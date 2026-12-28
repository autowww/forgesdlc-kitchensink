#!/usr/bin/env node
/**
 * Canonical Studio PDCA platinum UX scorer — merges DET + AI findings via scenario log-penalty model.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  aiFindingToAuditDataFinding,
  filterScoreableAiFindings,
  loadAiScoreGateOptionsFromEnv,
} from "../website-ux-auditor/lib/ai-audit-batches.js";
import {
  computeScenarioUxScores,
  SCENARIO_DIMENSION_IDS,
} from "../ui-app-audit/lib/scenario-ux-score.mjs";
import { findingsFromPageJson, toAuditFindings } from "./lib/score-page-findings.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const RULESET_PATH = path.join(__dirname, "lib/enterprise-app-ruleset.json");

/** Map scenario dimension → PDCA briefing axis. */
const DIMENSION_TO_PDCA_AXIS = {
  appShellStability: "page_identity",
  informationArchitecture: "page_identity",
  narrativeHero: "human_outcome",
  depthAndTechnicalDisclosure: "human_outcome",
  trustAndEcosystemTruth: "human_outcome",
  visualRhythmFirstScreen: "job_budget",
  accessibilitySemanticsMeta: "control_density",
  visualCatalogGovernance: "control_density",
  workflowContinuity: "job_budget",
  stateFeedbackRecovery: "human_outcome",
  dataActionability: "control_density",
};

const WIKI_AXIS = "wiki_functionality";

function loadJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function resolvePageType(pageJson) {
  if (pageJson.page_type) return pageJson.page_type;
  if (pageJson.requires_dual_wiki_gate) return "wiki_graph";
  const title = String(pageJson.title || "").toLowerCase();
  if (title.includes("wiki") || title.includes("graph")) return "wiki_graph";
  return "studio_ops";
}

function dedupeFindings(findings) {
  const seen = new Set();
  const out = [];
  for (const f of findings) {
    const key = `${f.ruleId || f.principleId}|${f.severity}|${(f.message || "").slice(0, 80)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(f);
  }
  return out;
}

function normalizeGptFindings(assessment) {
  const raw = assessment?.findings || [];
  const out = [];
  for (const f of raw) {
    const lane = String(f.lane || "").toLowerCase();
    if (lane === "deterministic" || f.rule_id?.startsWith("DET.")) continue;
    const principleId = f.principleId || f.principle_id || f.rule_id || "";
    if (!principleId && !f.title) continue;
    out.push(
      aiFindingToAuditDataFinding({
        principleId: principleId || "AI.PREMIUM.ENTERPRISE_FEEL",
        severity: f.severity || "minor",
        title: f.evidence || f.title || f.message || "",
        evidence: f.evidence || f.message || "",
        guardrail: f.guardrail || f.axis || "ai-judgment",
        confidence: f.confidence ?? 0.75,
        deterministicCoverage: f.deterministicCoverage || f.deterministic_coverage || "none",
        candidateDeterministicRule: f.candidateDeterministicRule || f.candidate_deterministic_rule || "",
        url: f.url || "",
      }),
    );
  }
  return out;
}

function rollupPdcaAxes(dimensions, pageType, ruleset) {
  const wikiRule = (ruleset.axes || []).find((a) => a.id === WIKI_AXIS);
  const wikiNa = wikiRule?.naUnlessPageTypes?.length && !wikiRule.naUnlessPageTypes.includes(pageType);
  /** @type {Record<string, { score: number, findingCount: number }>} */
  const axes = {};
  for (const axis of ruleset.axes || []) {
    if (axis.id === WIKI_AXIS && wikiNa) {
      axes[axis.id] = { score: 100, findingCount: 0, excluded: true };
      continue;
    }
    axes[axis.id] = { score: 100, findingCount: 0 };
  }
  for (const dimId of SCENARIO_DIMENSION_IDS) {
    const pdcaAxis = DIMENSION_TO_PDCA_AXIS[dimId];
    if (!pdcaAxis || !axes[pdcaAxis]) continue;
    const dim = dimensions[dimId];
    if (!dim) continue;
    const prev = axes[pdcaAxis].score;
    axes[pdcaAxis].score = Math.min(prev, dim.score);
    axes[pdcaAxis].findingCount += dim.findingCount || 0;
  }
  return axes;
}

/**
 * @param {object} opts
 */
export function buildPlatinumScore(opts) {
  const {
    auditData,
    assessment = null,
    aiFindingsPath = null,
    phase = "before",
    legacyGptOverall = null,
  } = opts;

  const ruleset = loadJson(RULESET_PATH);
  const pageType = auditData.pageType || "studio_ops";
  const aiGate = loadAiScoreGateOptionsFromEnv();

  let aiFindings = [];
  if (aiFindingsPath && fs.existsSync(aiFindingsPath)) {
    const aiPayload = loadJson(aiFindingsPath);
    aiFindings = (aiPayload.findings || []).map((f) =>
      f.lane === "ai" ? f : aiFindingToAuditDataFinding(f),
    );
  } else if (assessment) {
    aiFindings = normalizeGptFindings(assessment);
  }

  const detFindings = auditData.findings || [];
  const merged = dedupeFindings([...detFindings, ...filterScoreableAiFindings(aiFindings, aiGate)]);

  const scenarioScores = computeScenarioUxScores({
    auditData: { ...auditData, findings: merged, siteKind: auditData.siteKind || "a11y-studio" },
    findings: merged,
    siteKind: auditData.siteKind || "a11y-studio",
    minAiConfidence: aiGate.minConfidence,
  });

  const pdcaAxes = rollupPdcaAxes(scenarioScores.dimensions, pageType, ruleset);

  return {
    schema: "forge.studio_ux_platinum_score.v1",
    phase,
    overall: scenarioScores.overall,
    scoreBand: scenarioScores.scoreBand,
    dimensions: scenarioScores.dimensions,
    pdcaAxes,
    topDamageContributors: scenarioScores.topDamageContributors,
    coverage: scenarioScores.coverage,
    profile: scenarioScores.profile,
    legacyGptOverall,
    version: scenarioScores.version,
    formula: scenarioScores.formula,
    generatedAt: new Date().toISOString(),
  };
}

function assessmentFindingsToAudit(assessment, url = "") {
  const out = [];
  for (const f of assessment?.findings || []) {
    if (!f || typeof f !== "object") continue;
    const ruleId = String(f.rule_id || f.ruleId || f.principleId || "");
    const lane = String(f.lane || "").toLowerCase();
    if (lane === "ai" || ruleId.startsWith("AI.")) {
      out.push(
        aiFindingToAuditDataFinding({
          principleId: ruleId || "AI.PREMIUM.ENTERPRISE_FEEL",
          severity: f.severity || "minor",
          title: f.evidence || f.title || "",
          evidence: f.evidence || "",
          guardrail: f.axis || "ai-judgment",
          confidence: f.confidence ?? 0.75,
          deterministicCoverage: f.deterministicCoverage || f.deterministic_coverage || "none",
          url,
        }),
      );
      continue;
    }
    if (!ruleId) continue;
    out.push({
      ruleId,
      severity: f.severity || "minor",
      lane: "deterministic",
      message: f.evidence || f.message || ruleId,
      evidence: f.evidence || "",
      axis: f.axis || null,
      url,
      checkId: ruleId,
    });
  }
  return out;
}

export function buildAuditDataFromCycle(cycleDir, phase = "before") {
  const pagePath = phase === "after" ? path.join(cycleDir, "after-page.json") : path.join(cycleDir, "page.json");
  const auditPath = path.join(cycleDir, "pdca-audit-data.json");
  const pageJson = fs.existsSync(pagePath) ? loadJson(pagePath) : {};
  const domFindings = toAuditFindings(findingsFromPageJson(pageJson), pageJson.url || "");
  const assessmentPath = path.join(cycleDir, "assessment.json");
  const assessment = fs.existsSync(assessmentPath) ? loadJson(assessmentPath) : null;
  const assessmentFindings = assessment ? assessmentFindingsToAudit(assessment, pageJson.url || "") : [];
  const existing = fs.existsSync(auditPath) ? loadJson(auditPath).findings || [] : [];
  const findings = dedupeFindings([...existing, ...domFindings, ...assessmentFindings]);
  return {
    schemaVersion: 1,
    siteKind: "a11y-studio",
    pageSlug: pageJson.slug || "",
    pageType: resolvePageType(pageJson),
    url: pageJson.url || "",
    phase,
    detRuleMode: process.env.STUDIO_UX_PDca_DET_RULES || "core",
    findings,
    crawlSummary: { staticOnly: false },
  };
}

function main() {
  const args = process.argv.slice(2);
  const cycleDir = args[0];
  if (!cycleDir) {
    console.error("usage: score-studio-platinum.mjs <cycleDir> [--phase before|after]");
    process.exit(2);
  }
  const phaseIdx = args.indexOf("--phase");
  const phase = phaseIdx !== -1 ? args[phaseIdx + 1] : "before";

  const assessmentPath = path.join(cycleDir, "assessment.json");
  const assessment = fs.existsSync(assessmentPath) ? loadJson(assessmentPath) : null;
  const aiPath = path.join(cycleDir, "gpt-ai-findings.json");
  const legacyGpt = assessment?.scores?.overall ?? null;

  const auditData = buildAuditDataFromCycle(cycleDir, phase);
  const platinum = buildPlatinumScore({
    auditData,
    assessment,
    aiFindingsPath: aiPath,
    phase,
    legacyGptOverall: legacyGpt,
  });

  const outName = phase === "after" ? "platinum-overall-after.json" : "platinum-overall.json";
  fs.writeFileSync(path.join(cycleDir, outName), `${JSON.stringify(platinum, null, 2)}\n`);
  if (phase === "before") {
    fs.writeFileSync(path.join(cycleDir, "platinum-overall.json"), `${JSON.stringify(platinum, null, 2)}\n`);
  }

  const scoresPath = path.join(cycleDir, "scores.json");
  let scores = {};
  if (fs.existsSync(scoresPath)) {
    scores = loadJson(scoresPath);
  }
  const slice = {
    overall: platinum.overall,
    scoreBand: platinum.scoreBand,
    dimensions: platinum.pdcaAxes,
  };
  if (phase === "after") {
    scores.after = slice;
    scores.platinum_after = platinum;
  } else {
    scores.before = slice;
    scores.platinum = platinum;
  }
  scores.ruleset_pack = "forge-enterprise-app-pdca-platinum";
  scores.deterministic_ok = !platinum.topDamageContributors?.some(
    (c) => c.severity === "critical" || c.severity === "blocker",
  );
  fs.writeFileSync(scoresPath, `${JSON.stringify(scores, null, 2)}\n`);
  console.log(JSON.stringify({ ok: true, overall: platinum.overall, band: platinum.scoreBand?.label }));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main();
}
