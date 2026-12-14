# Optional platform deployment

This is a documented adaptation, not an importable NiFi flow export. Processor families and fields can differ by NiFi distribution/version. Use the component help for your build; the [Cloudera NiFi support matrix](https://docs.cloudera.com/dataflow/cloud/support-matrix/topics/cdf-supported-nifi-processors.html) identifies relevant component families. Use a disposable namespace, dedicated Kafka topic/group and synthetic fixtures only.

## 1. Wire ingestion to a staging prefix

Keep source and staging prefixes separate to prevent loops. Grant only the needed list/read or write permissions to the runtime identities, use managed credentials or approved services, and use the correct service principals for your cluster. Do not enable payload logging, include keys in flow parameters, or persist credentials in flow exports.

| Route | NiFi wiring | Staging contract |
|---|---|---|
| Batch | `ListS3` → `FetchS3Object` → `PutS3Object` | Copy only known synthetic `.hl7` fixtures to a batch prefix. For this demo use flat, unique basenames. Keep multi-message batch files intact at staging; the parser frames them on leading `MSH|` segments. |
| Stream | `ConsumeKafka` or the supported version-specific raw-message equivalent (for example `ConsumeKafka_2_6`) → `UpdateAttribute` → `PutS3Object` | Produce **one UTF-8 HL7 message per Kafka record**. Disable demarcated aggregation so a FlowFile represents one record. Map the partition and offset emitted by the installed processor to a filename `PARTITION-OFFSET.hl7`. Confirm the output attributes with one synthetic record before enabling delivery. If the installed processor cannot expose individual partition and offset values, use an approved version-specific Kafka adapter providing those values rather than inventing them. |
| Failures | Route retries and terminal failures explicitly | Keep failed transfers out of the normal processing prefix; check queue metrics and bulletins before retrying. |

For a streaming replay, have your approved producer publish the decoded `payload` values from `fixtures/stream.jsonl` in order into **one Kafka partition**; the JSON lines themselves are the offline emulator, not the broker message values. Choose a fresh demonstration consumer group and use an earliest/reset position only for this synthetic topic. The broker assigns the actual offsets. Never reset a production consumer group. For the walkthrough, wait for the batch copy and all four stream files before snapshotting the staged input.

This wiring retains **one staged object per partition/offset**, so re-delivery of the same broker position may overwrite the same staging key; two distinct Kafka offsets carrying the same payload survive as separate receipts. Use single-topic staging as documented. If multiple topics are required, extend source identity to include the topic and handle ordering deliberately.

## 2. Parse the staging snapshot

Using an approved transfer tool, sync the two isolated staging prefixes to separate local directories, preserving the filenames:

```sh
python3 hl7_demo.py --batch ./staged/batch --stream-dir ./staged/stream --output ./out
```

This is a bounded demo snapshot, not an always-running streaming writer. The Kafka and batch paths transport raw messages; the same normalization then serves both paths. It is not safe to apply this demo implementation to production or real patient records.

## 3. Publish the three datasets to Iceberg

Use a Spark environment with an authorized, Iceberg-enabled catalog, access to storage, and the existing platform-specific connector configuration. Set the Spark default catalog to the same configured catalog used in the publish job, and run [create_tables.spark.sql](../sql/create_tables.spark.sql), or have an authorized operator create those tables. Validate the chosen managed Iceberg formats with the read engine before the demo.

Upload just `raw.jsonl`, `parsed.jsonl` and `exceptions.jsonl` to a Spark-readable staging directory using approved access. Submit `publish_iceberg.py` as a CDE Spark job, or use Spark directly. Example using shell variables you provide through approved mechanisms:

```sh
spark-submit publish_iceberg.py \
  --input "$HL7_OUTPUT_LOCATION" \
  --catalog "$HL7_ICEBERG_CATALOG" --namespace hl7_demo \
  --run-id local_demo_1
```

The [Apache Iceberg Spark write guide](https://iceberg.apache.org/docs/latest/spark-writes/) describes the writer interface. This writer deliberately publishes by append in a demo namespace and refuses an already-observed run ID. There is **no cross-table transaction, exactly-once guarantee, or deduplication across run IDs**. Use one publisher at a time. If it fails partway, inspect and clean up the partial run with the cluster operator before rerunning; do not blindly choose a new run ID. In a higher-volume design, implement a proper delivery ledger and supported merge/upsert semantics for parsed events, verify checkpoint behavior, and set retention and access policies for raw messages.

## 4. Validate in Spark or Hue/Impala

1. Use [validate.sql](../sql/validate.sql) against the catalog that sees the Spark-created tables. If a query engine cannot yet see them, check that it is attached to the same catalog and follow the installed engine's metadata-refresh procedure.
2. Expect `6 raw / 3 parsed / 3 exceptions` with the supplied fixture set, and no repeated parsed keys within a single run.
3. Show counts and exception **reasons**, not raw payloads, in a demo walkthrough. Only privileged personnel should see raw messages in a real system.
4. Remove only your scratch tables or staging prefix per your organization's disposal rules. Do not run cleanup against shared or production paths.

The reference parser, staged-file contract and end-to-end CLI were tested locally. The optional Spark publisher has been Python syntax-checked, but Spark/Iceberg DDL, cloud identities, Kafka and NiFi have not been executed in a live platform for this package.
