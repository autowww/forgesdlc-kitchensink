/**
 * DET.APP.RECORD_SET_TABLE — comparable record sets with bulk/select need a table, not tile gallery.
 */

export const rule = {
  id: 'DET.APP.RECORD_SET_TABLE',
  lane: 'deterministic',
  phase: 'metrics',
  area: 'dataActionability',
  scoreDimension: 'dataActionability',
  defaultSeverity: 'major',
  priorityWeight: 10,
  source: 'docs/design/ux-audit/deterministic-design-rules.md#det-app-record-set-table',
};

const MIN_SELECTABLE_CARDS = 8;

/** @param {import('playwright').Page} page */
export async function collectRecordSetTableReport(page) {
  return page.evaluate((minCards) => {
    const visible = (el) => {
      if (!el || el.nodeType !== 1) return false;
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 8 && rect.height > 8;
    };

    const main =
      document.querySelector('[data-studio-workspace]') ||
      document.querySelector('main.fc-main') ||
      document.querySelector('main');
    if (!main) return { violations: [] };

    const hasPrimaryTable = [...main.querySelectorAll("table, [role='table']")].some(
      (t) => visible(t) && !t.closest('.ks-fe-object-inspector, [data-ks-hash="Foi"]'),
    );
    if (hasPrimaryTable) return { violations: [] };

    const selectableCards = [...main.querySelectorAll(
      '.fc-card input[type=checkbox], .ks-card input[type=checkbox], [data-selectable-row]',
    )].filter((el) => visible(el.closest('.fc-card, .ks-card, [role=row]') || el));

    const hasSelectAll = [...main.querySelectorAll('button, a')].some((el) => {
      if (!visible(el)) return false;
      return /select all|select rows|bulk/i.test(el.textContent || '');
    });

    const hasBulkToolbar = Boolean(
      main.querySelector('[data-bulk-toolbar], .fm-bulk-actions, [role="toolbar"][data-selection]'),
    );

    if (selectableCards.length >= minCards && (hasSelectAll || hasBulkToolbar)) {
      return {
        violations: [{ selectorHint: `cards=${selectableCards.length}`, bulk: hasBulkToolbar }],
      };
    }
    return { violations: [] };
  }, MIN_SELECTABLE_CARDS);
}

export function findingsFromRecordSetTableReport(report, url = '') {
  const violations = Array.isArray(report?.violations) ? report.violations : [];
  return violations.map((v) => ({
    severity: 'major',
    area: 'dataActionability',
    message: 'Record-set scan/compare job uses a card gallery instead of a data table (Dtb/Fqw).',
    evidence: String(v.selectorHint || ''),
    remediation: 'Remount primary body as Dtb with Sab for bulk actions.',
    ...(url ? { evidence: `${v.selectorHint} url=${url}` } : {}),
  }));
}

export async function run({ metrics, page, url }) {
  const report =
    metrics?.recordSetTableReport ?? (page ? await collectRecordSetTableReport(page) : null);
  if (!report?.violations?.length) return [];
  return findingsFromRecordSetTableReport(report, url || metrics?.url || '');
}
