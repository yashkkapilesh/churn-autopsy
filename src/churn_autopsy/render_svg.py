"""SVG renderers: per-account death certificates and a shareable summary card.

Self-contained SVG: system fonts only, no external images, every user-derived
string escaped.
"""

from __future__ import annotations

from churn_autopsy.fmt import esc, money, pct, prevent_label, tenure_text, wrap

SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
INK = "#2b2118"
PAPER = "#f7f1e3"
ACCENT = "#7a1f1f"
MUTED = "#6b5b4b"

PALETTE = ["#b8473d", "#c98a3a", "#5d7f9e", "#6d8f5e", "#8a6aa8", "#3f8f8a", "#a0705a", "#7d7d7d"]


def _text(
    x: float,
    y: float,
    s: str,
    size: int = 14,
    weight: str = "normal",
    fill: str = INK,
    family: str = SERIF,
    anchor: str = "start",
    style: str = "normal",
    spacing: float = 0,
) -> str:
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    st = f' font-style="{style}"' if style != "normal" else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{SERIF if family == SERIF else SANS}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{st}{ls}>{esc(s)}</text>'
    )


def certificate_svg(acc: dict, tool_version: str = "") -> str:
    """Render one account's 'certificate of churn' as an SVG string (720x460)."""
    w, h = 720, 460
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc("Certificate of churn for " + acc["label"])}">',
        f"<title>{esc('Certificate of churn: ' + acc['label'])}</title>",
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
        f'<rect x="10" y="10" width="{w - 20}" height="{h - 20}" fill="none" stroke="{INK}" stroke-width="3"/>',
        f'<rect x="18" y="18" width="{w - 36}" height="{h - 36}" fill="none" stroke="{INK}" stroke-width="1"/>',
        # little headstone, top right
        f'<path d="M612 112 v-44 a28 28 0 0 1 56 0 v44 z" fill="#d9d0bd" stroke="{INK}" stroke-width="1.5"/>',
        '<rect x="604" y="110" width="72" height="8" fill="#a99f8a"/>',
        _text(640, 82, "RIP", 13, "bold", INK, anchor="middle", spacing=1),
        _text(640, 99, acc["label"].replace("Account ", ""), 10, "normal", MUTED, anchor="middle"),
        _text(w / 2, 52, "CERTIFICATE OF CHURN", 26, "bold", INK, anchor="middle", spacing=4),
        _text(
            w / 2,
            72,
            "Office of the Churn Coroner · issued with kindness, filed for learning",
            11,
            "normal",
            MUTED,
            anchor="middle",
            style="italic",
        ),
        f'<line x1="40" y1="88" x2="590" y2="88" stroke="{INK}" stroke-width="0.8"/>',
    ]
    y = 116

    def field(label: str, value: str, size: int = 16, weight: str = "normal", fill: str = INK) -> None:
        nonlocal y
        out.append(_text(40, y, label.upper(), 10, "bold", MUTED, family=SANS, spacing=1.2))
        out.append(_text(200, y, value, size, weight, fill))
        y += 26

    field("Deceased", acc["label"], 17, "bold")
    plan_bits = f"{acc['plan']} plan · {money(acc['mrr'])}/mo"
    field("Plan", plan_bits)
    tenure = tenure_text(acc.get("tenure_months"))
    if acc.get("cancel_date"):
        tenure += f" · departed {acc['cancel_date']}"
    field("Tenure", tenure)
    field("Cause of death", acc["certificate_cause"], 18, "bold", ACCENT)
    out.append(_text(200, y - 8, f"({acc['primary_label']})", 12, "normal", MUTED, style="italic"))
    y += 14
    contrib = ", ".join(acc.get("contributing_labels") or []) or "none recorded"
    field("Contributing", wrap(contrib, 58, 1)[0], 14)

    quote = acc.get("quote") or (acc.get("signals") or [""])[0]
    out.append(_text(40, y, "EVIDENCE", 10, "bold", MUTED, family=SANS, spacing=1.2))
    if quote:
        lines = wrap(f"“{quote}”" if acc.get("quote") else quote, 62, 3)
        for i, line in enumerate(lines):
            out.append(
                _text(200, y + i * 19, line, 14, "normal", INK, style="italic" if acc.get("quote") else "normal")
            )
        y += 19 * len(lines) + 8
    else:
        out.append(_text(200, y, "No verbatim evidence on file.", 14, "normal", MUTED, style="italic"))
        y += 27

    signals = "; ".join(acc.get("signals") or []) or "none in the data"
    field("Warning signs", wrap(signals, 62, 1)[0], 14)

    conf = f"{pct(acc['confidence'])} ({acc['confidence_label']})"
    out.append(_text(40, y, "PREVENTABLE", 10, "bold", MUTED, family=SANS, spacing=1.2))
    out.append(_text(200, y, prevent_label(acc["preventable"]), 14, "bold"))
    out.append(_text(400, y, "CONFIDENCE", 10, "bold", MUTED, family=SANS, spacing=1.2))
    out.append(_text(490, y, conf, 14, "bold"))

    out.append(f'<line x1="40" y1="{h - 74}" x2="{w - 40}" y2="{h - 74}" stroke="{INK}" stroke-width="0.8"/>')
    for i, line in enumerate(wrap(acc.get("epitaph") or "", 80, 2)):
        out.append(_text(w / 2, h - 52 + i * 18, line, 14, "normal", INK, anchor="middle", style="italic"))
    footer = "Certified by churn-autopsy"
    if tool_version:
        footer += f" v{tool_version}"
    footer += " · deterministic rules · not a legal document · no customers were blamed"
    out.append(_text(w / 2, h - 22, footer, 9, "normal", MUTED, family=SANS, anchor="middle"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def summary_svg(report: dict) -> str:
    """Render a 1200x630 shareable summary card of the coroner's report."""
    w, h = 1200, 630
    s = report["summary"]
    t = s["totals"]
    bg, fg, sub = "#1e1a1d", "#f4ede1", "#b9ab98"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="Churn autopsy coroner\'s report summary">',
        "<title>Churn autopsy: coroner's report</title>",
        f'<rect width="{w}" height="{h}" fill="{bg}"/>',
        f'<rect x="16" y="16" width="{w - 32}" height="{h - 32}" fill="none" stroke="#4a3f3a" stroke-width="2"/>',
        _text(60, 92, "CORONER'S REPORT", 44, "bold", fg, spacing=5),
        _text(
            60,
            132,
            f"{t['accounts']} customers lost · {money(t['mrr'])}/mo MRR · "
            f"{pct(t['preventable_share_mrr'])} of it preventable or possibly preventable",
            22,
            "normal",
            sub,
        ),
    ]
    causes = [c for c in s["by_cause"] if c["mrr"] > 0 or c["count"] > 0][:7]
    max_mrr = max((c["mrr"] for c in causes), default=0) or 1
    y = 190
    bar_x, bar_w = 430, 560
    out.append(
        _text(bar_x, 178, "bar = lost MRR per month \u00b7 number = accounts", 14, "normal", "#8c7f70", family=SANS)
    )
    for i, c in enumerate(causes):
        color = PALETTE[i % len(PALETTE)]
        bw = max(4, round(bar_w * c["mrr"] / max_mrr))
        out.append(_text(bar_x - 16, y + 24, c["label"], 20, "normal", fg, family=SANS, anchor="end"))
        out.append(f'<rect x="{bar_x}" y="{y + 6}" width="{bw}" height="26" rx="3" fill="{color}"/>')
        out.append(_text(bar_x + bw + 12, y + 26, f"{money(c['mrr'])} · {c['count']}", 18, "normal", sub, family=SANS))
        y += 50
    out.append(
        _text(
            60,
            h - 50,
            "churn-autopsy · a cause-of-death certificate for every customer you lost",
            18,
            "normal",
            sub,
            family=SANS,
        )
    )
    out.append(
        _text(w - 60, h - 50, f"generated {report['generated_on']}", 16, "normal", "#8c7f70", family=SANS, anchor="end")
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def bar_chart_svg(rows: list[tuple[str, float, str]], width: int = 640, value_fmt=money) -> str:
    """Small inline horizontal bar chart used inside the HTML report. rows = (label, value, note)."""
    bar_h, gap, label_w = 22, 10, 230
    h = max(1, len(rows)) * (bar_h + gap) + 10
    max_v = max((v for _, v, _ in rows), default=0) or 1
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 {width} {h}" role="img" '
        f'aria-label="bar chart" style="max-width:{width}px">'
    ]
    for i, (label, value, note) in enumerate(rows):
        y = 5 + i * (bar_h + gap)
        bw = max(2, round((width - label_w - 140) * value / max_v))
        out.append(_text(label_w - 10, y + 16, label, 13, "normal", INK, family=SANS, anchor="end"))
        out.append(
            f'<rect x="{label_w}" y="{y}" width="{bw}" height="{bar_h}" rx="3" fill="{PALETTE[i % len(PALETTE)]}"/>'
        )
        out.append(
            _text(label_w + bw + 8, y + 16, f"{value_fmt(value)} {note}".strip(), 12, "normal", MUTED, family=SANS)
        )
    out.append("</svg>")
    return "\n".join(out)
