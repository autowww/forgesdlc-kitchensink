# PPTX visual fidelity — tiers and visual packs

## Why generated decks can look “generic”

The bridge has two jobs that pull in opposite directions:

1. **Semantic contract** — every shape must map to KSUX roles, hashes, and round-trip metadata.
2. **Stakeholder mockup** — slides must read like the hand-built packs (`ecosystem-pack-v2/source/build_mockups.js`, GPT Pro wireframe briefings).

Early generator output prioritized (1): labeled regions and hash chips. Reference packs prioritize (2): dozens of domain-specific cards, stage colors, arrows, and real copy density per slide.

Neither is wrong — they are **different fidelity tiers**.

## Fidelity tiers

| Tier | Name | What you get | When to use |
|---|---|---|---|
| **T0** | Region cards | `KSUX::<role>::<id>` boxes + hash chip | Draft KSUX, quick validation |
| **T1** | Archetype wireframes | Shell + table + inspector + Svc pills (`pptx_layouts.py`) | Operator app decks from `.ksux.json` |
| **T2** | Visual pack templates | Ported mockup grammars (ecosystem stage map, pull-through matrix, …) | Product proposal decks that must match a reference pack |
| **T2.5** | DOM trace lane | Viewport layout traced from live Studio → PPTX rectangles, hash chips, labels (no PNG embed) | Product decks schematically aligned to running UI |
| **T2.6** | PNG capture lane | Viewport PNGs embedded in slides (optional; not default for FM) | Quick visual reference only |
| **T3** | Tagged / manual PPTX | Lane B/C authoring; GPT Pro or designer-drawn slides | Highest polish; import via harness |

**Current default generation is T1.** Your ecosystem and GPT Pro examples are **T2–T3**.

## Visual packs

Set on the KSUX deck:

```json
"deck": {
  "visualPack": "enterprise-san"
}
```

| `visualPack` | Shell | Reference source |
|---|---|---|
| `enterprise-san` (default) | Horizontal **San** app nav, **Frh** page header, dark enterprise tokens | `ForgeStudioAppNav`, GPT Pro PPTX brief |
| `forge-market-studio` | Light Studio shell + product composers (watchlist tree, compare chart, company Cap, Foi viewer, wiki ASCII) | `forge-market/studio-ui`, `AppNav.tsx`, `TickersPage.tsx`, `CompanyPage.tsx` |
| `ecosystem-pack-v2` | Vertical sidebar + view/depth pills + stage-colored cards | `forge-market/docs/design/ecosystem-pack-v2/source/build_mockups.js` |

Per-screen overrides: `"visualTemplate": "ecosystem-overview"` on a screen (T2 composers in `pptx_visual_packs.py`).

## Closing the gap (maintainer checklist)

1. **Pick the tier explicitly** in Wiki A — do not expect T1 output to match T2 ecosystem slides without a `visualTemplate`.
2. **Port mockup functions, not screenshots** — translate `addShell`, `addCard`, `addStageHeader` from PptxGenJS into Python primitives; keep KSUX shape names on every group root.
3. **Use real nav labels and copy** from the product repo (`AppNav.tsx`, handbook operator pages).
4. **Stamp control captions** under each primitive: `Dtb · data table · ENT.APP.05`.
5. **Golden comparison** — keep reference `.pptx` beside generated output; diff shape counts and spot-check one slide per archetype.
6. **Product location** — high-fidelity product decks live under `docs/design/pptx-ux-bridge/<product>/` in the source repo; regenerate with that repo’s script.

## DOM trace lane (T2.5 — default for Forge Market)

Use **rendered KS control geometry from real Studio pages**, emitted as **PPTX frames and labels** (not screenshots):

1. **Trace** — Playwright records viewport bounding boxes for `[data-ks-hash]` roots and key studio regions → `pages/{slug}/layout.json`.
2. **Map** — `screenshot-map.json` maps KSUX `screen.id` → pack slug.
3. **Compose** — `generate_pptx.py --render-mode hybrid` draws scaled rectangles + hash chips + labels; falls back to T1 schematic wireframes when layout is missing.
4. **Coverage loop** — `capture-coverage.json` reports `layoutMissing`; re-run trace until `--render-mode trace` passes.

PNG embed remains available as `--render-mode capture` only.

### Forge Market Studio commands

```bash
# Trace layouts from live Studio + hybrid wireframe PPTX (default)
cd forge-market && ./scripts/generate-market-studio-pptx-capture.sh --trace-only

# Full capture (PNG + layout) then compose
cd forge-market && ./scripts/generate-market-studio-pptx-capture.sh --capture

# Schematic-only (no live Studio)
cd forge-market && ./scripts/generate-market-studio-pptx-ux.sh
```

Product artifacts: `forge-market/docs/design/pptx-ux-bridge/market-studio/market-studio.pptx`, `screenshot-map.json`, `capture-coverage.json`.

## Commands

```bash
# Kitchen Sink bridge verify
cd tools/pptx-ux-bridge && ./verify.sh

# Forge Market Studio deck (calls KS generator)
cd forge-market && ./scripts/generate-market-studio-pptx-ux.sh
```

## Related

- [01-pptx-semantic-authoring.md](01-pptx-semantic-authoring.md) — Wiki A contract
- [GPT Pro PPTX guidelines](../../prompts/gpt-pro-ux-findings-guidelines-pptx.md) — wireframe drawing rules
- `forge-market/docs/design/ecosystem-pack-v2/design/visual-system.md` — stage colors and view grammars
