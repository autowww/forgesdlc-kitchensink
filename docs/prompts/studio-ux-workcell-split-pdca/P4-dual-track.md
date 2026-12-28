# P4 — Dual-track campaign glue

**Model:** Composer 2.5  
**Allowlist:** `run-studio-ux-pdca-loop.sh`, `lib/implement_job.py`, `studio_ux_worker.py`

## Plan

When `split_mode` is set, analysis posts jobs, dispatches implement worker (subprocess), waits on `implement-result.json`, advances page queue from gate outcome. Monolith `--phase full` unchanged.

**Success:** Paper campaign with mock GPT produces job + result + updated `campaign-summary.json`.

## Do

1. Wire `launch_pack.split_mode` and `dispatch_implement` in UX runner.
2. After each job, wait for `implement-result.json` (timeout → HITL).
3. Use implement gates for page advance in split mode.

## Check

```bash
cd forge-workcells && python3 -m pytest tests/test_studio_ux_split_e2e.py -q
```

## Adjust

- Do not break `studio_ux_pdca_worker` monolith path.
