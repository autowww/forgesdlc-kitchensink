"""UX interface spokes hub — dual wiki plus the Lenses as-is / to-be summary."""
from __future__ import annotations

import json
from pathlib import Path

PAGE = {
    "slug": "ux-interface",
    "title": "UX Interface",
    "intro": "Describe a whole application once, then read it on web, desktop, and mobile.",
    "family": "Patterns",
    "layout": "showcase",
    "order": 8,
    "toc": [
        ("sec-intro", "Overview"),
        ("sec-spokes", "Spokes"),
        ("sec-theme", "Theme"),
        ("sec-lenses", "Lenses"),
        ("sec-cli", "Checker"),
    ],
}

_REPO = Path(__file__).resolve().parents[2]
_TO_BE = _REPO.parent / "forge-lenses" / "docs" / "design" / "ux-interface" / "lenses-studio.to-be.json"


def _theme_table() -> str:
    light = {
        "bg": "#f8fafc",
        "surface": "#ffffff",
        "text": "#0b1220",
        "muted": "#334155",
        "accent": "#b45309",
        "border": "#cbd5e1",
    }
    dark = {
        "bg": "#070b12",
        "surface": "#111827",
        "text": "#f8fafc",
        "muted": "#cbd5e1",
        "accent": "#fbbf24",
        "border": "#334155",
    }
    if _TO_BE.is_file():
        data = json.loads(_TO_BE.read_text(encoding="utf-8"))
        colors = (data.get("theme") or {}).get("colors") or {}
        found_light = colors.get("light") or {}
        found_dark = colors.get("dark") or {}
        if found_light.get("bg") and found_light.get("text"):
            light = {**light, **{k: str(v) for k, v in found_light.items()}}
        if found_dark.get("bg") and found_dark.get("text"):
            dark = {**dark, **{k: str(v) for k, v in found_dark.items()}}
    rows = []
    for role in ("bg", "surface", "text", "muted", "accent", "border"):
        rows.append(
            f"<tr><td>{role}</td><td><code>{light[role]}</code></td><td><code>{dark[role]}</code></td></tr>"
        )
    return "".join(rows)


def _lenses_summary() -> str:
    fallback_rail = ["Requirements", "Agents", "Repos", "Ship"]
    fallback_panels = ["Spec", "Breakdown", "Agent", "Evidence", "Ship"]
    rail = list(fallback_rail)
    panels = list(fallback_panels)
    if _TO_BE.is_file():
        data = json.loads(_TO_BE.read_text(encoding="utf-8"))
        shell = data.get("shell") or {}
        found = [str(item.get("label") or "") for item in shell.get("rail") or []]
        if found:
            rail = found
        for obj in shell.get("objects") or []:
            if obj.get("id") == "requirement":
                found_panels = [str(p.get("label") or "") for p in obj.get("panels") or []]
                if found_panels:
                    panels = found_panels
                break
    rail_html = "".join(f"<li>{label}</li>" for label in rail)
    panel_html = "".join(f"<li>{label}</li>" for label in panels)
    return f"""\
<ul>{rail_html}</ul>
<p class="mb-1">A requirement opens to:</p>
<ul class="mb-0">{panel_html}</ul>
"""


def render() -> str:
    lenses = _lenses_summary()
    theme_rows = _theme_table()
    return f"""\
<div class="forge-callout forge-callout-cyan mb-4" id="sec-intro">
  <p class="callout-label mb-1">Dual-wiki</p>
  <p class="mb-0">Wiki A is <code>docs/design/ux-interface/01-authoring.md</code>.
  Wiki B is <code>docs/design/ux-interface/02-spokes.md</code>.
  Machine contract: <code>ks.interface/1</code>.
  Slide decks stay <code>.ksux.json</code>.</p>
</div>

<section id="sec-spokes" class="ks-section">
  <h2 class="ks-section-title">Spokes</h2>
  <div class="table-responsive">
    <table class="table table-sm forge-support">
      <thead><tr><th>Spoke</th><th>Reading</th></tr></thead>
      <tbody>
        <tr><td>web</td><td>Responsive browser</td></tr>
        <tr><td>desktop</td><td>Electron renderer. Same information architecture as web.</td></tr>
        <tr><td>mobile</td><td>Stacked mobile web. Requirement panels are one step at a time.</td></tr>
      </tbody>
    </table>
  </div>
  <p class="mb-0"><a href="../docs/design/ux-interface/01-authoring.md">Wiki A</a>
  · <a href="../docs/design/ux-interface/02-spokes.md">Wiki B</a></p>
</section>

<section id="sec-theme" class="ks-section">
  <h2 class="ks-section-title">Theme</h2>
  <p>Every <code>ks.interface/1</code> file names two palettes. Modes are light and dark. The same colors apply on web, desktop, and mobile.</p>
  <div class="table-responsive">
    <table class="table table-sm forge-support">
      <thead><tr><th>Role</th><th>Light</th><th>Dark</th></tr></thead>
      <tbody>
        {theme_rows}
      </tbody>
    </table>
  </div>
  <p class="forge-support mb-0">The checker rejects a gray canvas. Body text must clear 7:1 against the canvas. Muted text must clear 4.5:1.</p>
</section>

<section id="sec-lenses" class="ks-section">
  <h2 class="ks-section-title">Lenses</h2>
  <p>As-is rail: Home, Work, Projects, Deploy. Home is a launcher. Agent runtime sits in Settings.</p>
  <p class="mb-1">To-be rail:</p>
  {lenses}
  <p class="forge-support mb-0">Source: <code>forge-lenses/docs/design/ux-interface/</code>. These files describe the interface. They do not render Studio.</p>
</section>

<section id="sec-cli" class="ks-section">
  <h2 class="ks-section-title">Checker</h2>
  <pre class="forge-code"><code>node tools/ux-interface/bin/check-interface.mjs --self-test
node tools/ux-interface/bin/check-interface.mjs --as-is app.as-is.json --to-be app.to-be.json</code></pre>
</section>
"""
