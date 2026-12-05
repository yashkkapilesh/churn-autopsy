"""CSV ingestion with flexible column mapping.

Every input is treated as untrusted: file size and row counts are capped, and
values are only ever parsed (never evaluated).
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_ROWS = 100_000
MAX_CELL_CHARS = 20_000

# Canonical field -> accepted header aliases (compared after normalisation).
FIELD_ALIASES: dict[str, list[str]] = {
    "account_id": ["account_id", "id", "customer_id", "account", "accountid", "customer", "org_id", "company_id"],
    "account_name": ["account_name", "name", "company", "company_name", "customer_name", "organization", "org_name"],
    "plan": ["plan", "tier", "plan_name", "subscription", "package", "pricing_plan"],
    "mrr": ["mrr", "monthly_revenue", "mrr_usd", "monthly_recurring_revenue", "revenue"],
    "arr": ["arr", "annual_revenue", "arr_usd", "acv"],
    "tenure_months": ["tenure_months", "tenure", "months_active", "lifetime_months", "age_months"],
    "signup_date": ["signup_date", "signup", "created_at", "start_date", "signed_up", "subscription_start"],
    "cancel_date": [
        "cancel_date",
        "churn_date",
        "cancelled_at",
        "canceled_at",
        "cancellation_date",
        "end_date",
        "churned_at",
    ],
    "exit_survey": [
        "exit_survey",
        "reason",
        "exit_reason",
        "cancellation_reason",
        "cancel_reason",
        "churn_reason",
        "feedback",
        "survey_response",
    ],
    "tickets": ["tickets", "support_tickets", "recent_tickets", "ticket_text", "last_tickets"],
    "csm_notes": ["csm_notes", "notes", "crm_notes", "owner_notes", "am_notes", "account_notes"],
    "last_login": ["last_login", "last_seen", "last_active", "last_activity", "last_login_date"],
    "usage": ["usage", "logins_30d", "active_users", "usage_score", "weekly_active_users", "events_30d"],
}

TEXT_FIELDS = ("exit_survey", "tickets", "csm_notes")
FIELD_NAMES = tuple(FIELD_ALIASES)

_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d.%m.%Y", "%d %b %Y", "%b %d, %Y", "%d %B %Y", "%B %d, %Y")


class InputError(ValueError):
    """Raised for unreadable or invalid input files."""


@dataclass
class Account:
    """One churned account, normalised from a CSV row."""

    row: int
    account_id: str
    account_name: str = ""
    plan: str = ""
    mrr: float = 0.0
    tenure_months: float | None = None
    signup_date: date | None = None
    cancel_date: date | None = None
    last_login: date | None = None
    usage: float | None = None
    texts: dict[str, str] = field(default_factory=dict)


@dataclass
class Mapping:
    """Canonical field -> list of CSV header names (several are concatenated for text fields)."""

    columns: dict[str, list[str]]

    def describe(self) -> dict[str, list[str]]:
        return {k: v for k, v in self.columns.items() if v}


def _norm(header: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", header.strip().lower()).strip("_")


def auto_map(headers: list[str], overrides: dict[str, list[str]] | None = None) -> Mapping:
    """Map CSV headers to canonical fields using aliases, then apply explicit overrides."""
    overrides = overrides or {}
    normalised = {_norm(h): h for h in headers}
    columns: dict[str, list[str]] = {}
    used: set[str] = set()
    for fname in FIELD_NAMES:
        if fname in overrides:
            continue
        for alias in FIELD_ALIASES[fname]:
            header = normalised.get(alias)
            if header and header not in used:
                columns[fname] = [header]
                used.add(header)
                break
    for fname, wanted in overrides.items():
        if fname not in FIELD_ALIASES:
            raise InputError(f"unknown field in column mapping: {fname!r} (known: {', '.join(FIELD_NAMES)})")
        resolved = []
        for name in wanted:
            if name in headers:
                resolved.append(name)
            elif _norm(name) in normalised:
                resolved.append(normalised[_norm(name)])
            else:
                raise InputError(f"column {name!r} for field {fname!r} not found in CSV headers")
        columns[fname] = resolved
    return Mapping(columns=columns)


def parse_money(value: str) -> float:
    """Parse '$1,240.50', '1240', '€99' -> float. Returns 0.0 for blanks/garbage."""
    if not value:
        return 0.0
    cleaned = re.sub(r"[^0-9.\-]", "", value.replace(",", ""))
    try:
        return max(0.0, float(cleaned)) if cleaned not in ("", "-", ".") else 0.0
    except ValueError:
        return 0.0


def parse_number(value: str) -> float | None:
    if value is None or not str(value).strip():
        return None
    try:
        return float(str(value).strip().replace(",", ""))
    except ValueError:
        return None


def parse_date(value: str) -> date | None:
    """Parse common date formats (ISO first). Returns None if unparseable."""
    if not value or not value.strip():
        return None
    text = value.strip()
    # Accept ISO timestamps like 2026-03-04T10:00:00Z by taking the date part.
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T ]", text)
    if m:
        text = m.group(1)
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def months_between(start: date, end: date) -> float:
    return max(0.0, round((end - start).days / 30.4375, 1))


def load_config(path: str | Path) -> dict:
    """Load a JSON config file: {"columns": {field: header|[headers]}, "taxonomy": path, ...}."""
    p = Path(path)
    if p.stat().st_size > 1024 * 1024:
        raise InputError("config file is larger than 1 MB")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"config is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("config must be a JSON object")
    return data


def normalise_overrides(raw: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for key, val in raw.items():
        if isinstance(val, str):
            out[key] = [val]
        elif isinstance(val, list) and all(isinstance(v, str) for v in val):
            out[key] = list(val)
        else:
            raise InputError(f"column mapping for {key!r} must be a string or list of strings")
    return out


def read_csv_text(path: str | Path) -> str:
    p = Path(path)
    if not p.is_file():
        raise InputError(f"input file not found: {p}")
    if p.stat().st_size > MAX_FILE_BYTES:
        raise InputError(f"input file exceeds {MAX_FILE_BYTES // (1024 * 1024)} MB cap")
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise InputError("could not decode input file")  # pragma: no cover - latin-1 never fails


def parse_accounts(text: str, overrides: dict[str, list[str]] | None = None) -> tuple[list[Account], Mapping]:
    """Parse CSV text into accounts. Raises InputError if no text/ID columns can be found."""
    csv.field_size_limit(MAX_CELL_CHARS * 10)
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    headers = [h for h in (reader.fieldnames or []) if h is not None]
    if not headers:
        raise InputError("CSV has no header row")
    mapping = auto_map(headers, overrides)
    if not any(mapping.columns.get(f) for f in TEXT_FIELDS) and not mapping.columns.get("last_login"):
        raise InputError(
            "no text columns found (exit_survey/tickets/csm_notes). Map one with "
            "--col exit_survey='Your Column' or a --config file."
        )

    def get(rec: dict, fname: str, joiner: str = " ") -> str:
        cols = mapping.columns.get(fname) or []
        parts = [(rec.get(c) or "").strip()[:MAX_CELL_CHARS] for c in cols]
        return joiner.join(p for p in parts if p)

    accounts: list[Account] = []
    for i, rec in enumerate(reader, start=2):
        if len(accounts) >= MAX_ROWS:
            raise InputError(f"more than {MAX_ROWS} rows; split the file")
        if not any((v or "").strip() for v in rec.values() if isinstance(v, str)):
            continue
        acc_id = get(rec, "account_id") or f"row-{i}"
        mrr = parse_money(get(rec, "mrr"))
        if not mrr and mapping.columns.get("arr"):
            mrr = round(parse_money(get(rec, "arr")) / 12.0, 2)
        signup = parse_date(get(rec, "signup_date"))
        cancel = parse_date(get(rec, "cancel_date"))
        tenure = parse_number(get(rec, "tenure_months"))
        if tenure is None and signup and cancel:
            tenure = months_between(signup, cancel)
        texts = {f: get(rec, f, joiner=" | ") for f in TEXT_FIELDS}
        accounts.append(
            Account(
                row=i,
                account_id=acc_id,
                account_name=get(rec, "account_name"),
                plan=get(rec, "plan") or "(none)",
                mrr=mrr,
                tenure_months=tenure,
                signup_date=signup,
                cancel_date=cancel,
                last_login=parse_date(get(rec, "last_login")),
                usage=parse_number(get(rec, "usage")),
                texts=texts,
            )
        )
    return accounts, mapping


def load_accounts(path: str | Path, overrides: dict[str, list[str]] | None = None) -> tuple[list[Account], Mapping]:
    return parse_accounts(read_csv_text(path), overrides)
