# P6 — Deprecate monolith

**Model:** Composer 2.5  
**Allowlist:** `studio_ux_pdca_runner.py`, `studio-ux-pdca-worker.md`, `.cursor/rules/forge-studio-ux-*.mdc`, `forge-cdp-manager/docs/STUDIO-UX-PDCA-FLOWS.md`, `forge-market/docs/handbook/operator/studio-ux-pdca.md`, `forge-agents/packages/studio_ux_notify/**`

## Plan

Tombstone `studio_ux_pdca_worker`; split Cursor rules; update handbooks; rebuild platform docs.

**Success:** CLI without `FORGE_STUDIO_UX_MONOLITH=1` refuses monolith; catalog marks deprecated.

## Do

1. Wrapper in `run_studio_ux_pdca_worker` with deprecation stderr + escape hatch.
2. Mark `studio-ux-pdca-worker.md` deprecated; point to split workers.
3. Split `.cursor/rules/forge-studio-ux-pdca-runner.mdc` into analysis + implement rules.
4. Update FM handbook, KS README, CDP flows doc.
5. Align `forge_studio_ux_notify.messages` with implement builders.
6. Rebuild forge-platform-website.

## Check

```bash
grep -q Deprecated forge-platform/docs/workcells/studio-ux-pdca-worker.md
grep -q studio_ux_worker forge-platform/docs/workcells/workcell-catalog.md
```

## Adjust

- Keep `FORGE_STUDIO_UX_MONOLITH=1` for one release cycle rollback.
