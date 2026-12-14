import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from personnel_quality import clean_iso, clean_pay, evaluate_all

ROOT = Path(__file__).resolve().parents[1]


class DemoTests(unittest.TestCase):
    def test_entry_point(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            cmd = [sys.executable, "-B", str(ROOT / "run_demo.py"), "--output-dir", d]
            result = subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["input_personnel_rows"], 5)
            self.assertEqual(summary["input_compensation_rows"], 8)
            self.assertEqual(summary["silver_personnel_rows"], 3)
            self.assertEqual(summary["silver_compensation_rows"], 3)
            self.assertEqual(summary["exception_rows"], 7)
            self.assertEqual(summary["exceptions_by_reason"]["compensation.unmatched_employee"], 1)
            self.assertEqual(summary["exceptions_by_reason"]["compensation.conflicting_amount"], 1)
            with (output / "silver_compensation.csv").open() as f:
                selected = [(r["employee_id"], r["annual_pay"]) for r in csv.DictReader(f)]
            self.assertIn(("E-002", "71000"), selected)
            self.assertNotIn(("E-999", "54000"), selected)
            self.assertEqual(json.loads((output / "quality_summary.json").read_text()), summary)

    def test_strict_types(self):
        self.assertIsNone(clean_iso("20250101"))
        self.assertIsNone(clean_iso("2025-02-29"))
        self.assertEqual(clean_iso("2024-02-29"), "2024-02-29")
        self.assertIsNone(clean_pay("70,000"))
        self.assertIsNone(clean_pay("-123"))
        self.assertIsNone(clean_pay("0"))

    def test_empty(self):
        self.assertEqual(evaluate_all([], []), {
            "personnel": [], "compensation": [], "exceptions": []
        })


if __name__ == "__main__":
    unittest.main()
