"""Shared visual language: colours, embedded fonts and the security-paper patterns.

Every surface (HTML report, SVG certificates, share card, web viewer) draws from
here so they read as one object: an official death certificate printed on
green security paper, with a guilloche border and a red coroner's stamp.
"""

from __future__ import annotations

import base64
import math
from functools import lru_cache
from importlib import resources
from urllib.parse import quote

from churn_autopsy.fmt import esc
from churn_autopsy.textfit import fit_text

# Security paper (light) and its night version.
PAPER = "#DCEFE2"
INK = "#13261C"
INK_2 = "#3B5646"
RULE = "#9DC2AA"
GUILLOCHE = "#5E8F70"
STAMP = "#C0262D"

DARK_PAPER = "#173022"
DARK_INK = "#E6F3EA"
DARK_INK_2 = "#A9C4B2"
DARK_RULE = "#2F5240"
DARK_GUILLOCHE = "#4F7D60"
DARK_STAMP = "#FF7A7F"

SANS = '"Schibsted Grotesk", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
MONO = '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'


@lru_cache(maxsize=4)
def _font_b64(name: str) -> str:
    data = resources.files("churn_autopsy").joinpath(f"assets/fonts/{name}").read_bytes()
    return base64.b64encode(data).decode("ascii")


def font_face_css(sans: bool = True, mono: bool = False) -> str:
    """``@font-face`` rules with the subset WOFF2 files embedded as data URIs (OFL licensed)."""
    rules = []
    if sans:
        rules.append(
            '@font-face{font-family:"Schibsted Grotesk";font-weight:400 900;font-style:normal;font-display:swap;'
            f'src:url(data:font/woff2;base64,{_font_b64("schibsted-grotesk.woff2")}) format("woff2")}}'
        )
    if mono:
        rules.append(
            '@font-face{font-family:"JetBrains Mono";font-weight:400 700;font-style:normal;font-display:swap;'
            f'src:url(data:font/woff2;base64,{_font_b64("jetbrains-mono.woff2")}) format("woff2")}}'
        )
    return "".join(rules)


def _wave(width: float, height: float, amp: float, periods: int, phase: float, steps: int = 24) -> str:
    """A sine wave across one tile, periodic in ``width`` so tiles join seamlessly."""
    pts = []
    for i in range(steps + 1):
        x = width * i / steps
        y = height / 2 + amp * math.sin(2 * math.pi * periods * x / width + phase)
        pts.append(f"{x:.2f} {y:.2f}")
    return "M" + " L".join(pts)


def guilloche_paths(width: float = 40, height: float = 24) -> list[str]:
    """Interlaced sine waves: the engraved line-work printed on certificates and banknotes."""
    paths = [_wave(width, height, height * 0.42, 1, k * math.pi / 2) for k in range(4)]
    paths += [_wave(width, height, height * 0.22, 2, k * math.pi / 3) for k in range(3)]
    return paths


def guilloche_pattern(pid: str = "guilloche", colour: str = GUILLOCHE, width: float = 40, height: float = 24) -> str:
    """SVG ``<pattern>`` element (place inside ``<defs>``)."""
    body = "".join(f'<path d="{d}"/>' for d in guilloche_paths(width, height))
    return (
        f'<pattern id="{pid}" width="{width}" height="{height}" patternUnits="userSpaceOnUse">'
        f'<g fill="none" stroke="{colour}" stroke-width="0.7">{body}</g></pattern>'
    )


def hatch_pattern(pid: str = "hatch", colour: str = STAMP) -> str:
    """Diagonal hatch used for 'possibly preventable' bars."""
    return (
        f'<pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="6" height="6" fill="none"/><line x1="0" y1="0" x2="0" y2="6" stroke="{colour}" '
        'stroke-width="3"/></pattern>'
    )


def _data_uri(svg: str) -> str:
    return "data:image/svg+xml," + quote(svg, safe=" =:/;,'-")


def guilloche_data_uri(colour: str = GUILLOCHE, background: str = PAPER) -> str:
    """The guilloche tile as a CSS-ready data URI (for ``background-image``)."""
    w, h = 40, 24
    body = "".join(f"<path d='{d}'/>" for d in guilloche_paths(w, h))
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'><rect width='{w}' height='{h}' "
        f"fill='{background}'/><g fill='none' stroke='{colour}' stroke-width='0.7'>{body}</g></svg>"
    )
    return _data_uri(svg)


def hatch_data_uri(colour: str = STAMP) -> str:
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='8' height='8'>"
        f"<path d='M-2 2 L2 -2 M0 8 L8 0 M6 10 L10 6' stroke='{colour}' stroke-width='2.2'/></svg>"
    )
    return _data_uri(svg)


def frame_svg(w: float, h: float, inset: float = 20, pid: str = "guilloche") -> str:
    """Full-bleed guilloche border with the paper laid on top and a fine ink keyline."""
    return (
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#{pid})"/>'
        f'<rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" fill="{PAPER}"/>'
        f'<rect x="{inset + 5}" y="{inset + 5}" width="{w - 2 * inset - 10}" height="{h - 2 * inset - 10}" '
        f'fill="none" stroke="{INK}" stroke-width="1"/>'
    )


def stamp_svg(
    cx: float,
    cy: float,
    width: float,
    title: str,
    label: str,
    footnote: str,
    rotate: float = -6,
    colour: str = STAMP,
    label_size: float = 22,
) -> str:
    """A rubber stamp: double rounded border, small title, the label in heavy type, a footnote."""
    pad = 18
    size, lines = fit_text(label, width - 2 * pad, label_size, 14, 800, 2)
    lh = size * 1.1
    height = pad + 14 + 10 + lh * len(lines) + 8 + 14 + pad
    x0, y0 = cx - width / 2, cy - height / 2
    out = [
        f'<g transform="rotate({rotate} {cx:.1f} {cy:.1f})" fill="{colour}" font-family=\'{SANS}\'>',
        f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{width:.1f}" height="{height:.1f}" rx="8" fill="none" '
        f'stroke="{colour}" stroke-width="3"/>',
        f'<rect x="{x0 + 6:.1f}" y="{y0 + 6:.1f}" width="{width - 12:.1f}" height="{height - 12:.1f}" rx="4" '
        f'fill="none" stroke="{colour}" stroke-width="1"/>',
    ]
    y = y0 + pad + 11
    out.append(
        f'<text x="{cx:.1f}" y="{y:.1f}" font-size="13" font-weight="700" text-anchor="middle">{esc(title)}</text>'
    )
    y += 10
    for line in lines:
        y += lh
        out.append(
            f'<text x="{cx:.1f}" y="{y - lh * 0.2:.1f}" font-size="{size}" font-weight="800" text-anchor="middle" '
            f'letter-spacing="-0.01em">{esc(line)}</text>'
        )
    y += 8 + 13
    out.append(
        f'<text x="{cx:.1f}" y="{y:.1f}" font-size="13" font-weight="700" text-anchor="middle">{esc(footnote)}</text>'
    )
    out.append("</g>")
    return "".join(out)
