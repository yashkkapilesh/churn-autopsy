import contextlib
import io
import os
import re
import subprocess
import sys
import unittest
import xml.dom.minidom
from datetime import date
from unittest import mock

from helpers import EXAMPLE_CSV, ROOT, TAX

from churn_autopsy.analyze import Options, run
from churn_autopsy.cli import main, use_color
from churn_autopsy.fmt import finding, long_date, short_date
from churn_autopsy.ingest import load_accounts, parse_accounts
from churn_autopsy.render_html import certificate_html, render_html
from churn_autopsy.render_svg import certificate_svg, register_number, summary_svg
from churn_autopsy.render_text import render_terminal
from churn_autopsy.textfit import ELLIPSIS, ellipsize, fit_text, text_width, wrap_width
from churn_autopsy.theme import font_face_css

EVIL = "<script>alert(1)</script>"


def example_report():
    accounts, mapping = load_accounts(EXAMPLE_CSV)
    return run(accounts, TAX, mapping, Options(), today=date(2026, 12, 5))


def svg_texts(svg: str) -> list[tuple[float, float, int, str, str, float]]:
    """(x, font-size, weight, anchor, text, tracking) for every <text> element."""
    out = []
    for m in re.finditer(
        r'<text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)" font-weight="(\d+)"([^>]*)>(.*?)</text>', svg
    ):
        attrs = m.group(4)
        anchor = "end" if 'text-anchor="end"' in attrs else ("middle" if "middle" in attrs else "start")
        tr = re.search(r'letter-spacing="(-?[\d.]+)em"', attrs)
        node = xml.dom.minidom.parseString(f"<t>{m.group(5)}</t>").documentElement.firstChild
        text = node.data if node else ""
        out.append(
            (float(m.group(1)), float(m.group(2)), int(m.group(3)), anchor, text, float(tr.group(1)) if tr else 0.0)
        )
    return out


class TextFitTests(unittest.TestCase):
    def test_width_scales_with_size_and_weight(self):
        self.assertAlmostEqual(text_width("abc", 20), 2 * text_width("abc", 10))
        self.assertGreater(text_width("Churn", 20, 800), text_width("Churn", 20, 400))
        self.assertEqual(text_width("", 20), 0)

    def test_ellipsize_fits_and_marks_truncation(self):
        long = "Death by spreadsheet of austerity, again and again and again"
        out = ellipsize(long, 150, 16, 700)
        self.assertTrue(out.endswith(ELLIPSIS))
        self.assertLessEqual(text_width(out, 16, 700), 150)
        self.assertEqual(ellipsize("short", 150, 16), "short")

    def test_wrap_respects_width_and_line_limit(self):
        text = "We switched to PlanHive because it includes portfolio dashboards out of the box " * 4
        lines = wrap_width(text, 300, 16, 400, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith(ELLIPSIS))
        for line in lines:
            self.assertLessEqual(text_width(line, 16), 300)

    def test_wrap_hard_breaks_unbroken_strings(self):
        lines = wrap_width("x" * 200, 120, 16, 400, 3)
        self.assertEqual(len(lines), 3)
        for line in lines:
            self.assertLessEqual(text_width(line, 16), 120)

    def test_fit_text_shrinks_before_truncating(self):
        size, lines = fit_text("Poor onboarding / never activated", 260, 24, 14, 800, 1)
        self.assertLess(size, 24)
        self.assertFalse(lines[0].endswith(ELLIPSIS))
        size, lines = fit_text("word " * 80, 260, 24, 14, 800, 1)
        self.assertEqual(size, 14)
        self.assertTrue(lines[0].endswith(ELLIPSIS))


class FormatTests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(long_date("2026-12-05"), "5 December 2026")
        self.assertEqual(short_date("2026-11-30"), "30 Nov 2026")
        self.assertEqual(short_date(None), "")
        self.assertEqual(long_date("not a date"), "not a date")

    def test_finding_and_register_number(self):
        hero, rest = finding({"preventable_share_mrr": 0.882})
        self.assertEqual(hero, "88%")
        self.assertIn("preventable", rest)
        self.assertEqual(register_number({"label": "Account #A212"}), "A212")
        self.assertEqual(register_number({"label": "Northwind", "row": 4}), "row 4")


class SvgTests(unittest.TestCase):
    def test_card_is_full_size_with_bleed_and_font(self):
        svg = summary_svg(example_report())
        self.assertIn('width="1200" height="630" viewBox="0 0 1200 630"', svg)
        self.assertIn('<rect width="1200" height="630"', svg)
        self.assertIn("font/woff2;base64,", svg)
        self.assertIn("Part of the PM tools family", svg)
        xml.dom.minidom.parseString(svg)

    def test_card_text_stays_inside_margins(self):
        r = example_report()
        r["source"] = "an extremely long export file name from the billing system " * 3 + ".csv"
        r["summary"]["by_cause"][0]["label"] = "A cause label far too long to fit in the register column " * 2
        svg = summary_svg(r)
        for x, size, weight, anchor, text, tracking in svg_texts(svg):
            if anchor == "start":
                self.assertLessEqual(x + text_width(text, size, weight, tracking), 1200 - 60, text)

    def test_certificate_escapes_and_fits(self):
        accounts, mapping = parse_accounts(
            f'id,company,plan,reason\nX1,{EVIL},{EVIL},too expensive {EVIL} "q" & more\n'
        )
        r = run(accounts, TAX, mapping, Options(anonymize=False), today=date(2026, 1, 1))
        svg = certificate_svg(r["accounts"][0], "0.1.0")
        self.assertNotIn(EVIL, svg)
        xml.dom.minidom.parseString(svg)
        for x, size, weight, anchor, text, tracking in svg_texts(svg):
            if anchor == "start":
                self.assertLessEqual(x + text_width(text, size, weight, tracking), 800 - 50, text)

    def test_certificate_without_fonts_is_smaller(self):
        acc = example_report()["accounts"][0]
        self.assertLess(len(certificate_svg(acc, embed_fonts=False)), len(certificate_svg(acc)) - 20000)


class HtmlTests(unittest.TestCase):
    def test_report_structure(self):
        html = render_html(example_report())
        self.assertIn("font-src data:", html)
        self.assertIn('class="hero">88%</span>', html)
        self.assertIn("Register of deaths", html)
        self.assertIn("Part of the PM tools family", html)
        self.assertIn("prefers-color-scheme:dark", html)
        self.assertEqual(html.count('<article class="cert"'), 40)
        self.assertNotIn("<svg", html)

    def test_certificate_html_escapes(self):
        acc = dict(example_report()["accounts"][0], label=EVIL, quote=EVIL, epitaph=EVIL)
        out = certificate_html(acc)
        self.assertNotIn(EVIL, out)
        self.assertIn("&lt;script&gt;", out)

    def test_font_faces(self):
        css = font_face_css(mono=True)
        self.assertEqual(css.count("@font-face"), 2)
        self.assertIn('"JetBrains Mono"', css)


class TerminalTests(unittest.TestCase):
    def test_fits_80_columns_and_plain_by_default(self):
        out = render_terminal(example_report())
        self.assertNotIn("\033[", out)
        for line in out.splitlines():
            self.assertLessEqual(len(line), 80, line)
        self.assertIn("88% of lost MRR", out)

    def test_color_is_optional(self):
        self.assertIn("\033[1;32m88%", render_terminal(example_report(), color=True))

    def test_no_color_env(self):
        tty = mock.Mock(isatty=lambda: True)
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertFalse(use_color(tty))
        with mock.patch.dict(os.environ, {"NO_COLOR": "", "TERM": "xterm"}):
            self.assertTrue(use_color(tty))
        self.assertFalse(use_color(io.StringIO()))

    def test_cli_output_is_plain_when_piped(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            main(["demo"])
        self.assertNotIn("\033[", out.getvalue())


class ViewerTests(unittest.TestCase):
    @unittest.skipUnless((ROOT / "examples" / "output" / "report.json").exists(), "examples not shipped")
    def test_viewer_is_built_from_template_and_example(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_web.py"), "--check"], capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    @unittest.skipUnless((ROOT / "web" / "index.html").exists(), "viewer not shipped")
    def test_viewer_never_uses_inner_html_and_embeds_example_safely(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", html)
        self.assertIn('id="example-report"', html)
        block = html.split('id="example-report">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("<", block)
        self.assertIn("script-src 'unsafe-inline'", html)
        self.assertIsNone(re.search(r"(src|href)\s*=\s*[\"']?https?:", html))
        self.assertNotIn("<link", html)


if __name__ == "__main__":
    unittest.main()
