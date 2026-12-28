# Portable PowerPoint annotation example

## Slide notes

```yaml
[KSUX]
id: approvals-queue
archetype: queue-workbench
title: Invoice approvals
primaryJob: Review blocked invoices and safely approve the selected set
entity: invoice
targets: [web, electron, mobile-web]
states: [default, loading, empty, error, stale, permission-denied]
interactions: [filter, sort, multi-select, bulk-approve, inspect-record, refresh]
invariants:
  - Selection count and scope remain visible before approval.
  - Freshness remains visible whenever queue data can become stale.
  - Approval consequences are shown before commit.
[/KSUX]
```

## Selection Pane names

```text
KSUX::screen-title::queue-title
KSUX::summary::queue-summary
KSUX::status::queue-status
KSUX::freshness::queue-freshness
KSUX::filter::queue-filters
KSUX::data-table::invoice-table
KSUX::inspector::invoice-detail
KSUX::primary-action::approve-selected
KSUX::secondary-action::export-view
```

For generated decks, these values are PptxGenJS `objectName` values.

## Primary action Alt Text metadata

```text
KSUX:{"role":"primary-action","id":"approve-selected","intent":"approve","scope":"selected","effect":"commit","requiresConfirmation":true,"successState":"receipt","recovery":"undo"}
```
