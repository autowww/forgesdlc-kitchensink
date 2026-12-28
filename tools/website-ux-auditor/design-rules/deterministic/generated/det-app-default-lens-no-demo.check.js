/**
 * DET.APP.DEFAULT_LENS_NO_DEMO — default lens must not show undisclosed demo/mock on primary path.
 */

export const DEMO_PRIMARY_RE = /\b(demo|sample|mock)\b/i;

export const rule = {
  id: 'DET.APP.DEFAULT_LENS_NO_DEMO',
  lane: 'deterministic',
  phase: 'metrics',
  area: 'trustAndEcosystemTruth',
  scoreDimension: 'trustAndEcosystemTruth',
  defaultSeverity: 'major',
  priorityWeight: 9,
  source: 'docs/design/ux-audit/deterministic-design-rules.md#det-app-default-lens-no-demo',
};

/** @param {import('playwright').Page} page */
export async function collectDefaultLensNoDemoReport(page) {
  return page.evaluate(() => {
    const visible = (el) => {
      if (!el || el.nodeType !== 1) return false;
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 8 && rect.height > 8;
    };

    const inAdvancedTab = (el) => {
      const tab = el.closest('[role="tabpanel"], [data-studio-advanced], [data-lens="advanced"]');
      if (!tab) return false;
      return tab.getAttribute('hidden') !== 'true' && visible(tab);
    };

    /** @type {Array<Record<string, unknown>>} */
    const violations = [];

    for (const el of document.querySelectorAll('[data-demo], [data-mock]')) {
      if (!visible(el) || inAdvancedTab(el)) continue;
      violations.push({ kind: 'data-demo', selectorHint: el.id ? `#${el.id}` : el.tagName });
    }

    for (const btn of document.querySelectorAll('button, a.fc-btn, .fc-btn')) {
      if (!visible(btn) || inAdvancedTab(btn)) continue;
      const label = (btn.textContent || btn.getAttribute('aria-label') || '').trim();
      if (/\b(demo|sample|mock)\b/i.test(label) && btn.classList.contains('fc-btn')) {
        violations.push({ kind: 'primary-demo-cta', selectorHint: label.slice(0, 40) });
      }
    }

    return { violations: violations.slice(0, 8) };
  });
}

export function findingsFromDefaultLensNoDemoReport(report, url = '') {
  const violations = Array.isArray(report?.violations) ? report.violations : [];
  return violations.map((v) => ({
    severity: 'major',
    area: 'trustAndEcosystemTruth',
    message: 'Demo or mock content is visible on the default lens without Advanced/sample mode.',
    evidence: `${v.kind}:${v.selectorHint}`,
    remediation: 'Move sample data behind Wlc/Svc Advanced mode or disclose on a non-default tab.',
    ...(url ? { evidence: `${v.kind}:${v.selectorHint} url=${url}` } : {}),
  }));
}

export async function run({ metrics, page, url }) {
  const report =
    metrics?.defaultLensNoDemoReport ??
    (page ? await collectDefaultLensNoDemoReport(page) : null);
  if (!report?.violations?.length) return [];
  return findingsFromDefaultLensNoDemoReport(report, url || metrics?.url || '');
}
