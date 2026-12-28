/**
 * DET.STUDIO.JOB_BUDGET — H2 budget and peer job regions (Studio shell only).
 */

import {
  countPeerJobRegionsScript,
  evaluateJobBudgetFindings,
  isStudioShellPresent,
} from '../../../../studio-ux-pdca/lib/studio-job-budget.mjs';

export const rule = {
  id: 'DET.STUDIO.JOB_BUDGET',
  lane: 'deterministic',
  phase: 'metrics',
  area: 'informationArchitecture',
  scoreDimension: 'visualRhythmFirstScreen',
  defaultSeverity: 'major',
  priorityWeight: 12,
  source: 'docs/design/ux-audit/deterministic-design-rules.md#det-studio-job-budget',
};

/**
 * @param {import('playwright').Page} page
 */
export async function collectJobBudgetReport(page) {
  if (!page) return null;
  const hasShell = await page.evaluate(() =>
    Boolean(
      document.querySelector('[data-studio-workspace]') ||
        document.querySelector('main.fc-main') ||
        document.querySelector('.fc-app-rail'),
    ),
  );
  if (!hasShell) return { skipped: true, reason: 'not-studio-shell' };

  return page.evaluate(() => {
    const visible = (el) => {
      if (!el || el.nodeType !== 1) return false;
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      if (el.getAttribute('aria-hidden') === 'true') return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 40 && rect.height > 40;
    };
    const inHiddenPanel = (el) => {
      let node = el;
      while (node && node !== document.body) {
        if (node.getAttribute?.('aria-hidden') === 'true') return true;
        if (node.hasAttribute?.('hidden')) return true;
        const style = window.getComputedStyle(node);
        if (style.display === 'none' || style.visibility === 'hidden') return true;
        node = node.parentElement;
      }
      return false;
    };
    const isInspector = (el) =>
      el.matches?.(
        "[data-ks-hash='Foi'], [data-ks-type='Foi'], .ks-fe-object-inspector, [data-studio-inspector]",
      ) ||
      Boolean(el.closest?.("[data-ks-hash='Foi'], [data-ks-type='Foi'], .ks-fe-object-inspector"));

    const main =
      document.querySelector('main.fc-main') ||
      document.querySelector('[data-studio-workspace]') ||
      document.querySelector('main');
    const regions = new Set();
    if (main) {
      for (const table of main.querySelectorAll("table, [role='table']")) {
        if (!visible(table) || inHiddenPanel(table) || isInspector(table)) continue;
        if (table.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
        regions.add('table');
      }
      for (const form of main.querySelectorAll(
        'form[data-studio-job], [data-studio-ingest], [data-ingest-workspace], .fm-ingest-panel, .studio-ingest-workspace',
      )) {
        if (!visible(form) || inHiddenPanel(form)) continue;
        regions.add('form');
      }
      for (const canvas of main.querySelectorAll(
        'canvas[data-studio-graph], .fm-graph-canvas, [data-ks-type="graph-canvas"]',
      )) {
        if (!visible(canvas) || inHiddenPanel(canvas)) continue;
        if (canvas.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
        regions.add('graph');
      }
    }
    return {
      h2Count: document.querySelectorAll('h2').length,
      hasTablist: Boolean(document.querySelector("[role='tablist']")),
      visiblePeerJobRegions: regions.size,
    };
  });
}

export function findingsFromJobBudgetReport(report, url = '') {
  if (!report || report.skipped) return [];
  const raw = evaluateJobBudgetFindings({
    h2Count: report.h2Count,
    hasTablist: report.hasTablist,
    visiblePeerJobRegions: report.visiblePeerJobRegions,
  });
  return raw.map((f) => ({
    severity: f.severity,
    area: 'informationArchitecture',
    message: f.message,
    evidence: f.evidence || '',
    remediation: 'Remount secondary jobs behind Svc/Wlc tabs so only one peer region is visible.',
    ...(url ? { evidence: `${f.evidence || ''} url=${url}`.trim() } : {}),
  }));
}

export async function run({ metrics, page, url }) {
  const report =
    metrics?.jobBudgetReport ?? (page ? await collectJobBudgetReport(page) : null);
  if (!report || report.skipped) return [];
  return findingsFromJobBudgetReport(report, url || metrics?.url || '');
}

export { isStudioShellPresent, evaluateJobBudgetFindings, countPeerJobRegionsScript };
