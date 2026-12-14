"""Portable quality rules shared by the local runner and the optional Spark job."""
from collections import Counter, defaultdict
from datetime import date

PERSONNEL = ("employee_id", "display_name", "division", "hire_date", "contact_ref")
COMPENSATION = ("employee_id", "effective_date", "annual_pay")
PERSONNEL_SILVER = PERSONNEL
COMPENSATION_SILVER = COMPENSATION
EXCEPTIONS = ("source", "employee_id", "reason", "row_count")


def clean_id(value):
    return str(value or "").strip().upper()


def clean_iso(value):
    raw = str(value or "").strip()
    try:
        parsed = date.fromisoformat(raw)
        if raw != parsed.isoformat():
            return None
        return raw
    except ValueError:
        return None


def clean_pay(value):
    raw = str(value or "").strip()
    if not raw.isascii() or not raw.isdigit() or len(raw) > 9:
        return None
    amount = int(raw)
    return amount if amount > 0 else None


def evaluate_group(employee_id, rosters, compensation):
    """Return (destination, row) pairs for a single normalized employee key."""
    bad = Counter()
    roster_rows = Counter()
    compensation_rows = Counter()
    for r in rosters:
        name, division, contact = (str(r.get(f) or "").strip()
                                   for f in ("display_name", "division", "contact_ref"))
        start = clean_iso(r.get("hire_date"))
        if not employee_id:
            bad["personnel", "missing_employee_id"] += 1
        elif not start:
            bad["personnel", "invalid_hire_date"] += 1
        elif not name or not division:
            bad["personnel", "missing_required_field"] += 1
        else:
            roster_rows[(employee_id, name, division, start, contact)] += 1
    if roster_rows:
        # An employee has one current roster record; deterministic fallback for ties.
        current = max(roster_rows, key=lambda r: (r[3], r[1], r[2], r[4]))
        yield "personnel", current
        for row, count in roster_rows.items():
            if count > 1:
                bad["personnel", "duplicate"] += count - 1
            if row != current:
                bad["personnel", "superseded_or_conflicting"] += 1
    for c in compensation:
        effective = clean_iso(c.get("effective_date"))
        amount = clean_pay(c.get("annual_pay"))
        if not employee_id:
            bad["compensation", "missing_employee_id"] += 1
        elif not effective:
            bad["compensation", "invalid_effective_date"] += 1
        elif amount is None:
            bad["compensation", "invalid_annual_pay"] += 1
        elif not roster_rows:
            bad["compensation", "unmatched_employee"] += 1
        else:
            compensation_rows[(employee_id, effective, amount)] += 1
    best_by_date = {}
    for row, count in sorted(compensation_rows.items()):
        _, effective, amount = row
        if count > 1:
            bad["compensation", "duplicate"] += count - 1
        if effective in best_by_date:
            bad["compensation", "conflicting_amount"] += 1
        best_by_date[effective] = amount
    for effective, amount in sorted(best_by_date.items()):
        yield "compensation", (employee_id, effective, amount)
    for (source, reason), count in sorted(bad.items()):
        yield "exceptions", (source, employee_id, reason, count)


def evaluate_all(rosters, compensation):
    """Group two iterable inputs, then run the same logic used by Spark."""
    roster_groups, compensation_groups = defaultdict(list), defaultdict(list)
    for row in rosters:
        roster_groups[clean_id(row.get("employee_id"))].append(row)
    for row in compensation:
        compensation_groups[clean_id(row.get("employee_id"))].append(row)
    outputs = {key: [] for key in ("personnel", "compensation", "exceptions")}
    for employee_id in sorted(set(roster_groups) | set(compensation_groups)):
        for destination, row in evaluate_group(
            employee_id, roster_groups[employee_id], compensation_groups[employee_id]
        ):
            outputs[destination].append(row)
    return outputs
