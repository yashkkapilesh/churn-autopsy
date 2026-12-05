---
name: churn-autopsy
description: Classifies churned or cancelled customers from exit surveys, support tickets, CSM notes and usage data into a cause-of-death taxonomy with verbatim evidence, then writes a coroner's report (causes by lost MRR, preventable vs. not, top quotes, next actions) and anonymized death-certificate cards. Use when asked "why are customers churning", to analyze cancellation reasons or exit surveys, to build a churn or lost-revenue report, or to run a churn autopsy / post-mortem on lost accounts.
---

# Churn Autopsy

Turn a CSV of churned accounts into a deterministic, evidence-backed coroner's report. The CLI does the counting and classification; you add judgment and commentary on top. Never invent numbers the CLI did not produce.

## 1. Run the deterministic CLI first

Check it is installed: `churn-autopsy --version`. If not: `pipx install churn-autopsy` (or `pip install churn-autopsy`; from a clone: `PYTHONPATH=src python -m churn_autopsy`). It needs only Python 3.10+.

```bash
churn-autopsy analyze <file.csv> -o autopsy/ --redact --format md
```

- Columns are auto-detected (id, company, plan, mrr/arr, signup/cancel dates, last_login, reason/exit survey, tickets, notes). If the CLI reports no text columns, map them: `--col exit_survey="Why did you cancel?" --col tickets="Ticket 1" --col tickets="Ticket 2"`.
- Pass known competitor names with `--competitors "A,B"`.
- Keep the default anonymization (`Account #A7F3`) for anything that will be shared. Only use `--show-names` if the user explicitly wants an internal list.
- No data yet? Run `churn-autopsy demo` to show what the output looks like.
- Do NOT pass `--llm` unless the user asks for it and understands that redacted text for unknown accounts will be sent to their provider. Use `--llm-dry-run` to show them exactly what would be sent.

Outputs in `autopsy/`: `report.html` (open in a browser), `report.md`, `report.json`, `accounts.csv`, `summary-card.svg`, `certificates/*.svg`.

## 2. Read the results

Read `autopsy/report.md` (or `report.json` for detail). Key fields: `summary.totals` (accounts, MRR, preventable share, unknown share), `summary.by_cause` (count, mrr, quotes, actions), `by_plan`, `by_tenure`, `competitors`, and per-account `primary_cause`, `contributing`, `confidence`, `evidence`, `notes` (stated vs. inferred).

## 3. Write the commentary

Write a short memo for PMs / CS leads, clearly separated from the CLI numbers:

1. **Headline**: the cause that killed the most MRR, and the preventable share, citing the CLI figures exactly.
2. **What the evidence says**: 2-3 verbatim quotes per top cause (from the report, already anonymized/redacted).
3. **Stated vs. inferred**: call out accounts where the stated reason disagrees with the evidence (for example "too expensive" plus long inactivity usually means a value gap).
4. **Segments**: anything notable by plan or tenure band (e.g. Starter accounts dying of never-activated within 3 months).
5. **Data gaps**: the unknown share, and low-confidence calls worth a human look.
6. **Three interventions** with a suggested owner (Product, CS, Support, Pricing), drawn from the report's recommended actions.

Tone: factual and kind. The certificates are darkly funny about the product or situation; never mock customers or individuals.

## 4. If the CLI cannot be installed

Fall back to doing it by hand, following the same rules so results stay comparable:
- Use the taxonomy: pricing, missing feature, bugs/reliability, poor onboarding/never activated, switched to competitor (name it), budget cuts/business closed, champion left/reorg, support quality, project ended/seasonal, low usage/no longer needed, unknown.
- Weight the exit survey above CSM notes above tickets; ignore negated mentions ("price wasn't the issue"); treat last login within 14 days of signup as never activated.
- For each account record primary cause, contributing causes, a verbatim quote, and preventability (preventable: feature/bugs/onboarding/support; possibly: pricing/competitor/champion/low usage; not: budget/project ended).
- Aggregate by count and lost MRR, and say clearly that the result was produced manually, not by the deterministic tool.
