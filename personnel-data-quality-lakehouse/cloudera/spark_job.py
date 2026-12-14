#!/usr/bin/env python3
"""Read Bronze Iceberg tables and publish Silver/quality Iceberg tables."""
import argparse
import json
import re
from datetime import date

from pyspark.sql import SparkSession
from pyspark.sql.types import (
    DateType, LongType, StringType, StructField, StructType,
)

from personnel_quality import COMPENSATION, EXCEPTIONS, PERSONNEL, clean_id, evaluate_group

OUTPUTS = {
    "personnel": (
        "silver_personnel",
        PERSONNEL,
        (StringType, StringType, StringType, DateType, StringType),
        (3,),
    ),
    "compensation": (
        "silver_compensation",
        COMPENSATION,
        (StringType, DateType, LongType),
        (1,),
    ),
    "exceptions": (
        "quality_exceptions",
        EXCEPTIONS,
        (StringType, StringType, StringType, LongType),
        (),
    ),
}


def field_schema(fields, types):
    return StructType(
        [StructField(name, kind(), nullable=False) for name, kind in zip(fields, types)]
    )


def convert_dates(row, date_cols):
    return tuple(date.fromisoformat(v) if i in date_cols else v for i, v in enumerate(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--namespace", required=True,
        help="Spark catalog and namespace for a disposable demo, e.g. demo_catalog.personnel_demo",
    )
    parser.add_argument(
        "--publish", action="store_true",
        help="Replace the three demo output tables. Omit to calculate counts only.",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)+", args.namespace, re.ASCII):
        parser.error("--namespace must be dot-separated catalog/namespace identifiers")
    ns = args.namespace
    spark = SparkSession.builder.appName("personnel-quality-demo").getOrCreate()
    tagged = None
    try:
        def keyed(table, fields):
            return (
                spark.table(f"{ns}.{table}").select(*fields).rdd
                .map(lambda row: (clean_id(row.employee_id), row.asDict()))
            )

        tagged = (
            keyed("bronze_personnel", PERSONNEL)
            .cogroup(keyed("bronze_compensation", COMPENSATION))
            .flatMap(lambda item: evaluate_group(item[0], *item[1]))
            .persist()
        )
        counts = {name: 0 for name in OUTPUTS}
        counts.update(tagged.countByKey())
        rejection_total = tagged.filter(lambda entry: entry[0] == "exceptions").map(
            lambda entry: entry[1][3]
        ).sum()
        for key, (table, fields, types, dates) in OUTPUTS.items():
            if not args.publish:
                continue
            rows = tagged.filter(lambda entry: entry[0] == key).map(
                lambda entry: convert_dates(entry[1], dates)
            )
            spark.createDataFrame(rows, field_schema(fields, types)).writeTo(
                f"{ns}.{table}"
            ).using("iceberg").createOrReplace()
        print(json.dumps({"output_records": counts, "rejected_input_rows": rejection_total,
                          "published": args.publish}, sort_keys=True))
    finally:
        if tagged is not None:
            tagged.unpersist()
        spark.stop()


if __name__ == "__main__":
    main()
