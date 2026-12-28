# KS PPTX–UX Bridge — master sequence

**Goal:** PPTX + dual-wiki as human SoT; KSUX as machine SoT; live registry for hashes; reverse-generate decks from contracts + ENT.APP.

**Repo:** `forgesdlc-kitchensink` only. Branch: `feature/pptx-ux-bridge`.

**Package source:** `/home/lzvyahin/Downloads/ks-pptx-ux-bridge-cursor-composer-2.5.zip`

**Default registry:** `docs/design/catalog/visual-registry.generated.json`

## Authority

- PPTX = narrative / stakeholder review / what the interface should do
- KSUX = semantic contract (round-trip with PPTX)
- Live registry = hash lifecycle
- Geometry = evidence only

## Forbidden (all leaves)

- No Mermaid
- No Fleet UX profile
- No zip installer into KS
- No inventing hashes (allocator in B04)
- No consumer submodule bumps
- Cursor rules: `alwaysApply: false` only

## ORDER

See [ORDER.txt](ORDER.txt). Campaign complete when **F03** Check is green.

## Phase map

| Wave | Leaves | Deliverable |
|------|--------|-------------|
| A | A00–A05 | Tool vendored + verify + live registry |
| B | B01–B05 | Dual-wiki + Cursor + showcase hub |
| C | C01–C04 | python-pptx generate + round-trip |
| D | D01–D04 | from-interface + wiki slides + Fqw golden |
| E | E01–E04 | Seed KSUX + showcase/pptx + drift check |
| F | F01–F03 | CI + docs + consistency gate |
