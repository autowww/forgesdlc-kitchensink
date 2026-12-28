/** Extract standard audit findings from Studio PDCA page.json capture facts. */

import { evaluateJobBudgetFindings } from "./studio-job-budget.mjs";

const MECHANISM_RE = /\b(harvest|api|pipeline|edgar|tv |xbrl|multi-select|forge_)\b/i;
const OUTCOME_RE = /\b(find|compare|track|review|watch|list|monitor|open|add|create|start)\b/i;

function normalizeLabel(s) {
  return String(s || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function isIssuerHubRoute(pageJson) {
  const routePath = pageJson.path || "";
  const url = pageJson.url || "";
  return /\/companies\/[^/]+/i.test(routePath) || /\/companies\/[^/]+/i.test(url);
}

function mkFinding({ ruleId, severity, message, axis, evidence = "" }) {
  return {
    ruleId,
    severity,
    lane: "deterministic",
    message,
    axis: axis || null,
    evidence,
    url: "",
  };
}

/**
 * @param {object} pageJson
 * @returns {object[]}
 */
export function findingsFromPageJson(pageJson) {
  const findings = [];
  const h1 = pageJson.h1 || "";
  const rail = pageJson.active_rail_label || "";
  const issuerHub = isIssuerHubRoute(pageJson);

  if (!h1) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.H1",
        severity: "major",
        axis: "page_identity",
        message: "Missing visible H1",
      }),
    );
  }

  if (h1 && rail && normalizeLabel(h1) !== normalizeLabel(rail) && !issuerHub) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.TITLE_NAV_MATCH",
        severity: "critical",
        axis: "page_identity",
        message: `H1 "${h1}" does not match active rail "${rail}"`,
      }),
    );
  } else if (issuerHub && h1 && rail && normalizeLabel(h1) !== normalizeLabel(rail)) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.TITLE_NAV_MATCH",
        severity: "minor",
        axis: "page_identity",
        message: `Issuer hub: H1 "${h1}" intentionally differs from parent rail "${rail}"`,
      }),
    );
  }

  const h2 = pageJson.h2_count ?? 0;
  const hasTabs = Boolean(pageJson.has_tablist);
  const peerRegions = pageJson.visible_peer_job_regions ?? 0;
  for (const jb of evaluateJobBudgetFindings({
    h2Count: h2,
    hasTablist: hasTabs,
    visiblePeerJobRegions: peerRegions,
  })) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.JOB_BUDGET",
        severity: jb.severity,
        axis: "job_budget",
        message: jb.message,
        evidence: jb.evidence || "",
      }),
    );
  }

  const maxRow = pageJson.max_action_row_buttons ?? 0;
  if (maxRow > 3) {
    findings.push(
      mkFinding({
        ruleId: "DET.BUTTON.GROUP.MAX",
        severity: "major",
        axis: "control_density",
        message: `Action row has ${maxRow} buttons (max 3)`,
      }),
    );
  }

  const primary = pageJson.primary_cta_count ?? 0;
  if (primary > 1) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.PRIMARY_CTA",
        severity: "major",
        axis: "control_density",
        message: `${primary} primary CTAs visible (max 1)`,
      }),
    );
  }

  for (const group of pageJson.visible_horizontal_button_groups || []) {
    const count = group.count ?? group.buttonCount ?? 0;
    if (count > 3) {
      findings.push(
        mkFinding({
          ruleId: "DET.BUTTON.GROUP.MAX",
          severity: "major",
          axis: "control_density",
          message: `Horizontal button group has ${count} actions (max 3): ${group.selector || group.labels?.join(", ") || ""}`,
          evidence: (group.labels || []).join(", "),
        }),
      );
    }
  }

  for (const strip of pageJson.card_action_strips || []) {
    const count = strip.actionCount ?? strip.count ?? 0;
    if (count > 1) {
      findings.push(
        mkFinding({
          ruleId: "DET.CARD.ACTION_LIMIT",
          severity: "warn",
          axis: "control_density",
          message: `Card action strip has ${count} primary-equivalent actions (max 1)`,
          evidence: strip.selector || "",
        }),
      );
    }
  }

  for (const sc of pageJson.segmented_control_groups || []) {
    const count = sc.buttonCount ?? sc.count ?? 0;
    if (count > 6) {
      findings.push(
        mkFinding({
          ruleId: "DET.STUDIO.JOB_BUDGET",
          severity: "warn",
          axis: "job_budget",
          message: `Segmented control has ${count} mode buttons — consider nested Svc`,
          evidence: (sc.labels || []).join(", "),
        }),
      );
    }
  }

  const lead = (pageJson.lead_text || "").toLowerCase();
  const mechanism = MECHANISM_RE.test(lead);
  const outcome = OUTCOME_RE.test(lead);
  if (lead && mechanism && !outcome) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.MECHANISM_LEAD",
        severity: "warn",
        axis: "human_outcome",
        message: "Lead copy is mechanism-first without outcome language",
      }),
    );
  }

  const emptyHeading = (pageJson.empty_heading || "").toLowerCase();
  const emptyCta = (pageJson.empty_cta || "").toLowerCase();
  for (const [label, text] of [
    ["empty heading", emptyHeading],
    ["empty CTA", emptyCta],
  ]) {
    if (!text) continue;
    if (MECHANISM_RE.test(text) && !OUTCOME_RE.test(text)) {
      findings.push(
        mkFinding({
          ruleId: "DET.STUDIO.MECHANISM_LEAD",
          severity: "major",
          axis: "human_outcome",
          message: `${label} is mechanism-first without outcome language`,
          evidence: text.slice(0, 120),
        }),
      );
    }
  }

  if (pageJson.progress_complete_while_idle) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.PROGRESS_BOUND_TO_JOB",
        severity: "major",
        axis: "human_outcome",
        message: "Progress shows complete while workspace is empty, idle, or error",
      }),
    );
  }

  if (pageJson.demo_on_default_lens) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.DEFAULT_LENS_NO_DEMO",
        severity: "major",
        axis: "job_budget",
        message: "Demo or mock content visible on default lens",
      }),
    );
  }

  if (pageJson.record_set_needs_table) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.RECORD_SET_TABLE",
        severity: "major",
        axis: "job_budget",
        message: "Record-set job uses card gallery instead of data table",
        evidence: pageJson.record_set_needs_table_evidence || "",
      }),
    );
  }

  if (pageJson.lifecycle_bar_as_wizard) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.LIFECYCLE_NOT_WIZARD",
        severity: "major",
        axis: "job_budget",
        message: "Lifecycle stage bar (Fwb) is acting as user-driven wizard stepper",
      }),
    );
  }

  const scrollH = pageJson.scroll_height ?? 0;
  const shotH = pageJson.screenshot_height ?? 0;
  if (scrollH > 900 && shotH > 0 && shotH < scrollH * 0.9 && !pageJson.capture_capped) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.FULLPAGE_SHOT",
        severity: "critical",
        axis: "job_budget",
        message: `Screenshot height ${shotH} << scroll height ${scrollH}`,
      }),
    );
  }

  if ((pageJson.ks_hash_count ?? 0) < 1) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.HASH",
        severity: "warn",
        axis: "control_density",
        message: "No data-ks-hash on page",
      }),
    );
  }
  if ((pageJson.testid_count ?? 0) < 1) {
    findings.push(
      mkFinding({
        ruleId: "DET.STUDIO.TESTID",
        severity: "minor",
        axis: "control_density",
        message: "No data-testid anchors",
      }),
    );
  }

  const banner = pageJson.freshness_banner_contrast;
  if (banner?.present && banner.contrastRatio != null && banner.contrastRatio < 4.5) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.DATA_REFRESH_STALENESS",
        severity: "major",
        axis: "human_outcome",
        message: `Stale/freshness banner contrast ${banner.contrastRatio} below 4.5:1`,
        evidence: banner.selector || "",
      }),
    );
  } else if (banner?.present && !banner.hasRefreshAction) {
    findings.push(
      mkFinding({
        ruleId: "DET.APP.DATA_REFRESH_STALENESS",
        severity: "warn",
        axis: "human_outcome",
        message: "Data freshness banner present without visible refresh/retry action",
      }),
    );
  }

  return findings;
}

/**
 * @param {object[]} findings
 * @param {string} [url]
 */
export function toAuditFindings(findings, url = "") {
  return findings.map((f) => ({
    ...f,
    url: f.url || url,
    checkId: f.checkId || f.ruleId,
  }));
}

/**
 * Legacy subtract-from-100 score for debug / fallback.
 * @param {object[]} findings
 */
export function legacySubtractScore(findings) {
  const penalties = { blocker: 30, critical: 25, major: 15, warn: 8, minor: 3 };
  let score = 100;
  for (const f of findings) {
    score -= penalties[f.severity] ?? 5;
  }
  return Math.max(0, Math.min(100, score));
}

export function deterministicOk(findings) {
  return !findings.some((f) => f.severity === "blocker" || f.severity === "critical");
}
