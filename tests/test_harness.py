"""Regression checks for human handoff, evidence arbitration and telemetry."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from harness.__main__ import main
from harness.context import get_case
from harness.llm import options
from harness.review import GOLD, measure, review


def vote(case, agent, **changes):
    answer = dict.fromkeys(options(case), "none")
    answer.update(GOLD[case["domain"]], kind=case["kind"])
    answer.update(changes)
    return dict(agent=agent, answer=answer, latency_ms=1800, error=None,
                cost_usd=0, input_tokens=100, output_tokens=30)


class HarnessTests(unittest.TestCase):
    def simulate(self, name, **changes):
        case = get_case(name)
        first = vote(case, "reader")
        last = vote(case, "critic", **changes)
        with patch("harness.llm.ask", side_effect=[first, last]) as ask:
            report = review(name, hourly_usd=0.5)
            self.assertEqual(ask.call_count, 2)
            self.assertEqual(ask.call_args.args[2], first["answer"])
        self.assertNotIn("approved", report["state"])
        return report, {c["id"]: c for c in report["controls"]}

    def test_paperwork_and_follow_up_are_distinct(self):
        report, controls = self.simulate("health")
        self.assertEqual(report["state"], "review_required")
        self.assertEqual(controls["MED-06"]["evidence"], ["L07"])
        self.assertEqual(controls["MED-07"]["status"], "missing")
        self.assertEqual(controls["MED-08"]["status"], "verify")
        self.assertEqual(report["metrics"]["input_tokens"], 200)
        self.assertEqual(report["metrics"]["output_tokens"], 60)
        self.assertEqual(report["metrics"]["compute_estimate_usd"], 0.0005)
        self.assertEqual(report["metrics"]["cost_usd"], 0)

    def test_contract_contradiction_overrides_consensus(self):
        report, controls = self.simulate("law")
        self.assertEqual(report["metrics"]["precision"], 1)
        self.assertEqual(report["metrics"]["recall"], 1)
        self.assertEqual(controls["DPA-G"]["status"], "conflict")
        self.assertEqual(controls["DPA-C"]["status"], "verify")
        self.assertEqual(controls["DPA-F"]["status"], "missing")
        self.assertEqual(controls["HDS"]["status"], "verify")

    def test_disputed_line_is_not_accepted(self):
        report, controls = self.simulate("health", **{"MED-03": "L06"})
        self.assertEqual(controls["MED-03"]["status"], "verify")
        self.assertEqual(controls["MED-03"]["evidence"], ["L04"])
        self.assertEqual(report["metrics"]["disagreements"], 1)
        self.assertAlmostEqual(report["metrics"]["recall"], 5 / 6)

    def test_wrong_document_kind_blocks_handoff(self):
        report, controls = self.simulate("health", kind="unknown")
        self.assertEqual(report["state"], "blocked")
        self.assertFalse(any(c["status"] == "evidence" for c in controls.values()))

    def test_failed_reader_stops_calls_and_keeps_usage_unknown(self):
        with patch("harness.llm.post", side_effect=TimeoutError) as post:
            report = review("law")
            post.assert_called_once()
        self.assertEqual(report["state"], "blocked")
        self.assertEqual(report["metrics"]["errors"], 1)
        self.assertIsNone(report["metrics"]["input_tokens"])
        self.assertIsNone(report["metrics"]["precision"])

    def test_unrelated_citation_reduces_precision(self):
        case = get_case("law")
        calls = [vote(case, role, **{"DPA-F": "L02"}) for role in ("reader", "critic")]
        self.assertAlmostEqual(measure("law", calls)["precision"], 8 / 9)

    def test_negative_prices_and_non_finite_estimates_rejected(self):
        with redirect_stderr(io.StringIO()):
            for price in ["-3", "inf", "NaN"]:
                with self.assertRaises(SystemExit):
                    main(["--hourly-usd", price])

    def test_no_inference_without_opt_in_or_preflight(self):
        with patch("harness.llm.post") as post, redirect_stdout(io.StringIO()):
            self.assertEqual(main([]), 0)
            with patch("harness.__main__.infrastructure", side_effect=[[], ValueError()]):
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main(["--live"])
            post.assert_not_called()
