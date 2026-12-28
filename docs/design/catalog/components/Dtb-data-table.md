# Dtb — Data table

**Hash:** `Dtb` · **Type:** component · **Family:** data-tables · **Status:** active

Sortable, paginated table for admin lists. Optional per-column header filters (text or select). Implemented in `js/ks-data-table.js` with styles in `css/forge-data-table.css`.

## Expected look

- Responsive scroll wrapper around a sticky-header table.
- Sortable columns use header buttons with `aria-sort`.
- When any column declares `filter`, a second header row renders compact text/search inputs or selects beneath the labels.
- Active filter cells show a cyan bottom accent (`forge-data-table__head-filter--active`).
- Pagination footer shows range summary and Previous/Next when `total > pageSize`.

## Root element

```html
<div class="forge-data-table-host" hash="Dtb" data-ks-hash="Dtb"
     data-ks-type="component" data-ks-name="data-table">
```

## Column filter contract

| Field | Type | Notes |
|-------|------|-------|
| `filter.type` | `'text'` \| `'select'` | Renders control in header filter row |
| `filter.placeholder` | string | Text input placeholder |
| `filter.scope` | `'column'` \| `'global'` | Text only; consumer applies global match across row values |
| `filter.options` | `{ value, label }[]` | Required for `select` |
| `filter.emptyLabel` | string | Select empty option label |

Callbacks:

- `onSort(sort, order)` — header label button clicked
- `onFilterChange(filters)` — debounced map `{ [columnKey]: value }`; omit key when cleared
- `filters` — controlled filter values passed back on re-render

## Accessibility

- Header cells use `scope="col"`.
- Sort buttons are native `<button type="button">` with ascending/descending `aria-sort` on `<th>`.
- Filter inputs use `aria-label="Filter {label}"`; selects use the same pattern.
- Pagination nav has `aria-label="Table pagination"`.

## Enterprise use

| Enterprise use | Related ENT.APP | Related DET |
|----------------|-----------------|-------------|
| Read-only operational lists in data workbench | ENT.APP.05 | `DET.DATA.TABLE_HEADERS`, `DET.DATA.COLOR_ONLY` |
| Primary job surface with selection → `Sab` | ENT.APP.05, ENT.APP.08 | `DET.APP.BULK_ACTION_SCOPE`, `DET.APP.EMPTY_LOADING_ERROR_SUCCESS` |

**Do not** add informal inline editable cells—use planned `ForgeEditableGridAdapter` (ENT.APP.05 `known_gaps`).

For full-page search + facet rails above a table, use `Ftb` separately; for column-scoped filters without extra chrome, use Dtb header filters.

Contract: [`enterprise-app/rules/ENT.APP.05.yaml`](../../enterprise-app/rules/ENT.APP.05.yaml).
