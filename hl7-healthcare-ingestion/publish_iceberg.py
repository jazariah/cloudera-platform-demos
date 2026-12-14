"""Publish local-demo JSONL output to three pre-existing Iceberg tables through Spark.

Run with spark-submit or Cloudera Data Engineering. No extra dependencies are needed
for hl7_demo.py; this optional adapter needs PySpark and a configured Iceberg catalog.
"""
import argparse
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Spark-readable directory with the three JSONL files")
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--namespace", default="hl7_demo")
    parser.add_argument("--run-id", required=True, help="new, non-sensitive ID for this planned append")
    args = parser.parse_args()
    for identifier in (args.catalog, args.namespace):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", identifier):
            parser.error("Catalog and namespace must be simple unquoted identifiers")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.run_id):
        parser.error("Run ID must be 1–64 letters, digits, underscores or hyphens")

    from pyspark.sql import SparkSession, functions as F

    spark = SparkSession.builder.appName("synthetic-hl7-demo-publisher").getOrCreate()
    common = "delivery_number BIGINT, origin STRING, payload_sha256 STRING"
    schemas = {
        "raw": (common + ", payload STRING", "raw_messages"),
        "parsed": (
            common + ", sender_app STRING, sender_facility STRING, control_id STRING, trigger STRING, "
            "message_timestamp_text STRING, patient_id STRING, location STRING", "parsed_events"
        ),
        "exceptions": (common + ", reason STRING", "exceptions"),
    }
    tables = {}
    for name, (schema, table) in schemas.items():
        full_table = f"{args.catalog}.{args.namespace}.{table}"
        if spark.table(full_table).where(F.col("run_id") == args.run_id).limit(1).count():
            raise RuntimeError(f"Run ID already exists in {full_table}. Inspect the existing run before retrying.")
        frame = spark.read.schema(schema).json(f"{args.input.rstrip('/')}/{name}.jsonl")
        tables[full_table] = frame.withColumn("run_id", F.lit(args.run_id))
    for table, frame in tables.items():
        frame.writeTo(table).append()
        print(f"Appended {table} for run {args.run_id}")
    spark.stop()


if __name__ == "__main__":
    main()
