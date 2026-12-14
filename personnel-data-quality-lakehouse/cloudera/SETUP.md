# Cloudera walkthrough

This is a **manual deployment guide**, not a NiFi import file. The local pipeline is tested; this walkthrough requires compatible running Cloudera services and is not an integration-test result.

## 1. Catalog, data location, credentials

Use a disposable development environment with a NiFi runtime whose installed processors support S3 and writing to an Iceberg catalog, a Spark 3 session or CDE job with that Iceberg catalog configured, and an Impala virtual warehouse that can see the resulting Iceberg tables. The table catalog client, authentication and cloud object storage are environment-specific. Verify the same catalog/warehouse storage path is accessible from all engines. Keep credentials in service-managed identities, secret-backed parameters, or your approved secret store. Do not export populated parameter contexts.

Substitute the actual authorized Spark catalog name for `demo_catalog` in `bronze.sql`. Run it as Spark SQL. Stage the two PSV fixtures in distinct inbound object prefixes that a limited demo identity can list and read. Give the NiFi writer permission only on the demo warehouse. Keep the Bronze input types as strings to preserve data quality problems.

## 2. NiFi: ingest two flows

Build one flow per input and route only the intended objects. The following pattern uses familiar processor names, but properties, processor availability, and supported catalog and version combinations depend on the installed runtime. Start with one file and prove it lands once before loading both.

1. Use `ListS3` → `FetchS3Object` (or your approved S3 ingress equivalent). In a single-file lab, pin object keys rather than ingesting other files from a shared prefix.
2. Configure a CSV reader with `|` separator, header enabled and **all-string field types** matching the respective Bronze DDL in `bronze.sql`. Either configure the reader directly on the Iceberg writer if supported or use `ConvertRecord` with an Avro writer and follow with an Avro reader. Do not coerce dates or pay to their final types in Bronze.
3. Wire success to the Iceberg record writer (for example, `PutIceberg` where supported by your version) and point each flow at the corresponding Bronze table. Route failure to a quarantine/output path or a monitored queue; never auto-terminate errors during validation. Apply backpressure and check data provenance during the demo.
4. With the included fixtures and empty tables, verify 5 personnel rows and 8 compensation rows. If reloading a file, avoid appending duplicates by using an isolated fresh namespace or a deployment-specific ingestion ledger; the demo quality dedupe does not replace ingress idempotency.

## 3. Spark/CDE: apply reusable rules

Ship `personnel_quality.py` as a Python dependency to driver and executors (use `--py-files` for `spark-submit` or the equivalent supported Python dependency mechanism for your CDE job). Configure Spark with the catalog previously used to create Bronze tables. For a Spark submission from the repository root:

```bash
spark-submit --py-files personnel_quality.py cloudera/spark_job.py \
  --namespace demo_catalog.personnel_demo
```

The default is a read-only preflight that calculates output counts. Add `--publish` only for a disposable namespace; it creates or replaces the three demo output tables individually, not as one transaction. Use it after checking that the catalog grants write access to those tables. Each replacement uses the Iceberg catalog writer. These are whole-fixture batches; this code does not implement CDC, incremental checkpoints, or production scaling for unusually high numbers of events per employee key. The Spark job applies the same per-employee rules as the local runner.

Expected preflight summary: 3 Silver personnel records, 3 Silver compensation records, 7 rejected input records (grouped in the exception output). Dates become typed in Silver. This demonstrator uses one currency-free integer for a fictional annual-pay figure; do not substitute payroll data.

## 4. Impala/Hue and Ranger

Open Hue using the Impala virtual warehouse that can see the Iceberg catalog. Refresh or invalidate its metadata as your environment requires, then run `hue_walkthrough.sql`.

Create a **Ranger masking policy** for the Impala service governing the demo namespace. Select `silver_personnel.contact_ref` for the restricted demonstration group, use a built-in masking type available on the platform, and verify the same query returns distinguishable masked/unmasked results for two authorized test users. Configure normal read permission as needed. The column contains invented strings, not real data or identifiers. A single SQL masking policy does not protect direct access to underlying cloud files; separately restrict other engines, object storage, and job identities.

## 5. Clean-up and repeatability

Use your team's namespace and storage lifecycle controls to remove only the isolated demo artifacts when no longer required. Never set up this repository against actual HR feeds or share raw exception tables. Before sharing flow exports, inspect parameter defaults, process provenance examples, paths, screenshots and any embedded properties for non-demo values.
