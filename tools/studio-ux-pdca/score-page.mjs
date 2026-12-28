#!/usr/bin/env node
/** Deterministic Studio UX scoring (DET subset + density/IA). */
import fs from "node:fs";
import path from "node:path";
import {
  deterministicOk,
  findingsFromPageJson,
  legacySubtractScore,
} from "./lib/score-page-findings.mjs";

function scoreFromPageJson(pageJson) {
  const findings = findingsFromPageJson(pageJson);
  const score = legacySubtractScore(findings);
  const blocker = findings.filter((f) => f.severity === "blocker").length;
  const critical = findings.filter((f) => f.severity === "critical").length;
  return { score, findings, blocker, critical, deterministic_ok: deterministicOk(findings) };
}

function axisScore(base, findings, ruleId, cap = 50) {
  return findings.some((f) => f.ruleId === ruleId && (f.severity === "critical" || f.severity === "major"))
    ? Math.min(cap, base)
    : base;
}

function buildLegacyAxisScores(b) {
  return {
    enterprise_ux: b.score,
    human_friendliness: Math.max(0, b.score - 5),
    wiki_functionality: b.score,
    page_identity: axisScore(b.score, b.findings, "DET.STUDIO.TITLE_NAV_MATCH", 40),
    job_budget: axisScore(b.score, b.findings, "DET.STUDIO.JOB_BUDGET", 45),
    control_density:
      b.findings.some(
        (f) =>
          f.ruleId === "DET.BUTTON.GROUP.MAX" ||
          f.ruleId === "DET.APP.PRIMARY_CTA" ||
          f.ruleId === "DET.CARD.ACTION_LIMIT",
      )
        ? Math.min(50, b.score)
        : b.score,
    overall: b.score,
  };
}

function main() {
  const cycleDir = process.argv[2];
  const outPath = process.argv[3] || path.join(cycleDir, "scores.json");
  if (!cycleDir) {
    console.error("usage: score-page.mjs <cycleDir> [outPath]");
    process.exit(2);
  }
  const beforePath = path.join(cycleDir, "page.json");
  const afterPath = path.join(cycleDir, "after-page.json");
  let before = { overall: 0 };
  let after = { overall: 0 };
  let deterministic = { deterministic_ok: true, findings: [] };

  const scoresPath = path.join(cycleDir, "scores.json");
  const platinumPath = path.join(cycleDir, "platinum-overall.json");
  let existing = {};
  if (fs.existsSync(scoresPath)) {
    existing = JSON.parse(fs.readFileSync(scoresPath, "utf8"));
  }
  const preservePlatinumBefore =
    process.env.FM_STUDIO_UX_PLATINUM_SCORE !== "0" &&
    (fs.existsSync(platinumPath) || existing.platinum || existing.before?.scoreBand);

  if (fs.existsSync(beforePath) && !preservePlatinumBefore) {
    const page = JSON.parse(fs.readFileSync(beforePath, "utf8"));
    const b = scoreFromPageJson(page);
    before = buildLegacyAxisScores(b);
    if (!fs.existsSync(afterPath)) {
      deterministic = b;
    }
  } else if (preservePlatinumBefore && existing.before) {
    before = existing.before;
    if (existing.deterministic_findings) {
      deterministic = {
        deterministic_ok: existing.deterministic_ok !== false,
        findings: existing.deterministic_findings,
      };
    }
  }

  if (fs.existsSync(afterPath)) {
    const page = JSON.parse(fs.readFileSync(afterPath, "utf8"));
    deterministic = scoreFromPageJson(page);
    after = buildLegacyAxisScores(deterministic);
  } else if (fs.existsSync(path.join(cycleDir, "assessment.json"))) {
    const assessment = JSON.parse(fs.readFileSync(path.join(cycleDir, "assessment.json"), "utf8"));
    if (assessment.scores && !process.env.FM_STUDIO_UX_PLATINUM_SCORE) {
      after = { ...assessment.scores };
      before = assessment.prior_scores ?? before;
    }
  }

  const payload = {
    before,
    after,
    deterministic_findings: deterministic.findings,
    deterministic_ok: deterministic.deterministic_ok,
    ruleset_pack: "forge-enterprise-app-pdca",
    ruleset_path: "tools/studio-ux-pdca/lib/enterprise-app-ruleset.json",
  };
  fs.writeFileSync(outPath, `${JSON.stringify(payload, null, 2)}\n`);
  console.log(JSON.stringify(payload));
}

main();
