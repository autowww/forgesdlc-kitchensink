#!/usr/bin/env node
/** Offline replay of platinum scoring across a campaign workbench directory. */
import fs from "node:fs";
import path from "node:path";
import { buildPlatinumScore, buildAuditDataFromCycle } from "./score-studio-platinum.mjs";
import { findingsFromPageJson, toAuditFindings } from "./lib/score-page-findings.mjs";

function walkCycles(root) {
  const cycles = [];
  if (!fs.existsSync(root)) return cycles;
  for (const pageDir of fs.readdirSync(path.join(root, "pages") || root)) {
    const pagePath = path.join(root, "pages", pageDir);
    if (!fs.statSync(pagePath).isDirectory()) continue;
    for (const iter of fs.readdirSync(pagePath)) {
      const cycle = path.join(pagePath, iter);
      if (fs.existsSync(path.join(cycle, "page.json"))) cycles.push({ slug: pageDir, cycle });
    }
  }
  return cycles;
}

function main() {
  const campaignDir = process.argv[2];
  if (!campaignDir) {
    console.error("usage: replay-platinum-score.mjs <campaignDir>");
    process.exit(2);
  }
  const cycles = walkCycles(campaignDir);
  const rows = [];
  let sum = 0;
  for (const { slug, cycle } of cycles) {
    const assessmentPath = path.join(cycle, "assessment.json");
    const assessment = fs.existsSync(assessmentPath) ? JSON.parse(fs.readFileSync(assessmentPath, "utf8")) : null;
    let auditData = buildAuditDataFromCycle(cycle, "before");
    if (!fs.existsSync(path.join(cycle, "pdca-audit-data.json"))) {
      const page = JSON.parse(fs.readFileSync(path.join(cycle, "page.json"), "utf8"));
      auditData.findings = toAuditFindings(findingsFromPageJson(page), page.url || "");
      fs.writeFileSync(path.join(cycle, "pdca-audit-data.json"), `${JSON.stringify(auditData, null, 2)}\n`);
    }
    const platinum = buildPlatinumScore({
      auditData,
      assessment,
      aiFindingsPath: path.join(cycle, "gpt-ai-findings.json"),
      phase: "before",
      legacyGptOverall: assessment?._legacy_gpt_scores?.overall ?? assessment?.scores?.overall ?? null,
    });
    fs.writeFileSync(path.join(cycle, "platinum-overall.json"), `${JSON.stringify(platinum, null, 2)}\n`);
    rows.push({
      slug,
      overall: platinum.overall,
      band: platinum.scoreBand?.label,
      legacy: platinum.legacyGptOverall,
      findings: auditData.findings?.length ?? 0,
    });
    sum += platinum.overall;
  }
  const mean = rows.length ? Math.round((sum / rows.length) * 10) / 10 : 0;
  console.log(JSON.stringify({ campaignDir, pages: rows.length, meanPlatinum: mean, rows }, null, 2));
}

main();
