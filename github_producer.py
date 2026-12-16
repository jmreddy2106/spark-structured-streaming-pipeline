import json
import logging
import os

import requests
from kafka import KafkaProducer

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("github_producer")

KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
GITHUB_URL = "https://api.github.com/repos/apache/spark/issues"


def on_send_success(record_metadata):
    log.info("Sent to %s [partition %s]", record_metadata.topic, record_metadata.partition)


def on_send_error(excp):
    log.error("Failed to send: %s", excp)


def fetch_issues():
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.get(GITHUB_URL, headers=headers, timeout=30)
    response.raise_for_status()  # a rate-limit or error body must never be sent as data
    return response.json()


def main():
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: str(k).encode("utf-8"),
        acks="all",
        retries=5,
    )
    try:
        for item in fetch_issues():
            producer.send("github-issues", key=item["id"], value=item) \
                .add_callback(on_send_success).add_errback(on_send_error)
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()
