"""Explicit CLI for the two public cases. No external document input."""

import argparse
import json
import math
import sys

from .context import APPROVED, get_case, infrastructure
from .review import review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=(*APPROVED, "both"), default="both")
    parser.add_argument("--live", action="store_true", help="use a local llama.cpp server")
    parser.add_argument("--hourly-usd", type=float, help="optional compute estimate per hour")
    parser.add_argument("--summary", action="store_true", help="emit a compact JSON audit record")
    args = parser.parse_args(argv)
    price = args.hourly_usd
    if price is not None and (not math.isfinite(price) or not 0 <= price <= 1_000_000):
        parser.error("invalid hourly rate")
    names = list(APPROVED) if args.case == "both" else [args.case]
    # Check every selected case before making any request.
    try:
        for name in names:
            get_case(name)
            infrastructure(name)
    except (ValueError, KeyError, TypeError, OSError):
        parser.error("preflight failed, check public fixtures and environment")
    if not args.live:
        print("Preflight passed. No model was contacted.")
        return 0
    reports = [review(name, price) for name in names]
    if args.summary:
        # Only bounded IDs and numeric counters are emitted. Never log raw model strings.
        compact = [{k: r[k] for k in ("domain", "recorded_at", "model", "document_sha256", "calls")}
                   for r in reports]
        print("HARNESS_RECORD=" + json.dumps(compact, separators=(",", ":"), allow_nan=False))
        for report in reports:
            print(report["domain"], report["state"], json.dumps(report["metrics"]))
    else:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
    return int(any(r["state"] == "blocked" for r in reports))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
