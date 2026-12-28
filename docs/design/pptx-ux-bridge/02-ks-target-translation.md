# Wiki B — KS component and target translation

## 1. Purpose

Translate KSUX semantic intent into the **right current KS choices** for each target without reproducing slide geometry literally.

```text
KSUX semantic IR → current KS registry → target-specific implementation plan
```

Enterprise operator constraints: [enterprise-app README](../enterprise-app/README.md). Executable resolver: [`tools/pptx-ux-bridge/harness/bin/ksux.mjs`](../../../tools/pptx-ux-bridge/harness/bin/ksux.mjs).

## 2. Selection hierarchy

Use this order:

1. **Current active KS composition** that supports the whole job.
2. Current KS layout/shell appropriate to the page type.
3. Current KS primitive or dynamic factory for each missing capability.
4. Governed adapter when KS deliberately delegates to another library, such as an editable grid.
5. New component proposal only after proving no current composition/primitive fits.

Explicit component hints are constraints, not unquestionable commands. Reject a hint when it is deprecated, target-incompatible, semantically wrong, or violates a KS contract.

## 3. Registry resolution

The authoritative source is the consumer checkout's:

```text
docs/design/catalog/visual-registry.generated.json
```

Resolve by stable hash first, then by source symbol/name/slug. Verify:

- `status` is `active`;
- target implementation lane is compatible;
- root marker contract can be emitted;
- aliases/deprecations are respected;
- source revision is recorded in the plan.

Do not copy registry rows into a permanent secondary catalog. This bridge catalog stores semantic mappings and expected hashes; the runtime registry verifies them.

## 4. Implementation lanes

| Lane | KS examples | Use |
|---|---|---|
| Python/static layout | `landing_page`, `listing_page`, `handbook_page`, `product_page` | Generated marketing/docs/product pages |
| DOM/CSS pattern | `.btn-forge`, badges, callouts, `fs-stage-carousel`, `fs-rail` | Static or progressively enhanced web |
| JS factory | `createDataTable`, `createFilterToolbar`, `createStepperWizard` | App-like web controls with mount/get/set/change/destroy |
| React primitive | `ForgeRunHeader`, `ForgeStatusBanner`, `ForgeObjectInspector` | Studio SPAs and reusable app surfaces |
| React/JS composition | `ForgeQueueWorkbench`, `ForgeRecordWorkspace`, `ForgeGovernedForm` | Complete operator jobs |
| Consumer app shell | Electron `WindowChrome`, preload, IPC, router shell | App-specific; not a KS Python layout |
| Native adapter | platform navigation/list/form/sheet | Semantic port only until KS has a native pack |

## 5. Archetype crosswalk

| KSUX archetype | Preferred KS choice | Supporting choices |
|---|---|---|
| `marketing-landing` | `Ldg` / `landing_page` | Product hero, marketing stat band, case study, people showcase, presentation controls |
| `product-architecture` | `Mkt` or `Prd` depending IA | Diagram templates, cross-references, topic previews |
| `docs-handbook` | `Hbk` / `handbook_page` | Sidebar, breadcrumbs, ToC, skip link |
| `reference` | `Shw`, `Hbk`, or `Spl` | Tables, code blocks, split preview/docs |
| `listing` | `Lst` / `listing_page` | Filter toolbar, pagination, cards/list rows |
| `gallery` | `Gly` / `gallery_page` | Card grid, `fs-rail`, gallery/lightbox controls |
| `queue-workbench` | `Fqw` / `ForgeQueueWorkbench` | `Ftb`, `Dtb`, `Sab`, `Fsm`, `Foi`, freshness/status |
| `record-workspace` | `Frw` / `ForgeRecordWorkspace` | `Frh`, `Fkg`, `Fwb`, `Fen`, split pane/inspector |
| `governed-form` | `Fgf` / `ForgeGovernedForm` | form controller, `Fes`, `Fip`, `Fcg`, `Fut`, sticky actions |
| `wizard` | `Swz` / `createStepperWizard` | form controller, error summary, sticky bottom actions |
| `async-operation` | `Fao` / `ForgeAsyncOperation` | `Fop`, `Ffi`, `Fsb`, `Fjc`, event timeline |
| `inspection-workspace` | `Fix` / `ForgeInspectionWorkspace` | split pane, `Fvw`, `Fda`, `Foi`, comments/handoff |
| `analytics` | `Fwm` / `ForgeWorkflowMetrics` | chart contract v2, slicers, data table drilldown |
| `ai-review` | `Fai` / `ForgeAISuggestionReview` | AI label, provenance, confidence, review/action/revert |
| `permission-boundary` | `Fpb` / `ForgePermissionBoundary` | `Far`, read-only field group, role preset |
| `presentation-story` | `fs-stage-carousel` or `fs-rail` | Hero/gallery/thumb/testimonial/logo/editorial variants |
| `desktop-studio` | Consumer Electron/React shell | KS tokens, React primitives, command palette, split panes |

## 6. Element-role crosswalk

### Actions

| Intent | Choice |
|---|---|
| One dominant page action | `.btn-forge` |
| Secondary action | outline button |
| Approve/reject/verify/rerun/commit | `Fda` / `ForgeDecisionActionBar` |
| Selection-scoped bulk action | `Sab` / sticky action bar with visible scope |
| Long-form persistent actions | `Sab` |
| Infrequent row action | action dropdown |
| Global expert command | `ks-command-palette` |
| Mobile quick action | `ks-bottom-sheet` or sticky bottom bar |

### Choice and filtering

| Need | Choice |
|---|---|
| Two to four immediate modes | `Svc` / segmented control |
| Long searchable flat list | `Gcb` / governed combobox |
| Hierarchical entities | `Tcb` / tree combobox |
| Quick facets | `Fcs` / filter-chip scroller |
| Full operational search/filter scope | `Ftb` / filter toolbar |
| Linked chart filters | chart slicers |

### Progress and history

| Meaning | Choice |
|---|---|
| User-driven linear task | `Swz` stepper wizard |
| Business lifecycle state | `Fwb` workflow stage bar |
| Static process explanation | `.forge-flow` |
| Historical evidence | `Fen` event timeline |
| Long-running execution | `Fop` operation progress |

Never turn a workflow stage bar into a clickable wizard unless the user controls the transitions.

### Feedback

| Meaning | Choice |
|---|---|
| Compact persistent metadata | badge |
| Primary operational condition | `Fsb` status banner |
| Business-rule guidance | callout |
| Field validation | inline validation |
| Multiple form errors | `Fes` error summary |
| Technical details | `Fdg` diagnostic panel |
| Result/undo | toast / `Fut` |
| Freshness | `Ffi` freshness indicator |

A badge is not an ACL, a serious failure surface, or an explanation for disabled actions.

### Data and inspection

| Need | Choice |
|---|---|
| Read-only sortable/paginated records | `Dtb` / `createDataTable` |
| Spreadsheet editing | `Feg` / governed editable-grid adapter |
| Persistent object detail | `Foi` + split pane |
| Diff and approval review | `Fvw` review panel |
| Raw technical evidence | `Fdg` diagnostic panel |
| Mobile short contextual detail | bottom sheet |
| Mobile complex detail | dedicated detail route |

## 7. Presentation primitives

Use **stage** when one item owns attention and **rail** when several peers remain visible.

| PPTX intent | KS choice |
|---|---|
| Full-width story beat | `fs-hero-carousel` |
| Image-first focal gallery | `fs-gallery-carousel` |
| Main image with direct thumbnail selection | `fs-thumb-gallery` |
| Peer cards | `fs-card-rail` / `fs-rail` |
| Testimonials | `fs-testimonial-slider` |
| Logos | `fs-logo-strip` |
| Editorial peeking sequence | `ks-editorial-peek-rail` |

Autoplay must pause on interaction and respect reduced motion. A slide transition is not permission to add routine product motion.

## 8. Target adapters

### Responsive Web UI

- Select a KS page layout only for page-oriented output; app workspaces may use React compositions in their own shell.
- Keep a single primary job and one primary CTA in the first viewport.
- Preserve route/deep-link state for filters and selected records.
- Use responsive scroll containers only where the contract permits; do not create page-wide horizontal overflow.
- Emit KS hash/type/name markers on governed roots.

### Electron Studio

- Reuse KS React primitives and CSS inside the renderer.
- Keep Electron window chrome, drag/no-drag regions, preload bridge, IPC, and shell grid in the consumer Studio repository.
- Prefer a persistent app rail, split-pane inspection, object inspector, keyboard shortcuts, and command palette.
- Do not use a bottom sheet as a desktop inspector.
- Document minimum widths and collapse secondary panels before degrading the main canvas.

### Mobile web / PWA

Transform the job rather than shrink the desktop layout:

| Desktop intent | Mobile-web transformation |
|---|---|
| Persistent left navigation | `ks-mobile-nav-sheet` / offcanvas |
| Wide data table | priority list/card view or explicit compact scroll region |
| Persistent inspector | bottom sheet for short tasks; detail route for complex tasks |
| Three-column docs/workspace | single main column + recoverable nav/ToC |
| Dense filter toolbar | filter sheet + applied-filter chips |
| Selection action bar | sticky bottom action with visible selection count/scope |
| Hover details | explicit tap/disclosure |
| Split comparison | stacked sections or mode switch preserving context |

Respect safe areas, software-keyboard overlap, tap targets, and reduced motion.

### Native mobile

Current KS code is web technology. The bridge may carry forward:

- semantic roles and screen archetypes;
- tokens as design references;
- state matrices and audit requirements;
- copy, data, and interaction contracts;
- traceability to source slides and KS concepts.

It must not claim direct reuse of DOM classes or JS/React components in SwiftUI, UIKit, Jetpack Compose, or native Android Views. A separate native adapter should map each KS semantic choice to a native component and record the substitution.

## 9. Selection scoring

The harness uses this conceptual priority:

```text
explicit active KS hash/name                         +100
whole-job archetype/composition match                 +40
semantic role match                                   +25
interaction/consequence match                         +20
target compatibility                                  +15
required-state coverage                               +10
forbidden-pattern or deprecated component            -100
```

A low-confidence choice remains in `unresolved` rather than being disguised as certainty.

## 10. Required traceability

Every implementation plan records:

- source deck and slide index/ID;
- source shape ID/name;
- semantic role and intent;
- selected KS hash/name/lane;
- registry verification status and revision;
- target transformation;
- selection rationale and confidence;
- unresolved decisions;
- deterministic, AI-review, and accessibility rules.

## 11. Bridge audit gates

At minimum:

- exactly one primary job per screen;
- at most one primary CTA and no more than three peer actions per row;
- required state coverage by archetype;
- form error summary when multiple fields can fail;
- table headers and non-color-only status;
- chart text summary or underlying data access;
- freshness for data that can become stale;
- selection scope before bulk actions;
- AI provenance/confidence/accept-reject-revert;
- disabled/permission reason rather than unexplained disabling;
- reduced motion and no hover-only critical behavior;
- mobile adaptation for tables, inspectors, navigation, and sticky actions;
- current active registry entry for all hashed choices.

## 12. Forbidden translation patterns

- Pixel-perfect absolute-position conversion from slide coordinates.
- Treating every rectangle as a card.
- Choosing controls by visual similarity rather than task semantics.
- Using `createDataTable` as an editable spreadsheet.
- Using a workflow stage bar as a wizard.
- Using badges as permissions or serious error explanations.
- Using a bottom sheet as an Electron desktop inspector.
- Treating a screenshot chart as data-native without a data contract.
- Reusing web components directly in native mobile while claiming parity.
- Freezing a copied registry snapshot instead of resolving the current KS registry.
