"""Command-line interface for churn-autopsy."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from importlib import resources
from pathlib import Path

from churn_autopsy import __version__
from churn_autopsy.analyze import Options, run
from churn_autopsy.ingest import InputError, load_accounts, load_config, normalise_overrides, parse_accounts
from churn_autopsy.render_html import render_html
from churn_autopsy.render_svg import certificate_svg, summary_svg
from churn_autopsy.render_text import Style, render_csv, render_json, render_markdown, render_terminal
from churn_autopsy.taxonomy import TaxonomyError, default_taxonomy_text, load_taxonomy

EXIT_OK, EXIT_GATE, EXIT_USAGE = 0, 1, 2

EPILOG = """examples:
  churn-autopsy demo                                  # keyless demo on the bundled example
  churn-autopsy analyze churned.csv -o autopsy/       # write HTML, MD, JSON, CSV, SVG certificates
  churn-autopsy analyze churned.csv --format md       # print Markdown to stdout
  churn-autopsy analyze churned.csv --col exit_survey="Why did you leave?" --col mrr="MRR (USD)"
  churn-autopsy analyze churned.csv --redact --redact-names "Priya,Dana Whitfield"
  churn-autopsy analyze churned.csv --max-unknown 20  # exit 1 if >20% of accounts are 'unknown'
  churn-autopsy taxonomy > my-taxonomy.json           # copy the default taxonomy, edit, pass --taxonomy

Nothing leaves your machine unless you pass --llm (BYOK; see --llm-dry-run).
"""


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="churn-autopsy",
        description="A cause-of-death certificate for every customer you lost. Classifies churned accounts "
        "into a cause taxonomy with verbatim evidence and writes a coroner's report.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"churn-autopsy {__version__}")
    sub = p.add_subparsers(dest="command")

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("-o", "--out", metavar="DIR", help="write all artifacts (html, md, json, csv, svg) to DIR")
        sp.add_argument(
            "--format",
            choices=["text", "json", "md", "html", "csv"],
            default="text",
            help="what to print to stdout (default: text summary)",
        )
        sp.add_argument("--taxonomy", metavar="FILE", help="custom cause taxonomy JSON (see `churn-autopsy taxonomy`)")
        sp.add_argument(
            "--config", metavar="FILE", help="JSON config: {columns, taxonomy, competitors, redact_names, salt}"
        )
        sp.add_argument(
            "--col",
            action="append",
            default=[],
            metavar="FIELD=HEADER",
            help="map a CSV header to a field (repeatable; repeat a field to concatenate columns)",
        )
        sp.add_argument("--competitors", metavar="LIST", help="comma-separated known competitor names")
        sp.add_argument(
            "--show-names",
            action="store_true",
            help="show real account IDs/names instead of hashed labels (default: anonymized)",
        )
        sp.add_argument("--salt", help="salt for hashed account labels (default: churn-autopsy)")
        sp.add_argument("--redact", action="store_true", help="scrub emails, phones, URLs and names from quotes")
        sp.add_argument("--redact-names", metavar="LIST", help="comma-separated names to scrub (implies --redact)")
        sp.add_argument("--no-certificates", action="store_true", help="skip per-account SVG certificates")
        sp.add_argument(
            "--max-unknown",
            type=float,
            metavar="PCT",
            help="exit 1 if more than PCT%% of accounts have an unknown cause",
        )
        sp.add_argument(
            "--max-preventable",
            type=float,
            metavar="PCT",
            help="exit 1 if more than PCT%% of lost MRR is preventable or possibly preventable",
        )
        sp.add_argument("--date", metavar="YYYY-MM-DD", help="override the report date (reproducible outputs)")
        g = sp.add_argument_group("optional LLM (BYOK, off by default)")
        g.add_argument(
            "--llm",
            action="store_true",
            help="opt in: classify 'unknown' accounts and write a narrative (labelled, separate)",
        )
        g.add_argument("--llm-provider", choices=["anthropic", "openai", "ollama"], help="default: detect from env")
        g.add_argument("--llm-model", help="model name (or env CHURN_AUTOPSY_MODEL)")
        g.add_argument("--llm-dry-run", action="store_true", help="print exactly what would be sent; send nothing")
        g.add_argument("--no-narrative", action="store_true", help="with --llm: skip the narrative summary")

    a = sub.add_parser(
        "analyze",
        help="analyze a CSV of churned accounts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=EPILOG,
    )
    a.add_argument("csv", help="path to the CSV file")
    add_common(a)
    d = sub.add_parser("demo", help="run on the bundled example (no setup, no key)")
    add_common(d)
    sub.add_parser("taxonomy", help="print the default cause taxonomy JSON (copy, edit, pass --taxonomy)")
    return p


def _parse_cols(pairs: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for pair in pairs:
        if "=" not in pair:
            raise InputError(f"--col expects FIELD=HEADER, got {pair!r}")
        field, header = pair.split("=", 1)
        out.setdefault(field.strip(), []).append(header.strip())
    return out


def _split(value: str | None) -> list[str]:
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_artifacts(report: dict, out: Path, certificates: bool = True) -> list[Path]:
    """Write every artifact for a report into ``out``. Returns the written paths."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in (
        ("report.html", render_html(report, include_certificates=certificates)),
        ("report.md", render_markdown(report)),
        ("report.json", render_json(report)),
        ("accounts.csv", render_csv(report)),
        ("summary-card.svg", summary_svg(report)),
    ):
        _write(out / name, text)
        written.append(out / name)
    if certificates:
        cert_dir = out / "certificates"
        cert_dir.mkdir(exist_ok=True)
        for old in cert_dir.glob("*.svg"):
            old.unlink()
        for rec in report["accounts"]:
            slug = re.sub(r"[^a-z0-9]+", "-", rec["label"].lower()).strip("-")[:60] or "account"
            path = cert_dir / f"{slug}.svg"
            _write(path, certificate_svg(rec, report["tool"]["version"]))
            written.append(path)
    return written


def use_color(stream) -> bool:
    """Colour only on a real terminal, and never when NO_COLOR is set (https://no-color.org)."""
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return EXIT_USAGE
    if args.command == "taxonomy":
        sys.stdout.write(default_taxonomy_text())
        return EXIT_OK
    try:
        return _run(args)
    except (InputError, TaxonomyError, OSError) as exc:
        print(f"churn-autopsy: {Style(use_color(sys.stderr)).error('error')}: {exc}", file=sys.stderr)
        return EXIT_USAGE


def _run(args: argparse.Namespace) -> int:
    from datetime import date

    config = load_config(args.config) if args.config else {}
    overrides = normalise_overrides(config.get("columns", {}) or {})
    overrides.update(_parse_cols(args.col))
    competitors = list(config.get("competitors", []) or []) + _split(args.competitors)
    tax_path = args.taxonomy or config.get("taxonomy")
    if tax_path and args.config and not args.taxonomy:
        tax_path = str((Path(args.config).parent / tax_path).resolve())
    tax = load_taxonomy(tax_path, competitors)
    redact_names = list(config.get("redact_names", []) or []) + _split(args.redact_names)

    if args.command == "demo":
        text = resources.files("churn_autopsy").joinpath("data/example_churn.csv").read_text(encoding="utf-8")
        accounts, mapping = parse_accounts(text, overrides or None)
        source = "bundled example: Plotline (fictional SaaS), 40 churned accounts"
    else:
        accounts, mapping = load_accounts(args.csv, overrides or None)
        source = Path(args.csv).name
    if not accounts:
        raise InputError("no data rows found in CSV")

    opts = Options(
        anonymize=not args.show_names,
        redact=bool(args.redact or redact_names or config.get("redact")),
        redact_names=redact_names,
        salt=args.salt or config.get("salt") or "churn-autopsy",
        source=source,
    )
    today = date.fromisoformat(args.date) if args.date else None
    report = run(accounts, tax, mapping, opts, today=today)

    if args.llm or args.llm_dry_run:
        from churn_autopsy import llm

        try:
            provider = (
                llm.resolve_provider(args.llm_provider, args.llm_model)
                if not args.llm_dry_run
                else (_dry_provider(args.llm_provider, args.llm_model))
            )
            payloads = llm.augment(
                report,
                accounts,
                provider,
                names=redact_names,
                narrative=not args.no_narrative,
                dry_run=args.llm_dry_run,
                log=lambda m: print(m, file=sys.stderr),
            )
        except llm.LLMError as exc:
            print(f"churn-autopsy: LLM step skipped: {exc}", file=sys.stderr)
            payloads = []
            if args.llm_dry_run:
                return EXIT_USAGE
        if args.llm_dry_run:
            print(f"# --llm-dry-run: {len(payloads)} request(s) would be sent. Nothing was sent.", file=sys.stderr)
            print(json.dumps(payloads, indent=2, ensure_ascii=False))
            return EXIT_OK

    if args.out:
        paths = write_artifacts(report, Path(args.out), certificates=not args.no_certificates)
        print(f"wrote {len(paths)} files to {args.out}", file=sys.stderr)

    renderers = {
        "text": lambda r: render_terminal(r, color=use_color(sys.stdout)),
        "json": render_json,
        "md": render_markdown,
        "html": render_html,
        "csv": render_csv,
    }
    sys.stdout.write(renderers[args.format](report))

    t = report["summary"]["totals"]
    err = Style(use_color(sys.stderr))
    status = EXIT_OK
    if args.max_unknown is not None and t["unknown_share"] * 100 > args.max_unknown:
        print(
            f"{err.error('gate failed')}: {t['unknown_share'] * 100:.1f}% unknown > {args.max_unknown}%",
            file=sys.stderr,
        )
        status = EXIT_GATE
    if args.max_preventable is not None and t["preventable_share_mrr"] * 100 > args.max_preventable:
        print(
            f"{err.error('gate failed')}: {t['preventable_share_mrr'] * 100:.1f}% preventable MRR "
            f"> {args.max_preventable}%",
            file=sys.stderr,
        )
        status = EXIT_GATE
    return status


def _dry_provider(name: str | None, model: str | None):
    """A provider description for dry runs: no key needed, nothing is sent."""
    from churn_autopsy import llm

    name = name or "anthropic"
    if name == "anthropic":
        return llm.Provider("anthropic", model or llm.ANTHROPIC_DEFAULT_MODEL, llm.ANTHROPIC_URL, {})
    return llm.Provider(name, model or "(your-model)", "(provider endpoint)", {})


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
