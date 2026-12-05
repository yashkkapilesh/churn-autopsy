"""SVG renderers: per-account death certificates and the 1200x630 share card.

Self-contained SVG: the embedded font is a data URI, there are no external
images, every user-derived string is escaped, and every string is measured
(see :mod:`churn_autopsy.textfit`) so nothing can overflow its box.
"""

from __future__ import annotations

from churn_autopsy import theme as T
from churn_autopsy.fmt import esc, finding, long_date, money, pct, short_date, tenure_text, verdict_label
from churn_autopsy.textfit import ellipsize, fit_text, text_width, wrap_width

FAMILY_LOCKUP = ("churn-autopsy", "Part of the PM tools family", "github.com/yashkkapilesh/churn-autopsy")


def _style(embed_fonts: bool) -> str:
    fonts = T.font_face_css() if embed_fonts else ""
    return f"<style>{fonts}text{{font-family:{T.SANS}}}</style>"


def _t(
    x: float,
    y: float,
    s: str,
    size: float,
    weight: int = 400,
    fill: str = T.INK,
    anchor: str = "start",
    tracking: float = 0,
) -> str:
    ls = f' letter-spacing="{tracking}em"' if tracking else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    attrs = f'x="{x:.1f}" y="{y:.1f}" font-size="{size:g}" font-weight="{weight}" fill="{fill}"{a}{ls}'
    return f"<text {attrs}>{esc(s)}</text>"


def _dotted(x1: float, x2: float, y: float) -> str:
    return (
        f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{T.INK_2}" stroke-width="1.2" '
        'stroke-linecap="round" stroke-dasharray="0.1 4"/>'
    )


def register_number(acc: dict) -> str:
    """'Account #A212' -> 'A212'; with --show-names fall back to the CSV row."""
    label = str(acc.get("label") or "")
    if "#" in label:
        return label.rsplit("#", 1)[1]
    return f"row {acc.get('row', '?')}"


def certificate_svg(acc: dict, tool_version: str = "", embed_fonts: bool = True) -> str:
    """One account's certificate of churn as a standalone SVG (800x640)."""
    w, h = 800, 640
    x0, x1 = 64, 736
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="{esc("Certificate of churn for " + str(acc["label"]))}">',
        f"<title>{esc('Certificate of churn: ' + str(acc['label']))}</title>",
        f"<defs>{_style(embed_fonts)}{T.guilloche_pattern()}</defs>",
        T.frame_svg(w, h, inset=22),
    ]
    num = "№ " + register_number(acc)
    num_size, _ = fit_text(num, 200, 24, 14, 700)
    num_w = text_width(num, num_size, 700)
    out.append(_t(x1, 82, ellipsize(num, 200, num_size, 700), num_size, 700, anchor="end"))
    out.append(
        _t(x0, 82, ellipsize("Certificate of churn", x1 - x0 - num_w - 24, 32, 800, -0.02), 32, 800, tracking=-0.02)
    )
    out.append(_t(x0, 106, "Office of the churn coroner. Issued with kindness, filed for learning.", 13, 400, T.INK_2))
    out.append(f'<rect x="{x0}" y="118" width="{x1 - x0}" height="2" fill="{T.INK}"/>')
    out.append(f'<rect x="{x0}" y="123" width="{x1 - x0}" height="0.8" fill="{T.INK}"/>')

    def field(
        x: float,
        y: float,
        width: float,
        label: str,
        value: str,
        size: float = 18,
        weight: int = 500,
        min_size: float = 13,
        fill: str = T.INK,
    ) -> None:
        out.append(_t(x, y, label, 13, 400, T.INK_2))
        fs, lines = fit_text(value, width - 8, size, min_size, weight, 1)
        out.append(_t(x, y + 24, lines[0], fs, weight, fill))
        out.append(_dotted(x, x + width - 16, y + 34))

    cols = (x0, 304, 520)
    widths = (cols[1] - cols[0], cols[2] - cols[1], x1 - cols[2] + 16)
    y = 150
    field(cols[0], y, widths[0], "Name of the deceased", str(acc["label"]), 19, 700)
    field(cols[1], y, widths[1], "Plan", str(acc.get("plan") or "Not recorded"))
    field(cols[2], y, widths[2], "Monthly value", f"{money(acc['mrr'])} a month")
    y += 62
    field(cols[0], y, widths[0], "Time as a customer", tenure_text(acc.get("tenure_months")))
    field(cols[1], y, widths[1], "Date of departure", short_date(acc.get("cancel_date")) or "Not recorded")
    field(cols[2], y, widths[2], "Last seen", short_date(acc.get("last_login")) or "Not recorded")

    # Immediate cause: the certificate wording, large; the taxonomy label goes on the stamp.
    y += 62
    cause_w = 400
    out.append(_t(x0, y, "Immediate cause of death", 13, 400, T.INK_2))
    fs, lines = fit_text(str(acc["certificate_cause"]), cause_w, 26, 17, 800, 1, -0.01)
    out.append(_t(x0, y + 32, lines[0], fs, 800, tracking=-0.01))
    out.append(_dotted(x0, x0 + cause_w, y + 44))
    y += 68
    contrib = ", ".join(acc.get("contributing_labels") or []) or "None recorded"
    field(x0, y, cause_w + 16, "Contributing causes", contrib, 16, 500)
    out.append(
        T.stamp_svg(620, 322, 216, "Coroner’s finding", str(acc["primary_label"]), verdict_label(acc["preventable"]))
    )

    y += 62
    out.append(_t(x0, y, "Evidence on file", 13, 400, T.INK_2))
    quote = acc.get("quote")
    text = f"“{quote}”" if quote else ("; ".join(acc.get("signals") or []) or "No verbatim evidence on file.")
    lines = wrap_width(text, x1 - x0, 16, 400, 2)
    for i, line in enumerate(lines):
        out.append(_t(x0, y + 24 + i * 22, line, 16, 400))
    out.append(_dotted(x0, x1, y + 56))

    y += 82
    signs = "; ".join(acc.get("signals") or []) or "None in the data"
    field(x0, y, 456, "Warning signs", signs, 15, 400)
    field(cols[2], y, widths[2], "Confidence", f"{pct(acc['confidence'])}, {acc['confidence_label']}", 15, 600)

    y += 58
    out.append(_t(x0, y, "Coroner’s remarks", 13, 400, T.INK_2))
    fs, lines = fit_text(str(acc.get("epitaph") or ""), x1 - x0, 16, 13, 500, 1)
    out.append(_t(x0, y + 24, lines[0], fs, 500))

    foot = "Certified by churn-autopsy" + (f" {tool_version}" if tool_version else "")
    foot += ". Deterministic rules. Not a legal document. No customer was blamed."
    out.append(_t(x0, h - 40, ellipsize(foot, x1 - x0, 13), 13, 400, T.INK_2))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _bar(x: float, y: float, width: float, height: float, verdict: str) -> str:
    """A register bar: red for preventable, red hatch for possibly, ink for the rest."""
    if verdict == "preventable":
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height}" fill="{T.STAMP}"/>'
    if verdict == "possibly":
        return (
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height}" fill="url(#hatch)"/>'
            f'<rect x="{x + 0.75:.1f}" y="{y + 0.75:.1f}" width="{max(0.5, width - 1.5):.1f}" height="{height - 1.5}" '
            f'fill="none" stroke="{T.STAMP}" stroke-width="1.5"/>'
        )
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height}" fill="{T.INK}"/>'


def summary_svg(report: dict) -> str:
    """The 1200x630 share card: the finding, the register of top causes and the coroner's stamp."""
    w, h, m = 1200, 630, 64
    s = report["summary"]
    t = s["totals"]
    hero, rest = finding(t)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="{esc(f"Churn autopsy: {hero} {rest}")}">',
        f"<title>{esc(f'Churn autopsy: {hero} {rest}')}</title>",
        f"<defs>{_style(True)}{T.guilloche_pattern()}{T.hatch_pattern()}</defs>",
        T.frame_svg(w, h, inset=20),
    ]
    date = long_date(report.get("generated_on"))
    date_w = text_width(date, 20, 500)
    meta = f"Coroner’s report · {report.get('source') or 'input'}"
    out.append(_t(m, 92, ellipsize(meta, w - 2 * m - date_w - 32, 20, 600), 20, 600, T.INK_2))
    out.append(_t(w - m, 92, date, 20, 500, T.INK_2, anchor="end"))

    # Finding: hero number, then the sentence beside it (baselines aligned to the hero).
    hero_size, base = 150, 236
    hero_w = text_width(hero, hero_size, 900, -0.03)
    out.append(_t(m - 6, base, hero, hero_size, 900, tracking=-0.03))
    rx = m + hero_w + 24
    fs, lines = fit_text(rest, w - m - rx, 52, 34, 800, 2, -0.02)
    lh = fs * 1.08
    for i, line in enumerate(lines):
        out.append(_t(rx, base - (len(lines) - 1 - i) * lh, line, fs, 800, tracking=-0.02))

    # The register: top causes by lost MRR, ruled like a ledger.
    left, right = m, 792
    top = 296
    out.append(_t(left, top, "Cause of death, by lost MRR", 16, 600, T.INK_2))
    out.append(_t(right, top, "A month", 16, 600, T.INK_2, anchor="end"))
    out.append(f'<rect x="{left}" y="{top + 12}" width="{right - left}" height="1.5" fill="{T.INK}"/>')
    causes = [c for c in s["by_cause"] if c["count"]][:5]
    max_mrr = max((c["mrr"] for c in causes), default=0) or 1
    label_w, bar_x, bar_max = 292, 376, 300
    pitch = 46
    for i, c in enumerate(causes):
        y = top + 12 + i * pitch
        out.append(_t(left, y + 31, ellipsize(c["label"], label_w, 21, 600), 21, 600))
        bw = max(3, bar_max * c["mrr"] / max_mrr)
        out.append(_bar(bar_x, y + 14, bw, 20, c["preventable"]))
        out.append(_t(right, y + 31, money(c["mrr"]), 21, 700, anchor="end"))
        out.append(f'<rect x="{left}" y="{y + pitch}" width="{right - left}" height="1" fill="{T.RULE}"/>')

    # The stamp and the totals, right column.
    col_x, col_w = 840, w - m - 840
    cx = col_x + col_w / 2
    lead = t.get("headline_label") or "Undetermined"
    lead_verdict = next((c["preventable"] for c in s["by_cause"] if c["label"] == lead), "unknown")
    out.append(T.stamp_svg(cx, 372, col_w - 16, "Leading cause", lead, verdict_label(lead_verdict), -5, label_size=24))
    out.append(_t(col_x, 488, f"{t['accounts']} accounts lost", 21, 700))
    out.append(_t(col_x, 516, f"{money(t['mrr'])} MRR a month", 21, 700))
    out.append(_t(col_x, 546, "Red: preventable. Hatched: possibly.", 15, 400, T.INK_2))

    # Footer lockup.
    name, family, url = FAMILY_LOCKUP
    fy = h - 40
    nx = m + text_width(name, 20, 700) + 16
    fx = nx + text_width(family, 20, 400) + 16
    out.append(_t(m, fy, name, 20, 700))
    out.append(_t(nx, fy, family, 20, 400, T.INK_2))
    out.append(_t(fx, fy, url, 20, 400, T.INK_2))
    out.append("</svg>")
    return "\n".join(out) + "\n"
