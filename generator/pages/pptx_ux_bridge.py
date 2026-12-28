"""PPTX UX bridge hub — dual-wiki maintainer corpus + CLI + interface seeds."""
from __future__ import annotations

from pathlib import Path

PAGE = {
    "slug": "pptx-ux-bridge",
    "title": "PPTX UX Bridge",
    "intro": "Semantic PowerPoint authoring and KS target translation.",
    "family": "Patterns",
    "layout": "showcase",
    "order": 8,
    "toc": [
        ("sec-intro", "Overview"),
        ("sec-lanes", "Authoring lanes"),
        ("sec-cli", "CLI"),
        ("sec-seeds", "Interface seeds"),
    ],
}

_REPO = Path(__file__).resolve().parents[2]
_INTERFACES = _REPO / "docs" / "design" / "pptx-ux-bridge" / "interfaces"


def _interface_rows() -> str:
    if not _INTERFACES.is_dir():
        return '<p class="forge-support mb-0">Interface KSUX seeds appear after campaign leaf E01.</p>'
    rows = []
    for path in sorted(_INTERFACES.glob("*.ksux.json")):
        stem = path.stem.removesuffix(".ksux") if path.stem.endswith(".ksux") else path.stem
        job = ""
        try:
            import json

            data = json.loads(path.read_text(encoding="utf-8"))
            screens = data.get("screens") or []
            if screens:
                job = str(screens[0].get("primaryJob") or "")[:120]
        except Exception:
            job = "(validate with ksux validate)"
        pptx_href = f"showcase/pptx/{stem}.pptx"
        rows.append(
            f"""<tr>
  <td><code>{stem}</code></td>
  <td class="forge-support">{job or "—"}</td>
  <td><a href="{pptx_href}">Download PPTX</a></td>
  <td><code>docs/design/pptx-ux-bridge/interfaces/{path.name}</code></td>
</tr>"""
        )
    if not rows:
        return '<p class="forge-support mb-0">No interface KSUX seeds yet.</p>'
    return (
        '<div class="table-responsive"><table class="table table-sm forge-support">'
        "<thead><tr><th>Seed</th><th>Primary job</th><th>PPTX</th><th>KSUX</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )


def render() -> str:
    return f"""\
<div class="forge-callout forge-callout-cyan mb-4" id="sec-intro">
  <p class="callout-label mb-1">Dual-wiki</p>
  <p class="mb-0">Maintainer specs live in <code>docs/design/pptx-ux-bridge/</code>
  (Wiki A semantic authoring, Wiki B KS translation). Machine contract:
  <code>*.ksux.json</code>. Verification: <code>tools/pptx-ux-bridge/verify.sh</code>.</p>
</div>

<section id="sec-lanes" class="ks-section">
  <h2 class="ks-section-title">Authoring lanes</h2>
  <ol class="forge-support">
    <li><strong>Governed generation</strong> — KSUX → PPTX + sidecar (round-trip).</li>
    <li><strong>Tagged PowerPoint</strong> — Office add-in (future); export tags to KSUX.</li>
    <li><strong>Portable annotation</strong> — speaker notes <code>[KSUX]</code> blocks + <code>KSUX::role::id</code> shape names.</li>
    <li><strong>Untagged import</strong> — heuristic inspect with <code>reviewRequired</code>.</li>
  </ol>
  <p class="mb-0"><a href="../docs/design/pptx-ux-bridge/01-pptx-semantic-authoring.md">Wiki A</a>
  · <a href="../docs/design/pptx-ux-bridge/02-ks-target-translation.md">Wiki B</a></p>
</section>

<section id="sec-cli" class="ks-section">
  <h2 class="ks-section-title">CLI</h2>
  <pre class="forge-code"><code>cd tools/pptx-ux-bridge
./verify.sh
node harness/bin/ksux.mjs validate examples/queue-workbench.ksux.json
node harness/bin/ksux.mjs plan examples/queue-workbench.ksux.json --target web
node harness/bin/ksux.mjs generate examples/queue-workbench.ksux.json --out /tmp/deck.pptx
node harness/bin/ksux.mjs from-interface --hash Fqw --out /tmp/Fqw.ksux.json --pptx /tmp/Fqw.pptx</code></pre>
</section>

<section id="sec-seeds" class="ks-section">
  <h2 class="ks-section-title">Interface seeds</h2>
  {_interface_rows()}
</section>
"""
