#!/usr/bin/env python3
"""Run the personnel pipeline with synthetic PSV fixtures and no services."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from personnel_quality import (
    COMPENSATION, COMPENSATION_SILVER, EXCEPTIONS, PERSONNEL, PERSONNEL_SILVER,
    evaluate_all,
)

HERE = Path(__file__).resolve().parent


def read_psv(path, fields):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="|")
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError(f"Unexpected header in {path.name}: expected {'|'.join(fields)}")
        rows = list(reader)
        if any(None in row or any(v is None for v in row.values()) for row in rows):
            raise ValueError(f"Malformed column count in {path.name}")
        return rows


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(rows)


def run(input_dir, output_dir):
    roster = read_psv(input_dir / "personnel_roster.psv", PERSONNEL)
    pay = read_psv(input_dir / "compensation_extract.psv", COMPENSATION)
    output = evaluate_all(roster, pay)
    output_dir.mkdir(parents=True, exist_ok=True)
    for key, file_name, fields in (
        ("personnel", "silver_personnel.csv", PERSONNEL_SILVER),
        ("compensation", "silver_compensation.csv", COMPENSATION_SILVER),
        ("exceptions", "quality_exceptions.csv", EXCEPTIONS),
    ):
        write_csv(output_dir / file_name, fields, output[key])
    by_reason = Counter()
    for source, _, reason, count in output["exceptions"]:
        by_reason[f"{source}.{reason}"] += count
    summary = {
        "input_personnel_rows": len(roster),
        "input_compensation_rows": len(pay),
        "silver_personnel_rows": len(output["personnel"]),
        "silver_compensation_rows": len(output["compensation"]),
        "exception_rows": sum(by_reason.values()),
        "exceptions_by_reason": dict(by_reason),
    }
    encoded = json.dumps(summary, indent=2, sort_keys=True)
    (output_dir / "quality_summary.json").write_text(encoded + "\n", encoding="utf-8")
    return encoded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=HERE / "data")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    print(run(args.input_dir, args.output_dir))


if __name__ == "__main__":
    main()
