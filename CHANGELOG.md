# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-05

### Added
- `churn-autopsy analyze`, `demo` and `taxonomy` commands (Python 3.10+, standard library only).
- Flexible CSV ingestion: auto-detected columns, `--col FIELD=HEADER`, JSON config, multi-column concatenation, ARR to MRR, tenure from signup/cancel dates.
- Deterministic classifier: weighted phrase rules, longest-match overlap resolution, pre- and post-negation, usage signals (never activated, idle before cancel, zero usage), competitor name capture, primary + contributing causes, confidence, verbatim evidence snippets, stated-vs-inferred flag.
- Default 11-cause taxonomy with certificate wording, epitaphs, preventability and recommended actions; custom taxonomies via JSON.
- Coroner's report: causes by count and lost MRR, by plan and tenure band, preventable vs. not, competitors, top quotes and actions per cause.
- Outputs: self-contained HTML (strict CSP), Markdown, JSON, per-account CSV, SVG death certificates, SVG summary card, shields.io badge.
- Privacy: anonymized hashed labels by default, `--redact` / `--redact-names`.
- Optional BYOK LLM layer (Anthropic, OpenAI-compatible, Ollama) for unknown accounts and a narrative, with `--llm-dry-run`; results kept separate from deterministic output.
- CI gates: `--max-unknown`, `--max-preventable`.
- Agent Skill (`skill/churn-autopsy/SKILL.md`), offline drag-and-drop viewer (`web/index.html`), composite GitHub Action.
- Example dataset (40 churned accounts of a fictional SaaS) with committed outputs.

[Unreleased]: https://github.com/yashkkapilesh/churn-autopsy/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yashkkapilesh/churn-autopsy/releases/tag/v0.1.0
