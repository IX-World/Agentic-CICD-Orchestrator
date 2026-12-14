"""Contract, reviewer and orchestration behavior for synthetic text policies."""

import json
import unittest
from pathlib import Path
from unittest.mock import mock_open, patch

from orchestrator.agents import transform
from orchestrator.contract import MAX_BYTES, Task
from orchestrator.engine import run

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def example(name):
    return Task.load(EXAMPLES / f"{name}.json")


def task_data(**changes):
    return {
        "scenario": "custom",
        "goal": "Check the proposed transformation.",
        "policy": [],
        "documented": [],
        "preserve": [],
        "examples": [["A", "A"]],
        **changes,
    }


class ContractTests(unittest.TestCase):
    def test_bad_fields_and_operations(self):
        for data in (
            None, {}, task_data(extra=True), task_data(scenario=" "),
            task_data(goal="x" * 241), task_data(goal="\ud800"),
            task_data(policy="nfc"), task_data(policy=["nfc", "nfc"]),
            task_data(documented=["unknown"]), task_data(preserve=["casefold"]),
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                Task.parse(data)

    def test_bounded_examples(self):
        for pairs in ([], [["A"]], [[0, "0"]], [["", "x" * 257]], [["", ""]] * 65):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                Task.parse(task_data(examples=pairs))
        valid = Task.parse(task_data(examples=[["x" * 256, ""]] * 64))
        self.assertEqual(len(valid.examples), 64)

    def test_limit_applies_to_bytes_before_decoding(self):
        payload = json.dumps(task_data()).encode().ljust(MAX_BYTES)
        with patch.object(Path, "open", mock_open(read_data=payload)):
            self.assertEqual(Task.load(Path("task.json")).scenario, "custom")
        with patch.object(Path, "open", mock_open(read_data=payload + b" ")):
            with self.assertRaisesRegex(ValueError, "64 KiB"):
                Task.load(Path("task.json"))

    def test_parse_detaches_examples_and_policy_from_caller(self):
        data = task_data(policy=["nfc"])
        task = Task.parse(data)
        data["policy"].clear()
        data["examples"][0][1] = "changed"
        self.assertEqual(task.policy, ("nfc",))
        self.assertEqual(task.examples, (("A", "A"),))


class ReviewerTests(unittest.TestCase):
    def test_unicode_and_whitespace(self):
        policy = ("nfc", "casefold", "collapse_spaces")
        output = transform("\tƘOFA\u00a0  Cafe\u0301\nStraße ", policy)
        self.assertEqual(output, "ƙofa café strasse")
        self.assertEqual(transform(output, policy), output)
        self.assertEqual(transform("Éبَ", ("strip_accents",)), "Eب")
        with self.assertRaises(ValueError):
            transform("", ("unknown",))

    def test_swap_makes_normalization_repeatable(self):
        # Stripping an isolated combining mark after collapsing leaves two spaces.
        policy = ["collapse_spaces", "strip_accents"]
        task = Task.parse(task_data(
            policy=policy, documented=policy, examples=[["  a \u0301 b  ", "a b"]],
        ))
        first, second = run(task)["attempts"]
        self.assertIn("second time", first["checks"][1]["findings"][0])
        self.assertEqual(second["policy"], list(reversed(policy)))
        self.assertEqual(second["decision"], "review_required")

    def test_hard_requirement_outweighs_two_matching_examples(self):
        task = Task.parse(task_data(
            policy=["casefold"], documented=["casefold"], preserve=["case"],
            examples=[["A", "a"], ["B", "b"]],
        ))
        first, last = run(task, budget=5)["attempts"]
        self.assertTrue(first["checks"][0]["passed"])
        self.assertEqual(last["policy"], [])
        self.assertEqual(len(last["checks"][0]["findings"]), 2)
        self.assertEqual(last["decision"], "blocked")

    def test_insert_only_documented_steps_and_break_ties_by_order(self):
        data = task_data(policy=["nfc"], documented=["nfc"], examples=[["ABC", "abc"]])
        self.assertEqual(run(Task.parse(data))["state"], "blocked")
        data["documented"].append("casefold")
        result = run(Task.parse(data))
        self.assertEqual(result["attempts"][1]["policy"], ["casefold", "nfc"])
        self.assertEqual(result["state"], "review_required")


class EngineTests(unittest.TestCase):
    def test_clean_run_still_requires_a_human(self):
        result = run(example("clean"), budget=1)
        self.assertEqual(result["state"], "review_required")
        self.assertEqual(len(result["attempts"]), 1)
        self.assertTrue(all(c["passed"] for c in result["attempts"][0]["checks"]))

    def test_repair_trace_is_stable_and_rechecks_every_agent(self):
        task = example("repair")
        result = run(task)
        first, last = result["attempts"]
        self.assertEqual([first["number"], last["number"]], [1, 2])
        self.assertEqual(first["decision"], "revise")
        self.assertEqual([c["passed"] for c in first["checks"]], [False, False, True])
        self.assertEqual(last["policy"], ["nfc", "collapse_spaces"])
        self.assertEqual(result["state"], "review_required")
        for attempt in (first, last):
            self.assertEqual([c["agent"] for c in attempt["checks"]], ["tests", "quality", "docs"])
        self.assertTrue(all(c["passed"] for c in last["checks"]))
        self.assertEqual(json.loads(json.dumps(result)), run(task))
        self.assertEqual(task, example("repair"))

    def test_unresolvable_contract_stops_early(self):
        result = run(example("blocked"), budget=5)
        first, last = result["attempts"]
        self.assertFalse(first["checks"][2]["passed"])
        self.assertEqual([c["passed"] for c in last["checks"]], [False, True, True])
        self.assertIn("No single edit", last["reason"])
        self.assertEqual(result["state"], "blocked")

    def test_exhausted_budget_prevents_repair(self):
        result = run(example("repair"), budget=1)
        self.assertEqual(len(result["attempts"]), 1)
        self.assertEqual(result["state"], "blocked")
        self.assertIn("budget", result["attempts"][0]["reason"])

    def test_invalid_budget_including_boolean(self):
        task = example("clean")
        for budget in (True, False, 0, -1, 6, 1.0, "2", None):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                run(task, budget=budget)
