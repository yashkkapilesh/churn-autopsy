"""Anonymisation (hashed account labels) and redaction of PII in quotes."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# Phone-ish: optional +country, groups of digits separated by space/dot/dash/parens, >= 7 digits total.
PHONE_RE = re.compile(r"(?<!\w)(?:\+\d{1,3}[\s.\-]?)?(?:\(\d{2,4}\)[\s.\-]?)?\d{2,4}(?:[\s.\-]\d{2,4}){1,4}(?!\w)")
URL_RE = re.compile(r"https?://\S+")
# "our champion Priya", "CTO Dana Whitfield", "Mr. Smith", "spoke with Alex"
ROLE_NAME_RE = re.compile(
    r"\b((?i:champion|admin|cto|ceo|cfo|coo|vp|director|manager|contact|owner|lead|founder"
    r"|mr\.|ms\.|mrs\.|dr\.|spoke with|talked to|emailed|called|met with|according to))"
    r"(\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
)
_NOT_NAMES = {
    "The",
    "A",
    "An",
    "And",
    "Or",
    "But",
    "We",
    "They",
    "He",
    "She",
    "It",
    "Our",
    "Their",
    "This",
    "That",
    "Left",
    "Said",
    "Was",
    "Is",
    "Has",
    "Had",
    "Moved",
    "Quit",
    "Retired",
    "Who",
    "Here",
    "There",
}


def account_label(account_id: str, salt: str = "churn-autopsy", length: int = 4) -> str:
    """Return a stable, anonymised label like 'Account #A7F3' for an account ID."""
    digest = hashlib.sha256(f"{salt}:{account_id}".encode()).hexdigest().upper()
    return f"Account #{digest[:length]}"


def assign_labels(ids: Iterable[str], salt: str = "churn-autopsy") -> dict[str, str]:
    """Assign unique hashed labels, growing the hash length only where collisions occur."""
    ids = list(dict.fromkeys(ids))
    length = 4
    while length <= 16:
        labels = {i: account_label(i, salt, length) for i in ids}
        if len(set(labels.values())) == len(labels):
            return labels
        length += 2
    return {i: account_label(i, salt, 32) for i in ids}  # pragma: no cover


def _phone_digits_ok(match: re.Match[str]) -> bool:
    raw = match.group(0)
    if re.fullmatch(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}", raw):
        return False  # looks like a date
    digits = re.sub(r"\D", "", raw)
    return 7 <= len(digits) <= 15


def redact(text: str, names: Iterable[str] = ()) -> str:
    """Scrub emails, phone numbers, URLs, role-attached first names and an explicit names list."""
    if not text:
        return text
    out = EMAIL_RE.sub("[email]", text)
    out = URL_RE.sub("[url]", out)
    out = PHONE_RE.sub(lambda m: "[phone]" if _phone_digits_ok(m) else m.group(0), out)

    def _role(m: re.Match[str]) -> str:
        name = m.group(3)
        first = name.split()[0]
        if first in _NOT_NAMES:
            return m.group(0)
        return m.group(1) + m.group(2) + "[name]"

    out = ROLE_NAME_RE.sub(_role, out)
    for name in sorted({n.strip() for n in names if n and len(n.strip()) >= 2}, key=len, reverse=True):
        out = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", "[name]", out, flags=re.IGNORECASE)
    return out


def mask_account_name(text: str, account_name: str) -> str:
    """Replace the account's own company name inside a quote (anonymised mode)."""
    if not text or not account_name or len(account_name.strip()) < 2:
        return text
    return re.sub(r"(?<!\w)" + re.escape(account_name.strip()) + r"(?!\w)", "[account]", text, flags=re.IGNORECASE)
