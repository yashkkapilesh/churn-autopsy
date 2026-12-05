import csv
import io
import json
import re
import unittest
import xml.dom.minidom
from datetime import date

from helpers import EXAMPLE_CSV, TAX

from churn_autopsy.analyze import Options, run, tenure_band
from churn_autopsy.ingest import load_accounts, parse_accounts
from churn_autopsy.render_html import render_html
from churn_autopsy.render_svg import certificate_svg, summary_svg
from churn_autopsy.render_text import render_csv, render_json, render_markdown

EVIL = "<script>alert(1)</script>"


def example_report(**kw):
    accounts, mapping = load_accounts(EXAMPLE_CSV)
    return run(accounts, TAX, mapping, Options(**kw), today=date(2026, 12, 5))


class ReportTests(unittest.TestCase):
    def test_aggregate_totals_consistent(self):
        r = example_report()
        s = r["summary"]
        self.assertEqual(s["totals"]["accounts"], 40)
        self.assertAlmostEqual(sum(c["mrr"] for c in s["by_cause"]), s["totals"]["mrr"], places=2)
        self.assertEqual(sum(c["count"] for c in s["by_cause"]), 40)
        self.assertEqual(sum(v["count"] for v in s["preventability"].values()), 40)
        self.assertEqual(sum(b["count"] for b in s["by_plan"]), 40)
        self.assertEqual(sum(b["count"] for b in s["by_tenure"]), 40)
        self.assertIn("PlanHive", s["competitors"])

    def test_anonymized_by_default(self):
        r = example_report()
        blob = json.dumps(r)
        self.assertNotIn("Brightwater", blob)
        self.assertNotIn("CUS-1001", blob)
        self.assertTrue(all(re.fullmatch(r"Account #[0-9A-F]{4,}", a["label"]) for a in r["accounts"]))

    def test_redact_flag_scrubs_quotes(self):
        blob = json.dumps(example_report(redact=True))
        self.assertNotIn("Priya", blob)
        self.assertNotIn("555-0134", blob)
        self.assertNotIn("@harborpine.example", blob)

    def test_show_names(self):
        r = example_report(anonymize=False)
        self.assertIn("Northwind Analytics", [a["label"] for a in r["accounts"]])

    def test_quotes_are_verbatim_substrings(self):
        accounts, _ = load_accounts(EXAMPLE_CSV)
        sources = " ".join(" ".join(a.texts.values()) for a in accounts)
        for c in example_report()["summary"]["by_cause"]:
            for q in c["quotes"]:
                self.assertIn(q["text"].strip("…"), sources)

    def test_tenure_bands(self):
        self.assertEqual(tenure_band(1), "0-3 mo")
        self.assertEqual(tenure_band(30), "24+ mo")
        self.assertEqual(tenure_band(None), "unknown")

    def _evil_report(self):
        text = f'id,company,plan,reason\n{EVIL},{EVIL},{EVIL},too expensive {EVIL} "quote" & more\n'
        accounts, mapping = parse_accounts(text)
        return run(accounts, TAX, mapping, Options(anonymize=False), today=date(2026, 1, 1))

    def test_html_escapes_everything_and_has_csp(self):
        html = render_html(self._evil_report())
        self.assertNotIn(EVIL, html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Content-Security-Policy", html)
        self.assertNotIn("<script", html.lower())
        self.assertNotIn("http://", html.replace("http://www.w3.org/2000/svg", ""))

    def test_svgs_are_well_formed_and_escaped(self):
        r = self._evil_report()
        for svg in (certificate_svg(r["accounts"][0], "0.1.0"), summary_svg(r)):
            xml.dom.minidom.parseString(svg)
            self.assertNotIn(EVIL, svg)
        for rec in example_report()["accounts"]:
            xml.dom.minidom.parseString(certificate_svg(rec))

    def test_csv_formula_injection_neutralised(self):
        text = 'id,reason\n=HYPERLINK("x"),too expensive\n'
        accounts, mapping = parse_accounts(text)
        r = run(accounts, TAX, mapping, Options(anonymize=False), today=date(2026, 1, 1))
        rows = list(csv.DictReader(io.StringIO(render_csv(r))))
        self.assertTrue(rows[0]["label"].startswith("'="))

    def test_markdown_and_json(self):
        r = example_report()
        md = render_markdown(r)
        self.assertIn("# Coroner's Report", md)
        self.assertIn("img.shields.io/badge/churn%20autopsy", md)
        self.assertEqual(json.loads(render_json(r))["schema"], "churn-autopsy/report@1")

    def test_report_is_deterministic(self):
        self.assertEqual(render_json(example_report()), render_json(example_report()))


if __name__ == "__main__":
    unittest.main()
