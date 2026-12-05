# Contributing to churn-autopsy

Thanks for helping! The most valuable contributions are **better phrases and causes**: every churn reason the rules miss is a bug.

## Dev setup

```bash
git clone https://github.com/yashkkapilesh/churn-autopsy
cd churn-autopsy
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
```

The runtime has zero dependencies; `pytest` and `ruff` are dev-only.

## Run the checks

```bash
python -m pytest            # or: python -m unittest discover -s tests
ruff check . && ruff format --check .
churn-autopsy demo          # smoke test
```

If your change affects output, regenerate the committed examples:

```bash
churn-autopsy analyze examples/plotline-churn.csv --config examples/plotline-config.json -o examples/output --date 2026-12-05
churn-autopsy analyze examples/plotline-churn.csv --config examples/plotline-config.json --llm-dry-run > examples/llm-dry-run.json
PYTHONPATH=src python scripts/build_web.py   # rebuild web/index.html (it embeds the example report)
```

Visual changes: the shared colours, fonts and guilloche pattern live in `src/churn_autopsy/theme.py`; SVG text is measured and fitted by `src/churn_autopsy/textfit.py` so nothing overflows. The HTML report's CSS (`base_css()` in `render_html.py`) is also injected into the web viewer, so edit the viewer in `scripts/viewer_template.html` and rebuild. Check the report at 400px, 720px and 1280px wide, in light and dark mode.

## How to add or tune a rule

Rules live in [`src/churn_autopsy/data/default_taxonomy.json`](src/churn_autopsy/data/default_taxonomy.json). Each cause has:

```json
{
  "id": "pricing",
  "label": "Pricing / too expensive",
  "certificate_cause": "Acute sticker shock",
  "epitaph": "Loved the product. Did not love the invoice.",
  "preventable": "possibly",
  "actions": ["..."],
  "rules": [{"phrase": "too expensive", "weight": 3}, {"phrase": "price", "weight": 1}]
}
```

Guidelines:

1. **Phrases are plain text**, case-insensitive and word-bounded. A trailing `*` matches any suffix (`crash*`). Hyphens and spaces are interchangeable. No regex, on purpose.
2. **Weights**: 3 = unambiguous ("too expensive", "switched to"), 2 = strong hint, 1 = weak/ambiguous ("price", "support").
3. **Absence phrases**: if "no X" means the cause (e.g. "no SSO"), add the full phrase "no sso"; otherwise "no" negates "sso".
4. **Add a test** in `tests/test_classify.py` with a realistic sentence that should (or should not) match.
5. **Tone**: certificate wording and epitaphs can be darkly funny about the product or situation. Never about the customer.

To add a whole new cause (e.g. `payment_failed` for involuntary churn), add a cause object with a unique `id` matching `[a-z0-9_]+`. Users can also do this without a PR via `--taxonomy`.

## Other contributions

- New column aliases: `FIELD_ALIASES` in `src/churn_autopsy/ingest.py`.
- New usage signals: `usage_signals()` in `src/churn_autopsy/classify.py`.
- New output format: add a renderer next to `render_text.py` that consumes the report dict (`schema: churn-autopsy/report@1`).
- New LLM provider: `resolve_provider`, `build_request` and `extract_text` in `src/churn_autopsy/llm.py` (stdlib `urllib` only, HTTPS only).

## Pull requests

Keep PRs focused, include tests, keep the runtime standard-library only, and describe the before/after on the example dataset if classification changes. By contributing you agree your work is licensed under the MIT License.
