"""Pipeline: accounts -> per-account certificates -> aggregate coroner's report.

The output of :func:`run` is a plain, JSON-serialisable dict. Every renderer
(HTML, Markdown, CSV, SVG) and the web viewer consume that same structure.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from churn_autopsy import __version__
from churn_autopsy.classify import FIELD_LABELS, Classification, classify
from churn_autopsy.ingest import Account, Mapping
from churn_autopsy.privacy import assign_labels, mask_account_name, redact
from churn_autopsy.taxonomy import Taxonomy

SCHEMA = "churn-autopsy/report@1"
TENURE_BANDS = ((3, "0-3 mo"), (6, "3-6 mo"), (12, "6-12 mo"), (24, "12-24 mo"), (float("inf"), "24+ mo"))
PREVENTABILITY_LABELS = {
    "preventable": "Preventable",
    "possibly": "Possibly preventable",
    "not_preventable": "Not preventable",
    "unknown": "Unknown",
}


@dataclass
class Options:
    anonymize: bool = True
    redact: bool = False
    redact_names: list[str] = field(default_factory=list)
    salt: str = "churn-autopsy"
    source: str = ""
    max_quotes: int = 3


def tenure_band(months: float | None) -> str:
    if months is None:
        return "unknown"
    for limit, label in TENURE_BANDS:
        if months < limit:
            return label
    return TENURE_BANDS[-1][1]  # pragma: no cover


def _scrub(text: str, acc: Account, opts: Options) -> str:
    out = text
    if opts.anonymize:
        out = mask_account_name(out, acc.account_name)
    if opts.redact:
        out = redact(out, opts.redact_names)
    return out


def _account_record(acc: Account, cls: Classification, label: str, tax: Taxonomy, opts: Options) -> dict:
    causes = tax.by_id()
    primary = causes[cls.primary]
    evidence = []
    for ev in cls.evidence:
        d = ev.to_dict()
        d["snippet"] = _scrub(d["snippet"], acc, opts)
        d["field_label"] = FIELD_LABELS.get(ev.field, ev.field)
        evidence.append(d)
    ignored = []
    for ev in cls.ignored:
        d = ev.to_dict()
        d["snippet"] = _scrub(d["snippet"], acc, opts)
        d["field_label"] = FIELD_LABELS.get(ev.field, ev.field)
        ignored.append(d)
    # Best verbatim quote: heaviest exit-survey evidence for the primary cause, else any field.
    prim_ev = [e for e in evidence if e["cause"] == cls.primary and e["field"] != "usage"]
    prim_ev.sort(key=lambda e: (0 if e["field"] == "exit_survey" else 1, -e["weight"]))
    quote = prim_ev[0]["snippet"] if prim_ev else ""
    rec = {
        "label": label,
        "account_id": None if opts.anonymize else acc.account_id,
        "account_name": None if opts.anonymize else (acc.account_name or None),
        "row": acc.row,
        "plan": acc.plan,
        "mrr": round(acc.mrr, 2),
        "tenure_months": acc.tenure_months,
        "tenure_band": tenure_band(acc.tenure_months),
        "signup_date": acc.signup_date.isoformat() if acc.signup_date else None,
        "cancel_date": acc.cancel_date.isoformat() if acc.cancel_date else None,
        "last_login": acc.last_login.isoformat() if acc.last_login else None,
        "primary_cause": cls.primary,
        "primary_label": primary.label,
        "certificate_cause": primary.certificate_cause,
        "epitaph": primary.epitaph,
        "contributing": cls.contributing,
        "contributing_labels": [causes[c].label for c in cls.contributing],
        "confidence": cls.confidence,
        "confidence_label": cls.confidence_label,
        "preventable": primary.preventable,
        "stated_cause": cls.stated_cause,
        "competitor": cls.competitor,
        "signals": cls.signals,
        "notes": cls.notes,
        "quote": quote,
        "scores": {k: v for k, v in cls.scores.items() if v > 0},
        "evidence": evidence,
        "ignored_negated": ignored,
    }
    if primary.id == tax.competitor_cause and cls.competitor:
        rec["epitaph"] = f"Left for {cls.competitor}. We hope they are very happy together. (We're fine. Really.)"
    return rec


def _bucket(records: list[dict], key: str, cause_order: list[str]) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        groups[r[key] or "unknown"].append(r)
    out = []
    for name, rs in groups.items():
        counts = Counter(r["primary_cause"] for r in rs)
        top = sorted(counts, key=lambda c: (-counts[c], cause_order.index(c)))[0]
        out.append(
            {
                "name": name,
                "count": len(rs),
                "mrr": round(sum(r["mrr"] for r in rs), 2),
                "top_cause": top,
                "causes": {c: counts[c] for c in sorted(counts, key=lambda c: (-counts[c], cause_order.index(c)))},
            }
        )
    if key == "tenure_band":
        order = [b for _, b in TENURE_BANDS] + ["unknown"]
        out.sort(key=lambda b: order.index(b["name"]) if b["name"] in order else 99)
    else:
        out.sort(key=lambda b: (-b["mrr"], b["name"]))
    return out


def aggregate(records: list[dict], tax: Taxonomy, opts: Options) -> dict:
    """Build the coroner's report from per-account records."""
    causes = tax.by_id()
    cause_order = [c.id for c in tax.causes]
    total_mrr = round(sum(r["mrr"] for r in records), 2)
    n = len(records)
    by_cause = []
    for cid in cause_order:
        rs = [r for r in records if r["primary_cause"] == cid]
        contrib = sum(1 for r in records if cid in r["contributing"])
        if not rs and not contrib:
            continue
        mrr = round(sum(r["mrr"] for r in rs), 2)
        quotes: list[dict] = []
        seen: set[str] = set()
        cands = []
        for r in rs:
            for e in r["evidence"]:
                if e["cause"] == cid and e["field"] != "usage" and e["snippet"]:
                    cands.append((0 if e["field"] == "exit_survey" else 1, -e["weight"], -r["mrr"], r["label"], e))
        cands.sort(key=lambda t: t[:4])
        for *_, label, e in cands:
            key = e["snippet"].lower()
            if key in seen:
                continue
            seen.add(key)
            quotes.append({"label": label, "field": e["field_label"], "text": e["snippet"]})
            if len(quotes) >= opts.max_quotes:
                break
        comp = Counter(r["competitor"] for r in rs if r.get("competitor"))
        c = causes[cid]
        by_cause.append(
            {
                "id": cid,
                "label": c.label,
                "certificate_cause": c.certificate_cause,
                "preventable": c.preventable,
                "count": len(rs),
                "mrr": mrr,
                "share_count": round(len(rs) / n, 4) if n else 0.0,
                "share_mrr": round(mrr / total_mrr, 4) if total_mrr else 0.0,
                "contributing_count": contrib,
                "avg_confidence": round(sum(r["confidence"] for r in rs) / len(rs), 3) if rs else 0.0,
                "quotes": quotes,
                "actions": c.actions,
                "competitors": dict(comp.most_common()),
            }
        )
    by_cause.sort(key=lambda b: (-b["mrr"], -b["count"], cause_order.index(b["id"])))

    prev = {}
    for key, label in PREVENTABILITY_LABELS.items():
        rs = [r for r in records if r["preventable"] == key]
        mrr = round(sum(r["mrr"] for r in rs), 2)
        prev[key] = {
            "label": label,
            "count": len(rs),
            "mrr": mrr,
            "share_mrr": round(mrr / total_mrr, 4) if total_mrr else 0.0,
        }

    competitors: dict[str, dict] = {}
    for r in records:
        if r.get("competitor"):
            c = competitors.setdefault(r["competitor"], {"count": 0, "mrr": 0.0})
            c["count"] += 1
            c["mrr"] = round(c["mrr"] + r["mrr"], 2)
    competitors = dict(sorted(competitors.items(), key=lambda kv: (-kv[1]["mrr"], kv[0])))

    unknown = [r for r in records if r["primary_cause"] == tax.unknown_cause]
    mismatches = [r for r in records if r["stated_cause"] and r["stated_cause"] != r["primary_cause"]]
    tenures = [r["tenure_months"] for r in records if r["tenure_months"] is not None]
    top = by_cause[0] if by_cause else None
    known = [b for b in by_cause if b["id"] != tax.unknown_cause]
    headline_cause = known[0] if known else top
    preventable_share = (
        round((prev["preventable"]["mrr"] + prev["possibly"]["mrr"]) / total_mrr, 4) if total_mrr else 0.0
    )

    return {
        "totals": {
            "accounts": n,
            "mrr": total_mrr,
            "arr": round(total_mrr * 12, 2),
            "avg_mrr": round(total_mrr / n, 2) if n else 0.0,
            "avg_tenure_months": round(sum(tenures) / len(tenures), 1) if tenures else None,
            "unknown_count": len(unknown),
            "unknown_share": round(len(unknown) / n, 4) if n else 0.0,
            "preventable_share_mrr": preventable_share,
            "stated_vs_inferred_mismatches": len(mismatches),
            "headline_cause": headline_cause["id"] if headline_cause else None,
            "headline_label": headline_cause["label"] if headline_cause else None,
        },
        "by_cause": by_cause,
        "by_plan": _bucket(records, "plan", cause_order),
        "by_tenure": _bucket(records, "tenure_band", cause_order),
        "preventability": prev,
        "competitors": competitors,
    }


def badge_url(report: dict) -> str:
    share = round(report["summary"]["totals"]["preventable_share_mrr"] * 100)
    color = "b22222" if share >= 50 else ("d2691e" if share >= 25 else "2e8b57")
    return f"https://img.shields.io/badge/churn%20autopsy-{share}%25%20preventable%20MRR-{color}"


def run(accounts: list[Account], tax: Taxonomy, mapping: Mapping, opts: Options, today: date | None = None) -> dict:
    """Classify every account and aggregate. Returns the full report dict."""
    labels = assign_labels([a.account_id for a in accounts], opts.salt)
    records = []
    for acc in accounts:
        label = labels[acc.account_id] if opts.anonymize else (acc.account_name or acc.account_id)
        records.append(_account_record(acc, classify(acc, tax), label, tax, opts))
    records.sort(key=lambda r: (-r["mrr"], r["label"]))
    report = {
        "schema": SCHEMA,
        "tool": {"name": "churn-autopsy", "version": __version__},
        "generated_on": (today or date.today()).isoformat(),
        "source": opts.source,
        "settings": {
            "anonymized": opts.anonymize,
            "redacted": opts.redact,
            "taxonomy": tax.name,
            "column_mapping": mapping.describe(),
        },
        "taxonomy": [
            {"id": c.id, "label": c.label, "preventable": c.preventable, "certificate_cause": c.certificate_cause}
            for c in tax.causes
        ],
        "summary": aggregate(records, tax, opts),
        "accounts": records,
        "llm": None,
    }
    report["badge"] = badge_url(report)
    return report
