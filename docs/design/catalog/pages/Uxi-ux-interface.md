---
hash: "Uxi"
name: "UX interface spokes"
type: "page"
status: "active"
source_paths:
  - generator/pages/ux_interface.py
showcase_url: "https://ks.forgesdlc.com/cases/showcase/ux-interface.html"
screenshot_url: "https://ks.forgesdlc.com/cases/showcase/screenshots/Uxi.png"
screenshot_status: "planned"
---

# Uxi — UX interface spokes

## Identity

- **Hash:** Uxi
- **Name:** UX interface spokes
- **Type:** page
- **Source paths:** `generator/pages/ux_interface.py`
- **Showcase URL:** https://ks.forgesdlc.com/cases/showcase/ux-interface.html
- **Screenshot:** planned

## Purpose

Handbook hub for `ks.interface/1`: the three spokes, the required light and dark palettes, the checker, and the Lenses as-is / to-be summary. Wiki A and Wiki B stay in `docs/design/ux-interface/`.

## Expected look

- Cyan dual-wiki callout names Wiki A, Wiki B, and the JSON schema id.
- Spokes table lists web, desktop, and mobile with one sentence each.
- Theme section is a table of light and dark hex roles: bg, surface, text, muted, accent, border. Light text is `#0b1220` on `#f8fafc`. Dark text is `#f8fafc` on `#070b12`.
- Lenses section shows the as-is rail and the to-be rail plus the five requirement panels.
- Checker section shows the two `check-interface.mjs` commands.

## Anatomy

`main#main` inside the showcase shell. Sections `#sec-intro`, `#sec-spokes`, `#sec-theme`, `#sec-lenses`, `#sec-cli`.

Registry **root_selector:** `main#main`.

## States

- **Default:** hub sections visible, including the Lenses rail labels.
- **Missing Lenses file:** the Lenses section still shows Requirements, Agents, Repos, Ship and the five panels.
- **Reduced motion:** no decorative motion on this page.

## Accessibility contract

- Section headings follow the page TOC order.
- The spokes table has a header row.
- Wiki links use the visible text Wiki A and Wiki B.

## Deterministic checks

- Built `ux-interface.html` contains `hash="Uxi"` and `data-ks-hash="Uxi"`.
- The page text includes `web`, `desktop`, and `mobile`.
- The page text includes `#0b1220` and `#f8fafc`.
- The page links to `01-authoring.md` and `02-spokes.md`.
