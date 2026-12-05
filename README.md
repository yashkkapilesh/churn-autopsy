# churn-autopsy

Turns a CSV of churned customers into a cause-of-death certificate for each one and a coroner's report for the team. For PMs and CS leads with hundreds of cancellation reasons sitting unread in exit surveys, tickets and CSM notes.

![Share card: 88% of lost MRR was preventable or possibly preventable, with the top causes by lost MRR](examples/output/summary-card.svg)

[![CI](https://github.com/yashkkapilesh/churn-autopsy/actions/workflows/ci.yml/badge.svg)](https://github.com/yashkkapilesh/churn-autopsy/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Zero dependencies](https://img.shields.io/badge/runtime%20deps-0-success)

Feed it a CSV of churned accounts. It classifies each one into a cause taxonomy (pricing, missing feature, bugs, never activated, competitor, budget, champion left, support, project ended, low usage), attaches the **verbatim evidence** that triggered the call, and rolls everything up into a **coroner's report**: causes by count and lost MRR, by plan and tenure, preventable vs. not, top quotes and next actions per cause. Plus an anonymized, darkly funny (but kind) **death certificate** for every account.

![The HTML coroner's report: the finding, key figures, the leading-cause stamp and the register of deaths by lost MRR](docs/report.png)

| One certificate per account |
|---|
| ![Certificate of churn for Account #A212: eloped with a competitor](examples/output/certificates/account-a212.svg) |

## What's New

**v0.1.0 (2026-12-05)**: first release. Deterministic classifier with negation handling and usage signals, coroner's report in HTML / Markdown / JSON / CSV, SVG death certificates and summary card, `--redact`, custom taxonomies, an optional bring-your-own-key LLM layer, an Agent Skill, and a drag-and-drop web viewer.

## Quickstart

```bash
# install (Python 3.10+, no dependencies)
pipx install churn-autopsy          # or: pip install churn-autopsy

# keyless demo on the bundled example (40 churned accounts of a fictional SaaS)
churn-autopsy demo

# your data: writes report.html, report.md, report.json, accounts.csv, summary-card.svg, certificates/*.svg
churn-autopsy analyze churned.csv -o autopsy/
```

From source:

```bash
git clone https://github.com/yashkkapilesh/churn-autopsy
cd churn-autopsy
python -m pip install -e .
churn-autopsy demo -o demo-output/
# or without installing anything:
PYTHONPATH=src python -m churn_autopsy demo
```

Then open `autopsy/report.html` in a browser. To filter and search the certificates, open [`web/index.html`](web/index.html) (a single offline file): it starts with the bundled example loaded, and you can open or drop your own `autopsy/report.json` on it.

## Sample output

Real output of `churn-autopsy demo`:

```text
churn-autopsy 0.1.0  ·  coroner's report  ·  5 December 2026
Source: bundled example: Plotline (fictional SaaS), 40 churned accounts

88% of lost MRR was preventable or possibly preventable
40 accounts lost, $28,610 MRR a month ($343,320 a year), 1 undetermined.

Cause of death                  Accts   Lost MRR  Share  Verdict
------------------------------  -----  ---------  -----  --------------------
Switched to competitor              6     $6,898    24%  Possibly preventable
Champion left / reorg               3     $5,549    19%  Possibly preventable
Bugs / reliability                  3     $3,950    14%  Preventable
Missing feature                     5     $2,768    10%  Preventable
Project ended / seasonal            4     $2,389     8%  Not preventable
Support quality                     2     $2,149     8%  Preventable
Pricing / too expensive             2     $2,130     7%  Possibly preventable
Low usage / no longer needed        4     $1,367     5%  Possibly preventable
+ 3 more causes in the full report

Top quote, Switched to competitor
  “We switched to PlanHive because it includes portfolio dashboards out of the
  box.”
  Account #9014, exit survey
```

Colour is used only on a terminal (the headline number, in green) and is off when `NO_COLOR` is set or output is piped.

And an excerpt of the generated [`report.md`](examples/output/report.md):

```markdown
### Switched to competitor (6 accounts, $6,898/mo, Possibly)

> “We switched to PlanHive because it includes portfolio dashboards out of the box.” — Account #A212, exit survey

> “We moved to PlanHive.” — Account #1E56, exit survey

- [ ] Rank competitors by lost MRR and build a one-page battlecard for the top one.
- [ ] Ask win/loss questions in the cancel flow: what did they get there that they lacked here?
```

Everything in [`examples/output/`](examples/output/) was produced by:

```bash
churn-autopsy analyze examples/plotline-churn.csv --config examples/plotline-config.json -o examples/output --date 2026-12-05
```

## Why not ChatGPT, Dovetail, or a churn dashboard?

Pasting exit surveys into a chatbot gives you a different answer every time, no audit trail, and a privacy problem. Research repositories like Dovetail are built for interviews, not for joining a cancel reason with MRR, tenure and last login. Churn dashboards tell you *how much* you lost, not *why*. churn-autopsy is deterministic (same CSV, same report), shows the exact sentence behind every call, weights causes by lost revenue, runs entirely on your laptop, and is free. An LLM is optional and only ever adds a labelled second opinion.

## How the classification works

Every account gets a score per cause. The highest score is the **primary cause**; others scoring at least 35% of it (and at least 1.5) are **contributing causes**.

| Step | Rule |
|---|---|
| Phrase rules | Each cause has weighted phrases (`"too expensive": 3`, `"price": 1`, `"switched to": 3`, ...). Case-insensitive, word-bounded, `*` suffix wildcard. Longest overlapping phrase wins, so "too expensive" is not also counted as "expensive". |
| Field weights | Exit survey x1.0, CSM notes x0.8, tickets x0.6. What the customer said counts most. |
| Negation | A match is ignored (and reported as negated) if `not`, `never`, `wasn't`, `no`, ... appears up to 4 words before it in the same clause, or a post-negator like "was not the issue" / "was fine" follows it. "No, it was too expensive" still counts: the comma ends the clause. |
| Usage signals | Last login within 14 days of signup: **never activated** (+3). No login for 60+ days before cancel: **low usage** (+2.5; 30+ days: +1.5). Zero recorded usage: +2. |
| Competitors | Known names from `--competitors` / config, or captured from "switched to X", "moving to X", "went with X", "left for X". |
| Tie-break | The cause the customer stated in the exit survey, then taxonomy order. |
| Confidence | `(1 - e^(-score/4)) * (0.55 + 0.45 * margin)`, where margin = (top - runner-up) / top. Labelled high (>= 70%), medium (>= 40%), low. |
| Stated vs. inferred | If the stated reason differs from the inferred primary cause, the account is flagged ("too expensive" + 90 days idle is usually a value gap). |
| Preventability | Each cause carries a verdict: preventable (missing feature, bugs, onboarding, support), possibly (pricing, competitor, champion left, low usage), not preventable (budget/closed, project ended). |

Default taxonomy (fully customizable, see [Configuration](#configuration)):

| Cause | Certificate wording | Preventable |
|---|---|---|
| Pricing / too expensive | Acute sticker shock | Possibly |
| Missing feature | Chronic roadmap deficiency | Preventable |
| Bugs / reliability | Repeated blunt-force outages | Preventable |
| Poor onboarding / never activated | Failure to thrive | Preventable |
| Switched to competitor | Eloped with a competitor | Possibly |
| Budget cuts / business closed | Death by spreadsheet of austerity | Not preventable |
| Champion left / reorg | Loss of a vital champion | Possibly |
| Support quality | Prolonged exposure to hold music | Preventable |
| Project ended / seasonal | Natural causes (mission accomplished) | Not preventable |
| Low usage / no longer needed | Slow fade from disuse | Possibly |
| Unknown | Undetermined (pending further enquiries) | Unknown |

The humour is always aimed at the product or the situation, never at the customer.

## Input

A CSV (comma, semicolon, tab or pipe; UTF-8 or Windows-1252). Columns are auto-detected from common names; map anything else with `--col FIELD=HEADER` or a config file. All fields are optional except at least one text field (or `last_login`).

| Field | Auto-detected headers (examples) |
|---|---|
| `account_id` | id, account_id, customer_id |
| `account_name` | name, company, customer_name |
| `plan` | plan, tier, subscription |
| `mrr` / `arr` | mrr, monthly_revenue / arr, acv (ARR is divided by 12) |
| `tenure_months` or `signup_date` + `cancel_date` | tenure, months_active / signup_date, created_at / cancel_date, churn_date |
| `exit_survey` | reason, exit_reason, cancellation_reason, churn_reason, feedback |
| `tickets` | tickets, support_tickets, recent_tickets |
| `csm_notes` | notes, csm_notes, crm_notes |
| `last_login` / `usage` | last_login, last_seen / usage, logins_30d, active_users |

Repeat `--col tickets=T1 --col tickets=T2` to concatenate several columns into one field.

## Outputs

| File | What |
|---|---|
| `report.html` | Self-contained coroner's report (no JS, strict CSP, all text escaped, embedded fonts, light and dark) with every certificate inline |
| `report.md` | Markdown version with checkbox action items and a shields.io badge |
| `report.json` | Everything, machine-readable (`schema: churn-autopsy/report@1`); the web viewer reads this |
| `accounts.csv` | One row per account: primary/contributing cause, confidence, competitor, quote (formula-injection safe) |
| `certificates/*.svg` | One death certificate per account, named by hashed label |
| `summary-card.svg` | 1200x630 card for a README, Slack, a deck or a social post |

README badge snippet (printed into `report.md`):

```markdown
![churn autopsy](https://img.shields.io/badge/churn%20autopsy-88%25%20preventable%20MRR-b22222)
```

## CLI reference

```text
churn-autopsy analyze FILE.csv [-o DIR] [--format text|json|md|html|csv]
                     [--col FIELD=HEADER ...] [--config FILE] [--taxonomy FILE]
                     [--competitors "A,B"] [--redact] [--redact-names "Jane Doe,Raj"]
                     [--show-names] [--salt S] [--no-certificates] [--date YYYY-MM-DD]
                     [--max-unknown PCT] [--max-preventable PCT]
                     [--llm] [--llm-provider anthropic|openai|ollama] [--llm-model M]
                     [--llm-dry-run] [--no-narrative]
churn-autopsy demo [same options]
churn-autopsy taxonomy            # print the default taxonomy JSON
```

Exit codes: `0` ok, `1` a `--max-*` gate failed, `2` bad input or usage. `--max-unknown 20` is a handy data-quality gate for a monthly job ("fail if more than 20% of churn has no usable reason").

## Optional LLM (bring your own key)

Off by default. With `--llm`, churn-autopsy can (1) suggest a cause for accounts the rules left as **unknown** and (2) write a short narrative summary. Results are stored separately (`llm_suggestion` per account, `llm.narrative` in the report), labelled "LLM" everywhere, and **never overwrite the deterministic result**. Suggested causes must be a valid taxonomy id, and suggested evidence is dropped unless it is a verbatim substring of what was sent.

| Provider | Environment |
|---|---|
| Anthropic (default) | `ANTHROPIC_API_KEY` (model override: `CHURN_AUTOPSY_MODEL` or `--llm-model`) |
| OpenAI-compatible | `OPENAI_API_KEY`, optional `OPENAI_BASE_URL`, model via `CHURN_AUTOPSY_MODEL` / `--llm-model` |
| Ollama (local) | `OLLAMA_HOST` (default `http://localhost:11434`), model via `CHURN_AUTOPSY_MODEL` / `--llm-model` |

```bash
churn-autopsy analyze churned.csv --llm-dry-run   # print exactly what would be sent; sends nothing
ANTHROPIC_API_KEY=... churn-autopsy analyze churned.csv --llm -o autopsy/
```

See [`examples/llm-dry-run.json`](examples/llm-dry-run.json) for the exact payloads produced for the example.

## Privacy

- Runs locally. No telemetry, no network calls, ever, unless you pass `--llm`.
- **Anonymized by default**: accounts appear as `Account #A7F3` (salted SHA-256 of the ID; set your own `--salt`), and the account's own company name is masked inside quotes. `--show-names` turns this off for internal use.
- `--redact` scrubs emails, phone numbers, URLs, names that follow a role ("our champion Priya", "CTO Dana Whitfield", "spoke with Alex") and any names you list with `--redact-names`.
- With `--llm`, only accounts classified as unknown are sent (label, plan, tenure band, and their text fields **always redacted first**, even without `--redact`), plus the aggregate numbers and already-selected quotes for the narrative. HTTPS only (plain HTTP is allowed only to localhost for Ollama), 60s timeout, keys read from environment variables and never written anywhere.

## Install as an Agent Skill

The skill tells your agent to run the deterministic CLI first, then write commentary on top of the numbers.

- **Claude Code**: `cp -r skill/churn-autopsy ~/.claude/skills/`, then ask "why are our customers churning? here's the export".
- **Codex / Cursor / Gemini CLI**: point the agent at [`skill/churn-autopsy/SKILL.md`](skill/churn-autopsy/SKILL.md) (for example, reference it from `AGENTS.md`, `.cursor/rules`, or `GEMINI.md`).

## GitHub Action

Run an autopsy on a churn export committed to a repo (for example, a monthly job) and write the report to the job summary:

```yaml
- uses: yashkkapilesh/churn-autopsy@v0.1.0
  with:
    csv: data/churned-2026-11.csv
    out: autopsy
    args: --redact --max-unknown 25
```

Full workflow: [`examples/workflow-monthly-autopsy.yml`](examples/workflow-monthly-autopsy.yml).

## Configuration

`--config my.json`:

```json
{
  "columns": { "exit_survey": "Why did you cancel?", "tickets": ["Ticket 1", "Ticket 2"], "mrr": "MRR (USD)" },
  "competitors": ["PlanHive", "Gantry"],
  "taxonomy": "my-taxonomy.json",
  "redact": true,
  "redact_names": ["Dana Whitfield"],
  "salt": "rotate-me-per-quarter"
}
```

Custom taxonomy: `churn-autopsy taxonomy > my-taxonomy.json`, then edit. Add a cause (for example `payment_failed` for involuntary churn), change phrases and weights, rewrite the certificate wording, epitaphs and recommended actions, or change field weights and negators. Phrases are plain text (no regex), so a taxonomy file can never become a ReDoS vector.

## Roadmap

- PNG export of certificates when a local converter is available
- Trend mode: compare two exports (this quarter vs. last) and show which causes grew
- Lead-time analysis: how long before cancel did the warning sign appear
- Built-in connectors for common exports (Stripe cancellations, Zendesk, HubSpot)
- Localized taxonomies (DE, FR, ES)

## Contributing

PRs welcome, especially new phrases and causes. See [CONTRIBUTING.md](CONTRIBUTING.md) for dev setup, tests, and how to add a rule. Please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Security issues: see [SECURITY.md](SECURITY.md).

The web viewer is built from `scripts/viewer_template.html` with `PYTHONPATH=src python scripts/build_web.py` (a test fails if `web/index.html` is stale). A terminal recording script for [vhs](https://github.com/charmbracelet/vhs) lives in [`docs/demo.tape`](docs/demo.tape).

## Part of the PM tools family

Small, local-first, free tools for product people:

- [momtest-lint](https://github.com/yashkkapilesh/momtest-lint): grades the interviewer, not the interview: a deterministic Interviewer Score for customer-interview transcripts
- [contradiction-miner](https://github.com/yashkkapilesh/contradiction-miner): research synthesis that surfaces disagreement (tensions backed by verified quotes) instead of averaging it away
- [pulse](https://github.com/yashkkapilesh/pulse): what the internet said about your product in the last 30 days, as a weekly digest
- [churn-autopsy](https://github.com/yashkkapilesh/churn-autopsy): **this repo**
- [interview-copilot](https://github.com/yashkkapilesh/interview-copilot): a quiet Chrome side-panel co-pilot for live interviews, with a coverage heatmap
- [prdroast](https://github.com/yashkkapilesh/prdroast): roast my PRD: a deterministic 12-dimension critic with a shareable score card
- [reqlint](https://github.com/yashkkapilesh/reqlint): ESLint for requirements: 25 EARS/INCOSE rules, SARIF, GitHub Action and VS Code extension
- [spec-bridge](https://github.com/yashkkapilesh/spec-bridge): compiles a PRD into GitHub Spec Kit / OpenSpec specs with EARS criteria and a gap report
- [receipts](https://github.com/yashkkapilesh/receipts): an evidence-graded PRD: every claim tagged Evidence / Assumption / Opinion and linked to its source
- [edge-oracle](https://github.com/yashkkapilesh/edge-oracle): the unhappy-path generator: turns a user story into a ranked edge-case matrix and Gherkin
- [rice-calibrate](https://github.com/yashkkapilesh/rice-calibrate): a forecasting score for PMs
- [hippo-detector](https://github.com/yashkkapilesh/hippo-detector): roadmap provenance for PMs and product ops: tags every roadmap item by where it came from (customer evidence, product data, exec request, competitor parity, tech debt, unknown) with a confidence and the reason, then prints your Roadmap DNA: '38% HiPPO'
- [roadmap-timemachine](https://github.com/yashkkapilesh/roadmap-timemachine): churn analytics for roadmaps
- [statusd](https://github.com/yashkkapilesh/statusd): cross-tool status diffs for PMs and TPMs
- [trace-graph](https://github.com/yashkkapilesh/trace-graph): why does this feature exist?
- [premortem](https://github.com/yashkkapilesh/premortem): a red-team panel for product bets
- [spec-drift](https://github.com/yashkkapilesh/spec-drift): did we build what we specified?
- [decision-ledger](https://github.com/yashkkapilesh/decision-ledger): product decisions vanish into Slack
- [meeting-receipt](https://github.com/yashkkapilesh/meeting-receipt): the cost and outcome of every meeting
- [launch-gate](https://github.com/yashkkapilesh/launch-gate): launch readiness in CI
- [alignment-radar](https://github.com/yashkkapilesh/alignment-radar): do we actually agree?
- [exec-lens](https://github.com/yashkkapilesh/exec-lens): read any PRD or spec through three lenses: a 3-line exec brief, a sales FAQ and a legal/risk view, each line linked to its source paragraph
- [ab-sanity](https://github.com/yashkkapilesh/ab-sanity): would your A/B test survive a stats reviewer?
- [metric-tree](https://github.com/yashkkapilesh/metric-tree): north-star decomposition for PMs
- [post-launch-review](https://github.com/yashkkapilesh/post-launch-review): the post-launch review nobody runs, in one command
- [track-audit](https://github.com/yashkkapilesh/track-audit): tracking plan vs code
- [uat-runner](https://github.com/yashkkapilesh/uat-runner): from acceptance criteria to a recorded UAT run
- [screen2process](https://github.com/yashkkapilesh/screen2process): as-is processes from screen recordings and click logs
- [rules-archaeologist](https://github.com/yashkkapilesh/rules-archaeologist): business rules dug out of legacy code
- [change-impact](https://github.com/yashkkapilesh/change-impact): diff two versions of a BRD or PRD and see which Jira/Linear stories, tests and API endpoints the change reaches
- [pm-wrapped](https://github.com/yashkkapilesh/pm-wrapped): your year in product as eight bold story cards
- [pm-bench](https://github.com/yashkkapilesh/pm-bench): an open benchmark of LLMs on real PM work: 100 tasks across PRD critique, prioritisation, synthesis faithfulness, metric reasoning and requirement quality
- [product-sense-daily](https://github.com/yashkkapilesh/product-sense-daily): a daily product-sense puzzle for PMs
- [pm-interview-gym](https://github.com/yashkkapilesh/pm-interview-gym): mock PM interviews scored like a boxing judge
- [product-md](https://github.com/yashkkapilesh/product-md): product.md: an open standard for a /product/ folder (product, personas, metrics, strategy, decisions) that every agent and PM tool can read

If churn-autopsy saved you an afternoon of reading exit surveys, a star helps other PMs find it. Thank you!

## License

[MIT](LICENSE) © 2026 yashkkapilesh

Reports, cards and certificates embed two fonts under the SIL Open Font License 1.1: [Schibsted Grotesk](src/churn_autopsy/assets/fonts/OFL-SchibstedGrotesk.txt) and [JetBrains Mono](src/churn_autopsy/assets/fonts/OFL-JetBrainsMono.txt). Their licences ship next to the font files in `src/churn_autopsy/assets/fonts/`.
