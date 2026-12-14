"""Synthetic HL7 v2 ADT demo; deliberately not a production HL7 parser."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Iterable, Iterator, NamedTuple


class InputRecord(NamedTuple):
    origin: str
    payload: str


def split_batch(text: str) -> Iterator[str]:
    """Frame synthetic messages on an MSH segment. Retain malformed prefixes."""
    current: list[str] = []
    for segment in text.splitlines():
        if not segment:
            continue
        if segment.startswith("MSH|") and current:
            yield "\r".join(current)
            current = []
        current.append(segment)
    if current:
        yield "\r".join(current)


def read_inputs(batch_dir: Path, stream_file: Path | None, stream_dir: Path | None = None) -> Iterator[InputRecord]:
    for path in sorted(batch_dir.glob("*.hl7")):
        for index, message in enumerate(split_batch(path.read_text(encoding="utf-8")), 1):
            yield InputRecord(f"batch:{path.name}:{index}", message)
    if stream_dir is not None:
        staged = []
        for path in stream_dir.glob("*.hl7"):
            match = re.fullmatch(r"([0-9]+)-([0-9]+)\.hl7", path.name)
            if not match:
                raise ValueError(f"Invalid streaming filename: {path.name}; use PARTITION-OFFSET.hl7")
            staged.append((int(match[1]), int(match[2]), path))
        for partition, offset, path in sorted(staged):
            # Decode bytes so transport line endings are retained in raw output.
            yield InputRecord(f"stream:{partition}:{offset}", path.read_bytes().decode("utf-8"))
        return
    if stream_file is None:
        return
    with stream_file.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid stream envelope on line {line_number}") from exc
            if not isinstance(event, dict) or not isinstance(event.get("payload"), str):
                raise ValueError(f"Missing text payload on stream line {line_number}")
            partition, offset = event.get("partition"), event.get("offset")
            if type(partition) is not int or type(offset) is not int or min(partition, offset) < 0:
                raise ValueError(f"Invalid partition/offset on stream line {line_number}")
            yield InputRecord(f"stream:{partition}:{offset}", event["payload"])


def parse_adt(payload: str) -> dict[str, str]:
    """Extract a small administrative subset of a pipe-delimited ADT message."""
    segments: dict[str, list[str]] = {}
    for line in payload.splitlines():
        fields = line.split("|")
        if len(fields) > 1:
            segments.setdefault(fields[0], fields)
    if not payload.startswith("MSH|"):
        raise ValueError("MISSING_LEADING_MSH")
    msh = segments["MSH"]
    if len(msh) < 10 or not msh[1] or not msh[9]:
        raise ValueError("MISSING_HEADER_FIELDS")
    component = msh[1][0]

    def component_field(fields: list[str], index: int) -> str:
        return fields[index].split(component)[0] if index < len(fields) else ""

    message_type = msh[8].split(component)
    if len(message_type) < 2 or message_type[0] != "ADT":
        raise ValueError("UNSUPPORTED_MESSAGE_TYPE")
    if not re.fullmatch("A[0-9]{2}", message_type[1]):
        raise ValueError("INVALID_ADT_TRIGGER")
    patient_id = component_field(segments.get("PID", []), 3)
    location = component_field(segments.get("PV1", []), 3)
    if not patient_id:
        raise ValueError("MISSING_PATIENT_ID")
    if not location:
        raise ValueError("MISSING_LOCATION")
    return {
        "sender_app": msh[2],
        "sender_facility": msh[3],
        "control_id": msh[9],
        "trigger": message_type[1],
        "message_timestamp_text": msh[6],
        "patient_id": patient_id,
        "location": location,
    }


def transform(records: Iterable[InputRecord]) -> tuple[list[dict], list[dict], list[dict]]:
    """Audit every delivery; publish only the first valid event per sender and control ID."""
    raw, parsed, exceptions = [], [], []
    seen: dict[tuple[str, str, str], str] = {}
    for delivery, record in enumerate(records, 1):
        canonical_payload = "\n".join(record.payload.splitlines())
        digest = hashlib.sha256(canonical_payload.encode()).hexdigest()
        envelope = {"delivery_number": delivery, "origin": record.origin, "payload_sha256": digest}
        raw.append({**envelope, "payload": record.payload})
        try:
            fields = parse_adt(record.payload)
        except ValueError as exc:
            exceptions.append({**envelope, "reason": str(exc)})
            continue
        key = (fields["sender_app"], fields["sender_facility"], fields["control_id"])
        if key in seen:
            reason = "DUPLICATE_MESSAGE" if seen[key] == digest else "CONTROL_ID_CONFLICT"
            exceptions.append({**envelope, "reason": reason})
            continue
        seen[key] = digest
        parsed.append({**envelope, **fields})
    return raw, parsed, exceptions


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    with path.open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(row, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    fixtures = Path(__file__).resolve().parent / "fixtures"
    parser.add_argument("--batch", type=Path, default=fixtures / "batch")
    streaming = parser.add_mutually_exclusive_group()
    streaming.add_argument("--stream", type=Path, help="local JSONL Kafka emulator fixture")
    streaming.add_argument("--stream-dir", type=Path, help="one message per PARTITION-OFFSET.hl7 file")
    parser.add_argument("--output", type=Path, default=Path("out"))
    args = parser.parse_args(argv)
    if not args.batch.is_dir():
        parser.error(f"Batch directory does not exist: {args.batch}")
    if args.stream_dir is not None and not args.stream_dir.is_dir():
        parser.error(f"Streaming directory does not exist: {args.stream_dir}")
    stream_file = args.stream
    if stream_file is None and args.stream_dir is None:
        stream_file = fixtures / "stream.jsonl"
    raw, parsed, exceptions = transform(read_inputs(args.batch, stream_file, args.stream_dir))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, rows in (("raw", raw), ("parsed", parsed), ("exceptions", exceptions)):
        write_jsonl(args.output / f"{name}.jsonl", rows)
    counts = {"raw": len(raw), "parsed": len(parsed), "exceptions": len(exceptions)}
    (args.output / "summary.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
