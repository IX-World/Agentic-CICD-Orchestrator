"""The offline showcase must preserve both observed successes and errors."""

import copy
import json
import unittest

from harness import llm
from harness.replay import RECORD, VIEWER, checked_report, embed, reports


class ReplayTests(unittest.TestCase):
    def test_view_matches_recorded_calls(self):
        html = VIEWER.read_text(encoding="utf-8")
        content = reports()
        self.assertEqual(len(content), 4)
        self.assertEqual(html, embed(html, content))
        self.assertIn("V2", html.upper())
        self.assertNotIn("</script><script>", embed(html, ["</script><script>"]))

    def test_first_run_blocked_the_wrong_kind(self):
        _, _, health, law = reports()
        self.assertEqual(law["state"], "blocked")
        self.assertEqual(law["kind"], "unknown")
        self.assertEqual(health["metrics"]["false_positives"], ["MED-07/L08"])
        self.assertEqual(law["metrics"]["classification_errors"], 2)

    def test_consensus_is_not_equivalent_to_evidence(self):
        health, law, _, _ = reports()
        self.assertEqual(health["metrics"]["false_positives"], [])
        self.assertEqual(law["metrics"]["false_positives"], ["DPA-F/L08"])
        self.assertEqual(law["metrics"]["disagreements"], 0)
        self.assertEqual(law["metrics"]["errors"], 0)
        self.assertAlmostEqual(law["metrics"]["precision"], 8 / 9)
        controls = {c["id"]: c for c in law["controls"]}
        self.assertEqual(controls["DPA-F"]["status"], "verify")
        self.assertEqual(controls["DPA-F"]["evidence"], [])
        self.assertEqual(controls["DPA-G"]["evidence"], ["L08"])

    def test_reject_edited_calls_before_building_html(self):
        pristine = json.loads(RECORD.read_text(encoding="utf-8"))["records"][0]
        for field, value in (("cost_usd", 5), ("output_tokens", 0), ("error", "failed"),
                             ("agent", "other"), ("answer", {"MED-01": "any text"})):
            modified = copy.deepcopy(pristine)
            modified["calls"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                checked_report(modified, "health", llm.MODEL)
