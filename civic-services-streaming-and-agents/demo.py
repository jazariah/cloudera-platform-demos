"""Standalone synthetic civic demo. No external calls unless using the loopback API."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
WINDOW_MS = 5 * 60 * 1000
SURGE_THRESHOLD = 3
FIELD_LABELS = {
    "employees_on_site": "Will other employees work at the home?",
    "business_deliveries": "Will business-related deliveries go to the home?",
    "parcel_reference": "What is the fictional parcel reference?",
    "exterior_sign": "Will you display an exterior sign?",
}


def read_json(path: Path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def get_catalog():
    return read_json(ROOT / "data/services.json")


def render_home_business_response(scenario: dict, catalog: dict) -> dict:
    """Apply an explicit, deterministic rule, not simulated LLM confidence."""
    if scenario.get("activity") != "home-based bookkeeping":
        return {
            "status": "unsupported_scenario",
            "disclaimer": "Synthetic demo only. Not official guidance.",
            "next_action": "Select the fictional home-based bookkeeping example.",
        }

    services = []
    missing = {}
    for key in ("business_licensing", "zoning"):
        record = catalog[key]
        services.append({
            "service": record["title"],
            "guidance": record["summary"],
            "source": record["id"],
        })
        for field in record["required_fields"]:
            value = scenario.get(field)
            # False is a supplied answer to a yes/no question, not a missing value.
            if value is None or (isinstance(value, str) and not value.strip()):
                missing.setdefault(field, {"question": FIELD_LABELS[field], "sources": []})
                missing[field]["sources"].append(record["id"])

    return {
        "status": "needs_information" if missing else "ready_for_fictional_review",
        "disclaimer": "Synthetic demo only. Not official guidance or a permit determination.",
        "relevant_services": services,
        "next_action": {
            "instruction": (
                "Provide the missing information before requesting a fictional review."
                if missing
                else "Submit the supplied answers to both fictional desks for review."
            ),
            "sources": [record["source"] for record in services],
        },
        "missing_information": missing,
    }


def isoformat_ms(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="seconds")


def read_events(path: Path):
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
                valid = (
                    isinstance(event, dict)
                    and all(isinstance(event.get(field), str) and event[field].strip()
                            for field in ("request_id", "district", "category", "source"))
                    and type(event.get("event_time_ms")) is int
                    and 0 <= event["event_time_ms"] < 4102444800000
                    and event.get("synthetic") is True
                )
                if not valid:
                    raise ValueError("expected valid service-request fields and synthetic=true")
            except ValueError as exc:
                raise ValueError(f"Invalid event on line {line_no}: {exc}") from exc
            yield event


def surge_alerts(events) -> list[dict]:
    counts = Counter()
    for event in events:
        if event["category"] == "streetlight":
            start = event["event_time_ms"] // WINDOW_MS * WINDOW_MS
            counts[(start, event["district"])] += 1
    return [
        {
            "alert_type": "streetlight_surge",
            "district": district,
            "window_start_utc": isoformat_ms(start),
            "window_end_utc": isoformat_ms(start + WINDOW_MS),
            "event_count": count,
            "synthetic": True,
        }
        for (start, district), count in sorted(counts.items())
        if count >= SURGE_THRESHOLD
    ]


class ServiceHandler(BaseHTTPRequestHandler):
    catalog = None

    def _send_json(self, status, body):
        payload = (json.dumps(body, ensure_ascii=True) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            self._send_json(200, {"status": "ok", "synthetic": True})
            return
        if url.path != "/services":
            self._send_json(404, {"error": "unknown path"})
            return
        try:
            params = parse_qs(url.query, keep_blank_values=True, max_num_fields=4)
        except ValueError:
            self._send_json(400, {"error": "invalid query"})
            return
        if set(params) != {"service"} or len(params["service"]) != 1 or not params["service"][0]:
            self._send_json(400, {"error": "specify exactly one service parameter"})
            return
        record = self.catalog.get(params["service"][0])
        if record is None:
            self._send_json(404, {"error": "unknown service"})
            return
        self._send_json(200, record)


def make_server(port: int = 0):
    class Handler(ServiceHandler):
        catalog = get_catalog()
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    agent = commands.add_parser("agent", help="Show grounded, deterministic sample output")
    agent.add_argument("--scenario", type=Path, default=ROOT / "data/home_bookkeeping.json")
    alerts = commands.add_parser("alerts", help="Show offline results for synthetic request events")
    alerts.add_argument("--events", type=Path, default=ROOT / "data/service_requests.jsonl")
    server = commands.add_parser("serve", help="Run the mock read-only directory on loopback")
    server.add_argument("--port", type=int, default=8080)
    args = cli.parse_args()

    try:
        if args.command == "serve":
            with make_server(args.port) as api:
                print(f"Mock directory listening on http://127.0.0.1:{api.server_port}", flush=True)
                try:
                    api.serve_forever()
                except KeyboardInterrupt:
                    pass
        elif args.command == "agent":
            scenario = read_json(args.scenario)
            if not isinstance(scenario, dict):
                raise ValueError("scenario must be a JSON object")
            print(json.dumps(render_home_business_response(scenario, get_catalog()), indent=2))
        elif args.command == "alerts":
            print(json.dumps(surge_alerts(read_events(args.events)), indent=2))
    except (ValueError, OSError) as exc:
        print(f"Demo error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
