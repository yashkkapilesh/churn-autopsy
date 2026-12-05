"""Markdown, JSON, CSV and terminal renderers."""

from __future__ import annotations

import csv
import io
import json

from churn_autopsy.fmt import clean, md_cell, money, pct, prevent_label

CSV_COLUMNS = [
    "label",
    "account_id",
    "account_name",
    "plan",
    "mrr",
    "tenure_months",
    "tenure_band",
    "cancel_date",
    "primary_cause",
    "primary_label",
    "contributing",
    "confidence",
    "confidence_label",
    "preventable",
    "stated_cause",
    "competitor",
    "quote",
    "signals",
    "evidence_count",
    "llm_cause",
    "llm_confidence",
]


def render_json(report: dict) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def _csv_safe(value: object) -> str:
    """Neutralise spreadsheet formula injection (=, +, -, @ at cell start)."""
    s = clean("" if value is None else value)
    if s and s[0] in "=+-@\t\r":
        return "'" + s
    return s


def render_csv(report: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_COLUMNS)
    for r in report["accounts"]:
        sug = r.get("llm_suggestion") or {}
        row = {
            **r,
            "contributing": ";".join(r["contributing"]),
            "signals": "; ".join(r["signals"]),
            "evidence_count": len(r["evidence"]),
            "llm_cause": sug.get("cause", ""),
            "llm_confidence": sug.get("confidence", ""),
        }
        w.writerow([_csv_safe(row.get(c)) if isinstance(row.get(c), str) else row.get(c) for c in CSV_COLUMNS])
    return buf.getvalue()


def render_markdown(report: dict) -> str:
    s = report["summary"]
    t = s["totals"]
    labels = {c["id"]: c["label"] for c in report["taxonomy"]}
    out: list[str] = []
    a = out.append
    a("# Coroner's Report")
    a("")
    privacy = "anonymized" if report["settings"]["anonymized"] else "NOT anonymized"
    if report["settings"]["redacted"]:
        privacy += " \u00b7 PII redacted"
    source = md_cell(report.get("source") or "input")
    a(
        f"_A cause-of-death certificate for every customer you lost._ Source: `{source}` \u00b7 "
        f"generated {report['generated_on']} \u00b7 {privacy}"
    )
    a("")
    a(f"![churn autopsy]({report['badge']})")
    a("")
    a(f"- **{t['accounts']} accounts lost**, {money(t['mrr'])}/mo MRR ({money(t['arr'])} ARR)")
    a(f"- **{pct(t['preventable_share_mrr'])}** of lost MRR was preventable or possibly preventable")
    a(f"- Leading cause by lost MRR: **{md_cell(t['headline_label'] or 'n/a')}**")
    a(
        f"- Unknown cause: {t['unknown_count']} account(s) ({pct(t['unknown_share'])})"
        + (f"; average tenure {t['avg_tenure_months']} months" if t["avg_tenure_months"] is not None else "")
    )
    if t["stated_vs_inferred_mismatches"]:
        a(f"- Stated reason differed from the inferred cause for {t['stated_vs_inferred_mismatches']} account(s)")
    a("")
    if report.get("llm") and report["llm"].get("narrative"):
        a("## Narrative summary (LLM-generated, not deterministic)")
        a("")
        a(
            f"> Written by an optional language model via `{report['llm'].get('provider', '')}` "
            "from the aggregate numbers."
        )
        a("")
        a(clean(report["llm"]["narrative"]))
        a("")
    a("## Causes of death")
    a("")
    a("| Cause | Accounts | Lost MRR | Share of MRR | Also contributing | Preventable |")
    a("|---|---:|---:|---:|---:|---|")
    for c in s["by_cause"]:
        a(
            f"| {md_cell(c['label'])} | {c['count']} | {money(c['mrr'])} | {pct(c['share_mrr'])} | "
            f"{c['contributing_count']} | {prevent_label(c['preventable'])} |"
        )
    a("")
    a("## Preventable vs. not")
    a("")
    a("| Verdict | Accounts | Lost MRR | Share |")
    a("|---|---:|---:|---:|")
    for v in s["preventability"].values():
        a(f"| {v['label']} | {v['count']} | {money(v['mrr'])} | {pct(v['share_mrr'])} |")
    a("")
    for key, title in (("by_plan", "By plan"), ("by_tenure", "By tenure")):
        a(f"## {title}")
        a("")
        a("| Segment | Accounts | Lost MRR | Top cause |")
        a("|---|---:|---:|---|")
        for b in s[key]:
            a(
                f"| {md_cell(b['name'])} | {b['count']} | {money(b['mrr'])} | "
                f"{md_cell(labels.get(b['top_cause'], ''))} |"
            )
        a("")
    if s["competitors"]:
        a("## Competitors named")
        a("")
        for name, v in s["competitors"].items():
            a(f"- **{md_cell(name)}**: {v['count']} account(s), {money(v['mrr'])}/mo")
        a("")
    a("## Findings and next actions")
    a("")
    for c in s["by_cause"]:
        if not c["count"]:
            continue
        a(f"### {md_cell(c['label'])} ({c['count']} accounts, {money(c['mrr'])}/mo, {prevent_label(c['preventable'])})")
        a("")
        for q in c["quotes"]:
            a(f"> “{md_cell(q['text'])}” — {md_cell(q['label'])}, {md_cell(q['field'])}")
            a("")
        for act in c["actions"]:
            a(f"- [ ] {md_cell(act)}")
        a("")
    a("## Case files")
    a("")
    a("| Account | Plan | MRR | Primary cause | Contributing | Confidence | Evidence |")
    a("|---|---|---:|---|---|---:|---|")
    for r in report["accounts"]:
        prim = r["primary_label"]
        if r.get("llm_suggestion"):
            prim += f" (LLM suggests: {labels.get(r['llm_suggestion'].get('cause'), '?')})"
        a(
            f"| {md_cell(r['label'])} | {md_cell(r['plan'])} | {money(r['mrr'])} | {md_cell(prim)} | "
            f"{md_cell(', '.join(r['contributing_labels']))} | {pct(r['confidence'])} | "
            f"{md_cell(r['quote'] or '; '.join(r['signals']))} |"
        )
    a("")
    a("---")
    a(f"Generated by churn-autopsy v{report['tool']['version']}. Deterministic rules; evidence quotes are verbatim.")
    a("")
    return "\n".join(out)


def render_terminal(report: dict, top: int = 8) -> str:
    s = report["summary"]
    t = s["totals"]
    lines = [
        f"churn-autopsy v{report['tool']['version']} — coroner's report for {report.get('source') or 'input'}",
        f"{t['accounts']} accounts lost · {money(t['mrr'])}/mo MRR · "
        f"{pct(t['preventable_share_mrr'])} preventable/possibly · {t['unknown_count']} unknown",
        "",
        f"{'CAUSE':<34}{'ACCTS':>6}{'LOST MRR':>12}{'SHARE':>8}  PREVENTABLE",
    ]
    for c in s["by_cause"][:top]:
        lines.append(
            f"{c['label'][:33]:<34}{c['count']:>6}{money(c['mrr']):>12}{pct(c['share_mrr']):>8}  "
            f"{prevent_label(c['preventable'])}"
        )
    lines.append("")
    top_quote = next((c for c in s["by_cause"] if c["quotes"]), None)
    if top_quote:
        q = top_quote["quotes"][0]
        lines.append(f"Top quote ({top_quote['label']}): “{clean(q['text'])[:140]}” — {q['label']}")
    return "\n".join(lines) + "\n"
