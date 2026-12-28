---
rule_id: DET.APP.RECORD_SET_TABLE
lane: deterministic
title: App record set table
summary: Comparable record sets with bulk/select need Dtb/Fqw, not a tile gallery.
source_rule: docs/design/ux-audit/deterministic-design-rules.md#det-app-record-set-table
registry_status: implemented
---

## Purpose

When the primary job is **scan**, **compare**, or **bulk** on many comparable records (select-all, bulk toolbar, ≥8 selectable cards), operators need a data table—not a card gallery. Do **not** cite **`DET.APP.TILE_AFFORDANCE`** for this pattern.

**Plan:** Count selectable cards and bulk affordances. **Do:** Remount body as **`Dtb`** with **`Sab`** bulk bar. **Check:** Primary visible `table` / `[role=table]` present (inspector `Foi` tables excluded). **Adjust:** Residual wrong-metaphor layouts → **`AI.APP.CONTROL_TYPE_FIT`**.

## Before example

```html
<main class="fc-main" data-studio-workspace="tickers">
  <div data-bulk-toolbar class="fm-bulk-actions">12 selected · Delete</div>
  <div class="row g-3">
    <!-- 10+ .fc-card each with input[type=checkbox] -->
  </div>
</main>
```

## After example

```html
<main class="fc-main" data-studio-workspace="tickers" data-ks-hash="Dtb">
  <div data-bulk-toolbar class="fm-bulk-actions" data-selection>12 selected · Compare</div>
  <div class="forge-table-wrap">
    <table>
      <thead><tr><th scope="col"><input type="checkbox" aria-label="Select all rows"></th><th scope="col">Ticker</th></tr></thead>
      <tbody><!-- rows --></tbody>
    </table>
  </div>
</main>
```

## Evidence and remediation

Run `tools/website-ux-auditor/auditor-tests/invoke-det-ruleset-harness.sh --only-rule DET.APP.RECORD_SET_TABLE`. Implementation: `design-rules/deterministic/generated/det-app-record-set-table.check.js`. Components: **`Dtb`**, **`Fqw`**, **`Sab`**.
