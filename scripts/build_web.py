"""Build web/index.html: the offline drag-and-drop viewer.

The viewer shares its CSS and fonts with the HTML report and opens with the
bundled example report (examples/output/report.json) already loaded.

    PYTHONPATH=src python scripts/build_web.py          # write web/index.html
    PYTHONPATH=src python scripts/build_web.py --check  # exit 1 if it is stale
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from churn_autopsy.render_html import base_css  # noqa: E402
from churn_autopsy.theme import font_face_css  # noqa: E402

TEMPLATE = ROOT / "scripts" / "viewer_template.html"
EXAMPLE = ROOT / "examples" / "output" / "report.json"
OUT = ROOT / "web" / "index.html"


def embed_json(data: object) -> str:
    """JSON that is safe inside a <script type="application/json"> element."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build() -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return (
        html.replace("/*@FONTS@*/", font_face_css(mono=True))
        .replace("/*@BASE_CSS@*/", base_css())
        .replace("/*@EXAMPLE_JSON@*/", embed_json(example))
    )


def main(argv: list[str]) -> int:
    html = build()
    if "--check" in argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != html:
            print("web/index.html is stale: run PYTHONPATH=src python scripts/build_web.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(html) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
