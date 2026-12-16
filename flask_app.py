import logging
import os

import mysql.connector
from flask import Flask, jsonify
from flask_cors import CORS

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)


def get_connection():
    # MYSQL_PASSWORD has no default on purpose: fail fast when it is missing.
    return mysql.connector.connect(
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ["MYSQL_PASSWORD"],
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3307")),
        database=os.environ.get("MYSQL_DATABASE", "github"),
        connection_timeout=5,
    )


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/issues")
def get_issues():
    try:
        conn = get_connection()
    except mysql.connector.Error:
        log.exception("MySQL connection failed")
        return jsonify({"error": "database unavailable"}), 503
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, program_name FROM issues;")
        rows = cursor.fetchall()
        cursor.close()
    except mysql.connector.Error:
        log.exception("MySQL query failed")
        return jsonify({"error": "query failed"}), 500
    finally:
        conn.close()
    return jsonify([{"id": r[0], "title": r[1], "program_name": r[2]} for r in rows])


if __name__ == "__main__":
    app.run(port=5000)
