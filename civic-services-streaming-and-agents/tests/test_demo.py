import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from demo import get_catalog, make_server, read_events, render_home_business_response, surge_alerts

ROOT = Path(__file__).resolve().parents[1]


class DemoTests(unittest.TestCase):
    def cli(self, command):
        output = subprocess.check_output([sys.executable, "demo.py", command], cwd=ROOT)
        return json.loads(output)

    def test_agent_entrypoint(self):
        result = self.cli("agent")
        self.assertEqual(result["status"], "needs_information")
        self.assertEqual(len(result["missing_information"]), 4)
        self.assertEqual(
            {service["source"] for service in result["relevant_services"]},
            {"demo:business-licensing", "demo:zoning"},
        )

    def test_false_is_supplied_and_blank_is_missing(self):
        result = render_home_business_response({
            "activity": "home-based bookkeeping",
            "employees_on_site": False,
            "business_deliveries": False,
            "parcel_reference": " ",
            "exterior_sign": False,
        }, get_catalog())
        self.assertEqual(set(result["missing_information"]), {"parcel_reference"})
        result = render_home_business_response({
            "activity": "home-based bookkeeping",
            "employees_on_site": False,
            "business_deliveries": False,
            "parcel_reference": "EXAMPLE-PARCEL",
            "exterior_sign": False,
        }, get_catalog())
        self.assertEqual(result["status"], "ready_for_fictional_review")

    def test_unsupported_activity(self):
        result = render_home_business_response({"activity": "other"}, get_catalog())
        self.assertEqual(result["status"], "unsupported_scenario")
        self.assertNotIn("relevant_services", result)

    def test_alerts_entrypoint_and_fixture(self):
        expected = json.loads((ROOT / "data/expected_alerts.json").read_text())
        self.assertEqual(self.cli("alerts"), expected)
        self.assertEqual(len(expected), 1)
        self.assertEqual(expected[0]["event_count"], 4)
        self.assertEqual(expected[0]["district"], "D-01")
        self.assertEqual(surge_alerts([]), [])

    def test_bad_event_reports_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            path.write_text('{"synthetic": false}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid event on line 1"):
                list(read_events(path))

    def test_http_contract(self):
        with make_server() as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                with urlopen(base + "/services?service=zoning", timeout=2) as response:
                    data = json.load(response)
                    self.assertEqual(response.headers.get_content_type(), "application/json")
                    self.assertEqual(data["id"], "demo:zoning")
                with urlopen(base + "/health", timeout=2) as response:
                    self.assertIs(json.load(response)["synthetic"], True)
                for path, status in [
                    ("/services?service=unknown", 404),
                    ("/services", 400),
                    ("/services?service=zoning&service=directory", 400),
                    ("/other", 404),
                ]:
                    with self.assertRaises(HTTPError) as ctx:
                        urlopen(base + path, timeout=2)
                    self.assertEqual(ctx.exception.code, status)
                    ctx.exception.close()
            finally:
                server.shutdown()
                worker.join(timeout=2)
