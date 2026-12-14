"""Policy proposal and three independent checks, all deterministic."""

import unicodedata as ud
from dataclasses import dataclass

from .contract import Task

Policy = tuple[str, ...]


def transform(text: str, policy: Policy) -> str:
    for op in policy:
        match op:
            case "nfc":
                text = ud.normalize("NFC", text)
            case "collapse_spaces":
                text = " ".join(text.split())
            case "casefold":
                text = text.casefold()
            case "strip_accents":
                # Intentionally lossy. Removing all Mn marks can change meaning.
                decomposed = ud.normalize("NFD", text)
                text = ud.normalize("NFC", "".join(c for c in decomposed if ud.category(c) != "Mn"))
            case _:
                raise ValueError(f"unknown operation: {op}")
    return text


@dataclass(frozen=True)
class Check:
    agent: str
    summary: str
    findings: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.findings

    def report(self) -> dict:
        return {
            "agent": self.agent,
            "passed": self.passed,
            "summary": self.summary,
            "findings": list(self.findings),
        }


def examples_agent(task: Task, policy: Policy) -> Check:
    failures = []
    for index, (source, expected) in enumerate(task.examples, start=1):
        output = transform(source, policy)
        if output != expected:
            failures.append(f"Case {index}: expected {expected!r}, got {output!r}.")
    count = len(task.examples)
    return Check("tests", f"{count - len(failures)} of {count} examples passed", tuple(failures))


def quality_agent(task: Task, policy: Policy) -> Check:
    issues = []
    conflicts = {"case": "casefold", "accents": "strip_accents"}
    for feature in task.preserve:
        if conflicts[feature] in policy:
            issues.append(f"{conflicts[feature]} violates the requirement to preserve {feature}.")
    for index, (source, _) in enumerate(task.examples, start=1):
        once = transform(source, policy)
        if transform(once, policy) != once:
            issues.append(f"Case {index} changes when normalized a second time.")
    summary = "Preservation and repeatability verified" if not issues else "Policy contract violated"
    return Check("quality", summary, tuple(issues))


def docs_agent(task: Task, policy: Policy) -> Check:
    missing = tuple(f"Undocumented operation: {op}." for op in policy if op not in task.documented)
    summary = "All operations documented" if not missing else "Missing operation documentation"
    return Check("docs", summary, missing)


REVIEWERS = (examples_agent, quality_agent, docs_agent)


def plan_edits(task: Task, policy: Policy):
    """Offer one edit at a time. Never modify a contract or expected result."""
    for i, operation in enumerate(policy):
        yield policy[:i] + policy[i + 1:], f"Remove {operation}."
    for operation in task.documented:
        if operation not in policy:
            for i in range(len(policy) + 1):
                yield policy[:i] + (operation,) + policy[i:], f"Insert {operation} at step {i + 1}."
    for i in range(len(policy) - 1):
        edited = list(policy)
        edited[i], edited[i + 1] = edited[i + 1], edited[i]
        yield tuple(edited), f"Swap {policy[i]} and {policy[i + 1]}."


def loss(checks: tuple[Check, ...]) -> tuple[int, int]:
    """Never trade a contract violation for a better example score."""
    rules = sum(len(c.findings) for c in checks if c.agent != "tests")
    cases = sum(len(c.findings) for c in checks if c.agent == "tests")
    return rules, cases


def propose(task: Task, policy: Policy, checks: tuple[Check, ...]):
    """Choose the best improving edit, breaking ties in planning order."""
    best = loss(checks)
    result = None
    for candidate, description in plan_edits(task, policy):
        score = loss(tuple(agent(task, candidate) for agent in REVIEWERS))
        if score < best:
            best, result = score, (candidate, description)
    return result
