"""Shared test helpers."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from churn_autopsy.ingest import Account  # noqa: E402
from churn_autopsy.taxonomy import load_default  # noqa: E402

TAX = load_default()
EXAMPLE_CSV = ROOT / "examples" / "plotline-churn.csv"
if not EXAMPLE_CSV.exists():  # e.g. running from an sdist: fall back to the packaged copy
    EXAMPLE_CSV = ROOT / "src" / "churn_autopsy" / "data" / "example_churn.csv"


def acct(survey: str = "", tickets: str = "", notes: str = "", **kw) -> Account:
    return Account(
        row=kw.pop("row", 2),
        account_id=kw.pop("account_id", "A1"),
        texts={"exit_survey": survey, "tickets": tickets, "csm_notes": notes},
        **kw,
    )
