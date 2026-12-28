---
rule_id: AI.APP.CONTROL_TYPE_FIT
lane: ai
title: Control type fit
summary: Wrong primitive for the job — tiles vs table, Fwb vs Swz, inspector vs second page.
source_rule: docs/design/ux-audit/ai-enabled-design-principles.md#ai-app-control-type-fit
---

## Purpose

Judgment overlay when deterministic counts pass but the wrong KS primitive hosts the job. Do **not** cite **`DET.APP.TILE_AFFORDANCE`** for record-set scan jobs — use **`DET.APP.RECORD_SET_TABLE`**.

**Plan:** Name the operator job (scan, ingest, lifecycle, wizard). **Do:** Remount with **`Dtb`/`Fqw`**, **`Swz`**, **`Fwb`**, or **`Foi`** as appropriate. **Check:** One primary primitive matches the job table in assess prompt. **Adjust:** Inspector beside table is one job, not peer regions.

## Related rules

- `DET.APP.RECORD_SET_TABLE`, `DET.APP.LIFECYCLE_NOT_WIZARD`, `DET.STUDIO.JOB_BUDGET`
