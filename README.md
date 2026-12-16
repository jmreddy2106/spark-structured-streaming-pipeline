# 🚀 End-to-End GitHub Data Pipeline with Docker, Kafka, Spark, MySQL, React Dashboard

This project demonstrates a complete, containerized data pipeline for collecting GitHub data, processing it using Spark, storing it in MySQL, and visualizing it via a React dashboard. The infrastructure is simulated locally using Docker, LocalStack, and Terraform.

---

## 📦 **Tech Stack**

- **Docker & Docker Compose** — Containerization
- **LocalStack** — Local AWS Cloud Simulation (S3)
- **Terraform** — Infrastructure as Code
- **Kafka** — Real-time Streaming
- **PySpark** — Data Transformation
- **MySQL** — Relational Database
- **Flask** — REST API Backend
- **React** — Frontend Dashboard

---

## Pipeline Design

![spark-streaming-](./images/project-logo.png)

## 🛠️ **Setup Instructions**

### 1. **Docker & LocalStack**

- Install Docker:

  - [Windows Guide](https://docs.docker.com/desktop/setup/install/windows-install/)
  - [Mac Guide](https://docs.docker.com/desktop/setup/install/mac-install/)

- Pull and Run LocalStack:
  ```bash
    docker run -d --name localstack -p 4566:4566 -e SERVICES=s3,iam,lambda -e DEFAULT_REGION=us-east-1 -e HOSTNAME_EXTERNAL=localhost localstack/localstack
  ```
- Start Other Images:
  ```bash
    cd docker-img
    cp .env.example .env     # local test values; .env is git-ignored
    docker compose up -d
  ```
- Export the same MySQL password for the Python scripts (they fail fast if it is missing):
  ```bash
    export MYSQL_PASSWORD=password          # Mac/Linux
    $env:MYSQL_PASSWORD = "password"        # Windows PowerShell
  ```
  Optional: `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (default `mock` for LocalStack) and `GITHUB_TOKEN` (raises the GitHub API rate limit). See `docker-img/.env.example`.
- If you used an older checkout, run `docker compose down` first so MySQL re-creates the `issues` table with the new primary key `(id, program_name)`.
- once you run the above command `docker compose`, it will create Kafka, Zookeeper and MySQL. The MySQL exposed port from `3306 -> 3307`. You need carefully, configure for back-edn API in Python to interact with MySQL

- ### Create a kafka topic (Manual)

  - From command prompt/terminal login to kafka container
    ```bash
        docker exec -it <CONTAINER_ID> bash
    ```
  - Create a topic
    ```bash
    kafka-topics.sh --bootstrap-server localhost:9092 --create --topic github-issues  --replication-factor 1 --partitions 1 || echo "Topic may already exist"
    ```
  - List all & describe the topic

    ```bash
    kafka-topics.sh --bootstrap-server localhost:9092 --list

    kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic github-issues
    ```

  - Produce a message to the topic (after running the `github_producer.py`)

    ```bash
    kafka-console-producer.sh --bootstrap-server localhost:9092 --topic github-issues --from-beginning --max-messages 1 --property print.timestamp=true --property print.key=true
    ```

  - Inspect end offsets (fast)

    ```bash
    kafka-run-class.sh kafka.tools.GetOffsetShell --bootstrap-server localhost:9092 --topic github-issues --time -1
    ```

### 2. Provision AWS Resources with Terraform

- Install Terraform: Terraform Installation as per your OS.
  - [Download Terraform](https://developer.hashicorp.com/terraform/install)
- From the terraforms directory:
  ```bash
    terraform init
    terraform plan
    terraform apply -auto-approve
  ```
- Test S3 Bucket:
  ```bash
    curl http://localhost:4566/github-pipeline-bucket
  ```

### 3. Kafka Monitoring (Optional)

- Install Offset Explorer: https://www.kafkatool.com/

- Useful for inspecting Kafka topics and messages.

### 4. Python Environment & Dependencies

- Create and activate a virtual environment:
  ```bash
    python -m venv .myenv         # Windows
    python3 -m venv .myenv        # Mac/Linux
    .myenv\Scripts\activate       # Windows
    source .myenv/bin/activate    # Mac/Linux
  ```
- Install dependencies:
  ```bash
        pip install -r requirements.txt
  ```

### 📊 Pipeline Workflow

#### Step 1: GitHub Data Producer

    python github_producer.py

#### Step 2: Kafka to S3 Consumer

    python kafka_to_s3.py

#### Step 3: Spark Processing to MySQL

To run PySpark job, follow below step up.

- Download the [spark-hadoop](https://archive.apache.org/dist/spark/spark-3.5.5/spark-3.5.5-bin-hadoop3.tgz) and extract or unzip into `C:\` on windows or `/opt/` in Linux (change permissions ot read and write). Add the spark directory to your system `PATH` and `SPARK_HOME`. Once the `SPARK_HOME`, set completed, run the `spark-shell` in cmd/terminal.

- Spark-hadoop needs hadoop native libraries (really no need Hadoop environment). Download the [winuntils](https://github.com/steveloughran/winutils/tree/master/hadoop-3.0.0/bin).

  - For Windows systems: create a directory hadoop\bin in `C:\` and place the `winutils.exe` and `hadoop.dll`. Add this directory to system PATH as `HADOOP_HOME`.
  - For Linux systems: Download hadoop native support [Hadoop](https://dlcdn.apache.org/hadoop/common/hadoop-3.3.5/hadoop-3.3.5.tar.gz). Untar `hadoop-3.3.5` to `/opt/hadoop` and add `HADOOP_HOME` to system path.

    ```bash
    export HADOOP_HOME=/opt/hadoop
    export PATH=$PATH:$HADOOP_HOME/bin
    export LD_LIBRARY_PATH=$HADOOP_HOME/lib/native:$LD_LIBRARY_PATH
    ```

    - Verify Native Library loading:
      ```bash
      hadoop checknative -a
      ```
    - Set the permission if needed
      ```bash
      chmod -R 755 $HADOOP_HOME/bin
      chmod -R 755 $HADOOP_HOME/sbin
      ```
    - Spark-Shell Errors: Set `HADOOP_HOME` in `spark-env.sh`
      ```bash
      echo "export HADOOP_HOME=/path/to/hadoop" >> $SPARK_HOME/conf/spark-env.sh
      ```

- You need extra .jars to rea from S3A raw data from localstack to MySQL curated data. Download below `.jars ` and copy/move files to `<SPARK-HOME>/jars/`.

- [MySQL Drivers](https://cdn.mysql.com/archives/mysql-connector-java-8.3/mysql-connector-j-8.3.0.zip)
- [Hadoop-AWS](https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.1/hadoop-aws-3.3.1.jar)
- [AWS-java-sdk-Bundle](https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.11.1026/aws-java-sdk-bundle-1.11.1026.jar)

  ```
  python spark_s3_to_mysql.py
  ```

### 🌐 Backend API

- Run the Flask server:
  ```
  python flask_app.py
  ```
- Endpoints: `GET /issues` (rows from MySQL) and `GET /health`. Database errors return 503/500 instead of a stack trace.
- Run the tests: `pip install pytest` then `python -m pytest tests`

### 💻 Frontend Dashboard

- Navigate to `react-dashboard` directory:

  ```
  npm install
  npm start
  ```

- Access the dashboard at:
  ```
  http://localhost:3000
  ```

### 🐳 Docker Container Access

- To access a running container:
  ```
  docker exec -it <CONTAINER_ID> bash
  ```

### 📂 Directory Structure

    ├── docker-img/           # docker-compose.yml, init.sql, .env.example
    ├── tests/                # pytest tests (Flask API)
    ├── terraforms/           # Terraform scripts
    ├── react-dashboard/      # Frontend React app
    ├── github_producer.py    # GitHub Kafka producer
    ├── kafka_to_s3.py        # Kafka consumer to S3
    ├── spark_s3_to_mysql.py  # Spark transformation script
    ├── flask_app.py          # Backend API server
    ├── requirements.txt      # Python dependencies
    └── README.md              # Project documentation

### 📣 Notes

- Recommended to use .myenv for your virtual environments to easily ignore them via .gitignore.
- Configuration and secrets: never commit `.env`. `docker-img/.env.example` holds safe local test values only; use a secrets manager outside local development.
- Re-running is safe: the consumer commits Kafka offsets only after the S3 upload and writes deterministic object keys, and the Spark job upserts into MySQL on the key `(id, program_name)`.
- LocalStack provides a cost-effective testing environment without deploying to AWS.
- Offset Explorer is optional but helpful for inspecting Kafka messages.
