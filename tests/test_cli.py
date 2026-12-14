"""Check the public CLI and the link between the engine and the demo."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import mock_open, patch

from orchestrator.__main__ import main
from orchestrator.contract import Task
from orchestrator.demo import ROOT, SCENARIOS, START, VIEWER, embed
from orchestrator.engine import run


class InterfaceTests(unittest.TestCase):
    def invoke(self, name, *options):
        with redirect_stdout(io.StringIO()) as output:
            result = main([str(ROOT / "examples" / f"{name}.json"), *options])
        return result, output.getvalue()

    def test_summary_explains_the_edit(self):
        code, output = self.invoke("repair")
        self.assertEqual(code, 0)
        self.assertIn("Remove strip_accents", output)
        self.assertIn("4 of 4 examples passed", output)
        self.assertIn("review_required", output)

    def test_blocked_exit_still_produces_json(self):
        code, output = self.invoke("repair", "--budget", "1", "--json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)["state"], "blocked")

    def test_missing_contract_fails_closed(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            self.invoke("missing")
        self.assertEqual(exc.exception.code, 2)

    def test_duplicate_fields_are_rejected(self):
        raw = b'{"goal": "first", "goal": "second"}'
        with patch.object(Path, "open", mock_open(read_data=raw)):
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                Task.load(Path("test.json"))

    def test_embedded_traces_match_actual_runs(self):
        html = VIEWER.read_text(encoding="utf-8")
        traces = [run(Task.load(ROOT / "examples" / f"{name}.json")) for name in SCENARIOS]
        self.assertEqual(embed(html, traces), html)

    def test_markup_round_trips_as_data(self):
        data = [{"goal": "étude </script> and <b> text"}]
        html = embed(START + "[]</script>", data)
        self.assertEqual(html.count("</script>"), 1)
        self.assertEqual(json.loads(html.split(START)[1].split("</script>")[0]), data)
        for malformed in ("", START, START * 2):
            with self.assertRaises(ValueError):
                embed(malformed, data)
