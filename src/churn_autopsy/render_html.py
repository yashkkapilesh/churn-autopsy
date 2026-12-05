"""Self-contained HTML coroner's report (no JS, strict CSP, all text escaped).

The page is one official document: the top of it is printed on green security
paper with a guilloche border (the finding, the key figures, the coroner's stamp
and the register of deaths by lost MRR), the details follow on plain paper.
The CSS and the certificate markup are shared with the web viewer
(``web/index.html``), which is built from this module by ``scripts/build_web.py``.
"""

from __future__ import annotations

from churn_autopsy import theme as T
from churn_autopsy.fmt import esc, finding, long_date, money, pct, short_date, tenure_text, verdict_label
from churn_autopsy.render_svg import FAMILY_LOCKUP, register_number

from .presentation import enhance_report

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"


def _vars(dark: bool) -> str:
    if dark:
        return (
            "--paper:#121212;--ink:#F2F2F2;--ink-2:#ABABAB;--rule:#2E2E2E;--panel:#1A1A1A;"
            f"--sec:{T.DARK_PAPER};--sec-ink:{T.DARK_INK};--sec-ink-2:{T.DARK_INK_2};--sec-rule:{T.DARK_RULE};"
            f"--stamp:{T.DARK_STAMP};--focus:#8FD3A8;"
            f'--guil:url("{T.guilloche_data_uri(T.DARK_GUILLOCHE, T.DARK_PAPER)}");'
            f'--hatch:url("{T.hatch_data_uri(T.DARK_STAMP)}");color-scheme:dark'
        )
    return (
        "--paper:#FFFFFF;--ink:#111111;--ink-2:#555555;--rule:#E4E4E4;--panel:#F7F7F7;"
        f"--sec:{T.PAPER};--sec-ink:{T.INK};--sec-ink-2:{T.INK_2};--sec-rule:{T.RULE};"
        f"--stamp:{T.STAMP};--focus:#1F6B3A;"
        f'--guil:url("{T.guilloche_data_uri()}");--hatch:url("{T.hatch_data_uri()}");color-scheme:light'
    )


def base_css() -> str:
    """Tokens, document band, register, tables, certificates and footer. Shared with the viewer."""
    dark = _vars(True)
    return (
        f":root{{{_vars(False)}}}"
        f'@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{{dark}}}}}'
        f':root[data-theme="dark"]{{{dark}}}'
        + f"""
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%;text-size-adjust:100%}}
body{{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.55 {T.SANS};font-feature-settings:"kern"}}
.wrap{{max-width:calc(1120px + 2 * max(5vw,16px));margin:0 auto;padding:0 max(5vw,16px)}}
h1,h2,h3,p,ol,ul,dl,dd,figure,blockquote{{margin:0}}
h2{{font-size:24px;line-height:1.2;font-weight:700;letter-spacing:-0.01em}}
h3{{font-size:16px;line-height:1.35;font-weight:700}}
.small,small{{font-size:13px;line-height:1.45}}
.mono,code{{font-family:{T.MONO};font-size:13px}}
.n{{text-align:right;white-space:nowrap}}
a{{color:inherit;text-underline-offset:3px}}
:focus-visible{{outline:3px solid var(--focus);outline-offset:2px}}

/* Security paper: the official document band */
.doc{{background:var(--sec);color:var(--sec-ink)}}
.edge{{height:20px;background:var(--guil);background-size:40px 24px;border-bottom:1px solid var(--sec-ink)}}
.edge.bottom{{border-bottom:0;border-top:1px solid var(--sec-ink)}}
.doc-head{{padding:32px 0 0}}
.doc-row{{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:end;gap:24px 40px;margin:0 0 40px}}
.doc-row>*{{min-width:0}}
.doc-head>*{{min-width:0}}
.meta{{font-size:13px;color:var(--sec-ink-2);margin-bottom:20px;overflow-wrap:anywhere}}
.meta b{{font-weight:600;color:var(--sec-ink)}}
h1{{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 28px;align-items:end;font-size:48px;line-height:1.05;
  font-weight:800;letter-spacing:-0.02em}}
h1 .hero{{font-size:112px;line-height:.82;font-weight:900;letter-spacing:-0.04em}}
h1 .rest{{max-width:26ch;padding-bottom:2px}}
.lede{{max-width:64ch;margin-top:20px;color:var(--sec-ink)}}
.figs{{display:flex;flex-wrap:wrap;gap:16px 0;margin-top:28px}}
.figs>div{{min-width:0;padding:0 24px 0 0;margin-right:24px;border-right:1px solid var(--sec-rule)}}
.figs>div:last-child{{border-right:0;margin-right:0}}
.figs dd{{font-size:44px;line-height:1;font-weight:800;letter-spacing:-0.02em}}
.figs dt{{font-size:13px;color:var(--sec-ink-2);margin-top:8px}}
.figs>div{{display:flex;flex-direction:column-reverse;justify-content:flex-end}}

/* The coroner's stamp */
.stamp{{--c:var(--stamp);display:inline-block;color:var(--c);border:3px solid var(--c);border-radius:8px;padding:5px;
  transform:rotate(-5deg);text-align:center;max-width:250px}}
.stamp>span{{display:block;border:1px solid var(--c);border-radius:4px;padding:12px 18px}}
.stamp .k{{display:block;font-size:13px;font-weight:700}}
.stamp .v{{display:block;font-size:24px;line-height:1.1;font-weight:800;letter-spacing:-0.01em;margin:6px 0}}
.doc-row .stamp{{margin:0 8px 8px 0}}

/* Register of deaths */
.register{{padding:8px 0 48px}}
.reg-head{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px 24px;margin-bottom:16px}}
.legend{{display:flex;flex-wrap:wrap;gap:4px 20px;font-size:13px;color:var(--sec-ink-2)}}
.legend span{{display:inline-flex;align-items:center;gap:8px}}
.key{{display:inline-block;width:20px;height:12px}}
.reg{{list-style:none;padding:0;border-top:2px solid var(--sec-ink)}}
.reg li{{display:grid;grid-template-columns:minmax(0,19rem) minmax(0,1fr) 6rem 6rem 9.5rem;gap:4px 24px;
  align-items:center;padding:12px 0;border-bottom:1px solid var(--sec-rule)}}
.reg li>*{{min-width:0}}
.reg .hdr{{font-size:13px;color:var(--sec-ink-2);padding:8px 0;border-bottom:1px solid var(--sec-ink)}}
.reg .cause b{{display:block;font-weight:600}}
.reg .cause small{{display:block;color:var(--sec-ink-2)}}
.track{{height:20px}}
.bar{{display:block;height:100%;min-width:3px;background:var(--sec-ink)}}
.bar.preventable,.key.preventable{{background:var(--stamp)}}
.bar.possibly,.key.possibly{{background:var(--hatch);box-shadow:inset 0 0 0 1.5px var(--stamp)}}
.bar.unknown,.key.unknown{{background:transparent;box-shadow:inset 0 0 0 1.5px var(--sec-ink)}}
.key.not_preventable{{background:var(--sec-ink)}}
.reg .amt{{font-weight:700}}.reg .hdr .amt{{font-weight:400}}
.verdict{{font-size:13px;font-weight:700;color:var(--sec-ink-2)}}
.verdict.preventable{{color:var(--stamp);border:2px solid var(--stamp);border-radius:4px;padding:1px 8px;display:inline-block;
  transform:rotate(-2deg)}}
.verdict.possibly{{color:var(--stamp)}}

/* Details on plain paper */
main.wrap{{padding-top:64px}}
section+section{{margin-top:64px}}
.sec-head{{display:grid;gap:8px;margin-bottom:24px;max-width:70ch}}
.sec-head p{{color:var(--ink-2)}}
.table-wrap{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
.table-wrap.narrow{{max-width:760px}}
table{{width:100%;border-collapse:collapse;font-size:16px}}
th,td{{text-align:left;padding:10px 24px 10px 0;border-bottom:1px solid var(--rule);vertical-align:top}}
th:last-child,td:last-child{{padding-right:0}}
th{{font-size:13px;font-weight:600;color:var(--ink-2);border-bottom:1px solid var(--ink);white-space:nowrap}}
td.n,th.n{{text-align:right}}
td.ev{{min-width:22ch;max-width:46ch;color:var(--ink-2)}}
.tag{{font-size:13px;font-weight:700;white-space:nowrap}}
.tag.preventable,.tag.possibly{{color:var(--stamp)}}
.tag.not_preventable,.tag.unknown{{color:var(--ink-2)}}
.split{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:48px}}
.split>*{{min-width:0}}
.split h3{{margin-bottom:8px}}
.stack{{display:flex;height:28px;margin-bottom:16px}}
.stack .bar{{min-width:0}}
.stack .bar.not_preventable{{background:var(--ink)}}
.stack .bar.possibly{{background:var(--hatch);box-shadow:inset 0 0 0 1.5px var(--stamp)}}
.stack .bar.unknown{{background:transparent;box-shadow:inset 0 0 0 1.5px var(--ink)}}
.causes{{border-top:1px solid var(--ink)}}
.cause-entry{{display:grid;grid-template-columns:minmax(0,18rem) minmax(0,1fr);gap:16px 48px;padding:24px 0;
  border-bottom:1px solid var(--rule)}}
.cause-entry>*{{min-width:0}}
.cause-entry .facts{{color:var(--ink-2);font-size:13px;margin-top:4px}}
.cause-entry .facts .tag{{display:block;margin-top:8px}}
blockquote{{max-width:70ch;padding-left:16px;border-left:2px solid var(--rule)}}
blockquote+blockquote{{margin-top:16px}}
blockquote cite{{display:block;font-style:normal;color:var(--ink-2);margin-top:4px;font-family:{T.MONO};font-size:13px}}
.todo{{margin-top:20px}}
.todo h4{{font-size:13px;font-weight:700;margin:0 0 4px}}
.todo ul{{padding-left:20px;max-width:70ch}}
.todo li+li{{margin-top:4px}}
.narrative{{border:1px solid var(--rule);background:var(--panel);padding:24px;max-width:78ch}}
.narrative p+p{{margin-top:12px}}
.narrative .small{{color:var(--ink-2);margin-bottom:12px}}
.llm{{font-size:13px;font-weight:700;color:var(--ink-2)}}
.prose{{max-width:70ch;color:var(--ink-2)}}

/* Certificate of churn (HTML twin of the SVG certificate) */
.certs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,500px),1fr));gap:32px}}
.cert{{container-type:inline-size;background:var(--sec) var(--guil);background-size:40px 24px;padding:14px;color:var(--sec-ink)}}
.cert-in{{background:var(--sec);outline:1px solid var(--sec-ink);outline-offset:-5px;padding:24px 26px 20px}}
.cert-top{{display:flex;justify-content:space-between;align-items:baseline;gap:16px;border-bottom:2px solid var(--sec-ink);
  padding-bottom:12px;margin-bottom:4px}}
.cert-top h3{{font-size:24px;font-weight:800;letter-spacing:-0.02em}}
.cert-no{{font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}}
.cert-office{{font-size:13px;color:var(--sec-ink-2);margin-top:8px}}
.cert-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 20px;margin-top:8px}}
.cert-grid>*{{min-width:0}}
.f{{padding:10px 0 6px;border-bottom:1.5px dotted var(--sec-ink-2)}}
.f .k{{display:block;font-size:13px;color:var(--sec-ink-2)}}
.f .v{{display:block;overflow-wrap:anywhere}}
.f.name .v{{font-weight:700}}
.f.cause .v{{font-size:24px;line-height:1.15;font-weight:800;letter-spacing:-0.01em}}
.f.wide{{grid-column:span 2}}
.f.full,.cause-block{{grid-column:1 / -1}}
.cause-block{{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 16px;align-items:center}}
.cause-block>*{{min-width:0}}
.cert .stamp{{max-width:200px;margin:12px 6px 4px 0}}
.cert .stamp .v{{font-size:16px}}
.cert .stamp>span{{padding:8px 14px}}
.cert-foot{{font-size:13px;color:var(--sec-ink-2);margin-top:12px}}
.cert details{{margin-top:12px;font-size:13px}}
.cert summary{{cursor:pointer;font-weight:600;min-height:24px}}
.cert details ul{{padding-left:18px;margin:8px 0 0}}
.cert details .neg{{text-decoration:line-through;color:var(--sec-ink-2)}}
@container (max-width:460px){{
  .cert-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  .f.wide{{grid-column:1 / -1}}
  .cause-block{{grid-template-columns:minmax(0,1fr)}}
  .cert-top{{flex-wrap:wrap}}.cert-top h3{{font-size:20px}}
  .cert-in{{padding:20px 18px 16px}}
  .cert .stamp{{justify-self:start;margin-left:6px}}
}}

/* Footer lockup (identical across the PM tools family) */
.lockup{{margin-top:80px;padding-top:24px;padding-bottom:48px;font-size:13px;color:var(--ink-2)}}
.lockup .line{{display:flex;flex-wrap:wrap;gap:4px 16px;border-top:1px solid var(--rule);padding-top:20px}}
.lockup b{{color:var(--ink);font-weight:700}}
.lockup .note{{margin-top:8px;max-width:90ch}}

@media (max-width:860px){{
  .doc-row{{grid-template-columns:minmax(0,1fr)}}
  .doc-row .stamp{{margin:8px 0 0 8px;justify-self:start}}
  .reg li{{grid-template-columns:minmax(0,1fr) 6rem 9rem;grid-template-areas:"cause amt verdict" "track track track"}}
  .reg .cause{{grid-area:cause}}.reg .track{{grid-area:track}}.reg .amt{{grid-area:amt}}.reg .verdict-cell{{grid-area:verdict}}
  .reg .accts{{display:none}}
  .reg .hdr{{grid-template-areas:"cause amt verdict"}}.reg .hdr .h-track,.reg .hdr .accts{{display:none}}
  .split,.cause-entry{{grid-template-columns:minmax(0,1fr)}}
  h1{{grid-template-columns:minmax(0,1fr)}}
  h1 .hero{{margin-bottom:8px}}
  h1 .rest{{max-width:none}}
  .figs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 16px}}
  .figs>div{{padding:0;margin:0;border:0}}
}}
@media (max-width:560px){{
  h1{{font-size:32px}}
  h1 .hero{{font-size:88px}}
  .figs dd{{font-size:36px}}
  .reg li{{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"cause amt" "track track" "verdict verdict"}}
  .reg .hdr{{grid-template-areas:"cause amt"}}.reg .hdr .verdict-cell{{display:none}}
}}
@media (prefers-reduced-motion:reduce){{*{{transition:none!important;animation:none!important}}}}
@media print{{.edge{{print-color-adjust:exact;-webkit-print-color-adjust:exact}}}}
"""
    )


def _tag(key: str) -> str:
    return f'<span class="tag {esc(key)}">{esc(verdict_label(key))}</span>'


def _table(
    head: list[str],
    rows: list[list[str]],
    numeric: set[int] | None = None,
    cls: dict | None = None,
    narrow: bool = False,
) -> str:
    numeric = numeric or set()
    cls = cls or {}

    def c(i: int) -> str:
        names = (["n"] if i in numeric else []) + ([cls[i]] if i in cls else [])
        return f' class="{" ".join(names)}"' if names else ""

    th = "".join(f"<th{c(i)}>{esc(h)}</th>" for i, h in enumerate(head))
    body = "".join("<tr>" + "".join(f"<td{c(i)}>{v}</td>" for i, v in enumerate(r)) + "</tr>" for r in rows)
    wrap = "table-wrap narrow" if narrow else "table-wrap"
    return f'<div class="{wrap}"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def stamp_html(title: str, label: str, footnote: str) -> str:
    return (
        f'<div class="stamp" role="img" aria-label="{esc(f"{title}: {label}. {footnote}")}"><span>'
        f'<span class="k">{esc(title)}</span><span class="v">{esc(label)}</span>'
        f'<span class="k">{esc(footnote)}</span></span></div>'
    )


def certificate_html(acc: dict, labels: dict | None = None, tool_version: str = "") -> str:
    """HTML twin of :func:`churn_autopsy.render_svg.certificate_svg` (responsive, selectable text)."""
    labels = labels or {}

    def f(cls: str, k: str, v: str) -> str:
        return f'<div class="f {cls}"><span class="k">{esc(k)}</span><span class="v">{esc(v)}</span></div>'

    quote = acc.get("quote")
    evidence = f"“{quote}”" if quote else ("; ".join(acc.get("signals") or []) or "No verbatim evidence on file.")
    trail = []
    for e in acc.get("evidence") or []:
        trail.append(
            f"<li>{esc(labels.get(e['cause'], e['cause']))} +{esc(e['weight'])} "
            f'<span class="mono">{esc(e["field_label"])}</span>: {esc(e["snippet"])}</li>'
        )
    for e in acc.get("ignored_negated") or []:
        trail.append(f'<li class="neg">Negated: {esc(e.get("phrase"))}: {esc(e.get("snippet"))}</li>')
    llm = ""
    if acc.get("llm_suggestion"):
        sug = acc["llm_suggestion"]
        llm = (
            f'<p class="cert-foot"><span class="llm">LLM suggests</span> '
            f"{esc(labels.get(sug.get('cause'), sug.get('cause')))} ({esc(pct(float(sug.get('confidence') or 0)))}), "
            "a separate opinion, not the certified cause.</p>"
        )
    foot = "Certified by churn-autopsy" + (f" {tool_version}" if tool_version else "")
    return (
        f'<article class="cert" aria-label="{esc("Certificate of churn for " + str(acc["label"]))}"><div class="cert-in">'
        f'<div class="cert-top"><h3>Certificate of churn</h3><span class="cert-no">№ {esc(register_number(acc))}</span></div>'
        '<p class="cert-office">Office of the churn coroner. Issued with kindness, filed for learning.</p>'
        '<div class="cert-grid">'
        + f("name", "Name of the deceased", str(acc["label"]))
        + f("", "Plan", str(acc.get("plan") or "Not recorded"))
        + f("", "Monthly value", f"{money(acc['mrr'])} a month")
        + f("", "Time as a customer", tenure_text(acc.get("tenure_months")))
        + f("", "Date of departure", short_date(acc.get("cancel_date")) or "Not recorded")
        + f("", "Last seen", short_date(acc.get("last_login")) or "Not recorded")
        + '<div class="cause-block"><div>'
        + f("cause", "Immediate cause of death", str(acc["certificate_cause"]))
        + f("contrib", "Contributing causes", ", ".join(acc.get("contributing_labels") or []) or "None recorded")
        + "</div>"
        + stamp_html("Coroner’s finding", str(acc["primary_label"]), verdict_label(acc["preventable"]))
        + "</div>"
        + f("full", "Evidence on file", evidence)
        + f("wide", "Warning signs", "; ".join(acc.get("signals") or []) or "None in the data")
        + f("", "Confidence", f"{pct(acc['confidence'])}, {acc['confidence_label']}")
        + f("full", "Coroner’s remarks", str(acc.get("epitaph") or ""))
        + "</div>"
        + llm
        + (
            f"<details><summary>Evidence trail ({len(acc.get('evidence') or [])})</summary><ul>{''.join(trail)}</ul></details>"
            if trail
            else ""
        )
        + f'<p class="cert-foot">{esc(foot)}. Deterministic rules. Not a legal document.</p>'
        "</div></article>"
    )


def register_html(by_cause: list[dict]) -> str:
    """The picture: causes of death by lost MRR as a ruled register on security paper."""
    rows = [c for c in by_cause if c["count"]]
    max_mrr = max((c["mrr"] for c in rows), default=0) or 1
    out = [
        '<section class="register" aria-labelledby="reg-title"><div class="reg-head">'
        '<h2 id="reg-title">Register of deaths, by lost MRR</h2>'
        '<p class="legend"><span><i class="key preventable"></i>Preventable</span>'
        '<span><i class="key possibly"></i>Possibly preventable</span>'
        '<span><i class="key not_preventable"></i>Not preventable</span>'
        '<span><i class="key unknown"></i>Undetermined</span></p></div>',
        '<ol class="reg"><li class="hdr" aria-hidden="true"><span class="cause">Cause of death</span>'
        '<span class="h-track">Lost MRR a month</span><span class="amt n">Amount</span>'
        '<span class="accts n">Accounts</span><span class="verdict-cell">Verdict</span></li>',
    ]
    for c in rows:
        width = max(0.4, 100 * c["mrr"] / max_mrr)
        out.append(
            f'<li><span class="cause"><b>{esc(c["label"])}</b><small>Certified as “{esc(c["certificate_cause"])}”'
            f"</small></span>"
            f'<span class="track"><i class="bar {esc(c["preventable"])}" style="width:{width:.1f}%"></i></span>'
            f'<span class="amt n">{money(c["mrr"])}</span>'
            f'<span class="accts n">{c["count"]} {"account" if c["count"] == 1 else "accounts"}</span>'
            f'<span class="verdict-cell"><span class="verdict {esc(c["preventable"])}">'
            f"{esc(verdict_label(c['preventable']))}</span></span></li>"
        )
    out.append("</ol></section>")
    return "".join(out)


def lockup_html(note: str) -> str:
    name, family, url = FAMILY_LOCKUP
    return (
        f'<footer class="lockup wrap"><p class="line"><b>{esc(name)}</b><span>{esc(family)}</span>'
        f'<span>{esc(url)}</span></p><p class="note">{note}</p></footer>'
    )


@enhance_report
def render_html(report: dict, include_certificates: bool = True) -> str:
    s = report["summary"]
    t = s["totals"]
    labels = {c["id"]: c["label"] for c in report["taxonomy"]}
    settings = report["settings"]
    hero, rest = finding(t)
    by_label = {c["label"]: c for c in s["by_cause"]}
    lead = by_label.get(t.get("headline_label") or "")
    parts: list[str] = []
    a = parts.append
    a("<!DOCTYPE html>")
    a('<html lang="en"><head><meta charset="utf-8">')
    a(f'<meta http-equiv="Content-Security-Policy" content="{CSP}">')
    a('<meta name="viewport" content="width=device-width, initial-scale=1">')
    a('<meta name="referrer" content="no-referrer">')
    a('<meta name="color-scheme" content="light dark">')
    a(f"<title>{esc(f'{hero} {rest}')}: churn autopsy</title>")
    a(f"<style>{T.font_face_css(mono=True)}{base_css()}</style></head><body>")

    # 1. The document band: finding, figures, stamp, register.
    privacy = "anonymized" if settings["anonymized"] else "not anonymized"
    if settings["redacted"]:
        privacy += ", PII redacted"
    a('<header class="doc"><div class="edge" aria-hidden="true"></div><div class="wrap"><div class="doc-head"><div>')
    a(
        f'<p class="meta">Coroner’s report · <b>{esc(report.get("source") or "input")}</b> · '
        f"{esc(long_date(report['generated_on']))} · {esc(privacy)}</p>"
    )
    a(f'<h1><span class="hero">{esc(hero)}</span> <span class="rest">{esc(rest)}</span></h1>')
    lede = (
        f"{t['accounts']} {'customer' if t['accounts'] == 1 else 'customers'} left, taking {money(t['mrr'])} of monthly "
        f"revenue ({money(t['arr'])} a year) with them."
    )
    if lead:
        lede += (
            f" The leading cause was “{lead['label']}”: {money(lead['mrr'])} a month, {pct(lead['share_mrr'])} of it."
        )
    lede_html = f'<p class="lede">{esc(lede)}</p>'
    prev = s["preventability"]
    saveable = prev.get("preventable", {}).get("count", 0) + prev.get("possibly", {}).get("count", 0)
    figs = [
        (str(t["accounts"]), "accounts lost"),
        (money(t["mrr"]), "MRR lost a month"),
        (f"{saveable}", "accounts preventable or possibly"),
        (str(t["unknown_count"]), "cause undetermined"),
    ]
    a("</div></div>")
    a(f'<div class="doc-row"><div>{lede_html}<dl class="figs">')
    a("".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for v, k in figs) + "</dl></div>")
    if lead:
        a(stamp_html("Leading cause", lead["label"], verdict_label(lead["preventable"])))
    a("</div>")
    a(register_html(s["by_cause"]))
    a('</div><div class="edge bottom" aria-hidden="true"></div></header>')

    a('<main class="wrap">')
    if report.get("llm") and report["llm"].get("narrative"):
        llm = report["llm"]
        a('<section><div class="sec-head"><h2>Narrative summary</h2></div><div class="narrative">')
        a(
            f'<p class="small"><span class="llm">LLM-generated.</span> Written by an optional language model '
            f"({esc(llm.get('provider', ''))}) from the aggregate numbers below. It is commentary, not part of the "
            "deterministic result.</p>"
        )
        for para in str(llm["narrative"]).split("\n\n"):
            if para.strip():
                a(f"<p>{esc(para.strip())}</p>")
        a("</div></section>")

    # Preventable or not.
    a('<section><div class="sec-head"><h2>Could it have been prevented?</h2>')
    a(
        "<p>Each cause carries a verdict in the taxonomy. Missing features, bugs, onboarding and support are "
        "preventable; pricing, competitors, champions and low usage are possibly preventable.</p></div>"
    )
    a('<div class="stack" role="img" aria-label="Share of lost MRR by verdict">')
    for k, v in prev.items():
        if v["share_mrr"] > 0:
            a(f'<i class="bar {esc(k)}" style="width:{100 * v["share_mrr"]:.2f}%"></i>')
    a("</div>")
    a(
        _table(
            ["Verdict", "Accounts", "Lost MRR", "Share of lost MRR"],
            [[_tag(k), str(v["count"]), money(v["mrr"]), pct(v["share_mrr"])] for k, v in prev.items()],
            {1, 2, 3},
            narrow=True,
        )
    )
    a("</section>")

    # Findings per cause.
    a('<section><div class="sec-head"><h2>Cause by cause: the evidence and what to do</h2>')
    a('<p>Quotes are verbatim from the source, after anonymization and redaction.</p></div><div class="causes">')
    for c in s["by_cause"]:
        if not c["count"]:
            continue
        a('<article class="cause-entry"><div>')
        a(f"<h3>{esc(c['label'])}</h3>")
        a(
            f'<p class="facts">{c["count"]} {"account" if c["count"] == 1 else "accounts"}, {money(c["mrr"])} a month, '
            f"average confidence {pct(c['avg_confidence'])}. Certified as “{esc(c['certificate_cause'])}”."
            f"{_tag(c['preventable'])}</p></div><div>"
        )
        for q in c["quotes"]:
            a(f"<blockquote><p>“{esc(q['text'])}”</p><cite>{esc(q['label'])}, {esc(q['field'])}</cite></blockquote>")
        if not c["quotes"]:
            a('<p class="prose">No verbatim quote on file; the call rests on usage signals.</p>')
        if c["actions"]:
            a('<div class="todo"><h4>What to do</h4><ul>')
            for act in c["actions"]:
                a(f"<li>{esc(act)}</li>")
            a("</ul></div>")
        a("</div></article>")
    a("</div></section>")

    mism = [r for r in report["accounts"] if r["stated_cause"] and r["stated_cause"] != r["primary_cause"]]
    if mism:
        a('<section><div class="sec-head"><h2>What they said versus why they left</h2>')
        a(
            "<p>The stated reason is not always the real one. For these accounts the rest of the evidence outweighed "
            "what the customer wrote in the exit survey.</p></div>"
        )
        a(
            _table(
                ["Account", "Stated reason", "Inferred cause", "Lost MRR"],
                [
                    [
                        f'<span class="mono">{esc(r["label"])}</span>',
                        esc(labels.get(r["stated_cause"], r["stated_cause"])),
                        esc(r["primary_label"]),
                        money(r["mrr"]),
                    ]
                    for r in mism
                ],
                {3},
                narrow=True,
            )
        )
        a("</section>")

    def bucket_table(buckets: list[dict], first: str) -> str:
        return _table(
            [first, "Accounts", "Lost MRR", "Top cause"],
            [
                [esc(b["name"]), str(b["count"]), money(b["mrr"]), esc(labels.get(b["top_cause"], b["top_cause"]))]
                for b in buckets
            ],
            {1, 2},
        )

    a('<section><div class="sec-head"><h2>Who left, by plan and tenure</h2></div><div class="split">')
    a(f"<div><h3>By plan</h3>{bucket_table(s['by_plan'], 'Plan')}</div>")
    a(f"<div><h3>By tenure</h3>{bucket_table(s['by_tenure'], 'Tenure')}</div>")
    a("</div></section>")

    if s["competitors"]:
        a('<section><div class="sec-head"><h2>Competitors named</h2></div>')
        a(
            _table(
                ["Competitor", "Accounts", "Lost MRR"],
                [[esc(k), str(v["count"]), money(v["mrr"])] for k, v in s["competitors"].items()],
                {1, 2},
                narrow=True,
            )
        )
        a("</section>")

    a(
        '<section><div class="sec-head"><h2>Case files</h2><p>Every account, with the call and the evidence behind it.</p></div>'
    )
    case_rows = []
    for r in report["accounts"]:
        prim = esc(r["primary_label"])
        if r.get("llm_suggestion"):
            sug = r["llm_suggestion"]
            prim += f'<br><span class="llm">LLM suggests: {esc(labels.get(sug.get("cause"), sug.get("cause")))}</span>'
        case_rows.append(
            [
                f'<span class="mono">{esc(r["label"])}</span>',
                esc(r["plan"]),
                money(r["mrr"]),
                esc(r["tenure_band"]),
                prim,
                esc(", ".join(r["contributing_labels"])),
                f"{pct(r['confidence'])}",
                esc(r["quote"] or "; ".join(r["signals"])),
            ]
        )
    a(
        _table(
            ["Account", "Plan", "MRR", "Tenure", "Primary cause", "Contributing", "Confidence", "Evidence"],
            case_rows,
            {2, 6},
            {7: "ev"},
        )
    )
    a("</section>")

    if include_certificates and report["accounts"]:
        a('<section><div class="sec-head"><h2>Certificates of churn</h2>')
        a(
            "<p>One per account, anonymized by default. The humour is aimed at the product and the situation, "
            "never at the customer.</p></div>"
        )
        a('<div class="certs">')
        for r in report["accounts"]:
            a(certificate_html(r, labels, report["tool"]["version"]))
        a("</div></section>")

    a('<section><div class="sec-head"><h2>How this was produced</h2></div><p class="prose">')
    a(
        "Every cause above was assigned by deterministic, weighted phrase rules with negation handling, plus usage "
        "signals such as signup, cancel and last-login dates. Same input, same output. "
        f"Taxonomy: {esc(settings['taxonomy'])}. "
    )
    if report.get("llm"):
        a("Anything marked LLM is a separate, optional layer and never overwrites the deterministic result. ")
    a("</p></section></main>")
    a(
        lockup_html(
            f"Generated locally by churn-autopsy {esc(report['tool']['version'])} on "
            f"{esc(long_date(report['generated_on']))}. Nothing left your machine unless an LLM option was explicitly "
            "enabled."
        )
    )
    a("</body></html>")
    return "\n".join(parts) + "\n"


__all__ = ["CSP", "base_css", "certificate_html", "register_html", "render_html", "stamp_html"]
