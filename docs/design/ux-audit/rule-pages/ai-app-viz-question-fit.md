---
rule_id: AI.APP.VIZ_QUESTION_FIT
lane: ai
title: Visualization question fit
summary: Chart topology matches the analytical question on the page.
source_rule: docs/design/ux-audit/ai-enabled-design-principles.md#ai-app-viz-question-fit
---

## Purpose

Judgment when the visualization type does not answer the stated operator question (time series vs exposure matrix vs rank table). No new DET — cite this AI rule with evidence from screenshot + axis labels.

**Plan:** State the analytical question from H1/lead. **Do:** Swap chart type or add table/heatmap companion. **Check:** A reviewer can map question → viz in one sentence. **Adjust:** Do not flag generic polish when the topology is correct but styling is weak.

## Related rules

- `AI.DASHBOARD.ACTIONABILITY_PRIORITY` — actionability vs vanity metrics
- `DET.STUDIO.MECHANISM_LEAD` — outcome-led copy for chart titles
