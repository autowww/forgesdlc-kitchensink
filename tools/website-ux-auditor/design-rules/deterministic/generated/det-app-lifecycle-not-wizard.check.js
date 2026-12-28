/**
 * DET.APP.LIFECYCLE_NOT_WIZARD — Fwb stage bar must not be the only Back/Next stepper.
 */

export const rule = {
  id: 'DET.APP.LIFECYCLE_NOT_WIZARD',
  lane: 'deterministic',
  phase: 'metrics',
  area: 'workflowContinuity',
  scoreDimension: 'workflowContinuity',
  defaultSeverity: 'major',
  priorityWeight: 9,
  source: 'docs/design/ux-audit/deterministic-design-rules.md#det-app-lifecycle-not-wizard',
};

/** @param {import('playwright').Page} page */
export async function collectLifecycleNotWizardReport(page) {
  return page.evaluate(() => {
    const visible = (el) => {
      if (!el || el.nodeType !== 1) return false;
      const style = window.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden') return false;
      const rect = el.getBoundingClientRect();
      return rect.width > 8 && rect.height > 8;
    };

    const stageBar = document.querySelector(
      '.ks-fe-stagebar, [data-ks-type="Fwb"], [data-ks-hash="Fwb"], .forge-workflow-stage-bar',
    );
    if (!stageBar || !visible(stageBar)) return { violations: [] };

    const wizard = document.querySelector(
      '[data-ks-type="Swz"], .ks-fe-wizard, [data-wizard-step], .wizard-steps',
    );
    if (wizard && visible(wizard)) return { violations: [] };

    const actions = [...document.querySelectorAll('button, a.fc-btn')].filter((el) => {
      if (!visible(el)) return false;
      const t = (el.textContent || '').trim().toLowerCase();
      return t === 'back' || t === 'next' || t === 'previous' || t.startsWith('step ');
    });

    const onlyStepper =
      actions.length >= 2 &&
      actions.every((el) => stageBar.contains(el) || el.closest('.ks-fe-stagebar, [data-ks-type="Fwb"]'));

    if (onlyStepper) {
      return { violations: [{ selectorHint: '.ks-fe-stagebar' }] };
    }
    return { violations: [] };
  });
}

export function findingsFromLifecycleNotWizardReport(report, url = '') {
  const violations = Array.isArray(report?.violations) ? report.violations : [];
  return violations.map((v) => ({
    severity: 'major',
    area: 'workflowContinuity',
    message: 'Lifecycle stage bar (Fwb) is acting as a user-driven wizard stepper.',
    evidence: String(v.selectorHint || ''),
    remediation: 'Use Swz for user-driven steps, or remove Back/Next from Fwb (system lifecycle only).',
    ...(url ? { evidence: `${v.selectorHint} url=${url}` } : {}),
  }));
}

export async function run({ metrics, page, url }) {
  const report =
    metrics?.lifecycleNotWizardReport ??
    (page ? await collectLifecycleNotWizardReport(page) : null);
  if (!report?.violations?.length) return [];
  return findingsFromLifecycleNotWizardReport(report, url || metrics?.url || '');
}
