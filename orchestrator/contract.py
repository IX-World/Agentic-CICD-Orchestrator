"""Bounded input contract. Policies are data, never Python expressions."""

import json
from dataclasses import dataclass
from pathlib import Path

OPERATIONS = ("nfc", "collapse_spaces", "casefold", "strip_accents")
MAX_BYTES = 64 * 1024


def _unique_fields(pairs: list) -> dict:
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate JSON field")
    return record


def _text(value: object, limit: int, field: str) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"{field} must be a string of at most {limit} characters")
    value.encode("utf-8")  # JSON escapes can encode an unpaired surrogate.
    return value


def _names(values: object, choices: tuple[str, ...], field: str) -> tuple[str, ...]:
    if not isinstance(values, list) or any(v not in choices for v in values):
        raise ValueError(f"{field} must be a list drawn from {choices}")
    if len(set(values)) != len(values):
        raise ValueError(f"{field} contains duplicates")
    return tuple(values)


@dataclass(frozen=True)
class Task:
    scenario: str
    goal: str
    policy: tuple[str, ...]
    documented: tuple[str, ...]
    preserve: tuple[str, ...]
    examples: tuple[tuple[str, str], ...]

    @classmethod
    def load(cls, path: Path) -> "Task":
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds 64 KiB")
        try:
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        except RecursionError as exc:
            raise ValueError("input is nested too deeply") from exc
        return cls.parse(data)

    @classmethod
    def parse(cls, data: object) -> "Task":
        fields = {"scenario", "goal", "policy", "documented", "preserve", "examples"}
        if not isinstance(data, dict) or set(data) != fields:
            raise ValueError(f"expected exactly these fields: {sorted(fields)}")
        scenario = _text(data["scenario"], 40, "scenario")
        goal = _text(data["goal"], 240, "goal")
        if not scenario.strip() or not goal.strip():
            raise ValueError("scenario and goal cannot be blank")
        pairs = data["examples"]
        if not isinstance(pairs, list) or not 1 <= len(pairs) <= 64:
            raise ValueError("provide between 1 and 64 examples")
        examples = []
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError("each example must be an [input, expected] pair")
            source, expected = pair
            examples.append((_text(source, 256, "input"), _text(expected, 256, "expected")))
        return cls(
            scenario,
            goal,
            _names(data["policy"], OPERATIONS, "policy"),
            _names(data["documented"], OPERATIONS, "documented"),
            _names(data["preserve"], ("case", "accents"), "preserve"),
            tuple(examples),
        )
