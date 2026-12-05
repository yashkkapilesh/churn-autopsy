# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| < 0.1 | No |

## Reporting a vulnerability

Please report vulnerabilities privately via GitHub: **Security > Report a vulnerability** on this repository (private vulnerability reporting). Do not open a public issue.

You can expect an acknowledgement within 3 business days and a status update within 10 business days. Confirmed issues are fixed in a patch release and credited in the changelog unless you prefer otherwise.

## Scope

In scope: the `churn-autopsy` CLI and library, generated reports (HTML/SVG/CSV/JSON), the Agent Skill, the GitHub Action and `web/index.html`.

Examples: script injection in generated HTML/SVG, CSV formula injection, PII leaking despite anonymization/redaction, data sent to a network without `--llm`, API keys being written to disk or logs, crashes or runaway resource use on crafted input.

Out of scope: vulnerabilities in third-party LLM providers, and the accuracy of the classifier (please file a normal issue).

## Threat model (local-first)

- Input CSVs, config and taxonomy files are treated as **untrusted**: size caps (50 MB CSV, 1 MB config/taxonomy, 100k rows, 20k chars per cell), no `eval`/`exec`/pickle/shell, taxonomy phrases are compiled from plain text (no user regex, no ReDoS).
- All user-derived text is escaped in HTML and SVG; generated HTML carries a strict Content-Security-Policy (`default-src 'none'`) and contains no JavaScript. The web viewer only uses `textContent` for data and has no network access under its CSP.
- CSV output neutralises leading `= + - @` to prevent spreadsheet formula injection.
- No network access unless `--llm` is passed. Then: HTTPS only (HTTP only to localhost), 60 s timeouts, keys only from environment variables, text redacted before sending, `--llm-dry-run` to inspect payloads.
- Anonymization uses a salted SHA-256 prefix. Labels are pseudonymous, not anonymous against someone who has your account list and salt; rotate `--salt` when sharing externally.
- Redaction is heuristic. Review shared outputs before publishing them outside your company.
