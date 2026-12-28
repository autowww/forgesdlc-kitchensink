# P3 — Implement workcell

**Model:** Composer 2.5  
**Allowlist:** `run-studio-ux-implement.sh`, `forge-workcells/**/studio_ux_implement_worker.py`, `cli.py`, `tests/test_studio_ux_implement_worker.py`

## Plan

Implement-only loop from `implement-job.json`; `studio_ux_implement_worker`; composer-2.5 default unchanged.

**Success:** Implement worker writes `implement-result.json`; never calls `assess-page-gpt.py`.

## Do

1. Add `--phase implement` path in loop or dedicated shell wrapper.
2. Add `studio_ux_implement_worker.py` + CLI + tests.
3. Paper mode: `SKIP_CURSOR_AGENT=1` still writes result envelope.

## Check

```bash
cd forge-workcells && python3 -m pytest tests/test_studio_ux_implement_worker.py -q
grep -q 'composer-2.5' forgesdlc-kitchensink/tools/studio-ux-pdca/run-cursor-pdca.sh
```

## Adjust

- Reject requests missing `job_path` or `cycle_dir`.
