# Personnel Data Quality Lakehouse

An end-to-end demo of how a data team can consolidate two batch feeds, identify data-quality problems, and provide governed query access. Everything in this repository is newly generated or written for the demo. People, identifiers and financial values are fictional; no source-system extracts are included.

```mermaid
flowchart LR
    PSV["Synthetic roster & compensation PSV"] --> S3["Object storage"]
    S3 --> NIFI["NiFi ingestion"]
    NIFI --> BRONZE["Bronze Iceberg tables"]
    BRONZE --> SPARK["Spark / CDE quality rules"]
    SPARK --> SILVER["Silver Iceberg tables"]
    SPARK --> EX["Quality exceptions"]
    SILVER --> BI["Impala / Hue"]
    EX --> BI
    RANGER["Ranger masking"] -.-> BI
```

## Try it locally

Requires Python 3.9+ and no extra packages. Run from this folder:

```bash
python3 run_demo.py
python3 -m unittest discover -s tests -v
```

The local runner maps the PSV files directly to the quality rules and publishes CSV/JSON rather than requiring an Iceberg catalog. It writes to `output/` (ignored by Git). Try `--input-dir` and `--output-dir` for a different fixture folder or destination.

Expected: 5 roster inputs, 8 compensation inputs, 3 accepted roster records, 3 accepted compensation records, and **7 rejected input rows**. The exception output groups rejected input rows by source, employee and reason, so use the `row_count` column to reconcile the total.

| Output | Meaning |
| --- | --- |
| `silver_personnel.csv` | Latest valid roster record per normalized employee ID. |
| `silver_compensation.csv` | One valid compensation row per matched employee and effective date. |
| `quality_exceptions.csv` | Counts for invalid dates, bad amounts, duplicates, conflicts, and unmatched IDs that occur in the input; no raw row payload. |
| `quality_summary.json` | Input/output counts and exception counts by reason. |

The demonstration normalizes employee identifiers and accepts only calendar-valid ISO dates. If multiple valid roster rows remain, it keeps the latest hire date, then uses a lexical tie-break. If two different pay figures share an employee and date, it keeps the higher figure and flags the alternative. Those are deterministic **demo** rules, not recommended production payroll rules; use trusted source priorities and business-owned exception handling in a real system.

## Run on Cloudera

See the [step-by-step setup](cloudera/SETUP.md). It includes Spark Bronze DDL, a Spark/CDE entry point using the same quality rules, a manually configured NiFi pattern and Hue/Impala verification SQL. Ranger masking is applied in your environment, not simulated by the local CSV runner.

**Verification scope:** Local end-to-end execution and unit tests go through the same transformation code as the Spark adapter. Cloud integrations, catalog permissions, NiFi processor settings and Ranger policies need to be validated in your own development tenant.

## Before public staging

Review changes and run the tests. Do not add real personnel data, internal paths/exported tenant settings, populated secrets, private screenshots or runtime outputs. If you want third parties to reuse this work, select an appropriate license before publishing; no license is granted by this repository.

---

**Author:** John Azariah ([@jazariah](https://github.com/jazariah))
