# P1 — Element protocol

**Model:** Composer 2.5  
**Allowlist:** `forgesdlc-kitchensink/tools/studio-ux-pdca/lib/implement_job.py`, `matrix_messages.py`, `lib/test_matrix_implement_job.py`, `paper_notify.py`

## Plan

Add `IMPLEMENT?` / `IMPLEMENT START` / `IMPLEMENT DONE` builders, job envelope helpers, operator command parsers, paper notify writer, and unit tests.

**Success:** pytest green; random chat does not parse as job; `IMPLEMENT DONE` not parsed as `IMPLEMENT?`.

## Do

1. Create `lib/implement_job.py` with build/write/load job, result, truncate, parse commands.
2. Extend `matrix_messages.py` with implement message builders.
3. Add `paper_notify.py` to append to `element-notify.json`.
4. Add `lib/test_matrix_implement_job.py`.

## Check

```bash
cd forgesdlc-kitchensink/tools/studio-ux-pdca
python3 -m pytest lib/test_matrix_implement_job.py lib/test_matrix_messages.py -q
```

## Adjust

- Keep `forge-agents/packages/studio_ux_notify` aligned in P6 if message shapes change.
