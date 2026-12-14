"""Reproduce the offline trace explorer and GitHub Actions summary."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

from .contract import Task
from .engine import run

ROOT = Path(__file__).resolve().parents[1]
VIEWER = ROOT / "docs" / "index.html"
START = '<script type="application/json" id="runs">'
SCENARIOS = {"repair": "review_required", "clean": "review_required", "blocked": "blocked"}


def embed(html: str, runs: list[dict]) -> str:
    if html.count(START) != 1:
        raise ValueError("expected one trace container")
    before, content = html.split(START)
    _, end, after = content.partition("</script>")
    if not end:
        raise ValueError("missing end of trace container")
    payload = json.dumps(runs, indent=2, ensure_ascii=False).replace("<", "\\u003c")
    return before + START + payload + end + after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh embedded traces")
    args = parser.parse_args()
    traces = []
    print("## Text normalization · decision report\n")
    print("| Scenario | Attempts | Initial tests | Final tests | Handoff | Elapsed |")
    print("| --- | ---: | --- | --- | --- | ---: |")
    for scenario, expected in SCENARIOS.items():
        task = Task.load(ROOT / "examples" / f"{scenario}.json")
        start = perf_counter()
        trace = run(task)
        elapsed = (perf_counter() - start) * 1000
        if task.scenario != scenario or trace["state"] != expected:
            sys.exit(f"Unexpected result for {scenario}")
        traces.append(trace)
        steps = trace["attempts"]
        first = steps[0]["checks"][0]["summary"]
        last = steps[-1]["checks"][0]["summary"]
        print(f"| {scenario} | {len(steps)} | {first} | {last} | {expected} | {elapsed:.2f} ms |")
    print("\nThe blocked fixture must remain blocked. No model calls, merges or deployments.")
    original = VIEWER.read_text(encoding="utf-8")
    refreshed = embed(original, traces)
    if args.write:
        VIEWER.write_text(refreshed, encoding="utf-8", newline="\n")
    elif original != refreshed:
        sys.exit("Stale demo. Run python -m orchestrator.demo --write and inspect the change.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
