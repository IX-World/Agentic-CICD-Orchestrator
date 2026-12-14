"""Command-line entry point for local use and CI."""

import argparse
import json
import sys
from pathlib import Path

from .contract import Task
from .engine import run


def describe(report: dict) -> str:
    lines = [report["scenario"], report["goal"]]
    for step in report["attempts"]:
        policy = " → ".join(step["policy"]) or "identity"
        lines.append(f"\nAttempt {step['number']} · {policy}")
        for check in step["checks"]:
            status = "PASS" if check["passed"] else "FAIL"
            lines.append(f"  {status}  {check['agent']:<8} {check['summary']}")
            lines.extend(f"        {message}" for message in check["findings"])
        lines.append(f"{step['decision']} · {step['reason']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Review a text policy with three local agents.")
    parser.add_argument("task", type=Path, help="path to a JSON contract")
    parser.add_argument("--budget", type=int, choices=range(1, 6), default=2)
    parser.add_argument("--json", action="store_true", help="print a machine-readable trace")
    args = parser.parse_args(argv)
    try:
        report = run(Task.load(args.task), args.budget)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2) if args.json else describe(report))
    return 0 if report["state"] == "review_required" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
