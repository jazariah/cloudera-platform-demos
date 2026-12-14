# SOC and operations log analytics

A defensive analytics demo: correlate synthetic firewall decisions with synthetic service logs. Use the matches as places to start investigating, not as evidence of an incident or its cause.

    Synthetic firewall JSONL ──┐
                               ├─ NiFi → Iceberg → Impala/Hue
    Synthetic service JSONL ───┘

    Offline: the same fixtures and queries → Python + SQLite → JSON report

## Run locally

Requires Python 3.10+. No packages, accounts, credentials, services or network are needed.

    python3 demo.py
    python3 -m unittest discover -s tests -v

The demo reads **5 security events** and **7 operations logs**. It returns **3 candidate correlations**: errors on the same host up to 15 minutes after a firewall deny. It includes the exact 15-minute boundary and excludes earlier and later errors, warnings, and records on other hosts. A separate result summarizes severity by host and service component.

## Walkthrough

1. Inspect the two files in **data/**. Note the shared host identifier and UTC event times.
2. Run the demo. Find the host with the most errors and compare its error count with its matched patterns.
3. Pick one correlation and identify the extra evidence needed to establish a cause. Avoid treating multiple matches for one event as separate incidents.
4. Follow the [Cloudera lab runbook](docs/cloudera-runbook.md) for the NiFi → Iceberg → Impala path. The files in **nifi/** are record schemas, not importable flow files.

Locally verified: Python entry point, SQLite analysis and expected results, malformed-row and duplicate-ID handling. The Cloudera integration is documented but not run on a live cluster. This is not a production SIEM, detection rule, or workload benchmark.

All events, host names and messages are fictional; IP addresses come from documentation ranges.

---

**Author:** John Azariah ([@jazariah](https://github.com/jazariah))
