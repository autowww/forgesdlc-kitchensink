---
rule_id: DET.APP.PROGRESS_BOUND_TO_JOB
lane: deterministic
title: App progress bound to job
summary: Progress must not show complete while the workspace is empty, idle, or error.
source_rule: docs/design/ux-audit/deterministic-design-rules.md#det-app-progress-bound-to-job
registry_status: implemented
---

## Purpose

Operators trust progress only when it reflects a real async job. **`Fao`** (ForgeAsyncOperation) and generic progress bars must not read **100%**, **complete**, or full `aria-valuenow` while the workspace primary state is empty, idle, or error.

**Plan:** Capture default lens with empty table and any visible progress. **Do:** Bind `Fao` to job receipts; hide or reset bars when idle. **Check:** Harness / `progressBoundReport` shows zero violations. **Adjust:** Residual cosmetic “done” copy → **`AI.APP.HONEST_PROGRESS`**.

## Before example

```html
<main class="fc-main" data-studio-workspace="ingest" data-studio-primary-state="empty">
  <div role="progressbar" aria-valuenow="100" aria-valuemax="100">Ingest complete</div>
  <p class="empty-state">No filings loaded yet.</p>
</main>
```

## After example

```html
<main class="fc-main" data-studio-workspace="ingest" data-studio-primary-state="empty">
  <div data-ks-hash="Fao" class="ks-fe-async-op" hidden aria-hidden="true"></div>
  <section class="studio-state--empty">
    <h2>No filings yet</h2>
    <p>Connect a source or upload a bundle to start ingest.</p>
    <button type="button" class="btn-primary">Add source</button>
  </section>
</main>
```

## Evidence and remediation

Run `tools/website-ux-auditor/auditor-tests/invoke-det-ruleset-harness.sh --only-rule DET.APP.PROGRESS_BOUND_TO_JOB`. Implementation: `design-rules/deterministic/generated/det-app-progress-bound-to-job.check.js`. Component: **`Fao`**.
