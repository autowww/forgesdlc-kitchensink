#!/usr/bin/env node
/**
 * Page-level DET audit for Studio UX PDCA — merges capture DOM findings + optional Playwright DET lane.
 * Usage: node audit-pdca-page.mjs <cycleDir> <studioBaseUrl> [consumerRepoRoot] [--phase before|after]
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

import { collectDomMetrics } from "../website-ux-auditor/lib/dom-metrics.js";
import {
  createDesignRuleRuntime,
  loadDesignRuleRegistry,
} from "../website-ux-auditor/lib/design-rule-runtime.js";
import { pageHasReactPrimitiveRoots } from "../ui-app-audit/lib/studio-dynamic-ux-ruleset.mjs";
import { studioUxDetRuntimeOpts } from "../ui-app-audit/lib/studio-ux-det-policy.mjs";
import { findingsFromPageJson, toAuditFindings } from "./lib/score-page-findings.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const CORE_DET_RULES = new Set([
  "DET.STUDIO.H1",
  "DET.STUDIO.TITLE_NAV_MATCH",
  "DET.STUDIO.JOB_BUDGET",
  "DET.STUDIO.MECHANISM_LEAD",
  "DET.STUDIO.FULLPAGE_SHOT",
  "DET.STUDIO.HASH",
  "DET.STUDIO.TESTID",
  "DET.BUTTON.GROUP.MAX",
  "DET.CARD.ACTION_LIMIT",
  "DET.APP.PRIMARY_CTA",
  "DET.APP.DATA_REFRESH_STALENESS",
]);

function resolvePlaywright() {
  const require = createRequire(import.meta.url);
  const candidates = [
    process.env.FORGE_STUDIO_UX_PLAYWRIGHT_ROOT,
    process.env.STUDIO_UI_ROOT,
    path.join(process.env.CONSUMER_REPO_ROOT || "", "studio-ui"),
    path.join(__dirname, "../../../forge-market/studio-ui"),
  ].filter(Boolean);
  for (const root of candidates) {
    const pkg = path.join(root, "node_modules", "playwright");
    if (fs.existsSync(pkg)) {
      return require(path.join(pkg, "index.js"));
    }
  }
  return null;
}

function resolvePageType(pageJson) {
  if (pageJson.page_type) return pageJson.page_type;
  if (pageJson.requires_dual_wiki_gate) return "wiki_graph";
  const title = String(pageJson.title || "").toLowerCase();
  if (title.includes("wiki") || title.includes("graph")) return "wiki_graph";
  return "studio_ops";
}

function normalizeDetFinding(f, url) {
  return {
    ruleId: f.ruleId || f.checkId || "DET.UNKNOWN",
    severity: f.severity || "minor",
    lane: "deterministic",
    message: f.message || f.evidence || "",
    evidence: f.evidence || "",
    axis: f.area || null,
    url: f.url || url,
    checkId: f.checkId || f.ruleId,
  };
}

function dedupeFindings(findings) {
  const seen = new Set();
  const out = [];
  for (const f of findings) {
    const key = `${f.ruleId}|${f.severity}|${(f.message || "").slice(0, 100)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(f);
  }
  return out;
}

async function applyActions(page, actions = []) {
  for (const action of actions) {
    if (action.type === "wait") {
      await page.waitForTimeout(action.ms ?? 500);
      continue;
    }
    if (action.type === "click") {
      const root = action.within ? page.locator(action.within) : page;
      if (action.name_regex) {
        const role = action.role || "button";
        await root.getByRole(role, { name: new RegExp(action.name_regex) }).first().click();
      } else if (action.role && action.name) {
        await root.getByRole(action.role, { name: action.name, exact: action.exact === true }).click();
      } else if (action.selector) {
        await root.locator(action.selector).first().click();
      }
      continue;
    }
    if (action.type === "goto_tab" && action.name) {
      const tab = page.getByRole("tab", { name: action.name, exact: false });
      if ((await tab.count()) > 0) await tab.first().click();
      else await page.getByRole("button", { name: action.name, exact: false }).first().click();
      continue;
    }
    if (action.type === "goto_rail" && action.name) {
      const tab = page.getByRole("tab", { name: action.name, exact: false });
      if ((await tab.count()) > 0) await tab.first().click();
      else {
        const btn = page.getByRole("button", { name: action.name, exact: false });
        if ((await btn.count()) > 0) await btn.first().click();
        else await page.locator(".fc-chip", { hasText: action.name }).first().click();
      }
    }
  }
}

async function runPlaywrightDet({ pageJson, studioUrl, consumerRepo, detMode }) {
  const playwrightModule = resolvePlaywright();
  if (!playwrightModule) return [];

  const { chromium } = playwrightModule;
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const target = new URL(pageJson.path, studioUrl).toString();

  try {
    await page.goto(target, { waitUntil: "networkidle", timeout: 90_000 });
    await applyActions(page, pageJson.actions || []);
    await page.waitForTimeout(800);

    const registry = await loadDesignRuleRegistry();
    const includePrimitives = await pageHasReactPrimitiveRoots(page);
    const detOpts = await studioUxDetRuntimeOpts("a11y-studio", { registry, includePrimitives });
    let onlyIds = detOpts.onlyDeterministicRuleIds || [];
    if (detMode === "core") {
      onlyIds = onlyIds.filter((id) => CORE_DET_RULES.has(id));
    } else if (detMode === "full" && resolvePageType(pageJson) !== "wiki_graph") {
      onlyIds = onlyIds.filter((id) => CORE_DET_RULES.has(id));
    }

    const uxRuntime = await createDesignRuleRuntime({
      onlyDeterministicRuleIds: onlyIds,
      excludeDeterministicRuleIds: detOpts.excludeDeterministicRuleIds,
    });

    const metrics = await collectDomMetrics(page, target);
    const ctx = {
      siteKind: "a11y-studio",
      repoRoot: consumerRepo || process.cwd(),
      structure: { pageType: "app-shell" },
    };
    const { findings } = await uxRuntime.runDeterministicRulesWithTrace({
      metrics,
      url: target,
      page,
      repoRoot: consumerRepo || process.cwd(),
      ctx,
    });
    return findings.map((f) => normalizeDetFinding(f, target));
  } finally {
    await browser.close();
  }
}

async function main() {
  const args = process.argv.slice(2);
  const cycleDir = args[0];
  const studioUrl = args[1];
  const consumerRepo = args[2] && !args[2].startsWith("--") ? args[2] : process.env.CONSUMER_REPO_ROOT || "";
  const phaseIdx = args.indexOf("--phase");
  const phase = phaseIdx !== -1 ? args[phaseIdx + 1] : "before";

  if (!cycleDir) {
    console.error("usage: audit-pdca-page.mjs <cycleDir> <studioUrl> [consumerRepo] [--phase before|after]");
    process.exit(2);
  }

  const pagePath =
    phase === "after" ? path.join(cycleDir, "after-page.json") : path.join(cycleDir, "page.json");
  if (!fs.existsSync(pagePath)) {
    console.error(`missing ${pagePath}`);
    process.exit(2);
  }

  const pageJson = JSON.parse(fs.readFileSync(pagePath, "utf8"));
  const detMode = (process.env.STUDIO_UX_PDca_DET_RULES || "core").toLowerCase();
  const manifestActionsPath = path.join(cycleDir, "page-manifest-entry.json");
  if (fs.existsSync(manifestActionsPath)) {
    const entry = JSON.parse(fs.readFileSync(manifestActionsPath, "utf8"));
    pageJson.actions = entry.actions || pageJson.actions;
    pageJson.path = entry.path || pageJson.path;
  }

  const domFindings = toAuditFindings(findingsFromPageJson(pageJson), pageJson.url || "");
  let detFindings = [];
  if (studioUrl && process.env.STUDIO_UX_PDca_SKIP_PLAYWRIGHT_DET !== "1") {
    try {
      detFindings = await runPlaywrightDet({ pageJson, studioUrl, consumerRepo, detMode });
    } catch (err) {
      console.error(JSON.stringify({ ok: false, warn: "playwright_det_failed", error: String(err?.message || err) }));
    }
  }

  const merged = dedupeFindings([...domFindings, ...detFindings]);
  const payload = {
    schemaVersion: 1,
    siteKind: "a11y-studio",
    pageSlug: pageJson.slug || "",
    pageType: resolvePageType(pageJson),
    url: pageJson.url || "",
    phase,
    detRuleMode: detMode,
    findings: merged,
    crawlSummary: { staticOnly: detFindings.length === 0 && process.env.STUDIO_UX_PDca_SKIP_PLAYWRIGHT_DET === "1" },
  };

  const outPath = path.join(cycleDir, "pdca-audit-data.json");
  fs.writeFileSync(outPath, `${JSON.stringify(payload, null, 2)}\n`);
  console.log(JSON.stringify({ ok: true, findings: merged.length, outPath }));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
