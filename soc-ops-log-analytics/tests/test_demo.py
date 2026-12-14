import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from demo import ROOT, run


class DemoTest(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as working_dir:
            result = subprocess.run(
                [sys.executable, str(ROOT / "demo.py")],
                check=True, capture_output=True, text=True, cwd=working_dir,
            )
        data = json.loads(result.stdout)
        self.assertEqual(data["input_rows"], {"security": 5, "operations": 7})
        self.assertEqual(
            [(r["event_id"], r["log_id"], r["seconds_after"]) for r in data["correlations"]],
            [("sec-001", "ops-002", 240), ("sec-003", "ops-003", 300), ("sec-005", "ops-006", 900)],
        )
        self.assertEqual(data["error_summary"][0]["host_id"], "demo-web-01")
        self.assertEqual(data["error_summary"][0]["error_count"], 3)

    def test_malformed_data_is_not_silently_counted(self):
        with tempfile.TemporaryDirectory() as scratch:
            data = Path(scratch)
            (data / "security.jsonl").write_text("{bad json}\n", encoding="utf-8")
            (data / "operations.jsonl").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"security\.jsonl:1:"):
                run(data)

    def test_duplicate_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as scratch:
            data = Path(scratch)
            line = (ROOT / "data/security.jsonl").read_text(encoding="utf-8").splitlines()[0]
            (data / "security.jsonl").write_text(line + "\n" + line + "\n", encoding="utf-8")
            (data / "operations.jsonl").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"security\.jsonl:2:"):
                run(data)
