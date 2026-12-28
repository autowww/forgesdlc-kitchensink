import assert from "node:assert/strict";
import { findingsFromPageJson } from "./score-page-findings.mjs";
import { buildPlatinumScore } from "../score-studio-platinum.mjs";

const graphEvidencePage = {
  slug: "graph-evidence",
  path: "/companies/NVDA/graph-evidence",
  title: "Graph evidence",
  h1: "NVIDIA CORP",
  active_rail_label: "Watchlists",
  h2_count: 3,
  has_tablist: true,
  primary_cta_count: 2,
  max_action_row_buttons: 2,
  visible_horizontal_button_groups: [
    { selector: ".fm-compare-actions", count: 9, labels: ["A", "B", "C", "D", "E", "F", "G", "H", "I"] },
  ],
  card_action_strips: [{ selector: ".fc-card", actionCount: 3 }],
  lead_text: "Harvest pipeline for EDGAR filings",
  ks_hash_count: 2,
  testid_count: 4,
  scroll_height: 1200,
  screenshot_height: 1180,
};

const findings = findingsFromPageJson(graphEvidencePage);
assert.ok(findings.some((f) => f.ruleId === "DET.BUTTON.GROUP.MAX"), "expects button group finding");
assert.ok(findings.some((f) => f.ruleId === "DET.CARD.ACTION_LIMIT"), "expects card strip finding");

const auditData = {
  schemaVersion: 1,
  siteKind: "a11y-studio",
  pageSlug: "graph-evidence",
  pageType: "studio_ops",
  findings,
  crawlSummary: { staticOnly: false },
};

const platinum = buildPlatinumScore({ auditData, phase: "before" });
assert.ok(platinum.overall <= 75, `graph-evidence platinum should be <= 75, got ${platinum.overall}`);
assert.notEqual(platinum.scoreBand?.id, "excellent", "should not be Excellent band");

console.log(JSON.stringify({ ok: true, overall: platinum.overall, band: platinum.scoreBand?.label }));
