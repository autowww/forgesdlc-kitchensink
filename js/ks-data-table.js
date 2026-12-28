/**
 * KS data table — sortable headers, optional header filters, pagination, responsive scroll wrapper.
 * @module ks-data-table
 */

function el(tag, className, attrs = {}) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  Object.entries(attrs).forEach(([k, v]) => {
    if (v != null) node.setAttribute(k, String(v));
  });
  return node;
}

function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

function sortIndicator(order) {
  if (order === "asc") return "▲";
  if (order === "desc") return "▼";
  return "↕";
}

function columnHasFilter(col) {
  return Boolean(col.filter && (col.filter.type === "text" || col.filter.type === "select"));
}

/**
 * @param {HTMLElement} container
 * @param {{
 *   id?: string,
 *   columns: Array<{
 *     key: string,
 *     label: string,
 *     sortable?: boolean,
 *     filter?: {
 *       type: 'text' | 'select',
 *       placeholder?: string,
 *       scope?: 'column' | 'global',
 *       options?: Array<{ value: string, label: string }>,
 *       emptyLabel?: string,
 *     },
 *     render?: (value: unknown, row: object) => HTMLElement|string|number,
 *   }>,
 *   rows?: object[],
 *   sort?: string,
 *   order?: 'asc'|'desc',
 *   page?: number,
 *   pageSize?: number,
 *   total?: number,
 *   emptyMessage?: string,
 *   filters?: Record<string, string>,
 *   filterDebounceMs?: number,
 *   onSort?: (sort: string, order: 'asc'|'desc') => void,
 *   onFilterChange?: (filters: Record<string, string>) => void,
 *   onPageChange?: (page: number) => void,
 *   onRowClick?: (row: object) => void,
 * }} options
 */
export function createDataTable(container, options) {
  const columns = options.columns || [];
  const rows = options.rows || [];
  const page = options.page || 1;
  const pageSize = options.pageSize || 25;
  const total = options.total != null ? options.total : rows.length;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const activeFilters = { ...(options.filters || {}) };
  const hasFilterRow = columns.some(columnHasFilter);
  const filterDebounceMs = options.filterDebounceMs ?? 200;

  container.innerHTML = "";
  const root = el("div", "forge-data-table-host", {
    hash: "Dtb",
    "data-ks-hash": "Dtb",
    "data-ks-type": "component",
    "data-ks-name": "data-table",
    id: options.id || undefined,
  });

  const emitFilterChange = options.onFilterChange
    ? filterDebounceMs > 0
      ? debounce(() => options.onFilterChange({ ...activeFilters }), filterDebounceMs)
      : () => options.onFilterChange({ ...activeFilters })
    : null;

  const wrap = el("div", "forge-data-table-wrap");
  const table = el("table", "forge-data-table");
  const thead = el("thead");
  const headRow = el("tr", "forge-data-table__head-labels");
  columns.forEach((col) => {
    const th = el("th", null, { scope: "col" });
    if (col.sortable) {
      const current = options.sort === col.key ? options.order || "asc" : "none";
      th.setAttribute("aria-sort", current === "none" ? "none" : current === "asc" ? "ascending" : "descending");
      const btn = el("button", null, { type: "button" });
      btn.textContent = `${col.label} ${sortIndicator(current === "none" ? null : current)}`;
      btn.addEventListener("click", () => {
        if (!options.onSort) return;
        let nextOrder = "asc";
        if (options.sort === col.key && options.order === "asc") nextOrder = "desc";
        options.onSort(col.key, nextOrder);
      });
      th.appendChild(btn);
    } else {
      th.textContent = col.label;
    }
    headRow.appendChild(th);
  });
  thead.appendChild(headRow);

  if (hasFilterRow) {
    const filterRow = el("tr", "forge-data-table__head-filters");
    columns.forEach((col) => {
      const th = el("th", null, { scope: "col" });
      const filterValue = activeFilters[col.key] || "";
      if (filterValue) th.classList.add("forge-data-table__head-filter--active");

      if (col.filter?.type === "text") {
        const input = el("input", "forge-data-table__filter-input", {
          type: "search",
          placeholder: col.filter.placeholder || `Filter ${col.label}`,
          "aria-label": `Filter ${col.label}`,
          "data-filter-key": col.key,
        });
        input.value = filterValue;
        input.addEventListener("input", () => {
          const next = input.value.trim();
          if (next) activeFilters[col.key] = next;
          else delete activeFilters[col.key];
          th.classList.toggle("forge-data-table__head-filter--active", Boolean(next));
          if (emitFilterChange) emitFilterChange();
        });
        th.appendChild(input);
      } else if (col.filter?.type === "select") {
        const select = el("select", "forge-data-table__filter-select", {
          "aria-label": `Filter ${col.label}`,
          "data-filter-key": col.key,
        });
        const empty = el("option", null, { value: "" });
        empty.textContent = col.filter.emptyLabel || `All ${col.label.toLowerCase()}`;
        select.appendChild(empty);
        (col.filter.options || []).forEach((opt) => {
          const option = el("option", null, { value: opt.value });
          option.textContent = opt.label;
          select.appendChild(option);
        });
        if (filterValue) select.value = filterValue;
        select.addEventListener("change", () => {
          if (select.value) activeFilters[col.key] = select.value;
          else delete activeFilters[col.key];
          th.classList.toggle("forge-data-table__head-filter--active", Boolean(select.value));
          if (emitFilterChange) emitFilterChange();
        });
        th.appendChild(select);
      }
      filterRow.appendChild(th);
    });
    thead.appendChild(filterRow);
  }

  table.appendChild(thead);

  const tbody = el("tbody");
  if (!rows.length) {
    const tr = el("tr");
    const td = el("td", "forge-data-table__empty", { colspan: String(columns.length) });
    td.textContent = options.emptyMessage || "No rows to display.";
    tr.appendChild(td);
    tbody.appendChild(tr);
  } else {
    rows.forEach((row) => {
      const tr = el("tr");
      if (options.onRowClick) {
        tr.classList.add("clickable-row");
        tr.addEventListener("click", () => options.onRowClick(row));
      }
      columns.forEach((col, idx) => {
        const td = el("td");
        const val = row[col.key];
        if (col.render) {
          const rendered = col.render(val, row);
          if (rendered instanceof HTMLElement) {
            td.appendChild(rendered);
          } else {
            td.textContent = rendered == null ? "—" : String(rendered);
          }
        } else {
          td.textContent = val == null ? "—" : String(val);
        }
        if (idx === 0 && options.onRowClick) {
          td.classList.add("tenant-link-cell");
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }
  table.appendChild(tbody);
  wrap.appendChild(table);
  root.appendChild(wrap);

  if (options.onPageChange && total > pageSize) {
    const footer = el("div", "forge-data-table__pagination");
    const summary = el("span", null);
    const start = (page - 1) * pageSize + 1;
    const end = Math.min(page * pageSize, total);
    summary.textContent = `Showing ${start}–${end} of ${total}`;
    footer.appendChild(summary);
    const nav = el("nav", null, { "aria-label": "Table pagination" });
    const prev = el("button", "btn btn-sm btn-outline-secondary", { type: "button" });
    prev.textContent = "Previous";
    prev.disabled = page <= 1;
    prev.addEventListener("click", () => options.onPageChange(page - 1));
    const next = el("button", "btn btn-sm btn-outline-secondary", { type: "button" });
    next.textContent = "Next";
    next.disabled = page >= totalPages;
    next.addEventListener("click", () => options.onPageChange(page + 1));
    const pageLabel = el("span", null);
    pageLabel.textContent = ` Page ${page} of ${totalPages} `;
    nav.appendChild(prev);
    nav.appendChild(pageLabel);
    nav.appendChild(next);
    footer.appendChild(nav);
    root.appendChild(footer);
  }

  container.appendChild(root);
  return { refresh: (next) => createDataTable(container, { ...options, ...next }) };
}
