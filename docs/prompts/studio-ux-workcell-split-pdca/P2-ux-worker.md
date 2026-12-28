# P2 — UX analysis workcell

**Model:** Composer 2.5  
**Allowlist:** `run-studio-ux-pdca-loop.sh`, `run-studio-ux-analysis.sh`, `forge-workcells/**/studio_ux_worker.py`, `cli.py`, `tests/test_studio_ux_worker.py`

## Plan

Add `--phase analysis` to the KS loop; `studio_ux_worker` runner; tests proving Cursor is never invoked.

**Success:** `forge-workcells run --workcell studio_ux_worker` writes `implement-job.json` and does not call `run-cursor-pdca.sh`.

## Do

1. Add `--phase analysis|implement|full` to loop script.
2. Analysis phase stops after posting implement jobs (paper or Matrix).
3. Add `studio_ux_worker.py` + CLI branch + tests.

## Check

```bash
cd forge-workcells && python3 -m pytest tests/test_studio_ux_worker.py -q
```

## Adjust

- Default `--phase full` preserves monolith until P6.
