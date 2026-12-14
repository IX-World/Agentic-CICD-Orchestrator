"""Check the frozen four-call public benchmark and render its offline viewer."""

import argparse
import json
import sys
from datetime import date

from . import llm
from .context import APPROVED, ROOT, get_case
from .review import report_for

VIEWER = ROOT / "docs" / "index.html"
RECORD = ROOT / "harness" / "reference.json"
BASELINE = ROOT / "harness" / "baseline.json"
START = '<script type="application/json" id="reports">'
RUNS = "https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/runs/"


def checked_report(item: dict, domain: str, model: str) -> dict:
    case = get_case(domain)
    if set(item) != {"domain", "document_sha256", "recorded_at", "model", "calls"}:
        raise ValueError("unexpected record")
    if item["domain"] != domain or item["document_sha256"] != APPROVED[domain]:
        raise ValueError("case mismatch")
    if item["model"] != model or len(item["calls"]) != 2:
        raise ValueError("unexpected run")
    recorded = date.fromisoformat(item["recorded_at"])
    for role, call in zip(("reader", "critic"), item["calls"], strict=True):
        if set(call) != {"agent", "answer", "input_tokens", "output_tokens",
                         "latency_ms", "cost_usd", "error"}:
            raise ValueError("unexpected call metadata")
        if call["agent"] != role or call["error"] is not None or call["cost_usd"] != 0:
            raise ValueError("incomplete or unexpected reference call")
        llm.validate(case, call["answer"])
        for field in ("latency_ms", "input_tokens", "output_tokens"):
            if type(call[field]) is not int or call[field] <= 0:
                raise ValueError("invalid measurement")
        if call["output_tokens"] > llm.MAX_OUTPUT or call["input_tokens"] + call["output_tokens"] > 4096:
            raise ValueError("invalid usage")
    report = report_for(case, item["calls"], recorded.isoformat())
    report["model"] = model
    return report


def recorded_run(path, model, series):
    record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=llm.unique)
    if type(record["run_id"]) is not int or record["run_id"] <= 0:
        raise ValueError("invalid run ID")
    output = []
    for item, domain in zip(record["records"], APPROVED, strict=True):
        report = checked_report(item, domain, model)
        report["series"] = series
        report["run_url"] = RUNS + str(record["run_id"])
        output.append(report)
    return output


def reports():
    return recorded_run(RECORD, llm.MODEL, "latest") + recorded_run(BASELINE, "qwen3-1.7b-q8", "baseline")


def embed(template, content):
    if template.count(START) != 1:
        raise ValueError("expected one replay container")
    before, remainder = template.split(START)
    _, end, after = remainder.partition("</script>")
    if not end:
        raise ValueError("incomplete replay container")
    payload = json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False)
    return before + START + payload.replace("<", "\\u003c") + end + after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    content = reports()
    original = VIEWER.read_text(encoding="utf-8")
    refreshed = embed(original, content)
    if args.write:
        VIEWER.write_text(refreshed, encoding="utf-8", newline="\n")
    elif original != refreshed:
        raise SystemExit("Run python -m harness.replay --write and review the trace diff.")
    print("## Document review · recorded CPU reference\n")
    for item in content:
        m = item["metrics"]
        print(f"- {item['model']} · {item['domain']} · {item['state']} · {m['latency_ms']} ms · "
              f"{m['input_tokens']} in / {m['output_tokens']} out · "
              f"{m['errors']} call errors · {m['disagreements']} disagreements")
    print(f"\n[First run]({content[-1]['run_url']}) · [Second run]({content[0]['run_url']}). "
          "Replay only. No inference in this CI job.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
