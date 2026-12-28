# PPTX UX bridge — dual-wiki maintainer docs

Governed bridge from PowerPoint UX media to Forge Kitchen Sink (KS) implementation choices for responsive Web UI, Electron Studio, mobile web, and native-mobile handoff.

## Core decision

**Do not convert a slide into DOM pixels.** A PowerPoint deck is a narrative and spatial authoring surface; it cannot reliably express application state, permissions, keyboard behavior, responsive collapse, data bindings, or target-specific interaction. The canonical artifact pairing is:

```text
proposal.pptx              # visual intent and stakeholder-review media
proposal.ksux.json         # versioned semantic UX contract
```

Both may be generated from the same source model. When only an unannotated PPTX exists, the harness creates a lower-confidence semantic draft and marks decisions for review.

Slide decks stay `.ksux.json`. A whole application shell — rail, routes, and an as-is / to-be pair across web, desktop, and mobile — uses [`ks.interface/1`](../ux-interface/README.md). Do not merge the two schemas.

## Dual-wiki layout

This folder holds **maintainer governance** split into two wikis. They are the human-readable contract for the bridge; the executable tool lives separately.

| Wiki | File | Covers |
|------|------|--------|
| **Wiki A** — PPTX semantic authoring | [01-pptx-semantic-authoring.md](01-pptx-semantic-authoring.md) | Decks, slides, speaker notes, shape names, Alt Text, states, actions, responsive intent, and traceability on the **left** side of the bridge: PowerPoint → KSUX semantic IR |
| **Wiki B** — KS target translation | [02-ks-target-translation.md](02-ks-target-translation.md) | Archetype crosswalk, component resolution, target adapters, audit gates, and forbidden patterns on the **right** side: KSUX semantic IR → current KS registry → target plan |
| **Visual fidelity** | [03-pptx-visual-fidelity.md](03-pptx-visual-fidelity.md) | T0–T3 fidelity tiers, visual packs, and how to match reference mockup packs |

**Product decks** (Wiki A/B prose, `.ksux.json`, `.pptx`) belong in each **source repo** under `docs/design/pptx-ux-bridge/<product>/` — not in Kitchen Sink. Example: `forge-market/docs/design/pptx-ux-bridge/market-studio/`. KS ships only the tool and generic composition/layout interface seeds.

Related surfaces (not duplicated here):

| Surface | Role |
|---------|------|
| [tools/pptx-ux-bridge/](../../../tools/pptx-ux-bridge/) | Executable package: harness CLI, schemas, catalog crosswalk, examples, verification |
| [docs/design/catalog/visual-registry.generated.json](../catalog/visual-registry.generated.json) | Authoritative KS hash registry for plan resolution |
| [docs/design/enterprise-app/README.md](../enterprise-app/README.md) | ENT.APP operator UX contracts that bridge plans must satisfy |
| Showcase / consumer sites | Generated HTML with KS hash markers — not the authoring source of truth |

The machine-readable crosswalk is in [`tools/pptx-ux-bridge/catalog/ks-component-map.json`](../../../tools/pptx-ux-bridge/catalog/ks-component-map.json). The semantic contract schema is in [`tools/pptx-ux-bridge/schema/ksux.schema.json`](../../../tools/pptx-ux-bridge/schema/ksux.schema.json).

## Bridge flow (numbered)

1. Ingest PPTX and optional sidecar; normalize to KSUX semantic IR.
2. Resolve choices against the **current** KS visual registry.
3. Adapt per target (web, Electron, mobile web, native mobile).
4. Emit implementation plan, prompt, and audit artifacts.

## Target truth

| Target | Reuse level | Boundary |
|---|---:|---|
| Responsive Web UI | Direct | KS layouts, CSS, JS factories, React primitives, and compositions per application architecture |
| Electron Studio | Direct inside renderer | KS tokens and React widgets; Electron chrome, preload, IPC, and shell stay in the consumer app |
| Mobile web / PWA | Direct with transformations | Offcanvas, bottom sheets, rails, stacked workspaces — transform rather than shrink |
| Native iOS / Android | Semantic only in v1 | Preserve KSUX intent and audit contract; map to native controls through a separate adapter |

## Quick start (CLI)

From repo root:

```bash
cd tools/pptx-ux-bridge
./verify.sh

# Validate a semantic deck contract
node harness/bin/ksux.mjs validate examples/queue-workbench.ksux.json

# Resolve KS choices for a target
node harness/bin/ksux.mjs plan examples/queue-workbench.ksux.json \
  --target electron \
  --registry ../../docs/design/catalog/visual-registry.generated.json \
  --out examples/generated/queue-workbench.electron.plan.json
```

Composer entry points: `.cursor/commands/ksux-from-pptx.md`, `ksux-plan-all.md`, `ksux-audit.md`, `ksux-bootstrap.md`. Generated workflow output defaults to `tools/pptx-ux-bridge/.work/<deck-stem>/`.

## Recommended production workflow

1. Create or update a KSUX semantic contract first (Wiki A).
2. Generate the presentation and PPTX sidecar from that contract, or annotate a manually edited deck.
3. Resolve component choices against the **current** KS registry, not a copied list (Wiki B).
4. Generate one target plan per surface.
5. Implement compositions before primitives; run bridge audit, KS UX audit, accessibility audit, and target interaction tests.
6. Keep source slide/shape identifiers in the implementation plan and pull request evidence.

## PDCA adoption

Implementation leaves: [docs/prompts/ks-pptx-ux-pdca/](../../prompts/ks-pptx-ux-pdca/). Cursor runner: `.cursor/rules/ks-pptx-ux-pdca.mdc`.
