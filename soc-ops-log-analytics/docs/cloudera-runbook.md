# Rebuild in a Cloudera lab

This is a manual reference workflow, not a live-tested deployment. It assumes an Impala environment with Iceberg v2 and a compatible NiFi PutIceberg processor. Match the [Cloudera Iceberg ingestion instructions](https://docs.cloudera.com/cfm/latest/nifi-iceberg/topics/cfm-cdw-iceberg-ingest-buildflow.html) to your installed version. Processor options, storage credentials and supported catalogs vary by deployment.

## 1. Configure a shared catalog

Use the same Iceberg catalog and warehouse for NiFi and Impala. In the documented CDW workflow this is a Hive Catalog controller service pointing to the Hive Metastore used by CDW. Configure storage access and TLS outside the repository. Scope the write identity to the two lab tables and their storage locations, and use a read identity for the Hue walkthrough.

Run [the lab DDL](../sql/impala_setup.sql) in Hue's Impala editor. Pick a fresh database name if **telemetry_demo** conflicts with an existing dataset; don't reuse tables with a different schema. The example uses the [documented Iceberg storage handler](https://docs.cloudera.com/cdw-runtime/cloud/iceberg-how-to/topics/iceberg-create-table.html).

## 2. Build two NiFi flows

| Input fixture | JsonTreeReader schema | PutIceberg table |
| --- | --- | --- |
| data/security.jsonl | nifi/security_events.avsc | security_events |
| data/operations.jsonl | nifi/operations_logs.avsc | operations_logs |

- Use an approved source. On a single-node lab, GetFile from one dedicated staging directory per lane works. Stage copies because GetFile can remove source files. In a distributed deployment, use an approved shared storage source instead.
- For a deterministic single batch and compatibility with JSON readers, convert each fixture to a JSON array before staging. Example from this repo:

      python3 -c 'import json,sys; print(json.dumps([json.loads(line) for line in sys.stdin if line.strip()]))' < data/security.jsonl > /tmp/demo-security.json

  Repeat for operations.jsonl with a different output filename. Move the two files into their respective input directories.
- Configure a JsonTreeReader per lane with schema text from the matching Avro file and timestamp format **yyyy-MM-dd'T'HH:mm:ssXXX**. Validate a sample so event_ts becomes an Avro timestamp, not a string. Do not enable the sink until the reader types match the table.
- Wire each source to PutIceberg and select its reader, the shared catalog service, destination namespace and table. See the [PutIceberg configuration guide](https://docs.cloudera.com/cfm/latest/nifi-iceberg/topics/cfm-cdw-iceberg-ingest-target-processor.html).
- Route failures to a lab-only quarantine queue and inspect its records locally. Start the sinks before the file sources and ingest one copy of each batch. Iceberg appends are not deduplicated here: use a fresh lab namespace for replay, or arrange an authorized reset. The local SQLite primary keys do not apply in Iceberg.

## 3. Validate in Hue/Impala

Refresh catalog metadata if required in your deployment after the external writer commits. Select the lab namespace, then run:

    USE telemetry_demo;
    SELECT COUNT(*) FROM security_events;  -- 5 on one clean batch
    SELECT COUNT(*) FROM operations_logs;  -- 7 on one clean batch

Run [correlations.sql](../sql/correlations.sql) and [error_summary.sql](../sql/error_summary.sql). Expect 3 pairs with offsets of 240, 300 and 900 seconds. The query assumes UTC; verify your cluster's [timestamp conversion settings](https://docs.cloudera.com/runtime/7.3.4/impala-sql-reference/topics/impala-timestamp.html) if the offsets or displayed times disagree.

If data is missing, check NiFi's queues and the table namespace and location before changing the SQL. Do not enable collection of live logs without a separate authorization, privacy and retention review. The fixture workflow does not connect to live systems.
