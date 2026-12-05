"""Self-contained HTML coroner's report (no JS, strict CSP, all text escaped)."""

from __future__ import annotations

from churn_autopsy.fmt import esc, money, pct, prevent_label
from churn_autopsy.render_svg import bar_chart_svg, certificate_svg

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:"

CSS = """
:root{--ink:#2b2118;--muted:#6b5b4b;--paper:#fbf8f2;--card:#fff;--line:#e6dccb;--accent:#7a1f1f}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);
font:15px/1.55 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 20px 64px}
h1{font-family:Georgia,'Times New Roman',serif;font-size:40px;margin:0 0 4px;letter-spacing:1px}
h2{font-family:Georgia,'Times New Roman',serif;font-size:24px;margin:40px 0 12px;border-bottom:1px solid var(--line);padding-bottom:6px}
h3{margin:18px 0 6px;font-size:17px}.sub{color:var(--muted);margin:0 0 20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.tile .v{font-size:26px;font-weight:700}.tile .k{color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}
th{background:#f3ece0;font-weight:600}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;border:1px solid var(--line);background:#f6efe3}
.p-preventable{background:#fde2df;border-color:#f3b7b0}.p-possibly{background:#fdf0d9;border-color:#f0d29a}
.p-not_preventable{background:#e2f0e0;border-color:#b6d6b0}.p-unknown{background:#eee;border-color:#ddd}
blockquote{margin:6px 0;padding:6px 12px;border-left:3px solid var(--accent);background:#fff;font-style:italic}
blockquote small{display:block;font-style:normal;color:var(--muted);font-size:12px}
.cause{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px 16px 12px;margin:12px 0}
.certs{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px}
.certs svg{width:100%;height:auto;border-radius:4px;box-shadow:0 1px 3px rgba(0,0,0,.12)}
.llm{border:2px dashed #8a6aa8;border-radius:8px;padding:8px 16px;background:#f7f2fb}
.note{color:var(--muted);font-size:13px}footer{margin-top:48px;color:var(--muted);font-size:13px}
details summary{cursor:pointer;color:var(--accent)}
"""


def _pill(key: str) -> str:
    return f'<span class="pill p-{esc(key)}">{esc(prevent_label(key))}</span>'


def _table(head: list[str], rows: list[list[str]], numeric: set[int] | None = None) -> str:
    numeric = numeric or set()
    th = "".join(f'<th class="n">{esc(h)}</th>' if i in numeric else f"<th>{esc(h)}</th>" for i, h in enumerate(head))
    body = []
    for r in rows:
        tds = "".join(f'<td class="n">{c}</td>' if i in numeric else f"<td>{c}</td>" for i, c in enumerate(r))
        body.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def render_html(report: dict, include_certificates: bool = True) -> str:
    s = report["summary"]
    t = s["totals"]
    labels = {c["id"]: c["label"] for c in report["taxonomy"]}
    parts: list[str] = []
    a = parts.append
    a("<!DOCTYPE html>")
    a('<html lang="en"><head><meta charset="utf-8">')
    a(f'<meta http-equiv="Content-Security-Policy" content="{CSP}">')
    a('<meta name="viewport" content="width=device-width, initial-scale=1">')
    a('<meta name="referrer" content="no-referrer">')
    a("<title>Churn autopsy: coroner&#x27;s report</title>")
    a(f"<style>{CSS}</style></head><body><main>")
    a("<h1>Coroner&#x27;s Report</h1>")
    settings = report["settings"]
    flags = []
    flags.append("anonymized" if settings["anonymized"] else "NOT anonymized")
    if settings["redacted"]:
        flags.append("PII redacted")
    a(
        f'<p class="sub">A cause-of-death certificate for every customer you lost. '
        f"Source: <b>{esc(report.get('source') or 'input')}</b> · generated {esc(report['generated_on'])} "
        f"· {esc(', '.join(flags))} · taxonomy: {esc(settings['taxonomy'])}</p>"
    )
    a('<div class="tiles">')
    tiles = [
        (str(t["accounts"]), "accounts lost"),
        (money(t["mrr"]), f"MRR lost ({money(t['arr'])} ARR)"),
        (pct(t["preventable_share_mrr"]), "of lost MRR preventable or possibly preventable"),
        (t["headline_label"] or "n/a", "leading cause by lost MRR"),
        (pct(t["unknown_share"]), "unknown cause (data gap)"),
    ]
    for v, k in tiles:
        a(f'<div class="tile"><div class="v">{esc(v)}</div><div class="k">{esc(k)}</div></div>')
    a("</div>")

    if report.get("llm") and report["llm"].get("narrative"):
        llm = report["llm"]
        a('<h2>Narrative summary <span class="pill">LLM-generated</span></h2><div class="llm">')
        a(
            f'<p class="note">Written by an optional language model ({esc(llm.get("provider", ""))}) from the '
            "aggregate numbers below. It is commentary, not part of the deterministic result.</p>"
        )
        for para in str(llm["narrative"]).split("\n\n"):
            if para.strip():
                a(f"<p>{esc(para.strip())}</p>")
        a("</div>")

    a("<h2>Causes of death by lost MRR</h2>")
    rows = [(c["label"], c["mrr"], f"· {c['count']} acct") for c in s["by_cause"] if c["count"]]
    a(bar_chart_svg(rows))
    a(
        _table(
            ["Cause", "Accounts", "Share", "Lost MRR", "Share of MRR", "Also contributing", "Preventable"],
            [
                [
                    esc(c["label"]),
                    str(c["count"]),
                    pct(c["share_count"]),
                    money(c["mrr"]),
                    pct(c["share_mrr"]),
                    str(c["contributing_count"]),
                    _pill(c["preventable"]),
                ]
                for c in s["by_cause"]
            ],
            {1, 2, 3, 4, 5},
        )
    )

    a("<h2>Preventable vs. not</h2>")
    a(
        _table(
            ["Verdict", "Accounts", "Lost MRR", "Share of MRR"],
            [[_pill(k), str(v["count"]), money(v["mrr"]), pct(v["share_mrr"])] for k, v in s["preventability"].items()],
            {1, 2, 3},
        )
    )

    def bucket_table(buckets: list[dict], title: str) -> None:
        a(f"<h3>{esc(title)}</h3>")
        a(
            _table(
                [title.split()[-1].capitalize(), "Accounts", "Lost MRR", "Top cause", "Mix"],
                [
                    [
                        esc(b["name"]),
                        str(b["count"]),
                        money(b["mrr"]),
                        esc(labels.get(b["top_cause"], b["top_cause"])),
                        esc(", ".join(f"{labels.get(k, k)} {v}" for k, v in b["causes"].items())),
                    ]
                    for b in buckets
                ],
                {1, 2},
            )
        )

    a("<h2>Who died, by segment</h2>")
    bucket_table(s["by_plan"], "By plan")
    bucket_table(s["by_tenure"], "By tenure")

    if s["competitors"]:
        a("<h2>Competitors named</h2>")
        a(
            _table(
                ["Competitor", "Accounts", "Lost MRR"],
                [[esc(k), str(v["count"]), money(v["mrr"])] for k, v in s["competitors"].items()],
                {1, 2},
            )
        )

    a("<h2>Findings and next actions, per cause</h2>")
    for c in s["by_cause"]:
        if not c["count"]:
            continue
        a('<div class="cause">')
        a(f"<h3>{esc(c['label'])} — {c['count']} account(s), {money(c['mrr'])}/mo {_pill(c['preventable'])}</h3>")
        a(
            f'<p class="note">Certificate wording: <i>{esc(c["certificate_cause"])}</i>. '
            f"Average confidence {pct(c['avg_confidence'])}.</p>"
        )
        for q in c["quotes"]:
            a(f"<blockquote>“{esc(q['text'])}”<small>{esc(q['label'])} · {esc(q['field'])}</small></blockquote>")
        if c["actions"]:
            a("<p><b>Recommended next actions</b></p><ul>")
            for act in c["actions"]:
                a(f"<li>{esc(act)}</li>")
            a("</ul>")
        a("</div>")

    mism = [r for r in report["accounts"] if r["stated_cause"] and r["stated_cause"] != r["primary_cause"]]
    if mism:
        a("<h2>Stated vs. inferred</h2>")
        a(
            '<p class="note">What the customer said is not always why they left. These accounts gave a stated reason '
            "that the rest of the evidence outweighed.</p>"
        )
        a(
            _table(
                ["Account", "Stated", "Inferred primary", "Lost MRR"],
                [
                    [
                        esc(r["label"]),
                        esc(labels.get(r["stated_cause"], r["stated_cause"])),
                        esc(r["primary_label"]),
                        money(r["mrr"]),
                    ]
                    for r in mism
                ],
                {3},
            )
        )

    a("<h2>Case files</h2>")
    case_rows = []
    for r in report["accounts"]:
        llm_note = ""
        if r.get("llm_suggestion"):
            sug = r["llm_suggestion"]
            llm_note = (
                f'<br><span class="pill">LLM suggests: {esc(labels.get(sug.get("cause"), sug.get("cause")))}</span>'
            )
        case_rows.append(
            [
                esc(r["label"]),
                esc(r["plan"]),
                money(r["mrr"]),
                esc(r["tenure_band"]),
                esc(r["primary_label"]) + llm_note,
                esc(", ".join(r["contributing_labels"])),
                f"{pct(r['confidence'])} ({esc(r['confidence_label'])})",
                esc(r["quote"] or "; ".join(r["signals"])),
            ]
        )
    a(
        _table(
            ["Account", "Plan", "MRR", "Tenure", "Primary cause", "Contributing", "Confidence", "Evidence"],
            case_rows,
            {2},
        )
    )

    if include_certificates and report["accounts"]:
        a("<h2>Certificates of churn</h2>")
        a(
            '<p class="note">One per account. Anonymized by default. The humour is aimed at the product and the '
            "situation, never at the customer.</p>"
        )
        a('<div class="certs">')
        for r in report["accounts"]:
            a(certificate_svg(r, report["tool"]["version"]))
        a("</div>")

    a(
        "<footer><p><b>How this was produced.</b> Every cause above was assigned by deterministic, weighted phrase "
        "rules with negation handling plus usage signals (dates, logins). Same input, same output. "
        "Evidence quotes are verbatim from the source (after anonymization/redaction). "
    )
    if report.get("llm"):
        a("Anything marked LLM is a separate, optional layer and never overwrites the deterministic result. ")
    a(
        f"Generated by churn-autopsy v{esc(report['tool']['version'])}. Nothing left your machine unless an LLM "
        "option was explicitly enabled.</p></footer>"
    )
    a("</main></body></html>")
    return "\n".join(parts) + "\n"
