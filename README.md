# forgesdlc-kitchensink

Shared design system for ForgeSDLC documentation sites.

**Git / branching (Forge Team tier):** [`docs/GIT-WORKFLOW.md`](docs/GIT-WORKFLOW.md).

## Canonical documentation shell

**For generated static documentation pages, treat the Kitchen Sink showcase as the single source of truth for HTML structure.**

- **Layout:** [`showcase_page`](components/layouts.py) — sticky site header, `forge-sidebar` left rail, main `doc-content`, optional right-rail `forge-toc`.
- **Assets:** [`forge-theme.css`](css/forge-theme.css) + [`forge-theme.js`](js/forge-theme.js) (paths are typically copied into your site’s `assets/` during build). Forge Fleet’s `/admin/` also loads [`forge-fleet-admin.css`](css/forge-fleet-admin.css) (overview tiles, charts, trend UI) from the same `kitchensink/css/` tree when served via `/admin/ks/css/…`.
- **Composition reference:** [`generator/build-showcase.py`](generator/build-showcase.py) — `_render_page()` builds the `common` kwargs and calls `showcase_page(body_html=..., toc_html=..., **common)` for the default `layout` path. **Copy that call shape** in other generators rather than inventing parallel page shells.

Other layouts in `layouts.py` (`handbook_page`, `product_page`, `chapter_page`, `landing_page`, `gallery_page`, `split_page`, …) remain for **existing sites and special cases** (home/hero, card grids, split demos, legacy handbooks). **New** cross-project doc output should target **`showcase_page`** unless you have a hard requirement for a different shell.

### Using `showcase_page` in your generator

Minimal pattern (adjust paths for your repo layout):

```python
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "kitchensink" / "components"))

from layouts import showcase_page

sidebar_html = """<div class="nav-rail">
  <a class="doc-sidebar-link" href="index.html">Home</a>
</div>"""

body_html = "<p class=\"forge-support\">Your Markdown → HTML body.</p>"

toc_html = ""  # or right-rail links: '<a class="nav-link" href="#sec-1">Section</a>'

html = showcase_page(
    browser_title="My Page — My Site",
    brand_name="My Site",
    brand_subtitle="Docs",
    page_title="My Page",
    breadcrumb_html='<nav aria-label="breadcrumb"><ol class="breadcrumb mb-1">...</ol></nav>',
    sidebar_html=sidebar_html,
    offcanvas_html="",  # often same as sidebar_html
    body_html=body_html,
    toc_html=toc_html,
    footer_html="<footer>...</footer>",
    extra_css="",
    extra_js=["assets/showcase.js"],  # optional; KS showcase uses this for modals/diagrams
    theme_css_href="assets/forge-theme.css",
    theme_js_href="assets/forge-theme.js",
)
```

This mirrors the `common` dict and `showcase_page(...)` invocation in `build-showcase.py` (`_render_page`, default branch).

### Migration (other repositories)

Converging **existing** generators to this shell is **separate work** (not required to use this repo):

| Project | Generator | Direction |
|---------|-----------|-----------|
| **forgesdlc** | `generator/build-site.py` | Prefer `showcase_page` over `product_page` where a doc-style shell fits; keep `landing_page` for true marketing/hero pages if needed. |
| **blueprints-website** | `generator/build-handbook.py` | Align handbook HTML with `showcase_page` where feasible; `handbook_page` may remain until migrated. |

## Contents

| Directory | Purpose |
|-----------|---------|
| `css/` | Theme stylesheets — `forge-theme.css` (blueprints), `forgesdlc-theme.css` (forgesdlc.com), `docs-theme.css` (shared docs) |
| `js/` | Client-side scripts — navigation, portal, theme logic |
| `components/` | Python UI component library — atomic HTML renderers, page layouts, HTML transforms |
| `assets/svg/` | Diagram **type templates** only (Forge palette); content diagrams live in each project |
| `generator/` | `build-showcase.py` — Kitchen Sink **showcase** mini-site into `showcase/` (gitignored); `ks_assets.py` — copy theme/JS/SVG into consumer `website/assets/` (forgesdlc.com, blueprints handbook) |
| `museum/studio/` | **Lenses Studio (static museum)** — prebuilt SPA from [forge-lenses](https://github.com/autowww/forge-lenses) `lenses-enterprise/` (`npm run build:museum`); not produced by `build-showcase.py`. |
| `museum/museum-data/` | **Read-only JSON** served as `/studio/museum-data/*.json` to satisfy Studio `GET /api/…` in museum mode. Edit to change demo content; see [`museum/README.md`](museum/README.md). |
| `forge-autodoc/` | Markdown → static handbook HTML (`python3 -m forge_autodoc`); consumed by **blueprints-website** and **forgesdlc** via `kitchensink/forge-autodoc` (no separate submodule) |
| `react/` | Optional React primitives — e.g. **`WorkspaceLensControl`**; consumed by **Lenses Studio** via `npm run sync-kitchensink-react` in `forge-lenses/lenses-enterprise` (see `react/README.md`) |
| `docs/tools/` | Cursor workflow for the UX auditor — [`forge-website-ux-auditor-cursor.md`](docs/tools/forge-website-ux-auditor-cursor.md) |
| `docs/prompt-packs/` | **Site UX prompt packs** — per-product narrative and hero guidance; see [`docs/prompt-packs/README.md`](docs/prompt-packs/README.md) |
| `docs/design/` | **Forge Enterprise UI** ([`forge-enterprise-ui.md`](docs/design/forge-enterprise-ui.md)) — theme packs (`fs_pack`) and static sites; **Lenses Studio shell** ([`lenses-studio-shell.md`](docs/design/lenses-studio-shell.md)) — Electron window, `/studio/` SPA, `/__ks/` reuse; **Forge enterprise AI website standard** ([`forge-enterprise-ai-website-standard.md`](docs/design/forge-enterprise-ai-website-standard.md); **[v2 addendum — homepage shell](docs/design/forge-enterprise-ai-website-standard-v2-addendum.md)**) — public-site copy, IA, trust model, handbook-vs-landing rules; **Forge enterprise app UX standard** ([`forge-enterprise-app-ux-standard.md`](docs/design/forge-enterprise-app-ux-standard.md)) — operator Studio SPAs, ENT.APP.01–10, Studio UX PDCA (`DET.STUDIO.*`); **ENT.APP YAML contracts** ([`enterprise-app/README.md`](docs/design/enterprise-app/README.md)) |
| `tools/website-ux-auditor/` | **Forge Website UX Auditor** — Node + Playwright heuristic audit → `.cursor/plans/forge-ux-remediation/`; see [`README.md`](tools/website-ux-auditor/README.md), [`FORGE_SITE_COMMANDS.md`](tools/website-ux-auditor/FORGE_SITE_COMMANDS.md) |
| `tools/pptx-ux-bridge/` | **PPTX–UX bridge** — dual-wiki maintainer specs (`docs/design/pptx-ux-bridge/`), KSUX machine contract, PPTX generate/inspect/plan CLI; verify with `cd tools/pptx-ux-bridge && ./verify.sh`; showcase hub [`pptx-ux-bridge.html`](showcase/pptx-ux-bridge.html) (hash `wKG`) |
| `tools/ux-interface/` | **Interface spokes** — dual wiki (`docs/design/ux-interface/`), `ks.interface/1` JSON for web, desktop, and mobile, with a required light and dark palette; checker `node tools/ux-interface/bin/check-interface.mjs`; showcase hub [`ux-interface.html`](showcase/ux-interface.html) (hash `Uxi`) |

## Kitchen Sink showcase

From the repo root:

```bash
python3 generator/build-showcase.py
```

Open `index.html` in a browser (it redirects to `showcase/index.html`). For reliable diagram previews and modals, serve over HTTP, e.g. `python3 -m http.server` then visit `http://localhost:8000/showcase/index.html`.

**Interactive `react-primitives-live.html`:** this page loads sample JSON with normal `GET` requests. Build the Vite bundle, then the showcase (so `showcase/data/react-primitives/` and `showcase/assets/react-primitives-demo.js` exist). Details: `showcase-react-app/README.md`.

```bash
(cd showcase-react-app && npm ci && npm run build) && python3 generator/build-showcase.py
```

The legacy `test.html` is a redirect to the same entry point.

### Lenses Studio static museum (`/studio/`)

The hosted Kitchen Sink site also serves a **read-only** build of **Lenses Studio** at **`/studio/`**. The SPA lives under **`museum/studio/`**; **`GET /api/…`** is satisfied by static JSON in **`museum/museum-data/`** (no Python server on Firebase).

- **Not** part of `python3 generator/build-showcase.py` — refresh only when you want to update the museum UI or demo data.
- From this repo root, with a sibling **forge-lenses** checkout:

  ```bash
  ./scripts/rebuild-static-studio-museum.sh
  ```

  Then commit **`museum/studio/`** (and **`museum/museum-data/`** if you changed fixtures). Override the forge-lenses path with **`FORGE_LENSES_ROOT`** if needed.

- **`./scripts/deploy-firebase.sh`** (and **`scripts/stage-dist.sh`**) copy `museum/studio/` → `dist/studio/`, `museum/museum-data/` → `dist/studio/museum-data/`, and mirror `css/`, `js/`, `assets/svg/` into `dist/__ks/`. Details: [`museum/README.md`](museum/README.md).

### Showcase layouts (`generator/build-showcase.py`)

Each page module under `generator/pages/` sets `PAGE["layout"]`, which `_render_page` maps to a layout function in `components/layouts.py`:

| `layout` | Function | Typical use |
|----------|----------|-------------|
| `"showcase"` (default) | `showcase_page` | **Canonical doc shell** — sidebar, main body, optional right-rail ToC. Use for almost all component and token documentation. |
| `"gallery"` | `gallery_page` | Full-width main column (no right ToC). Used by **`diagrams.html`** for the bento diagram catalog. |
| `"landing"` | `landing_page` | Top nav + hero + body, no sidebar. **`index.html`** (home) and **`living-background.html`**. |
| `"split"` | `split_page` | Two-column main (demo left, notes right). **`split-layout.html`** exercises this in the built site; `layout_previews.py` also emits `preview-split.html`. |
| `"listing"` | `listing_page` | Marketing chrome + optional filter sidebar + listing column. **`enterprise-marketing.html`**; `layout_previews.py` emits **`preview-listing.html`**. |

New pages should default to **`showcase`** unless they intentionally need gallery width, a marketing landing shell, a listing hub, or a split main.

## Usage as submodule

```bash
git submodule add <url> kitchensink
```

Then reference styles and components from your generator:

```python
import sys
sys.path.insert(0, "kitchensink/components")
from components import render_card, render_badge
from transforms import enhance_tables
```

CSS is copied to your `website/assets/` during build.

## Blueprint diagram fences (Markdown → HTML)

Handbook and product-site generators run Markdown through HTML transforms that replace fenced blocks with static SVG tiles (Forge palette) and optional click-to-expand legend modals.

**Public fence names (use in blueprint / product Markdown):**

- ` ```blueprint-diagram ` — inline tile (no lightbox)
- ` ```blueprint-diagram-expand ` — tile opens modal with catalog legend when `key:` matches a known template
- ` ```blueprint-diagram-ascii ` — monospace ASCII / box-drawing in the diagram shell; optional `key:` / `alt:` / `caption:` / `expand:` prefix (same modal behavior as SVG when `expand:` is true and `key:` is valid)
- **Enriched flow** — a ` ```blueprint-diagram ` fence (no `src:`) with `node:` / `detail:` / `more:` metadata (plus optional `title:` / `summary:`) renders an HTML step flow with per-step one-liners and an **Expand** flyout for deep-dive text; see [`docs/ascii-to-ks-diagrams.md`](docs/ascii-to-ks-diagrams.md) § Enriched flow fences

**Legacy aliases** (still accepted by transforms): ` ```ks-diagram ` / ` ```ks-diagram-expand `; ASCII: ` ```ks-diagram-ascii `.

Heuristics for picking a `key:` from ASCII intent are documented in [`docs/ascii-to-ks-diagrams.md`](docs/ascii-to-ks-diagrams.md).

**Inline example:**

```markdown
```blueprint-diagram
key: swimlane
alt: Cross-team handoffs
```
```

**Expand example:**

```markdown
```blueprint-diagram-expand
key: linear
alt: End-to-end flow
```
```

**ASCII example:**

```markdown
```blueprint-diagram-ascii
key: linear
alt: Sketch of a linear flow
caption: Optional caption below the figure
+------+     +------+
|  A   | --> |  B   |
+------+     +------+
```
```

**Custom SVG under `assets/`:**

```markdown
```blueprint-diagram-expand
src: svg/my-flow.svg
alt: Program-specific figure
expand: true
```
```

- **Catalog keys** (`linear`, `swimlane`, `sequence`, …) and SVG filenames are defined in [`generator/pages/_diagram_gallery.py`](generator/pages/_diagram_gallery.py) (`_FAMILIES`).
- **Legend text** for the modal is shipped to sites as `ks-diagram-catalog.js` (metadata extracted from the showcase `DIAGRAM_DETAILS` object); keep catalog and templates in sync when you add types.
- The **diagram runtime** is loaded on **showcase** pages only (`diagram-code-examples.html`, diagram parallels)—not on consumer handbook/product builds by default.
- GitHub does not render diagram fences; use the published HTML site or build [`generator/build-showcase.py`](generator/build-showcase.py) locally for live previews.

## Design tokens

Built on Bootstrap 5.3 dark mode. Primary palette:

- Background: `#0A0E17` (deep space)
- Amber accent: `#F59E0B`
- Cyan accent: `#06B6D4`
- Fonts: Proxima Nova Black (display), Open Sans (body / labels), Courier New (code); load Proxima via Adobe Fonts or `@font-face`
