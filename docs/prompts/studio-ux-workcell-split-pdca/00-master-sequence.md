# Studio UX workcell split — master sequence

Orchestrator: high-tier main (Grok) between Composer phases. Do **not** edit this file during execution.

## Campaign goal

Split `studio_ux_pdca_worker` into `studio_ux_worker` (analysis) and `studio_ux_implement_worker` (implementation) with Element handoff and paper-mode tests. Deprecate the monolith last.

## Phase order

| Phase | Composer prompt | Gate before next |
|-------|-----------------|------------------|
| P0 | [P0-contracts.md](P0-contracts.md) | Schemas + catalog stubs + Element grammar doc |
| P1 | [P1-element-protocol.md](P1-element-protocol.md) | `test_matrix_implement_job.py` green |
| P2 | [P2-ux-worker.md](P2-ux-worker.md) | Analysis loop never invokes Cursor |
| P3 | [P3-implement-worker.md](P3-implement-worker.md) | Implement loop never calls GPT assess |
| P4 | [P4-dual-track.md](P4-dual-track.md) | Paper campaign handoff e2e |
| P5 | [P5-test-gate.md](P5-test-gate.md) | Full pytest suites green |
| P6 | [P6-deprecate.md](P6-deprecate.md) | Monolith wrapper + docs tombstone |

## Model policy

- **Grok:** plan, review checkpoints, unlock next phase.
- **Composer 2.5** (standard, not `-fast`): each P1–P6 implementation prompt.

## Shared template

Composer phases use [_prompt-template.md](_prompt-template.md).
