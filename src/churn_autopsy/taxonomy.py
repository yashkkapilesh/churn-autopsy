"""Cause taxonomy: loading, validation and phrase compilation.

A taxonomy is plain JSON (see ``data/default_taxonomy.json``). Users can copy it
with ``churn-autopsy taxonomy > my.json``, edit it, and pass ``--taxonomy my.json``.
Phrases are compiled into word-bounded regexes by this module; user-supplied
regex is deliberately NOT supported (no ReDoS surface from config files).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

PREVENTABILITY = ("preventable", "possibly", "not_preventable", "unknown")
MAX_TAXONOMY_BYTES = 1024 * 1024
MAX_PHRASE_CHARS = 120


class TaxonomyError(ValueError):
    """Raised when a taxonomy file is invalid."""


@dataclass
class Rule:
    phrase: str
    weight: float
    pattern: re.Pattern[str]


@dataclass
class Cause:
    id: str
    label: str
    certificate_cause: str
    epitaph: str
    preventable: str
    actions: list[str]
    rules: list[Rule] = field(default_factory=list)


@dataclass
class Taxonomy:
    name: str
    causes: list[Cause]
    field_weights: dict[str, float]
    negators: list[str]
    post_negators: list[str]
    negation_window: int
    competitors: list[str]
    unknown_cause: str
    competitor_cause: str | None
    raw: dict

    def by_id(self) -> dict[str, Cause]:
        return {c.id: c for c in self.causes}

    def order(self) -> dict[str, int]:
        return {c.id: i for i, c in enumerate(self.causes)}


def compile_phrase(phrase: str) -> re.Pattern[str]:
    """Compile a phrase like "raised the price*" into a case-insensitive, word-bounded regex.

    Whitespace between words is flexible; hyphens/spaces are interchangeable; a trailing
    ``*`` on a word matches any word-character suffix.
    """
    words = phrase.strip().lower().split()
    if not words:
        raise TaxonomyError("empty phrase")
    parts = []
    for w in words:
        star = w.endswith("*")
        core = w.rstrip("*")
        if not core:
            raise TaxonomyError(f"bad phrase {phrase!r}")
        esc = re.escape(core).replace(r"\-", "[-\\s]?").replace("'", "['’]?")
        parts.append(esc + (r"\w*" if star else ""))
    body = r"\s+".join(parts)
    return re.compile(r"(?<![\w'])" + body + r"(?![\w'])", re.IGNORECASE)


def _req_str(obj: dict, key: str, ctx: str, default: str | None = None) -> str:
    val = obj.get(key, default)
    if not isinstance(val, str) or not val.strip():
        raise TaxonomyError(f"{ctx}: '{key}' must be a non-empty string")
    return val


def parse_taxonomy(data: dict) -> Taxonomy:
    """Validate a taxonomy dict and compile its rules."""
    if not isinstance(data, dict) or not isinstance(data.get("causes"), list):
        raise TaxonomyError("taxonomy must be an object with a 'causes' list")
    causes: list[Cause] = []
    seen: set[str] = set()
    for i, c in enumerate(data["causes"]):
        if not isinstance(c, dict):
            raise TaxonomyError(f"cause #{i} must be an object")
        cid = _req_str(c, "id", f"cause #{i}")
        if not re.fullmatch(r"[a-z0-9_]{1,40}", cid):
            raise TaxonomyError(f"cause id {cid!r} must match [a-z0-9_]{{1,40}}")
        if cid in seen:
            raise TaxonomyError(f"duplicate cause id {cid!r}")
        seen.add(cid)
        prev = c.get("preventable", "unknown")
        if prev not in PREVENTABILITY:
            raise TaxonomyError(f"cause {cid!r}: preventable must be one of {PREVENTABILITY}")
        rules: list[Rule] = []
        for r in c.get("rules", []) or []:
            if not isinstance(r, dict) or not isinstance(r.get("phrase"), str):
                raise TaxonomyError(f"cause {cid!r}: each rule needs a 'phrase' string")
            phrase = r["phrase"]
            if len(phrase) > MAX_PHRASE_CHARS:
                raise TaxonomyError(f"cause {cid!r}: phrase too long: {phrase[:30]}...")
            weight = r.get("weight", 1)
            if not isinstance(weight, (int, float)) or isinstance(weight, bool) or not 0 < weight <= 10:
                raise TaxonomyError(f"cause {cid!r}: weight for {phrase!r} must be a number in (0, 10]")
            rules.append(Rule(phrase=phrase, weight=float(weight), pattern=compile_phrase(phrase)))
        actions = c.get("actions", [])
        if not isinstance(actions, list) or not all(isinstance(a, str) for a in actions):
            raise TaxonomyError(f"cause {cid!r}: actions must be a list of strings")
        label = _req_str(c, "label", f"cause {cid!r}")
        causes.append(
            Cause(
                id=cid,
                label=label,
                certificate_cause=str(c.get("certificate_cause") or label),
                epitaph=str(c.get("epitaph") or ""),
                preventable=prev,
                actions=list(actions),
                rules=rules,
            )
        )
    unknown = data.get("unknown_cause", "unknown")
    if unknown not in seen:
        raise TaxonomyError(f"unknown_cause {unknown!r} is not a defined cause id")
    comp = data.get("competitor_cause", "competitor")
    if comp is not None and comp not in seen:
        comp = None
    fw = data.get("field_weights", {}) or {}
    field_weights = {"exit_survey": 1.0, "csm_notes": 0.8, "tickets": 0.6}
    for k, v in fw.items():
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 10:
            raise TaxonomyError(f"field weight {k!r} must be a number in [0, 10]")
        field_weights[k] = float(v)
    window = data.get("negation_window", 4)
    if not isinstance(window, int) or not 0 <= window <= 10:
        raise TaxonomyError("negation_window must be an integer 0-10")

    def str_list(key: str) -> list[str]:
        val = data.get(key, []) or []
        if not isinstance(val, list) or not all(isinstance(x, str) and x.strip() for x in val):
            raise TaxonomyError(f"'{key}' must be a list of non-empty strings")
        return [x.strip() for x in val]

    return Taxonomy(
        name=str(data.get("name", "custom taxonomy")),
        causes=causes,
        field_weights=field_weights,
        negators=[n.lower() for n in str_list("negators")],
        post_negators=[n.lower() for n in str_list("post_negators")],
        negation_window=window,
        competitors=str_list("competitors"),
        unknown_cause=unknown,
        competitor_cause=comp,
        raw=data,
    )


def default_taxonomy_text() -> str:
    return resources.files("churn_autopsy").joinpath("data/default_taxonomy.json").read_text(encoding="utf-8")


def load_default() -> Taxonomy:
    return parse_taxonomy(json.loads(default_taxonomy_text()))


def load_taxonomy(path: str | Path | None = None, extra_competitors: list[str] | None = None) -> Taxonomy:
    """Load the default taxonomy or a JSON file, optionally adding known competitor names."""
    if path is None:
        data = json.loads(default_taxonomy_text())
    else:
        p = Path(path)
        if p.stat().st_size > MAX_TAXONOMY_BYTES:
            raise TaxonomyError("taxonomy file exceeds 1 MB")
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise TaxonomyError(f"taxonomy is not valid JSON: {exc}") from exc
    if extra_competitors:
        existing = list(data.get("competitors", []) or [])
        data["competitors"] = existing + [c for c in extra_competitors if c not in existing]
    return parse_taxonomy(data)
