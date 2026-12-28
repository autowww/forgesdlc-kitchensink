---
hash: "wKG"
name: "PPTX UX bridge showcase"
type: "page"
status: "active"
source_paths:
  - generator/pages/pptx_ux_bridge.py
showcase_url: "https://ks.forgesdlc.com/cases/showcase/pptx-ux-bridge.html"
screenshot_url: "https://ks.forgesdlc.com/cases/showcase/screenshots/wKG.png"
screenshot_status: "planned"
---

# wKG — PPTX UX bridge showcase page

## Identity

- **Hash:** wKG
- **Name:** PPTX UX bridge showcase
- **Type:** page
- **Category:** page
- **Source paths:** `generator/pages/pptx_ux_bridge.py`
- **Showcase URL / status:** https://ks.forgesdlc.com/cases/showcase/pptx-ux-bridge.html (active preview page)
- **Screenshot URL / status:** https://ks.forgesdlc.com/cases/showcase/screenshots/wKG.png — status **planned**

## Purpose

Dual-wiki handbook hub for the KS PPTX–UX bridge: authoring lanes, CLI workflow, interface seeds, and downloadable generated decks under `showcase/pptx/`.

## Expected look

- Cyan dual-wiki callout introduces maintainer docs (`docs/design/pptx-ux-bridge/`) and machine `*.ksux.json` contracts.
- Interface seed table lists hash stem, primary job, PPTX download link, and KSUX path.
- CLI section documents `tools/pptx-ux-bridge/harness/bin/ksux.mjs` subcommands.

## Anatomy

`main#main` content region inside the showcase shell; sections `#sec-intro`, `#sec-lanes`, `#sec-cli`, `#sec-seeds`.

Registry **root_selector:** `main#main`.

## States

- **Default:** stable layout chrome and hub sections visible.
- **Loading / empty:** when no interface seeds exist, `#sec-seeds` shows a short placeholder (not blank silence).
- **Reduced motion:** no decorative motion on this page.

## Variants

Single canonical hub per hash `wKG`; theme packs may restyle tokens but must not remove hash markers or seed table structure.

## Responsive behavior

Seed table uses responsive wrapper; links remain tappable on narrow viewports.

## Accessibility contract

- Section headings follow page TOC order (`sec-intro` … `sec-seeds`).
- Download links include visible text (“Download PPTX”), not icon-only controls.

## Deterministic checks

- Page builds to `showcase/pptx-ux-bridge.html`.
- Root emits `hash="wKG"` and `data-ks-hash="wKG"`.
- Links to maintainer docs under `docs/design/pptx-ux-bridge/`.
- Generated decks resolve as `showcase/pptx/{Hash}.pptx` for composition/layout seeds.

## Enterprise look and feel rules

Maintainer-facing tone: governed authoring lanes, live registry verification, no geometry-as-layout-SoT claims.
