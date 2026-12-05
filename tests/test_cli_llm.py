import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from helpers import EXAMPLE_CSV, TAX

from churn_autopsy import llm
from churn_autopsy.analyze import Options, run
from churn_autopsy.cli import main
from churn_autopsy.ingest import parse_accounts


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_demo_text(self):
        code, out, _ = run_cli("demo")
        self.assertEqual(code, 0)
        self.assertIn("40 accounts lost", out)

    def test_analyze_writes_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            code, _, _ = run_cli("analyze", str(EXAMPLE_CSV), "-o", d, "--format", "json", "--date", "2026-12-05")
            self.assertEqual(code, 0)
            names = {p.name for p in Path(d).iterdir()}
            self.assertTrue(
                {"report.html", "report.md", "report.json", "accounts.csv", "summary-card.svg", "certificates"} <= names
            )
            self.assertEqual(len(list((Path(d) / "certificates").glob("*.svg"))), 40)

    def test_gates(self):
        code, _, err = run_cli("demo", "--max-preventable", "10")
        self.assertEqual(code, 1)
        self.assertIn("gate failed", err)
        code, _, _ = run_cli("demo", "--max-unknown", "50", "--max-preventable", "99")
        self.assertEqual(code, 0)

    def test_bad_input_exit_2(self):
        code, _, err = run_cli("analyze", "/nonexistent/file.csv")
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_col_mapping_flag(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            p.write_text("Org,Why did you leave?\nA,budget cuts\n", encoding="utf-8")
            code, out, _ = run_cli("analyze", str(p), "--col", "exit_survey=Why did you leave?", "--format", "json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["accounts"][0]["primary_cause"], "budget")

    def test_taxonomy_dump(self):
        code, out, _ = run_cli("taxonomy")
        self.assertEqual(code, 0)
        self.assertIn('"causes"', out)

    def test_llm_dry_run_sends_nothing_and_redacts(self):
        code, out, err = run_cli("demo", "--llm-dry-run")
        self.assertEqual(code, 0)
        payloads = json.loads(out)
        self.assertGreaterEqual(len(payloads), 2)  # 1 unknown account + narrative
        blob = json.dumps(payloads)
        self.assertNotIn("ops@coralbay.example", blob)
        self.assertNotIn("Coral Bay", blob)
        self.assertIn("Nothing was sent", err)


class LlmTests(unittest.TestCase):
    def _report(self):
        text = "id,company,reason\nA1,Zed Inc,we have our reasons. Mail ceo@zed.example\nA2,Bee,too expensive\n"
        accounts, mapping = parse_accounts(text)
        return accounts, run(accounts, TAX, mapping, Options(), today=date(2026, 1, 1))

    def test_provider_resolution_and_https(self):
        p = llm.resolve_provider(env={"ANTHROPIC_API_KEY": "k"})
        self.assertEqual(p.name, "anthropic")
        self.assertEqual(p.model, llm.ANTHROPIC_DEFAULT_MODEL)
        with self.assertRaises(llm.LLMError):
            llm.resolve_provider(env={})
        with self.assertRaises(llm.LLMError):
            llm.resolve_provider(
                "openai", "m", env={"OPENAI_API_KEY": "k", "OPENAI_BASE_URL": "http://evil.example/v1"}
            )
        p = llm.resolve_provider("ollama", "m", env={"OLLAMA_HOST": "http://localhost:11434"})
        self.assertTrue(p.url.endswith("/api/chat"))

    def test_augment_keeps_deterministic_and_validates(self):
        accounts, report = self._report()
        sent = []

        def fake(url, headers, body, timeout):
            sent.append(body)
            content = body["messages"][0]["content"]
            if "Cause ids" in content:
                text = '{"cause": "budget", "confidence": 0.7, "evidence": "we have our reasons", "rationale": "r"}'
            else:
                text = "Narrative here."
            return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}

        provider = llm.Provider("anthropic", "m", llm.ANTHROPIC_URL, {})
        llm.augment(report, accounts, provider, transport=fake)
        unknown = [a for a in report["accounts"] if a["primary_cause"] == "unknown"][0]
        self.assertEqual(unknown["llm_suggestion"]["cause"], "budget")
        self.assertEqual(unknown["primary_cause"], "unknown")  # deterministic result untouched
        self.assertEqual(report["llm"]["narrative"], "Narrative here.")
        self.assertNotIn("ceo@zed.example", json.dumps(sent))
        self.assertNotIn("Zed Inc", json.dumps(sent))

    def test_augment_drops_invalid_cause_and_fake_evidence(self):
        accounts, report = self._report()

        def fake(url, headers, body, timeout):
            return {"choices": [{"message": {"content": '{"cause": "aliens", "evidence": "made up"}'}}]}

        provider = llm.Provider("openai", "m", "https://x.example/v1/chat/completions", {})
        llm.augment(report, accounts, provider, narrative=False, transport=fake)
        self.assertFalse(any(a.get("llm_suggestion") for a in report["accounts"]))


if __name__ == "__main__":
    unittest.main()
