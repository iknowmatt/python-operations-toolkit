"""Summarize JSON Lines service events without retaining request data."""

import json
import os
import sys
from collections import Counter


def summarize(lines, allowed=("api", "worker", "web")):
    """Count server errors separately from invalid input and client errors."""
    totals, failures = Counter(), Counter()
    invalid = 0
    for line in lines:
        try:
            event = json.loads(line)
        except (ValueError, RecursionError):
            invalid += 1
            continue
        if not isinstance(event, dict):
            invalid += 1
            continue
        name, status = event.get("service"), event.get("status")
        valid_name = isinstance(name, str) and name in allowed
        valid_status = type(status) is int and 100 <= status <= 599
        if not valid_name or not valid_status:
            invalid += 1
            continue
        totals[name] += 1
        if 500 <= status <= 599:
            failures[name] += 1
    return {
        "invalid": invalid,
        "services": {
            name: {"requests": count, "server_errors": failures[name]}
            for name, count in sorted(totals.items())
        },
    }


def main(lines):
    allowed = os.getenv('HEALTH_SERVICES', 'api,worker,web').split(',')
    report = summarize(lines, {s.strip() for s in allowed if s.strip()})
    print(json.dumps(report, indent=2))
    if report["invalid"] or not report["services"]:
        return 2
    return int(any(item["server_errors"] for item in report["services"].values()))


if __name__ == "__main__":
    sys.exit(main(sys.stdin))
