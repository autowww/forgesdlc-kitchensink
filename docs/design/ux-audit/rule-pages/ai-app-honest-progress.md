---
rule_id: AI.APP.HONEST_PROGRESS
lane: ai
title: Honest progress on default lens
summary: Default lens must not perform done — fake percentages, mock completeness, or idle green bars.
source_rule: docs/design/ux-audit/ai-enabled-design-principles.md#ai-app-honest-progress
---

## Purpose

Operators trust progress only when it tracks a real job. Pair with **`DET.APP.PROGRESS_BOUND_TO_JOB`** when DOM shows complete progress while empty/idle.

**Plan:** Compare progress UI to workspace primary state. **Do:** Remount as **`Fao`** bound to job receipts. **Check:** Idle workspace shows no 100% bar. **Adjust:** Use indeterminate state instead of decorative completion.

## Related rules

- `DET.APP.PROGRESS_BOUND_TO_JOB` — deterministic idle + complete bar
- `AI.EMPTY_STATE.USEFULNESS` — empty copy when no job exists
