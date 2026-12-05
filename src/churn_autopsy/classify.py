"""Deterministic classifier: weighted phrase rules + negation + usage signals.

Same input + same taxonomy => same output, always. No randomness, no network.

Scoring, per account:
  1. For each text field (exit_survey, csm_notes, tickets) find every rule match.
     Overlapping matches are resolved longest-phrase-first, so "too expensive"
     beats "expensive" and "slow support" beats "slow".
  2. A match is *negated* (ignored, but reported) if a negator ("not", "never",
     "wasn't", ...) appears within ``negation_window`` words before it in the same
     clause, or a post-negator ("was not the issue", "was fine") follows it in the
     same clause.
  3. score[cause] += rule.weight * field_weight[field]   (each phrase counts once per field)
  4. Usage signals add weight: last login within 14 days of signup -> onboarding;
     no login for 30/60+ days before cancel -> low_usage; zero usage -> low_usage.
  5. Competitor names (known list or "switched to <Name>") add to the competitor cause.
  6. Primary = highest score (ties: the cause stated in the exit survey, then
     taxonomy order). Contributing = other causes scoring >= max(1.5, 35% of primary).
  7. Confidence = (1 - e^(-score/4)) * (0.55 + 0.45 * margin), margin = (top - second) / top.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from churn_autopsy.ingest import TEXT_FIELDS, Account
from churn_autopsy.taxonomy import Taxonomy

FIELD_LABELS = {"exit_survey": "exit survey", "tickets": "tickets", "csm_notes": "CSM notes", "usage": "usage data"}
_CLAUSE_BREAK = re.compile(r"[.;!?:,\n|()\u2014]|\s-\s|\bbut\b|\bhowever\b|\balthough\b|\bthough\b", re.IGNORECASE)
_WORD = re.compile(r"[\w']+")
_COMPETITOR_CAPTURE = re.compile(
    r"(?i:\b(?:switch(?:ed|ing)?(?:\s+over)?\s+to|mov(?:ed|ing)(?:\s+over)?\s+to|migrat(?:ed|ing)\s+to"
    r"|went\s+with|going\s+with|go\s+with|chose|choosing|replac(?:ed|ing)\s+(?:you|us|it)\s+with"
    r"|in\s+favou?r\s+of|left\s+for|signed\s+with))\s+"
    r"([A-Z][\w&+\-]*(?:\.[A-Za-z]+)?(?:[ \t]+[A-Z][\w&+\-]*)?)"
)
_NOT_COMPETITOR = {
    "The",
    "A",
    "An",
    "Our",
    "Their",
    "Your",
    "Another",
    "Something",
    "Someone",
    "Annual",
    "Monthly",
    "Next",
    "Q1",
    "Q2",
    "Q3",
    "Q4",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "It",
    "Them",
    "This",
    "That",
    "In",
    "Free",
    "Basic",
    "Pro",
    "Enterprise",
    "Starter",
    "Growth",
    "Team",
    "Business",
    "I",
    "We",
}

ACTIVATION_DAYS = 14
IDLE_STRONG_DAYS = 60
IDLE_DAYS = 30


@dataclass
class Evidence:
    cause: str
    field: str
    phrase: str
    weight: float
    snippet: str
    start: int = 0
    end: int = 0
    negated: bool = False

    def to_dict(self) -> dict:
        return {
            "cause": self.cause,
            "field": self.field,
            "phrase": self.phrase,
            "weight": round(self.weight, 2),
            "snippet": self.snippet,
            "negated": self.negated,
        }


@dataclass
class Classification:
    primary: str
    contributing: list[str]
    confidence: float
    scores: dict[str, float]
    evidence: list[Evidence]
    ignored: list[Evidence]
    signals: list[str]
    stated_cause: str | None
    competitor: str | None
    notes: list[str] = field(default_factory=list)

    @property
    def confidence_label(self) -> str:
        if self.confidence >= 0.7:
            return "high"
        if self.confidence >= 0.4:
            return "medium"
        if self.confidence > 0:
            return "low"
        return "none"


def normalise_text(text: str) -> str:
    """Same-length normalisation so match offsets map back onto the original verbatim text."""
    return text.replace("\u2019", "'").replace("\u2018", "'")


def snippet_for(text: str, start: int, end: int, max_len: int = 180) -> str:
    """Return the verbatim sentence around [start, end), trimmed with ellipses if long."""
    left = max(text.rfind(ch, 0, start) for ch in ".!?\n|")
    s = left + 1 if left >= 0 else 0
    rights = [i for i in (text.find(ch, end) for ch in ".!?\n|") if i != -1]
    e = min(rights) + 1 if rights else len(text)
    if text[e - 1 : e] in ("|", "\n"):
        e -= 1
    sent = text[s:e].strip()
    if len(sent) <= max_len:
        return sent
    half = max_len // 2
    mid = (start + end) // 2
    ws = max(s, mid - half)
    we = min(e, ws + max_len)
    # snap to word boundaries
    while ws > s and not text[ws - 1].isspace():
        ws -= 1
    while we < e and not text[we].isspace():
        we += 1
    piece = text[ws:we].strip()
    return ("\u2026" if ws > s else "") + piece + ("\u2026" if we < e else "")


def _clause_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    cs = 0
    for m in _CLAUSE_BREAK.finditer(text, 0, start):
        cs = m.end()
    m = _CLAUSE_BREAK.search(text, end)
    ce = m.start() if m else len(text)
    return cs, ce


def is_negated(text: str, start: int, end: int, tax: Taxonomy) -> bool:
    """True if a negator precedes the match (within the window, same clause) or a post-negator follows it."""
    low = text.lower()
    cs, ce = _clause_bounds(low, start, end)
    before = low[cs:start]
    all_before = _WORD.findall(before)
    words = all_before[-tax.negation_window :] if tax.negation_window else []
    joined_before = " " + " ".join(all_before) + " "
    for neg in tax.negators:
        if " " in neg:
            if f" {neg} " in joined_before:
                return True
        elif neg in words:
            return True
    after = " ".join(_WORD.findall(low[end:ce]))
    return any(pn in after for pn in tax.post_negators)


def _match_field(text: str, field_name: str, tax: Taxonomy) -> tuple[list[Evidence], list[Evidence]]:
    norm = normalise_text(text)
    candidates: list[tuple[int, int, str, float, str]] = []
    for cause in tax.causes:
        for rule in cause.rules:
            for m in rule.pattern.finditer(norm):
                candidates.append((m.start(), m.end(), cause.id, rule.weight, rule.phrase))
    # Longest span first, then heavier weight, then position: deterministic overlap resolution.
    candidates.sort(key=lambda c: (-(c[1] - c[0]), -c[3], c[0], c[2]))
    taken: list[tuple[int, int]] = []
    accepted: list[Evidence] = []
    ignored: list[Evidence] = []
    seen_phrase: set[tuple[str, str]] = set()
    fw = tax.field_weights.get(field_name, 1.0)
    for start, end, cid, weight, phrase in candidates:
        if any(start < t_end and end > t_start for t_start, t_end in taken):
            continue
        taken.append((start, end))
        ev = Evidence(cid, field_name, phrase, weight * fw, snippet_for(text, start, end), start, end)
        if is_negated(norm, start, end, tax):
            ev.negated = True
            ignored.append(ev)
            continue
        if (cid, phrase) in seen_phrase:
            continue
        seen_phrase.add((cid, phrase))
        accepted.append(ev)
    accepted.sort(key=lambda e: e.start)
    ignored.sort(key=lambda e: e.start)
    return accepted, ignored


def find_competitor(texts: dict[str, str], tax: Taxonomy) -> tuple[str | None, Evidence | None]:
    """Find a competitor name: known list first, then 'switched to <Name>' style capture."""
    for fname in TEXT_FIELDS:
        text = texts.get(fname) or ""
        norm = normalise_text(text)
        for name in tax.competitors:
            m = re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", norm, re.IGNORECASE)
            if m and not is_negated(norm, m.start(), m.end(), tax):
                return name, Evidence(
                    tax.competitor_cause or "",
                    fname,
                    f"competitor: {name}",
                    3.0 * tax.field_weights.get(fname, 1.0),
                    snippet_for(text, m.start(), m.end()),
                    m.start(),
                    m.end(),
                )
    for fname in TEXT_FIELDS:
        text = texts.get(fname) or ""
        norm = normalise_text(text)
        for m in _COMPETITOR_CAPTURE.finditer(norm):
            name = m.group(1).rstrip(".")
            first = name.split()[0]
            if first in _NOT_COMPETITOR or len(name) < 2:
                continue
            if len(name.split()) == 2 and name.split()[1] in _NOT_COMPETITOR:
                name = first
            name_end = m.start(1) + len(name)
            if is_negated(norm, m.start(), name_end, tax):
                continue
            return name, Evidence(
                tax.competitor_cause or "",
                fname,
                f"competitor: {name}",
                1.0 * tax.field_weights.get(fname, 1.0),
                snippet_for(text, m.start(), name_end),
                m.start(1),
                name_end,
            )
    return None, None


def usage_signals(acc: Account, tax: Taxonomy) -> list[tuple[str, float, str]]:
    """Return (cause_id, weight, description) tuples derived from dates/usage numbers."""
    ids = {c.id for c in tax.causes}
    out: list[tuple[str, float, str]] = []
    never_activated = False
    if acc.last_login and acc.signup_date:
        active_days = (acc.last_login - acc.signup_date).days
        if 0 <= active_days <= ACTIVATION_DAYS:
            never_activated = True
            out.append(("onboarding", 3.0, f"Last login was {active_days} day(s) after signup: never activated"))
    if not never_activated and acc.last_login and acc.cancel_date:
        idle = (acc.cancel_date - acc.last_login).days
        if idle >= IDLE_STRONG_DAYS:
            out.append(("low_usage", 2.5, f"No login for {idle} days before cancelling"))
        elif idle >= IDLE_DAYS:
            out.append(("low_usage", 1.5, f"No login for {idle} days before cancelling"))
    if acc.usage is not None and acc.usage <= 0 and not never_activated:
        if acc.tenure_months is not None and acc.tenure_months <= 2:
            out.append(("onboarding", 2.0, "Zero recorded usage in a young account"))
        elif not any(c == "low_usage" for c, _, _ in out):
            out.append(("low_usage", 2.0, "Zero recorded usage before cancelling"))
    return [s for s in out if s[0] in ids]


def classify(acc: Account, tax: Taxonomy) -> Classification:
    """Classify one account. Pure function of (account, taxonomy)."""
    order = tax.order()
    scores: dict[str, float] = {c.id: 0.0 for c in tax.causes}
    evidence: list[Evidence] = []
    ignored: list[Evidence] = []
    stated_scores: dict[str, float] = {}
    for fname in TEXT_FIELDS:
        text = acc.texts.get(fname) or ""
        if not text.strip():
            continue
        acc_ev, ign = _match_field(text, fname, tax)
        evidence.extend(acc_ev)
        ignored.extend(ign)
        for ev in acc_ev:
            scores[ev.cause] += ev.weight
            if fname == "exit_survey":
                stated_scores[ev.cause] = stated_scores.get(ev.cause, 0.0) + ev.weight

    competitor, comp_ev = find_competitor(acc.texts, tax)
    if comp_ev is not None and tax.competitor_cause:
        scores[tax.competitor_cause] += comp_ev.weight
        evidence.append(comp_ev)
        if comp_ev.field == "exit_survey":
            stated_scores[tax.competitor_cause] = stated_scores.get(tax.competitor_cause, 0.0) + comp_ev.weight

    signals: list[str] = []
    for cid, weight, desc in usage_signals(acc, tax):
        scores[cid] += weight
        signals.append(desc)
        evidence.append(Evidence(cid, "usage", "usage signal", weight, desc))

    scores = {k: round(v, 3) for k, v in scores.items()}
    stated = None
    if stated_scores:
        stated = sorted(stated_scores, key=lambda c: (-stated_scores[c], order[c]))[0]

    ranked = sorted(
        (c for c in scores if scores[c] > 0 and c != tax.unknown_cause),
        key=lambda c: (-scores[c], 0 if c == stated else 1, order[c]),
    )
    notes: list[str] = []
    if not ranked:
        primary, contributing, confidence = tax.unknown_cause, [], 0.0
        if not any((acc.texts.get(f) or "").strip() for f in TEXT_FIELDS):
            notes.append("No exit survey, ticket or CSM text for this account.")
        else:
            notes.append("Text present but no taxonomy phrase matched.")
    else:
        primary = ranked[0]
        top = scores[primary]
        second = scores[ranked[1]] if len(ranked) > 1 else 0.0
        threshold = max(1.5, 0.35 * top)
        contributing = [c for c in ranked[1:] if scores[c] >= threshold][:3]
        margin = (top - second) / top if top else 0.0
        confidence = round((1 - math.exp(-top / 4.0)) * (0.55 + 0.45 * margin), 3)
        if stated and stated != primary:
            notes.append(
                f"Stated reason ({stated}) differs from the inferred primary cause ({primary}); "
                "treat the stated reason as a symptom and check the evidence."
            )
        if primary == "pricing" and any(s.startswith(("No login", "Zero recorded")) for s in signals):
            notes.append("Price complaint alongside low usage: often a value gap rather than a pricing problem.")
    return Classification(
        primary=primary,
        contributing=contributing,
        confidence=confidence,
        scores=scores,
        evidence=evidence,
        ignored=ignored,
        signals=signals,
        stated_cause=stated,
        competitor=competitor,
        notes=notes,
    )
