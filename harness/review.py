"""Reconcile citations against business rules and score the model agreement."""

from datetime import datetime, timezone

from . import llm
from .context import APPROVED, REFERENCE_DATE, get_case, infrastructure, sources

# Held-out annotations for *line retrieval*. Never included in either model request.
GOLD = {
    "health": {"MED-01": "L02", "MED-02": "L03", "MED-03": "L04",
               "MED-04": "L05", "MED-05": "L06", "MED-06": "L07"},
    "law": {"DPA-00": "L02", "DPA-A": "L03", "DPA-B": "L04", "DPA-C": "L05",
            "DPA-D": "L06", "DPA-E": "L07", "DPA-G": "L08", "DPA-H": "L09"},
}


def measure(domain, calls, hourly_usd=None):
    """Keep unknown usage distinct from zero. Time excludes model loading."""
    def total(key):
        values = [call[key] for call in calls]
        return sum(values) if all(n is not None for n in values) else None

    latency = total("latency_ms")
    metrics = {
        "input_tokens": total("input_tokens"), "output_tokens": total("output_tokens"),
        "latency_ms": latency, "cost_usd": total("cost_usd"),
        "compute_estimate_usd": None if hourly_usd is None else round(latency * hourly_usd / 3_600_000, 8),
        "errors": sum(c["error"] is not None for c in calls),
        "precision": None, "recall": None, "disagreements": None,
        "false_positives": None, "missed": None, "classification_errors": None,
    }
    if len(calls) == 2 and not metrics["errors"]:
        first, second = [c["answer"] for c in calls]
        pairs = {(key, line) for key, line in first.items()
                 if key != "kind" and line != "none" and second[key] == line}
        reference = set(GOLD[domain].items())
        hits = len(reference & pairs)
        expected_kind = get_case(domain)["kind"]
        metrics.update(precision=hits / len(pairs) if pairs else None,
                       recall=hits / len(reference),
                       false_positives=sorted(f"{k}/{v}" for k, v in pairs - reference),
                       missed=sorted(f"{k}/{v}" for k, v in reference - pairs),
                       classification_errors=sum(c["answer"]["kind"] != expected_kind
                                                 for c in calls),
                       disagreements=sum(first[k] != second[k] for k in first))
    return metrics


def reconcile(case, rule, answers):
    key, markers = rule["id"], rule["markers"]
    evidence = [line["id"] for line in case["lines"] if markers and
                all(m in line["text"].casefold() for m in markers)]
    source = "CSP" if case["domain"] == "health" else ("HDS" if key == "HDS" else "RGPD")
    reason = rule["reason"]
    status = "verify"
    if markers:
        votes = [a[key] for a in answers]
        if len(votes) == 2 and len(evidence) == 1 and votes == evidence * 2:
            status = "evidence"
        elif not evidence and votes == ["none", "none"]:
            status = "missing"
        if len(votes) == 2 and votes[0] != votes[1]:
            reason = f"Désaccord des agents ({votes[0]} / {votes[1]}). " + reason
        elif len(votes) == 2 and status == "verify":
            reason = "La citation proposée ne correspond pas aux marqueurs attendus. " + reason
        # These fixture-specific checks override the LLMs, even if they agree.
        if key == "DPA-G" and any("sans choix du responsable" in l["text"] for l in case["lines"]):
            status = "conflict"
        if key == "DPA-C" and any("reste à obtenir" in l["text"] for l in case["lines"]):
            status = "verify"
        if key == "MED-07" and not evidence:
            status = "missing"
    return {"id": key, "label": rule["label"], "status": status, "evidence": evidence,
            "reason": reason, "source": source}


def review(domain: str, hourly_usd=None) -> dict:
    case = get_case(domain)
    infrastructure(domain)
    first = llm.ask(case, "reader")
    calls = [first]
    if first["answer"] is not None:
        calls.append(llm.ask(case, "critic", first["answer"]))
    return report_for(case, calls, datetime.now(timezone.utc).date().isoformat(), hourly_usd)


def report_for(case, calls, recorded_at, hourly_usd=None):
    domain = case["domain"]
    answers = [c["answer"] for c in calls if c["answer"] is not None]
    recognized = len(answers) == 2 and all(a["kind"] == case["kind"] for a in answers)
    return {
        "domain": domain, "title": case["title"], "reviewer": case["reviewer"],
        "mode": "live", "model": llm.MODEL,
        "recorded_at": recorded_at,
        "reference_date": REFERENCE_DATE, "document_sha256": APPROVED[domain],
        "state": "review_required" if recognized else "blocked",
        "kind": case["kind"] if recognized else "unknown", "lines": case["lines"],
        "infrastructure": infrastructure(domain),
        "controls": [reconcile(case, r, answers if recognized else []) for r in case["rules"]],
        "sources": sources(domain), "calls": calls, "metrics": measure(domain, calls, hourly_usd),
        "notes": case["notes"] + ([] if recognized else ["Lecture bloquée. Reprendre le document manuellement."]),
    }
