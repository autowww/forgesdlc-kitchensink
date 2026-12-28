# Wiki A — PPTX semantic authoring contract

## 1. Purpose

Use PowerPoint as a stakeholder-friendly UX medium while preserving enough semantics to implement the design as governed product UX rather than a screenshot replica.

This wiki covers the **left side** of the bridge:

```text
PowerPoint narrative and spatial media → KSUX semantic intermediate representation
```

Executable intake: [`tools/pptx-ux-bridge/harness/bin/ksux.mjs`](../../../tools/pptx-ux-bridge/harness/bin/ksux.mjs).

## 2. Authoring lanes

### Lane A — Governed generation

Generate both `.pptx` and `.ksux.json` from one semantic model. This is the most reliable and round-trippable lane. The PPTX is a review artifact; the JSON is the implementation contract.

### Lane B — Tagged PowerPoint

Use a PowerPoint add-in or automation to attach tags to the presentation, slides, and shapes, then export the tags and geometry to `.ksux.json`. PowerPoint exposes slide/shape tags, shape names, Alt Text, coordinates, and text through its JavaScript API.

### Lane C — Portable file-only annotation

For decks that must work without an add-in, use:

- a `[KSUX] ... [/KSUX]` YAML block in speaker notes for slide-level intent;
- Selection Pane shape names for stable shape identity;
- Alt Text for semantic role and behavior metadata;
- ordinary slide geometry only as a fallback signal.

### Lane D — Untagged import

The harness can infer a draft from text, shape types, placeholders, and geometry. This lane is **heuristic**. Every inferred screen receives a confidence score and `reviewRequired: true` when semantics are missing.

## 3. Canonical artifact pairing

Keep the files together and version them together:

```text
invoice-operations.pptx
invoice-operations.ksux.json
```

The sidecar is canonical for:

- primary user job;
- screen archetype;
- target surfaces;
- actions and consequences;
- states, permissions, freshness, and recovery;
- responsive invariants;
- data bindings and data-native chart/table intent;
- explicit KS component hints;
- traceability to slides and shapes.

The PPTX remains canonical for:

- narrative order and stakeholder review sequence;
- visual emphasis and content hierarchy;
- approximate spatial grouping;
- imagery, diagrams, and presentation copy.

## 4. Deck-level metadata

Recommended deck metadata:

| Field | Meaning | Example |
|---|---|---|
| `version` | KSUX contract version | `1` |
| `deck.id` | Stable product artifact ID | `invoice-ops-v2` |
| `deck.title` | Human title | `Invoice operations redesign` |
| `deck.targets` | Intended outputs | `web`, `electron`, `mobile-web` |
| `deck.mode` | Product context | `operator-app`, `marketing`, `docs` |
| `deck.themePack` | KS visual pack preference | `enterprise` |
| `deck.ksRevision` | Optional KS commit or registry SHA | `96a3ccf...` |
| `deck.sourcePptx` | Source filename | `invoice-operations.pptx` |

Do not use target names to force a layout. They constrain adaptation; the user job and interaction model determine the screen composition.

## 5. Slide model

### Default rule: one slide = one product screen in one meaningful state

Good slide units:

- a queue in its default state;
- the same queue in empty/error/stale state;
- a selected-row state with contextual bulk actions;
- a record with its inspector open;
- one step of a governed wizard;
- one mobile divergence that materially changes the interaction.

Avoid using one slide for an entire application sitemap or for several unrelated screens. Use a section divider or architecture slide for that purpose and mark it `narrative-only`.

### Required slide semantics

Every implementation-bearing slide should specify:

- stable `id`;
- `archetype`;
- `title`;
- `primaryJob` in outcome language;
- `states` represented or required;
- `targets` if different from deck defaults;
- important `interactions` and their consequences;
- `invariants` that must survive responsive adaptation.

## 6. Speaker-notes block

Put this portable block in the slide's speaker notes:

```yaml
[KSUX]
id: approvals-queue
archetype: queue-workbench
title: Invoice approvals
primaryJob: Review blocked invoices and safely approve the selected set
entity: invoice
targets: [web, electron, mobile-web]
states: [default, loading, empty, error, stale, permission-denied]
interactions:
  - filter
  - sort
  - multi-select
  - bulk-approve
  - inspect-record
invariants:
  - Selection count and scope remain visible before approval.
  - Freshness is visible whenever data can become stale.
  - Approval consequences are shown before commit.
density: dense
navigation: persistent
[\/KSUX]
```

The closing marker may also be written as `[/KSUX]`; the escaped form above is only to keep Markdown processors from treating it specially.

Metadata overrides geometric inference. The harness should never overwrite explicit metadata with a weaker heuristic.

## 7. Shape identity and metadata

### Selection Pane name

Use this stable pattern:

```text
KSUX::screen-title::queue-title
KSUX::filter::status-filter
KSUX::data-table::invoice-table
KSUX::primary-action::approve-selected
KSUX::inspector::invoice-detail
KSUX::status::freshness
```

General pattern: `KSUX::<role>::<id>`.

When generating PowerPoint with PptxGenJS, set the Selection Pane name with `objectName`, for example:

```javascript
slide.addText("Approve selected", {
  x: 9.6, y: 6.4, w: 2.4, h: 0.5,
  objectName: "KSUX::primary-action::approve-selected"
});
```

Do not use the generic `name` option for this purpose; it does not stamp the text shape's PowerPoint object name.

### Alt Text metadata

Alt Text may contain a compact JSON object prefixed with `KSUX:`:

```text
KSUX:{"role":"primary-action","intent":"approve","selectionScope":"selected","consequence":"commit","requiresConfirmation":true}
```

Use Alt Text for behavior semantics only when it does not compromise the accessible description. When the image itself needs meaningful Alt Text, keep accessibility text as the description and export richer tags through the sidecar/add-in lane.

### PowerPoint tags

For an add-in-based lane, use uppercase tag keys and export them to the sidecar:

```text
KS_ROLE=primary-action
KS_ID=approve-selected
KS_INTENT=approve
KS_SCOPE=selected
KS_COMPONENT_HINT=Fda
```

Do not depend on a file parser discovering Office tag storage. The add-in should export tags through the PowerPoint object model.

## 8. Semantic roles

| Role | Meaning | Typical slide content |
|---|---|---|
| `screen-title` | Page/screen identity | H1, product screen title |
| `summary` | Outcome/scope lead | One short explanatory paragraph |
| `navigation` | Persistent or local wayfinding | Rail, tabs, breadcrumbs |
| `primary-action` | One dominant next action | Create, submit, approve |
| `secondary-action` | Supporting action | Export, cancel, compare |
| `decision-action` | Governed approve/reject/verify action | Review toolbar |
| `filter` | Search/filter/scope control | Facets, combobox, segmented mode |
| `metric` | KPI or operational summary | Count, target, freshness |
| `status` | Current operational condition | Stale, failed, awaiting approval |
| `data-table` | Read-only tabular work surface | Sortable/paginated records |
| `editable-grid` | Spreadsheet-like edit surface | Governed grid adapter |
| `chart` | Data-native visualization | Line, bar, heatmap, KPI |
| `form-field` | Data entry control | Input, select, textarea |
| `error-summary` | Form-wide validation summary | Submit errors |
| `workflow-stage` | Business lifecycle state | Draft → Review → Approved |
| `wizard-step` | User-controlled task step | Configure → Review → Commit |
| `timeline` | Historical evidence | Audit/events |
| `progress` | Long-running operation | Job progress and retry |
| `freshness` | Data age and refresh | Last updated, refresh action |
| `inspector` | Contextual object details | Side panel, mobile detail sheet |
| `review` | Diff/evidence review | Checklist, proposed changes |
| `diagnostic` | Technical detail behind disclosure | Raw JSON, traces |
| `permission` | Read-only/denied reason | Access boundary |
| `ai-suggestion` | Reviewable AI proposal | Provenance, confidence, controls |
| `hero` | Page-opening narrative region | Headline, outcome, CTA |
| `media` | Image/video/illustration | Product screenshot or diagram |
| `gallery` | Homogeneous peer media/items | Card or image collection |
| `decorative` | Non-semantic visual treatment | Background flourishes |
| `narrative-only` | Presentation context, not a product screen | Divider, agenda, architecture overview |

## 9. Geometry is evidence, not a contract

Normalize every shape to slide-relative bounds (`x`, `y`, `w`, `h` from 0 to 1). Geometry may suggest regions:

- top band → header;
- narrow left band → navigation;
- narrow right band → inspector;
- bottom band → sticky/contextual actions;
- center → primary workspace.

These are fallback signals. A 16:9 slide does not automatically mean desktop, and a 9:16 slide does not automatically mean native mobile. Explicit target metadata wins.

## 10. Interaction annotation

PowerPoint animations and hyperlinks are illustrative, not sufficient as an application behavior contract. Record behavior explicitly:

```json
{
  "action": {
    "intent": "approve",
    "scope": "selected",
    "effect": "commit",
    "requiresConfirmation": true,
    "successState": "receipt",
    "recovery": "undo"
  }
}
```

For navigation, distinguish:

- route change;
- tab/lens switch;
- disclosure;
- modal/overlay;
- object inspection;
- external link.

## 11. State coverage

State is part of the UX, not optional documentation. Common required states:

```text
default, loading, empty, error, success, stale,
permission-denied, read-only, disabled-with-reason,
selected, editing, pending, reduced-motion
```

Use duplicate slides only when the visual/state difference matters. Otherwise list required states in notes/sidecar and let the implementation plan generate the state matrix.

## 12. Charts, tables, and media

### Data-native content

A chart or table should include a binding or data contract when it must become an interactive component:

```json
{
  "role": "chart",
  "chartKind": "line",
  "dataBinding": "analytics.weeklyThroughput",
  "altSummary": "Throughput rose for six weeks, then flattened.",
  "drilldown": "records?period={point.period}"
}
```

If only a screenshot exists and no data contract is supplied, the harness must classify it as `media`, not silently invent a data source.

### Presentation media

Record:

- whether the media is illustrative or evidence;
- crop/focal point;
- caption and accessible summary;
- whether click opens a link, topic preview, or lightbox;
- whether it is one focal item (`stage`) or one of several peers (`rail`).

## 13. Responsive intent

Author invariants rather than fixed coordinates:

```text
- The current record remains visible while its details are inspected.
- The primary action stays reachable when the software keyboard is open.
- Filters remain recoverable after navigating to a detail route.
- No critical information exists only on hover.
```

Add target overrides only for material divergences:

```json
{
  "targetOverrides": {
    "mobile-web": {
      "presentation": "priority-list",
      "inspector": "detail-route",
      "actions": "sticky-bottom"
    }
  }
}
```

## 14. Accessibility authoring

Every implementation-bearing slide should provide or imply:

- a screen title;
- logical reading/focus order;
- names for icon-only controls;
- text alternatives for diagrams/charts;
- non-color status labels;
- keyboard behavior for desktop/web;
- reduced-motion behavior where transitions exist.

Mark decorative shapes as decorative so they do not enter the semantic plan.

## 15. PPTX review checklist

- [ ] Deck has a stable ID, target list, and product mode.
- [ ] Each implementation slide has one primary job.
- [ ] Each screen has a stable slide ID and archetype.
- [ ] Interactive shapes have stable role/ID metadata.
- [ ] Consequences, permissions, and recovery are explicit.
- [ ] Required states are represented or listed.
- [ ] Charts/tables distinguish data-native content from screenshots.
- [ ] Responsive invariants are written as behavior, not coordinates.
- [ ] Accessibility descriptions do not get replaced by implementation metadata.
- [ ] Sidecar and PPTX are versioned together.
