# Source basis

Reviewed on **2026-08-20**. The harness deliberately resolves the current KS registry at execution time because the library can evolve after this review.

## Forge Kitchen Sink

- [Kitchen Sink showcase](https://ks.forgesdlc.com/cases/showcase/index.html) — catalog of tokens, controls, React primitives, presentation controls, navigation, tables, layouts, enterprise compositions, charts, and audit ecosystem.
- [Design system for agents](https://ks.forgesdlc.com/cases/showcase/for-agents.html) — machine-oriented token, control, layout, product-theme, and presentation reference.
- [Page layouts](https://ks.forgesdlc.com/cases/showcase/layouts.html) — `showcase_page`, `landing_page`, `marketing_page`, `listing_page`, `gallery_page`, `split_page`, `handbook_page`, `chapter_page`, and `product_page`.
- [Enterprise app compositions](https://ks.forgesdlc.com/cases/showcase/enterprise-app-compositions.html) — queue, form, async, record, permission, persistence, inspection, adaptive, metrics, AI review, job center, and supporting patterns.
- [Forge React primitives](https://ks.forgesdlc.com/cases/showcase/forge-react-primitives.html) — run header, metadata grid, status, stage, decisions, timeline, diagnostics, and review.
- [Presentation controls](https://ks.forgesdlc.com/cases/showcase/presentation-controls.html) — stage/rail model and derived hero, gallery, thumbnail, card, testimonial, and logo patterns.
- [Overlays and transitions](https://ks.forgesdlc.com/cases/showcase/overlays-transitions.html) — command palette, bottom sheet, and reduced-motion view transition.
- [Auditor and fixing ecosystem](https://ks.forgesdlc.com/cases/showcase/ux-audit-ecosystem.html) — ruleset → rule page → detection → fixture → auditor → fixer → verification loop.

## KS source contracts

- [Visual catalog README](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/README.md) — stable three-letter hashes, current generated registry, root markers, screenshot and change governance.
- [Visual ontology](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/ONTOLOGY.md) — page, layout, component, primitive, interaction, desktop-interface, and page-type classification.
- [Contract template](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/contract-template.md) — anatomy, states, responsive, accessibility, deterministic and AI-review sections.
- [Page-type design guidelines](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/page-types/Ks-page-type-design-guidelines.md) — Web, dashboard, wizard, analytics, presentation, and desktop-studio expectations.
- [React primitives family](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/primitives/FAM-react-primitives.md) — hashes and contracts for shared React primitives.
- [Enterprise app UX standard](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/forge-enterprise-app-ux-standard.md) — whole-job compositions, control-selection guide, state and audit requirements.
- [Forge Enterprise UI](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/forge-enterprise-ui.md) — enterprise pack, calm surfaces, and Web/Electron split.
- [Lenses Studio shell](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/lenses-studio-shell.md) — Electron/React/Python architecture and the boundary between KS and consumer window chrome.
- [Generated visual registry](https://github.com/autowww/forgesdlc-kitchensink/blob/master/docs/design/catalog/visual-registry.generated.json) — runtime authority for active hashes and source symbols. Blob observed during this review: `96a3ccf6c517258e691770777dedbcb495686377`.

## PowerPoint metadata and Open XML

- [Tag PowerPoint presentations, slides, and shapes](https://learn.microsoft.com/en-us/office/dev/add-ins/powerpoint/tagging-presentations-slides-shapes) — key/value metadata through the PowerPoint JavaScript object model.
- [PowerPoint Shape class](https://learn.microsoft.com/en-us/javascript/api/powerpoint/powerpoint.shape) — shape name, Alt Text, tags, coordinates, text frame, and other shape properties.
- [Working with notes slides](https://learn.microsoft.com/en-us/office/open-xml/presentation/working-with-notes-slides) — notes as PresentationML parts.
- [`p:cNvPr` Open XML element](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.linq.p.cnvpr) — non-visual drawing properties including `id`, `name`, `descr`, and `title`.
- [PresentationML document structure](https://learn.microsoft.com/en-us/office/open-xml/presentation/structure-of-a-presentationml-document) — package and slide-part relationships used by the portable parser.
