"""Small formatting and escaping helpers shared by all renderers."""

from __future__ import annotations

import html
import re
import textwrap

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(text: object) -> str:
    """Drop control characters that would make XML/HTML ill-formed."""
    return _CTRL.sub("", "" if text is None else str(text))


def esc(text: object) -> str:
    """Escape for HTML/SVG text and attribute contexts."""
    return html.escape(clean(text), quote=True)


def money(value: float, decimals: int = 0) -> str:
    return f"${value:,.{decimals}f}"


def pct(value: float, decimals: int = 0) -> str:
    return f"{value * 100:.{decimals}f}%"


def wrap(text: str, width: int, max_lines: int) -> list[str]:
    """Wrap text to ``width`` chars; truncate with an ellipsis after ``max_lines``."""
    lines = textwrap.wrap(clean(text), width=width, break_long_words=True) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        lines[-1] = (last[: max(0, width - 1)].rstrip() + "\u2026") if len(last) >= width else last + "\u2026"
    return lines


def md_cell(text: object) -> str:
    """Make text safe inside a Markdown table cell."""
    return clean(text).replace("|", "\\|").replace("\n", " ").strip()


def prevent_label(key: str) -> str:
    return {
        "preventable": "Preventable",
        "possibly": "Possibly",
        "not_preventable": "Not preventable",
        "unknown": "Unknown",
    }.get(key, key)


def tenure_text(months: float | None) -> str:
    if months is None:
        return "unknown"
    if months < 1:
        return "< 1 month"
    return f"{months:g} month" + ("" if months == 1 else "s")


_MONTHS = [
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
]


def long_date(iso: str | None) -> str:
    """'2026-12-05' -> '5 December 2026' (returns the input unchanged if it is not an ISO date)."""
    try:
        y, m, d = (int(p) for p in str(iso).split("-"))
        return f"{d} {_MONTHS[m - 1]} {y}"
    except (ValueError, IndexError):
        return clean(iso)


def short_date(iso: str | None) -> str:
    """'2026-11-30' -> '30 Nov 2026'; empty for missing values."""
    if not iso:
        return ""
    full = long_date(iso)
    parts = full.split(" ")
    if len(parts) == 3 and parts[1] in _MONTHS:
        return f"{parts[0]} {parts[1][:3]} {parts[2]}"
    return full


def finding(totals: dict) -> tuple[str, str]:
    """The report's headline finding, split into (hero number, rest of the sentence)."""
    return pct(totals["preventable_share_mrr"]), "of lost MRR was preventable or possibly preventable"


def verdict_label(key: str) -> str:
    """Long-form verdict used on certificates and stamps."""
    return {
        "preventable": "Preventable",
        "possibly": "Possibly preventable",
        "not_preventable": "Not preventable",
        "unknown": "Undetermined",
    }.get(key, key)
