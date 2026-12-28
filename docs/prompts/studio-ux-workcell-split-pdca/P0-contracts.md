# P0 — Contracts and prompt pack

**Model:** Composer 2.5  
**Allowlist:** `forge-platform/schemas/studio_ux_implement_*.schema.json`, `forge-platform/docs/workcells/studio-ux-*.md`, `forge-platform/docs/workcells/workcell-catalog.md`, `forgesdlc-kitchensink/docs/prompts/studio-ux-workcell-split-pdca/*`

## Plan

Land schemas, catalog stubs, Element grammar, and this prompt pack.

**Success:** JSON schemas validate; catalog lists `studio_ux_worker` and `studio_ux_implement_worker`; prompt pack has P0–P6 files.

## Do

1. Add `studio_ux_implement_job.v1` and `studio_ux_implement_result.v1` schemas + samples.
2. Extend `studio_ux_cycle.v1` with `phase` and implement artifact paths.
3. Add worker docs and Element protocol page.
4. Update workcell catalog (keep monolith listed as deprecated).
5. Write P1–P6 Composer prompts.

## Check

```bash
test -f forge-platform/schemas/studio_ux_implement_job.v1.schema.json
test -f forge-platform/docs/workcells/studio-ux-element-protocol.md
grep -q studio_ux_worker forge-platform/docs/workcells/workcell-catalog.md
```

## Adjust

- Do not remove `studio_ux_pdca_worker` from catalog until P6.
