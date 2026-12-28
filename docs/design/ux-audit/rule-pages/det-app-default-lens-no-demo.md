---
rule_id: DET.APP.DEFAULT_LENS_NO_DEMO
lane: deterministic
title: App default lens no demo
summary: Default lens must not show undisclosed demo/mock on the primary analyst path.
source_rule: docs/design/ux-audit/deterministic-design-rules.md#det-app-default-lens-no-demo
registry_status: implemented
---

## Purpose

**`DET.APP.DEMO_DISCLOSURE`** requires labels on any visible demo region. This rule adds: the **default** route/lens must not expose `[data-demo]` / `[data-mock]` or a primary Demo/Sample/Mock CTA unless the operator explicitly chose Advanced or Sample mode (`Wlc` / `Svc`).

**Plan:** Load the default deep link without query flags. **Do:** Move sample data behind Advanced tab or disclosed Sample mode. **Check:** No visible demo nodes on default lens. **Adjust:** Labeled Sample tab selection passes; undisclosed mock on home fails.

## Before example

```html
<main class="fc-main" data-studio-workspace="analyst">
  <section data-mock class="card">
    <h2>NVDA snapshot</h2>
    <p>Synthetic ticker row for layout only.</p>
  </section>
</main>
```

## After example

```html
<main class="fc-main" data-studio-workspace="analyst">
  <div role="tablist" aria-label="Lens">
    <button role="tab" aria-selected="true">Live</button>
    <button role="tab" aria-selected="false" aria-controls="panel-sample">Sample</button>
  </div>
  <section role="tabpanel" id="panel-sample" hidden>
    <span class="badge studio-demo-label">Sample data</span>
    <!-- mock rows -->
  </section>
</main>
```

## Evidence and remediation

Run `tools/website-ux-auditor/auditor-tests/invoke-det-ruleset-harness.sh --only-rule DET.APP.DEFAULT_LENS_NO_DEMO`. Implementation: `design-rules/deterministic/generated/det-app-default-lens-no-demo.check.js`. Component: **`Wlc`**.
