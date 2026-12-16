import os

import findspark
findspark.init()

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, explode
from pyspark.sql.types import *

# Define the relevant schema from JSON
# Define schema of the incoming JSON from Kafka
issue_schema = StructType([
    StructField("url", StringType()),
    StructField("repository_url", StringType()),
    StructField("labels_url", StringType()),
    StructField("comments_url", StringType()),
    StructField("events_url", StringType()),
    StructField("html_url", StringType()),
    StructField("id", LongType()),
    StructField("node_id", StringType()),
    StructField("number", LongType()),
    StructField("title", StringType()),
    StructField("user", StructType([
        StructField("login", StringType()),
        StructField("id", LongType()),
        StructField("node_id", StringType()),
        StructField("avatar_url", StringType()),
        StructField("gravatar_id", StringType()),
        StructField("url", StringType()),
        StructField("html_url", StringType()),
        StructField("followers_url", StringType()),
        StructField("following_url", StringType()),
        StructField("gists_url", StringType()),
        StructField("starred_url", StringType()),
        StructField("subscriptions_url", StringType()),
        StructField("organizations_url", StringType()),
        StructField("repos_url", StringType()),
        StructField("events_url", StringType()),
        StructField("received_events_url", StringType()),
        StructField("type", StringType()),
        StructField("user_view_type", StringType()),
        StructField("site_admin", BooleanType())
    ])),
    StructField("labels", ArrayType(StructType([
        StructField("id", LongType()),
        StructField("node_id", StringType()),
        StructField("url", StringType()),
        StructField("name", StringType()),
        StructField("color", StringType()),
        StructField("default", BooleanType()),
        StructField("description", StringType())
    ]))),
    StructField("state", StringType()),
    StructField("locked", BooleanType()),
    StructField("assignee", StructType([
        StructField("login", StringType()),
        StructField("id", LongType()),
        StructField("node_id", StringType()),
        StructField("avatar_url", StringType()),
        StructField("gravatar_id", StringType()),
        StructField("url", StringType()),
        StructField("html_url", StringType()),
        StructField("followers_url", StringType()),
        StructField("following_url", StringType()),
        StructField("gists_url", StringType()),
        StructField("starred_url", StringType()),
        StructField("subscriptions_url", StringType()),
        StructField("organizations_url", StringType()),
        StructField("repos_url", StringType()),
        StructField("events_url", StringType()),
        StructField("received_events_url", StringType()),
        StructField("type", StringType()),
        StructField("user_view_type", StringType()),
        StructField("site_admin", BooleanType())
    ])),
    StructField("assignees", ArrayType(MapType(StringType(), StringType()))),
    StructField("milestone", NullType()),
    StructField("comments", LongType()),
    StructField("created_at", StringType()),
    StructField("updated_at", StringType()),
    StructField("closed_at", StringType()),
    StructField("author_association", StringType()),
    StructField("type", StringType()),
    StructField("active_lock_reason", StringType()),
    StructField("draft", BooleanType()),
    StructField("pull_request", StructType([
        StructField("url", StringType()),
        StructField("html_url", StringType()),
        StructField("diff_url", StringType()),
        StructField("patch_url", StringType()),
        StructField("merged_at", StringType())
    ])),
    StructField("body", StringType()),
    StructField("closed_by", NullType()),
    StructField("reactions", StructType([
        StructField("url", StringType()),
        StructField("total_count", LongType()),
        StructField("+1", LongType()),
        StructField("-1", LongType()),
        StructField("laugh", LongType()),
        StructField("hooray", LongType()),
        StructField("confused", LongType()),
        StructField("heart", LongType()),
        StructField("rocket", LongType()),
        StructField("eyes", LongType())
    ])),
    StructField("timeline_url", StringType()),
    StructField("performed_via_github_app", NullType()),
    StructField("state_reason", StringType())
])

# Spark session with S3 and MySQL connector settings
spark = SparkSession.builder \
    .appName("S3ToMySQL") \
    .config("spark.hadoop.fs.s3a.endpoint", "http://localhost:4566") \
    .config("spark.hadoop.fs.s3a.access.key", os.environ.get("AWS_ACCESS_KEY_ID", "mock")) \
    .config("spark.hadoop.fs.s3a.secret.key", os.environ.get("AWS_SECRET_ACCESS_KEY", "mock")) \
    .config("spark.hadoop.fs.s3a.path.style.access", "true") \
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false") \
    .getOrCreate()

# Read all JSON files under the 'issues' prefix
raw_df = spark.read.option("multiline", "true").schema(issue_schema).json("s3a://github-pipeline-bucket/issues/*.json")

exploded_df = (
    raw_df.select("id", "title", explode("labels").alias("label"))
    .select("id", "title", col("label.name").alias("program_name"))
    .where(col("program_name").isNotNull())
    # Primary key is (id, program_name): drop repeats so one run cannot collide with itself.
    .dropDuplicates(["id", "program_name"])
)

# Write to local filesystem partitioned by label name
#exploded_df.write \
#    .mode("overwrite") \
#    .partitionBy("program_name") \
#    .format("json") \
#    .save("file:///D:/projects/real-time-pipeline/issues_partitioned_by_label")


exploded_df.show()

UPSERT_SQL = (
    "INSERT INTO issues (id, title, program_name) VALUES (%s, %s, %s) "
    "ON DUPLICATE KEY UPDATE title = VALUES(title)"
)


def upsert_partition(rows):
    """Upsert one partition. Re-running the job updates rows instead of failing on duplicate keys."""
    import mysql.connector  # imported here so it resolves on the executor

    batch = [(r["id"], r["title"], r["program_name"]) for r in rows]
    if not batch:
        return
    conn = mysql.connector.connect(
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ["MYSQL_PASSWORD"],
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3307")),
        database=os.environ.get("MYSQL_DATABASE", "github"),
    )
    try:
        cursor = conn.cursor()
        cursor.executemany(UPSERT_SQL, batch)
        conn.commit()
    finally:
        conn.close()


os.environ["MYSQL_PASSWORD"]  # fail fast on the driver before any work starts
exploded_df.foreachPartition(upsert_partition)

print("Database table updated.")

spark.stop()
