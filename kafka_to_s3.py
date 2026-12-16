import json
import logging
import os
import signal

import boto3
from kafka import KafkaConsumer

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("kafka_to_s3")

# --- CONFIGURATION ---
KAFKA_TOPIC = "github-issues"
KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_GROUP_ID = "github-issues-s3-lander"

S3_BUCKET = "github-pipeline-bucket"
S3_PREFIX = "issues/"  # S3 folder
LOCALSTACK_ENDPOINT = "http://localhost:4566"
AWS_ACCESS_KEY = os.environ.get("AWS_ACCESS_KEY_ID", "mock")
AWS_SECRET_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY", "mock")

running = True


def _stop(signum, frame):
    global running
    running = False


def main():
    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    s3 = boto3.client(
        "s3",
        endpoint_url=LOCALSTACK_ENDPOINT,
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        region_name="us-east-1",
    )
    consumer = KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=KAFKA_GROUP_ID,
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=1000,  # lets the loop notice a shutdown request
    )
    log.info("Listening to topic '%s'...", KAFKA_TOPIC)
    try:
        while running:
            for message in consumer:
                # Deterministic key: a redelivered message overwrites itself, no duplicates.
                s3_key = f"{S3_PREFIX}{message.topic}-{message.partition}-{message.offset}.json"
                s3.put_object(
                    Bucket=S3_BUCKET,
                    Key=s3_key,
                    Body=json.dumps(message.value, indent=2),
                    ContentType="application/json",
                )
                consumer.commit()  # commit only after the object is stored
                log.info("Uploaded: %s", s3_key)
                if not running:
                    break
    finally:
        consumer.close()
        log.info("Consumer closed")


if __name__ == "__main__":
    main()
