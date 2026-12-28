---
rule_id: DET.APP.LIFECYCLE_NOT_WIZARD
lane: deterministic
title: App lifecycle not wizard
summary: Fwb stage bar must not be the only Back/Next stepper; use Swz for user-driven steps.
source_rule: docs/design/ux-audit/deterministic-design-rules.md#det-app-lifecycle-not-wizard
registry_status: implemented
---

## Purpose

**`Fwb`** (Forge workflow stage bar) shows **system lifecycle** (pipeline stages driven by backend state). User-driven **Back/Next** step flows belong in **`Swz`**. Fail when stage bar is the sole stepper without a real wizard step list. True wizards still require **`DET.APP.WIZARD_PROGRESS_CONTROLS`**.

**Plan:** Find `.ks-fe-stagebar` / `[data-ks-type="Fwb"]` and primary Back/Next actions. **Do:** Move user steps to `Swz`; keep `Fwb` read-only or system-driven. **Check:** No Back/Next-only navigation on lifecycle bar alone. **Adjust:** Residual misuse → **`AI.APP.CONTROL_TYPE_FIT`**.

## Before example

```html
<main class="fc-main">
  <nav class="ks-fe-stagebar" data-ks-hash="Fwb" aria-label="Pipeline">
    <button type="button">Back</button>
    <span>Validate</span>
    <button type="button" class="btn-primary">Next</button>
  </nav>
</main>
```

## After example

```html
<main class="fc-main">
  <div class="ks-fe-wizard" data-ks-type="Swz" data-wizard-step="2" data-wizard-total="4">
    <p class="wizard-meta">Step 2 of 4</p>
    <button type="button">Back</button>
    <button type="button" class="btn-primary">Next</button>
  </div>
  <div class="ks-fe-stagebar" data-ks-hash="Fwb" aria-label="System pipeline" aria-readonly="true">
    <!-- read-only stage indicators, no Back/Next -->
  </div>
</main>
```

## Evidence and remediation

Run `tools/website-ux-auditor/auditor-tests/invoke-det-ruleset-harness.sh --only-rule DET.APP.LIFECYCLE_NOT_WIZARD`. Implementation: `design-rules/deterministic/generated/det-app-lifecycle-not-wizard.check.js`. Component: **`Swz`**.
