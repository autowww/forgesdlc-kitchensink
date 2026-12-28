# PPTX UX Bridge

A governed bridge from PowerPoint UX media to Forge Kitchen Sink (KS) implementation choices for responsive Web UI, Electron Studio, mobile web, and native-mobile handoff.

This package lives in the Kitchen Sink repository at [`tools/pptx-ux-bridge/`](.).

## Core decision

**Do not convert a slide into DOM pixels.** A PowerPoint deck is a narrative and spatial authoring surface; it cannot reliably express application state, permissions, keyboard behavior, responsive collapse, data bindings, or target-specific interaction. The canonical artifact is therefore:

```text
proposal.pptx              # visual intent and stakeholder-review media
proposal.ksux.json         # versioned semantic UX contract
```

Both may be generated from the same source model. When only an unannotated PPTX exists, the harness creates a lower-confidence semantic draft and marks decisions for review.

Pipeline: PPTX + optional sidecar → ingest and normalize → KSUX semantic IR → current KS visual registry resolver → target adapter (Web, Electron, mobile web, or native mobile) → implementation plan, prompt, and audit.

## The dual wiki

The upstream package ships wiki pages for semantic authoring and KS target translation. The executable crosswalk is in [`catalog/ks-component-map.json`](catalog/ks-component-map.json); the semantic contract is in [`schema/ksux.schema.json`](schema/ksux.schema.json).

## Target truth

| Target | Reuse level | Boundary |
|---|---:|---|
| Responsive Web UI | Direct | KS layouts, CSS, JS factories, React primitives, and compositions can be used according to the application architecture. |
| Electron Studio | Direct inside renderer | KS supplies tokens and reusable React widgets; Electron window chrome, preload, IPC, and app shell remain in the consumer app repository. |
| Mobile web / PWA | Direct with transformations | Reuse responsive KS controls, offcanvas/mobile navigation, bottom sheets, rails, and stacked workspaces. |
| Native iOS / Android | Semantic only in v1 | Current KS is a web/Electron system, not a native component kit. Preserve the KSUX intent and audit contract, then map to native controls through a separate adapter. |

## Package contents

```text
tools/pptx-ux-bridge/
  schema/     KSUX intermediate-representation and plan JSON Schemas
  catalog/    Machine-readable archetype, component, and target crosswalk
  harness/    Node CLI plus portable Python PPTX-inspection fallback
  prompts/    Reusable prompt preamble and create/update template
  examples/   Annotated semantic input and generated target plans/prompts
  .work/      Default workflow output (gitignored)
  SOURCES.md  KS and Microsoft source basis
  verify.sh   One-command package validation
```

## Quick start

From the Kitchen Sink repository root:

```bash
cd tools/pptx-ux-bridge/harness
npm install  # optional for the all-Node PPTX inspector

# Validate a semantic deck contract
node bin/ksux.mjs validate ../examples/queue-workbench.ksux.json

# Resolve KS choices for a target
node bin/ksux.mjs plan ../examples/queue-workbench.ksux.json \
  --target electron \
  --out ../examples/queue-workbench.electron.plan.json

# Verify deterministic bridge rules
node bin/ksux.mjs audit ../examples/queue-workbench.electron.plan.json

# Produce an implementation/update prompt
node bin/ksux.mjs prompt ../examples/queue-workbench.ksux.json \
  --target mobile-web \
  --mode update \
  --out ../examples/queue-workbench.mobile.prompt.md

# Create a semantic draft from a portable annotated PPTX
node bin/ksux.mjs inspect ./proposal.pptx --out ./proposal.ksux.json

# Run the full multi-target workflow (defaults to tools/pptx-ux-bridge/.work/)
node bin/ksux-workflow.mjs ../examples/queue-workbench.ksux.json
```

Run package verification from `tools/pptx-ux-bridge/`:

```bash
cd tools/pptx-ux-bridge
./verify.sh
```

To verify component hashes against the live checkout rather than the harness fixture registry, pass the current generated registry:

```bash
node harness/bin/ksux.mjs plan proposal.ksux.json \
  --target web \
  --registry docs/design/catalog/visual-registry.generated.json
```

## Recommended production workflow

1. Create or update a KSUX semantic contract first.
2. Generate the presentation and PPTX sidecar from that contract, or annotate a manually edited deck.
3. Resolve component choices against the **current** KS registry, not a copied list.
4. Generate one target plan per surface.
5. Implement compositions before low-level primitives and low-level primitives before one-off controls.
6. Run bridge audit, KS UX audit, accessibility audit, and target-specific interaction tests.
7. Keep source slide/shape identifiers in the implementation plan and pull request evidence.

## Integration position

This package is intentionally a bridge, not a replacement for the KS visual registry or auditor. The registry remains authoritative for stable hashes and active/deprecated status. The generated plan records which KS choice came from which PPTX slide or shape and which target transformation altered it.
