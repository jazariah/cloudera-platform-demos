# Synthetic HL7 ingestion with NiFi and Iceberg

Ingest fictional HL7 v2 ADT messages from an object-store batch path and a Kafka stream. Preserve the received message text for auditing, then publish a small, queryable administrative projection. Bad messages, repeated deliveries and reused control IDs are visible separately.

**This repo uses entirely fictional administrative fixtures. It does not process real patient data, model a production interface or claim compliance.**

## Run on a laptop

Requires Python 3.10+; no packages, network access, containers or credentials.

```sh
python3 hl7_demo.py
python3 -m unittest discover -s tests -v
```

The demo prints `{"exceptions": 3, "parsed": 3, "raw": 6}` and creates:

| Local output | Contents |
|---|---|
| `out/raw.jsonl` | One receipt per delivery, including the received message text and its checksum |
| `out/parsed.jsonl` | Three distinct ADT events with a synthetic identifier, trigger and location |
| `out/exceptions.jsonl` | One identical repeat, one missing-identifier message and one conflicting control ID |
| `out/summary.json` | Counts for the live walkthrough |

Batch inputs are multiplexed text files. The streaming fixture stores each Kafka-like delivery in an envelope with a partition, offset and text payload. Another CLI mode reads one staged file per Kafka delivery:

```sh
python3 hl7_demo.py --batch ./staged/batch --stream-dir ./staged/stream --output ./out
```

## Architecture

```mermaid
flowchart LR
  S3["Object store: ADT batch"] --> NF["NiFi: list and fetch"]
  K["Kafka: one message per record"] --> NC["NiFi: consume"]
  NF --> S["Staging"]
  NC --> S
  S --> P["Reference parser and quality rules"]
  P --> R["Raw Iceberg"]
  P --> D["Parsed Iceberg"]
  P --> Q["Exception Iceberg"]
  R --> E["Read-only validation"]
  D --> E
  Q --> E
```

[Platform runbook](docs/platform-runbook.md) documents the NiFi staging paths and the optional Spark/CDE Iceberg writer. [SQL checks](sql/validate.sql) reconcile the results and identify repeat keys. Python tests exercise the offline entry point and both fixture and staged ingestion formats. NiFi, Kafka, cloud object storage, Cloudera and an Iceberg cluster are **not required for those tests and were not exercised**.

## Scope and publication checks

- The parser handles the illustrated pipe-delimited ADT shape, not arbitrary HL7 variants. It does not implement full delimiter escaping, repetitions, continuations, MLLP framing, acknowledgments, clinical validation or encoding negotiation.
- Deduplication is deterministic within one run and uses the sending application, sending facility and message control ID. A matching checksum denotes a repeated message; a changed body under the same key is quarantined. Raw rows retain message text; batch framing normalizes the segment separators to CR before a message is passed into the parser. This is not a byte-for-byte archival claim for the original full batch.
- Keep just the included synthetic fixtures. Do not add actual identifiers, captured messages, interface definitions from real environments, screenshots, object-store names, credential stores or cluster endpoints. Review files and Git history before pushing. Add a license only after establishing rights and choosing the license yourself.

---

**Author:** John Azariah ([@jazariah](https://github.com/jazariah))
