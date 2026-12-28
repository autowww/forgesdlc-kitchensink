# P5 — Test gate

**Model:** Composer 2.5  
**Allowlist:** `forge-workcells/tests/test_studio_ux*.py`, `forgesdlc-kitchensink/tools/studio-ux-pdca/lib/test_*.py`

## Plan

Consolidate isolation and paper e2e tests before deprecation.

**Success:** All listed pytest commands exit 0.

## Do

1. Add `test_studio_ux_split_e2e.py` paper handoff test.
2. Run full KS matrix + emit regression suite.
3. Document check commands in KS README.

## Check

```bash
cd forgesdlc-kitchensink/tools/studio-ux-pdca
python3 -m pytest lib/test_emit_validate.py lib/test_matrix_messages.py lib/test_matrix_implement_job.py -q
cd ../../../forge-workcells
python3 -m pytest tests/test_studio_ux_worker.py tests/test_studio_ux_implement_worker.py tests/test_studio_ux_split_e2e.py -q
```

## Adjust

- Fix failures before P6; Grok checkpoint required.
