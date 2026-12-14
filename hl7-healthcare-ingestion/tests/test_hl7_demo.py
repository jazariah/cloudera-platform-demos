import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hl7_demo import InputRecord, parse_adt, read_inputs, split_batch, transform

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_batch_cr_and_crlf(self):
        data = (ROOT / "fixtures/batch/synthetic-adt.hl7").read_text()
        for newline in ("\r", "\r\n"):
            messages = list(split_batch(newline.join(data.splitlines())))
            self.assertEqual(2, len(messages))
            self.assertEqual("A08", parse_adt(messages[1])["trigger"])

    def test_dedup_conflict_and_malformed(self):
        raw, parsed, exceptions = transform(read_inputs(ROOT / "fixtures/batch", ROOT / "fixtures/stream.jsonl"))
        self.assertEqual((6, 3, 3), (len(raw), len(parsed), len(exceptions)))
        self.assertEqual(["DUPLICATE_MESSAGE", "MISSING_PATIENT_ID", "CONTROL_ID_CONFLICT"], [x["reason"] for x in exceptions])
        self.assertEqual(["A01", "A08", "A02"], [x["trigger"] for x in parsed])
        self.assertEqual("DEMO_WARD_B", parsed[2]["location"])
        self.assertTrue(all("payload" in x for x in raw))
        self.assertTrue(all("payload" not in x for x in parsed + exceptions))
        self.assertEqual(raw[0]["payload_sha256"], raw[2]["payload_sha256"])

    def test_newline_normalization_does_not_change_raw(self):
        batch = (ROOT / "fixtures/batch/synthetic-adt.hl7").read_text()
        payload = list(split_batch(batch))[0]
        alt = payload.replace("\r", "\r\n") + "\r\n"
        raw, parsed, exceptions = transform([InputRecord("a", payload), InputRecord("b", alt)])
        self.assertEqual(alt, raw[1]["payload"])
        self.assertEqual(1, len(parsed))
        self.assertEqual("DUPLICATE_MESSAGE", exceptions[0]["reason"])

    def test_bad_batch_prefix_quarantined(self):
        raw, parsed, exceptions = transform([InputRecord("bad", "this is not HL7")])
        self.assertEqual(1, len(raw))
        self.assertFalse(parsed)
        self.assertEqual("MISSING_LEADING_MSH", exceptions[0]["reason"])

    def test_staged_kafka_files(self):
        with tempfile.TemporaryDirectory() as stage:
            entries = [json.loads(line) for line in (ROOT / "fixtures/stream.jsonl").read_text().splitlines()]
            for row in reversed(entries):
                (Path(stage) / f"{row['partition']}-{row['offset']}.hl7").write_bytes(row["payload"].encode())
            raw, parsed, exceptions = transform(read_inputs(ROOT / "fixtures/batch", None, Path(stage)))
            self.assertEqual((6, 3, 3), (len(raw), len(parsed), len(exceptions)))
            self.assertEqual(entries[0]["payload"], raw[2]["payload"])

    def test_public_cli(self):
        with tempfile.TemporaryDirectory() as output:
            result = subprocess.run([sys.executable, "hl7_demo.py", "--output", output], cwd=ROOT, check=True, capture_output=True, text=True)
            self.assertEqual({"raw": 6, "parsed": 3, "exceptions": 3}, json.loads(result.stdout))
            self.assertEqual(3, len((Path(output) / "parsed.jsonl").read_text().splitlines()))


if __name__ == "__main__":
    unittest.main()
