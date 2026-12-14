"""Synthetic fixtures, preflight boundaries and the local model adapter, with no server."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from harness import context, llm


class ContextTests(unittest.TestCase):
    def test_only_approved_cases_are_loaded(self):
        for domain in ("health", "law"):
            self.assertEqual(context.get_case(domain)["domain"], domain)
            self.assertTrue(context.infrastructure(domain))
        with patch.object(Path, "read_bytes", return_value=b'{"domain":"health"}') as read:
            with self.assertRaises(ValueError):
                context.get_case("third")
            read.assert_not_called()
            with self.assertRaises(ValueError):
                context.get_case("health")

    def test_manifest_boundary_changes_are_refused(self):
        raw = (context.ROOT / "harness" / "environment.json").read_text(encoding="utf-8")
        changes = {
            "classification": "real", "inference": "remote", "connectors": ["archive"],
            "write_back": True, "review_required": 1, "max_calls_per_case": 3, "logging": "full",
        }
        for field, value in changes.items():
            config = json.loads(raw)
            config["boundary"][field] = value
            mock_config = patch.object(Path, "read_text", return_value=json.dumps(config))
            with self.subTest(field=field), mock_config:
                with self.assertRaises(ValueError):
                    context.manifest("law")

    def test_incomplete_infrastructure_is_refused(self):
        valid = context.manifest("health")
        for bad in ({}, dict(valid, backups=" "), dict(valid, assurance=0), dict(valid, extra="x")):
            with self.subTest(scenario=bad), patch.object(context, "manifest", return_value=bad):
                with self.assertRaises(ValueError):
                    context.infrastructure("health")


class LocalModelTests(unittest.TestCase):
    def setUp(self):
        self.case = context.get_case("health")
        self.answer = {key: values[-1] for key, values in llm.options(self.case).items()}
        self.answer.update({"kind": "discharge_letter", "MED-01": "L02"})
        # Replace the transport before every model test, including exception paths.
        self.http = self.enterContext(patch.object(llm.http.client, "HTTPConnection"))
        self.connection = self.http.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200

    def ask(self, content=None, *, finish="stop", inputs=100, outputs=45):
        payload = {
            "usage": {"prompt_tokens": inputs, "completion_tokens": outputs},
            "choices": [{"finish_reason": finish, "message": {
                "content": json.dumps(self.answer) if content is None else content,
            }}],
        }
        self.response.read.return_value = json.dumps(payload).encode()
        return llm.ask(self.case, "reader")

    def assert_rejected(self, call, error="invalid_response"):
        self.assertIsNone(call["answer"])
        self.assertEqual(call["error"], error)
        self.assertNotIn("arbitrary text", json.dumps(call))

    def test_closed_schema_matches_each_document(self):
        for domain in ("health", "law"):
            case = context.get_case(domain)
            body = llm.request_body(case, "reader", None)
            schema = body["response_format"]["schema"]
            fields = {r["id"] for r in case["rules"] if r["markers"]}
            self.assertEqual(set(schema["required"]), fields | {"kind"})
            self.assertEqual(set(schema["properties"]), fields | {"kind"})
            self.assertFalse(schema["additionalProperties"])
            for field in fields:
                self.assertEqual(set(schema["properties"][field]["enum"]),
                                 {line["id"] for line in case["lines"]} | {"none"})
            self.assertEqual(body["max_tokens"], 384)
            self.assertNotIn("tools", body)

    def test_only_critic_gets_the_proposed_citations(self):
        for agent in ("reader", "critic"):
            body = llm.request_body(self.case, agent, self.answer)
            message = json.loads(body["messages"][1]["content"])
            self.assertEqual(message["document"], self.case["lines"])
            if agent == "critic":
                self.assertEqual(message["proposed_citations"], self.answer)
            else:
                self.assertNotIn("proposed_citations", message)
            self.assertNotIn("notes", message)

    def test_valid_reply_uses_only_loopback_and_closes(self):
        call = self.ask(inputs=4096 - llm.MAX_OUTPUT, outputs=llm.MAX_OUTPUT)
        self.http.assert_called_once_with("127.0.0.1", 18089, timeout=160)
        method, path = self.connection.request.call_args.args[:2]
        self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
        self.response.read.assert_called_once_with(llm.MAX_BYTES + 1)
        self.connection.close.assert_called_once()
        self.assertEqual(call["answer"], self.answer)
        self.assertEqual(call["output_tokens"], llm.MAX_OUTPUT)
        self.assertEqual(call["cost_usd"], 0)
        self.assertIsNone(call["error"])

    def test_no_redirect_or_read_after_non_success(self):
        self.response.status = 302
        self.assert_rejected(self.ask(), "inference_unavailable")
        self.assertEqual(self.connection.request.call_count, 1)
        self.response.read.assert_not_called()
        self.connection.close.assert_called_once()

    def test_oversize_transport_rejected_before_decode(self):
        self.response.read.return_value = b" " * (llm.MAX_BYTES + 1)
        with patch.object(llm.json, "loads") as loads:
            self.assert_rejected(llm.ask(self.case, "reader"))
            loads.assert_not_called()

    def test_truncated_reply_never_counts_as_an_answer(self):
        call = self.ask(finish="length")
        self.assert_rejected(call, "incomplete_completion")
        self.assertEqual(call["input_tokens"], 100)

    def test_unknown_lines_duplicates_and_extra_fields_are_rejected(self):
        for answer in (
            dict(self.answer, kind="arbitrary text"), dict(self.answer, extra="arbitrary text"),
            {**self.answer, "MED-01": "L99"}, {"kind": "unknown"},
        ):
            self.assert_rejected(self.ask(json.dumps(answer)))
        duplicate = '{"kind":"unknown",' + json.dumps(self.answer)[1:]
        self.assert_rejected(self.ask(duplicate))

    def test_usage_must_be_positive_integral_and_within_budget(self):
        counts = ((-1, 1), (0, 1), (1, 0), (10, True), (10, 0.1), (10, llm.MAX_OUTPUT + 1), (4096, 1))
        for inputs, outputs in counts:
            with self.subTest(inputs=inputs, outputs=outputs):
                self.assert_rejected(self.ask(inputs=inputs, outputs=outputs))

    def test_transport_errors_expose_only_stable_codes(self):
        for error, code in ((TimeoutError, "timeout"), (OSError, "inference_unavailable")):
            self.connection.request.side_effect = error("arbitrary text")
            self.assert_rejected(self.ask(), code)
        self.assertEqual(self.connection.close.call_count, 2)
