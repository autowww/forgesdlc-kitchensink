/**
 * DET.APP.PROGRESS_BOUND_TO_JOB — progress must not show complete while workspace is idle/empty.
 */

export const rule = {
  id: 'DET.APP.PROGRESS_BOUND_TO_JOB',
  lane: 'deterministic',
  phase: 'metrics',
  area: 'stateFeedbackRecovery',
  scoreDimension: 'stateFeedbackRecovery',
  defaultSeverity: 'major',
  priorityWeight: 10,
  source: 'docs/design/ux-audit/deterministic-design-rules.md#det-app-progress-bound-to-job',
};

/** @param {import('playwright').Page} page */
export async function collectProgressBoundReport(page) {
  return page.evaluate(() => {
    const visible = (el) => {
      if (!el || el.nodeType !== 1) return false;
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 8 && rect.height > 8;
    };

    const workspace =
      document.querySelector('[data-studio-workspace]') ||
      document.querySelector('main.fc-main') ||
      document.querySelector('main');
    if (!workspace) return { violations: [] };

    const idleState = workspace.querySelector(
      '[data-studio-primary-state="empty"], [data-studio-primary-state="idle"], .studio-state--empty, .studio-state--idle, .empty-state',
    );
    const errorState = workspace.querySelector(
      '[data-studio-primary-state="error"], .studio-state--error',
    );
    const workspaceIdle = Boolean(idleState || errorState);

    /** @type {Array<Record<string, unknown>>} */
    const violations = [];

    for (const bar of workspace.querySelectorAll('[role="progressbar"]')) {
      if (!visible(bar)) continue;
      const max = Number(bar.getAttribute('aria-valuemax') ?? 100);
      const now = Number(bar.getAttribute('aria-valuenow') ?? 0);
      const pct = max > 0 ? now / max : 0;
      if (workspaceIdle && pct >= 0.99) {
        violations.push({ selectorHint: bar.id ? `#${bar.id}` : '[role=progressbar]' });
      }
    }

    for (const gauge of workspace.querySelectorAll(
      '.progress-bar, [data-progress], .ks-fe-async-op__bar, [data-ks-type="Fao"] .progress',
    )) {
      if (!visible(gauge)) continue;
      const text = (gauge.textContent || '').trim();
      if (/\b100\s*%|complete|done\b/i.test(text) && workspaceIdle) {
        violations.push({ selectorHint: gauge.className?.toString().slice(0, 40) || '.progress' });
      }
    }

    return { violations: violations.slice(0, 6) };
  });
}

export function findingsFromProgressBoundReport(report, url = '') {
  const violations = Array.isArray(report?.violations) ? report.violations : [];
  return violations.map((v) => ({
    severity: 'major',
    area: 'stateFeedbackRecovery',
    message: 'Progress shows complete while workspace is empty, idle, or error.',
    evidence: `container="${String(v.selectorHint || '')}"`,
    remediation: 'Bind ForgeAsyncOperation (Fao) to real job receipts; hide or reset progress when idle.',
    ...(url ? { evidence: `container="${v.selectorHint}" url=${url}` } : {}),
  }));
}

export async function run({ metrics, page, url }) {
  const report =
    metrics?.progressBoundReport ?? (page ? await collectProgressBoundReport(page) : null);
  if (!report?.violations?.length) return [];
  return findingsFromProgressBoundReport(report, url || metrics?.url || '');
}
