"""Run a deterministic, offline SOC correlation demo using synthetic files only."""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLUMNS = {
    "security_events": ("event_id", "event_ts", "host_id", "category", "action", "source_ip", "destination_port"),
    "operations_logs": ("log_id", "event_ts", "host_id", "component", "level", "message", "environment"),
}


def unix_timestamp(value: str) -> int:
    return int(datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def load_fixture(db: sqlite3.Connection, table: str, fixture: Path) -> int:
    columns = COLUMNS[table]
    parameter_list = ", ".join("?" for _ in columns)
    insert_sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({parameter_list})"
    row_count = 0
    with fixture.open(encoding="utf-8") as source:
        for lineno, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                values = tuple(record[key] for key in columns)
                for key, value in zip(columns, values):
                    if key == "destination_port":
                        if type(value) is not int or not 1 <= value <= 65535:
                            raise ValueError("expected a valid port integer")
                    elif not isinstance(value, str) or not value:
                        raise ValueError(f"expected a nonempty string for {key}")
                unix_timestamp(record["event_ts"])
                db.execute(insert_sql, values)
            except (ValueError, KeyError, TypeError, sqlite3.IntegrityError) as exc:
                raise ValueError(f"{fixture.name}:{lineno}: {exc}") from exc
            row_count += 1
    return row_count


def run(data_dir: Path = ROOT / "data") -> dict:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_function("UNIX_TIMESTAMP", 1, unix_timestamp, deterministic=True)
    try:
        db.executescript((ROOT / "sql" / "local_schema.sql").read_text(encoding="utf-8"))
        counts = {
            "security": load_fixture(db, "security_events", data_dir / "security.jsonl"),
            "operations": load_fixture(db, "operations_logs", data_dir / "operations.jsonl"),
        }
        def query(name: str) -> list[dict]:
            statement = (ROOT / "sql" / name).read_text(encoding="utf-8")
            return [dict(row) for row in db.execute(statement)]

        return {"input_rows": counts, "correlations": query("correlations.sql"), "error_summary": query("error_summary.sql")}
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data", help="Directory containing the two JSONL fixtures")
    args = parser.parse_args()
    try:
        result = run(args.data_dir)
    except (OSError, ValueError) as exc:
        parser.exit(status=1, message=f"Demo could not run: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
