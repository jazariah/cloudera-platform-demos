# Platform Demos

Small, self-contained demos of data-platform patterns: streaming, lakehouse ingestion, data quality and log analytics.
Each demo runs offline with the Python standard library and **entirely synthetic data**. The `platform`/`cloudera`/runbook folders describe how the same pattern maps onto NiFi, Kafka, Flink, Iceberg and Cloudera platform services (documented, not live-tested); the two Spark scripts there (`publish_iceberg.py`, `spark_job.py`) need PySpark.

**Author:** John Azariah ([@jazariah](https://github.com/jazariah))

| Demo | What it shows | Offline run | Platform reference |
|---|---|---|---|
| [civic-services-streaming-and-agents](civic-services-streaming-and-agents/) | A civic-services assistant that routes a fictional inquiry, plus a streaming job that detects streetlight-report surges | Python + local mock directory | NiFi, Flink SQL, Agent Studio notes |
| [hl7-healthcare-ingestion](hl7-healthcare-ingestion/) | Ingest fictional HL7 v2 ADT messages (batch + stream), keep the raw text for audit, publish a queryable projection; bad and duplicate messages handled | Python | NiFi, Kafka, Iceberg |
| [personnel-data-quality-lakehouse](personnel-data-quality-lakehouse/) | Consolidate two batch feeds, find data-quality problems, give governed query access (bronze/silver pattern) | Python | NiFi, Spark, Iceberg, Hue |
| [soc-ops-log-analytics](soc-ops-log-analytics/) | Correlate synthetic firewall decisions with service logs as investigation starting points | Python + SQLite | NiFi, Iceberg, Impala |

Each folder has its own README with run steps and what has and has not been tested. These are learning demos, not production systems. No license has been chosen yet.
