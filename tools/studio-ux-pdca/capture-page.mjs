#!/usr/bin/env node
/**
 * Playwright full-page capture for Studio UX PDCA.
 * Screenshots nested scroll roots (e.g. main.fc-main), not only the viewport.
 * Usage: node capture-page.mjs <baseUrl> <pageJson> <outDir> [--mode before|after]
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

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

const playwrightModule = resolvePlaywright();
if (!playwrightModule) {
  console.error("playwright not found — set CONSUMER_REPO_ROOT or STUDIO_UI_ROOT");
  process.exit(1);
}
const { chromium } = playwrightModule;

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
        const loc = root.getByRole(action.role, {
          name: action.name,
          exact: action.exact === true,
        });
        if ((await loc.count()) > 1) {
          await loc.first().click();
        } else {
          await loc.click();
        }
      } else if (action.selector) {
        const loc = root.locator(action.selector);
        if (action.first !== false) {
          await loc.first().click();
        } else {
          await loc.click();
        }
      }
      continue;
    }
    if (action.type === "goto_tab" && action.name) {
      const tab = page.getByRole("tab", { name: action.name, exact: false });
      if ((await tab.count()) > 0) {
        await tab.first().click();
      } else {
        await page.getByRole("button", { name: action.name, exact: false }).first().click();
      }
      continue;
    }
    if (action.type === "goto_rail" && action.name) {
      const tab = page.getByRole("tab", { name: action.name, exact: false });
      if ((await tab.count()) > 0) {
        await tab.first().click();
      } else {
        const btn = page.getByRole("button", { name: action.name, exact: false });
        if ((await btn.count()) > 0) {
          await btn.first().click();
        } else {
          await page.locator(".fc-chip", { hasText: action.name }).first().click();
        }
      }
      continue;
    }
    if (action.type === "fill" && action.selector) {
      const loc = page.locator(action.selector);
      if (action.first !== false) {
        await loc.first().fill(action.value ?? "");
      } else {
        await loc.fill(action.value ?? "");
      }
    }
  }
}

function extractViewportLayout(page) {
  return page.evaluate(() => {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const MIN_W = 20;
    const MIN_H = 14;
    const MAX_FRAMES = 96;
    const frames = [];
    const seen = new Set();

    function pushFrame(el, source) {
      if (!el || (el.offsetParent === null && el.tagName !== "BODY")) return;
      const r = el.getBoundingClientRect();
      if (r.width < MIN_W || r.height < MIN_H) return;
      if (r.bottom < 4 || r.top > vh - 4 || r.right < 4 || r.left > vw - 4) return;
      const hash = el.getAttribute("data-ks-hash");
      const ksType = el.getAttribute("data-ks-type");
      const ksName = el.getAttribute("data-ks-name");
      const testid = el.getAttribute("data-testid");
      const role = el.getAttribute("role") || el.tagName.toLowerCase();
      const label =
        el.getAttribute("aria-label") ||
        el.querySelector("h1, h2, h3, caption, th")?.textContent?.trim() ||
        "";
      const text = (label || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 72);
      const key = [
        Math.round(r.left / 8),
        Math.round(r.top / 8),
        Math.round(r.width / 8),
        Math.round(r.height / 8),
        hash || testid || role,
      ].join(":");
      if (seen.has(key)) return;
      seen.add(key);
      frames.push({
        x: Math.round(r.left),
        y: Math.round(r.top),
        w: Math.round(r.width),
        h: Math.round(r.height),
        hash,
        ksType,
        ksName,
        testid,
        role,
        text,
        source,
      });
    }

    for (const el of document.querySelectorAll("[data-ks-hash]")) {
      pushFrame(el, "ks-hash");
    }
    const structural = [
      '[data-testid="studio-app-nav"]',
      "main.fc-main",
      "[role='tablist']",
      "table",
      ".fc-card",
      ".fc-header",
      "h1",
    ];
    for (const sel of structural) {
      for (const el of document.querySelectorAll(sel)) {
        pushFrame(el, "structural");
      }
    }

    frames.sort((a, b) => b.w * b.h - a.w * a.h);
    const kept = [];
    for (const frame of frames) {
      if (kept.length >= MAX_FRAMES) break;
      const contained = kept.some(
        (other) =>
          frame.x >= other.x &&
          frame.y >= other.y &&
          frame.x + frame.w <= other.x + other.w &&
          frame.y + frame.h <= other.y + other.h &&
          frame.hash &&
          frame.hash === other.hash,
      );
      if (!contained) kept.push(frame);
    }
    return { viewport: { width: vw, height: vh }, frames: kept };
  });
}

function extractDomFacts(page, title) {
  return page.evaluate((pageTitle) => {
    function parseRgb(color) {
      const m = String(color || "").match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
      if (!m) return null;
      return [Number(m[1]), Number(m[2]), Number(m[3])];
    }
    function luminance(rgb) {
      const [r, g, b] = rgb.map((v) => {
        const c = v / 255;
        return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }
    function contrastRatio(fg, bg) {
      const l1 = luminance(fg);
      const l2 = luminance(bg);
      const lighter = Math.max(l1, l2);
      const darker = Math.min(l1, l2);
      return (lighter + 0.05) / (darker + 0.05);
    }

    const hashes = [...document.querySelectorAll("[data-ks-hash]")].map((el) =>
      el.getAttribute("data-ks-hash"),
    );
      const h1 = document.querySelector("h1")?.textContent?.trim() ?? "";
      const activeRail =
        document.querySelector(".fc-app-rail__btn--active .fc-app-rail__label")?.textContent?.trim() ??
        document.querySelector('[aria-current="page"]')?.textContent?.trim() ??
        "";
      const nav = [...document.querySelectorAll(".fc-app-rail__label, nav a, [role='navigation'] a")]
        .map((a) => a.textContent?.trim())
        .filter(Boolean)
        .slice(0, 20);
      const buttons = [...document.querySelectorAll("button, a.btn, .ks-button, .fc-btn")].filter(
        (el) => el.offsetParent !== null,
      );
      const ctas = buttons.map((el) => el.textContent?.trim()).filter(Boolean).slice(0, 30);
      const primaryCtas = buttons.filter(
        (el) =>
          el.classList.contains("fc-btn") &&
          !el.classList.contains("fc-btn--ghost") &&
          el.offsetParent !== null,
      ).length;
      const h2Count = document.querySelectorAll("h2").length;
      const hasTablist = Boolean(document.querySelector("[role='tablist']"));
      const actionRows = [
        ...document.querySelectorAll(".fc-header-actions, .fm-compare-actions, .fm-tab-primary-actions"),
      ].map((row) => row.querySelectorAll("button:not([hidden])").length);
      const maxActionRow = actionRows.length ? Math.max(...actionRows) : 0;
      const lead =
        document.querySelector("h1 + p, h1 + .text-muted")?.textContent?.trim() ?? "";
      const testids = [...document.querySelectorAll("[data-testid]")]
        .map((el) => el.getAttribute("data-testid"))
        .filter(Boolean)
        .slice(0, 40);

      const segmented_control_groups = [];
      for (const el of document.querySelectorAll("[role='tablist'], .fc-segmented, [data-ks-type='Svc']")) {
        const btns = [...el.querySelectorAll("button, [role='tab']")].filter((b) => b.offsetParent !== null);
        if (btns.length < 2) continue;
        segmented_control_groups.push({
          selector: el.id ? `#${el.id}` : el.className?.toString().slice(0, 40) || "[role=tablist]",
          buttonCount: btns.length,
          labels: btns.map((b) => b.textContent?.trim()).filter(Boolean).slice(0, 12),
        });
      }

      const card_action_strips = [];
      for (const card of document.querySelectorAll(".fc-card, [data-ks-type='Cap'], .ks-card")) {
        const strip = card.querySelector(".fc-card__actions, .card-actions, .fc-inline-actions");
        if (!strip) continue;
        const actions = [...strip.querySelectorAll("button, a.fc-btn, .fc-btn")].filter(
          (a) => a.offsetParent !== null,
        );
        if (actions.length > 1) {
          card_action_strips.push({
            selector: card.id ? `#${card.id}` : ".fc-card",
            actionCount: actions.length,
            labels: actions.map((a) => a.textContent?.trim()).filter(Boolean).slice(0, 6),
          });
        }
      }

      const visible_horizontal_button_groups = [];
      const groupSelectors = [
        ".fc-header-actions",
        ".fm-compare-actions",
        ".fm-tab-primary-actions",
        ".fc-toolbar",
        ".fc-inline-actions",
        "[role='toolbar']",
      ];
      for (const sel of groupSelectors) {
        for (const row of document.querySelectorAll(sel)) {
          if (row.closest(".fc-app-rail, header.fc-header")) continue;
          const btns = [...row.querySelectorAll("button, a.fc-btn, .fc-btn")].filter(
            (b) => b.offsetParent !== null,
          );
          if (btns.length > 1) {
            visible_horizontal_button_groups.push({
              selector: sel,
              count: btns.length,
              labels: btns.map((b) => b.textContent?.trim()).filter(Boolean).slice(0, 8),
            });
          }
        }
      }

      let freshness_banner_contrast = { present: false };
      const banner = document.querySelector(
        ".fc-status-banner, [data-ks-type='Fsb'], .forge-status-banner, .fm-stale-banner",
      );
      if (banner && banner.offsetParent !== null) {
        const style = window.getComputedStyle(banner);
        const fg = parseRgb(style.color);
        const bg = parseRgb(style.backgroundColor);
        const ratio = fg && bg ? contrastRatio(fg, bg) : null;
        const hasRefresh = Boolean(
          banner.querySelector(
            "button, [role='button'], a[href*='refresh'], a[href*='retry']",
          ),
        );
        freshness_banner_contrast = {
          present: true,
          selector: banner.className?.toString().slice(0, 60) || ".fc-status-banner",
          contrastRatio: ratio != null ? Math.round(ratio * 100) / 100 : null,
          hasRefreshAction: hasRefresh,
        };
      }

      const scrollRoot =
        document.querySelector("main.fc-main") ||
        document.querySelector("[data-studio-scroll]") ||
        document.scrollingElement ||
        document.documentElement;

      const visibleEl = (el) => {
        if (!el || el.nodeType !== 1) return false;
        const style = window.getComputedStyle(el);
        if (style.display === "none" || style.visibility === "hidden") return false;
        if (el.getAttribute("aria-hidden") === "true") return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 40 && rect.height > 40;
      };
      const inHiddenPanel = (el) => {
        let node = el;
        while (node && node !== document.body) {
          if (node.getAttribute?.("aria-hidden") === "true") return true;
          if (node.hasAttribute?.("hidden")) return true;
          const style = window.getComputedStyle(node);
          if (style.display === "none" || style.visibility === "hidden") return true;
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
        document.querySelector("main.fc-main") ||
        document.querySelector("[data-studio-workspace]") ||
        document.querySelector("main");

      const peerRegions = new Set();
      if (main) {
        for (const table of main.querySelectorAll("table, [role='table']")) {
          if (!visibleEl(table) || inHiddenPanel(table) || isInspector(table)) continue;
          if (table.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
          peerRegions.add("table");
        }
        for (const form of main.querySelectorAll(
          "form[data-studio-job], [data-studio-ingest], [data-ingest-workspace], .fm-ingest-panel, .studio-ingest-workspace",
        )) {
          if (!visibleEl(form) || inHiddenPanel(form)) continue;
          peerRegions.add("form");
        }
        for (const canvas of main.querySelectorAll(
          "canvas[data-studio-graph], .fm-graph-canvas, [data-ks-type='graph-canvas']",
        )) {
          if (!visibleEl(canvas) || inHiddenPanel(canvas)) continue;
          if (canvas.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
          peerRegions.add("graph");
        }
      }

      const emptyRegion = main?.querySelector(
        "[data-studio-primary-state='empty'], .studio-state--empty, .empty-state",
      );
      const idleRegion = main?.querySelector(
        "[data-studio-primary-state='idle'], .studio-state--idle",
      );
      const errorRegion = main?.querySelector(
        "[data-studio-primary-state='error'], .studio-state--error",
      );
      const workspaceIdle = Boolean(emptyRegion || idleRegion || errorRegion);
      let progressCompleteWhileIdle = false;
      if (main && workspaceIdle) {
        for (const bar of main.querySelectorAll('[role="progressbar"]')) {
          if (!visibleEl(bar)) continue;
          const max = Number(bar.getAttribute("aria-valuemax") ?? 100);
          const now = Number(bar.getAttribute("aria-valuenow") ?? 0);
          if (max > 0 && now / max >= 0.99) progressCompleteWhileIdle = true;
        }
      }

      let demoOnDefaultLens = false;
      for (const el of document.querySelectorAll("[data-demo], [data-mock]")) {
        if (!visibleEl(el)) continue;
        const tab = el.closest('[role="tabpanel"][hidden], [data-studio-advanced][hidden]');
        if (tab) continue;
        demoOnDefaultLens = true;
        break;
      }

      let recordSetNeedsTable = false;
      let recordSetNeedsTableEvidence = "";
      if (main) {
        const hasPrimaryTable = [...main.querySelectorAll("table, [role='table']")].some(
          (t) => visibleEl(t) && !t.closest(".ks-fe-object-inspector, [data-ks-hash='Foi']"),
        );
        if (!hasPrimaryTable) {
          const selectableCards = [...main.querySelectorAll(
            ".fc-card input[type=checkbox], .ks-card input[type=checkbox]",
          )].filter((el) => visibleEl(el.closest(".fc-card, .ks-card") || el));
          const hasBulk = [...main.querySelectorAll("button, a")].some((el) => {
            if (!visibleEl(el)) return false;
            return /select all|bulk/i.test(el.textContent || "");
          });
          if (selectableCards.length >= 8 && hasBulk) {
            recordSetNeedsTable = true;
            recordSetNeedsTableEvidence = `selectable_cards=${selectableCards.length}`;
          }
        }
      }

      const stageBar = document.querySelector(
        ".ks-fe-stagebar, [data-ks-type='Fwb'], [data-ks-hash='Fwb']",
      );
      let lifecycleBarAsWizard = false;
      if (stageBar && visibleEl(stageBar)) {
        const wizard = document.querySelector("[data-ks-type='Swz'], .ks-fe-wizard");
        if (!wizard || !visibleEl(wizard)) {
          const stepBtns = [...document.querySelectorAll("button, a.fc-btn")].filter((el) => {
            if (!visibleEl(el)) return false;
            const t = (el.textContent || "").trim().toLowerCase();
            return t === "back" || t === "next" || t === "previous";
          });
          lifecycleBarAsWizard =
            stepBtns.length >= 2 &&
            stepBtns.every((el) => stageBar.contains(el) || el.closest(".ks-fe-stagebar"));
        }
      }

      const emptyHeading =
        emptyRegion?.querySelector("h2, h3, .empty-state__title")?.textContent?.trim() ?? "";
      const emptyCta =
        emptyRegion?.querySelector("button, a.fc-btn")?.textContent?.trim() ?? "";

      return {
        document_title: document.title,
        page_title: pageTitle,
        h1,
        active_rail_label: activeRail,
        nav_labels: nav,
        cta_labels: ctas,
        primary_cta_count: primaryCtas,
        h2_count: h2Count,
        has_tablist: hasTablist,
        visible_peer_job_regions: peerRegions.size,
        max_action_row_buttons: maxActionRow,
        lead_text: lead,
        empty_heading: emptyHeading,
        empty_cta: emptyCta,
        progress_complete_while_idle: progressCompleteWhileIdle,
        demo_on_default_lens: demoOnDefaultLens,
        record_set_needs_table: recordSetNeedsTable,
        record_set_needs_table_evidence: recordSetNeedsTableEvidence,
        lifecycle_bar_as_wizard: lifecycleBarAsWizard,
        ks_hash_count: hashes.length,
        ks_hashes: [...new Set(hashes)],
        testid_count: document.querySelectorAll("[data-testid]").length,
        testids,
        segmented_control_groups,
        card_action_strips,
        visible_horizontal_button_groups,
        freshness_banner_contrast,
        url: location.href,
        scroll_height: scrollRoot.scrollHeight || 0,
        client_height: scrollRoot.clientHeight || 0,
      };
  }, title);
}

function pngDimensions(filePath) {
  try {
    const buf = fs.readFileSync(filePath);
    if (buf.length < 24 || buf.toString("ascii", 1, 4) !== "PNG") {
      return null;
    }
    return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  } catch {
    return null;
  }
}

async function expandScrollRoots(page) {
  await page.evaluate(() => {
    const nodes = new Set();
    const roots = [
      document.querySelector("main.fc-main"),
      document.querySelector("[data-studio-scroll]"),
    ].filter(Boolean);
    for (const root of roots) {
      let el = root;
      while (el && el !== document.documentElement) {
        nodes.add(el);
        el = el.parentElement;
      }
    }
    for (const sel of [".fc-app-content", ".fc-app-body", ".fc-shell", "#root"]) {
      const el = document.querySelector(sel);
      if (el) nodes.add(el);
    }
    for (const node of [document.documentElement, document.body]) {
      if (node) nodes.add(node);
    }
    for (const el of nodes) {
      el.style.overflow = "visible";
      el.style.height = "auto";
      el.style.maxHeight = "none";
      el.style.minHeight = "0";
    }
  });
}

async function captureFullScroll(page, shotPath, viewportPath) {
  await page.screenshot({ path: viewportPath, fullPage: false });

  const metrics = await page.evaluate(() => {
    const root =
      document.querySelector("main.fc-main") ||
      document.querySelector("[data-studio-scroll]") ||
      document.scrollingElement ||
      document.documentElement;
    return {
      scrollHeight: root.scrollHeight,
      clientHeight: root.clientHeight,
    };
  });

  await expandScrollRoots(page);
  await page.waitForTimeout(250);

  const maxCapture = parseInt(process.env.STUDIO_UX_MAX_CAPTURE_HEIGHT || "12000", 10);
  let captureCapped = false;
  const remeasured = await page.evaluate(() => {
    const root =
      document.querySelector("main.fc-main") ||
      document.querySelector("[data-studio-scroll]") ||
      document.scrollingElement ||
      document.documentElement;
    return {
      scrollHeight: root.scrollHeight,
      clientHeight: root.clientHeight,
    };
  });
  const scrollHeight = remeasured.scrollHeight || metrics.scrollHeight;

  if (maxCapture > 0 && scrollHeight > maxCapture) {
    captureCapped = true;
    await page.evaluate((maxH) => {
      const root =
        document.querySelector("main.fc-main") ||
        document.querySelector("[data-studio-scroll]") ||
        document.scrollingElement;
      if (root) {
        root.style.maxHeight = `${maxH}px`;
        root.style.overflow = "hidden";
      }
      for (const node of [document.documentElement, document.body, document.getElementById("root")]) {
        if (node) node.style.maxHeight = `${maxH}px`;
      }
    }, maxCapture);
    await page.waitForTimeout(150);
  }

  const rootSelector = "main.fc-main, [data-studio-scroll]";
  const rootLoc = page.locator(rootSelector).first();
  let shotMode = "fullPage";
  if ((await rootLoc.count()) > 0) {
    try {
      await rootLoc.screenshot({ path: shotPath, timeout: 120_000 });
      shotMode = "scrollRoot";
    } catch {
      await page.screenshot({ path: shotPath, fullPage: true, timeout: 120_000 });
    }
  } else {
    await page.screenshot({ path: shotPath, fullPage: true, timeout: 120_000 });
  }

  const pngDims = pngDimensions(shotPath);
  const screenshot_height = pngDims?.height || scrollHeight;

  return {
    scroll_height: scrollHeight,
    client_height: remeasured.clientHeight || metrics.clientHeight,
    screenshot_height,
    screenshot_width: pngDims?.width || 1440,
    shot_mode: shotMode,
    capture_capped: captureCapped,
    capture_cap_px: captureCapped ? maxCapture : null,
  };
}

function writeDescription(outDir, facts, mode) {
  const lines = [
    `# Page capture (${mode})`,
    "",
    `- **URL:** ${facts.url}`,
    `- **Title:** ${facts.document_title}`,
    `- **H1:** ${facts.h1 || "(none)"}`,
    `- **Active rail:** ${facts.active_rail_label || "(none)"}`,
    `- **H2 count:** ${facts.h2_count}`,
    `- **Has tablist:** ${facts.has_tablist}`,
    `- **Primary CTAs:** ${facts.primary_cta_count}`,
    `- **Max action-row buttons:** ${facts.max_action_row_buttons}`,
    `- **Scroll height:** ${facts.scroll_height}`,
    `- **Screenshot height:** ${facts.screenshot_height}`,
    `- **KS hashes:** ${facts.ks_hash_count} (${facts.ks_hashes.join(", ") || "none"})`,
    `- **data-testid count:** ${facts.testid_count}`,
    "",
    "## data-testid hooks",
    ...(facts.testids?.length ? facts.testids.map((t) => `- ${t}`) : ["- (none)"]),
    "",
    "## Lead",
    facts.lead_text || "(none)",
    "",
    "## Navigation labels",
    ...(facts.nav_labels.length ? facts.nav_labels.map((l) => `- ${l}`) : ["- (none)"]),
    "",
    "## Visible CTAs",
    ...(facts.cta_labels.length ? facts.cta_labels.map((l) => `- ${l}`) : ["- (none)"]),
    "",
  ];
  fs.writeFileSync(path.join(outDir, "description.md"), `${lines.join("\n")}\n`);
}

function resolveScenarioSteps(pageDef) {
  if (Array.isArray(pageDef.steps) && pageDef.steps.length > 0) {
    return pageDef.steps.map((step, index) => ({
      index,
      label: String(step.label || `step-${index + 1}`),
      actions: step.actions || [],
      capture: step.capture !== false,
    }));
  }
  return [
    {
      index: 0,
      label: "initial",
      actions: pageDef.actions || [],
      capture: true,
    },
  ];
}

function slugStepLabel(label) {
  return String(label || "step")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 48) || "step";
}

async function captureScenarioStep(page, pageDef, step, outDir, mode) {
  await applyActions(page, step.actions);
  await page.waitForTimeout(800);
  const layout = await extractViewportLayout(page);
  const stepDir = path.join(outDir, "steps", `${String(step.index + 1).padStart(2, "0")}-${slugStepLabel(step.label)}`);
  fs.mkdirSync(stepDir, { recursive: true });
  const shotName = mode === "after" ? "after.png" : "before.png";
  const shotPath = path.join(stepDir, shotName);
  const viewportName = mode === "after" ? "after-viewport.png" : "before-viewport.png";
  const viewportPath = path.join(stepDir, viewportName);
  const shotMeta = await captureFullScroll(page, shotPath, viewportPath);
  const facts = await extractDomFacts(page, pageDef.title);
  facts.screenshot_height = shotMeta.screenshot_height || shotMeta.scroll_height;
  facts.screenshot_width = shotMeta.screenshot_width || 1440;
  facts.scroll_height = shotMeta.scroll_height || facts.scroll_height;
  facts.capture_capped = Boolean(shotMeta.capture_capped);
  facts.capture_cap_px = shotMeta.capture_cap_px ?? null;
  facts.screenshot_mode = shotMeta.shot_mode || "fullPage";
  facts.step_index = step.index;
  facts.step_label = step.label;
  const pageJson = {
    slug: pageDef.slug,
    path: pageDef.path,
    title: pageDef.title,
    requires_dual_wiki_gate: Boolean(pageDef.requires_dual_wiki_gate),
    mode,
    captured_at: new Date().toISOString(),
    screenshot: shotName,
    viewport_screenshot: viewportName,
    step_index: step.index,
    step_label: step.label,
    ...facts,
  };
  const jsonName = mode === "after" ? "after-page.json" : "page.json";
  fs.writeFileSync(path.join(stepDir, jsonName), `${JSON.stringify(pageJson, null, 2)}\n`);
  fs.writeFileSync(
    path.join(stepDir, "layout.json"),
    `${JSON.stringify({ ...layout, slug: pageDef.slug, path: pageDef.path, step_index: step.index, step_label: step.label }, null, 2)}\n`,
  );
  writeDescription(stepDir, facts, `${mode} — ${step.label}`);
  return {
    index: step.index,
    label: step.label,
    screenshot: path.relative(outDir, shotPath),
    pageJson: path.relative(outDir, path.join(stepDir, jsonName)),
    layoutJson: path.relative(outDir, path.join(stepDir, "layout.json")),
    facts,
    shotPath,
    pageJsonPath: path.join(stepDir, jsonName),
  };
}

async function main() {
  const baseUrl = process.argv[2];
  const pageJsonPath = process.argv[3];
  const outDir = process.argv[4];
  const modeIdx = process.argv.indexOf("--mode");
  const mode = modeIdx !== -1 ? process.argv[modeIdx + 1] : "before";
  const layoutOnly = process.argv.includes("--layout-only");
  if (!baseUrl || !pageJsonPath || !outDir) {
    console.error("usage: capture-page.mjs <baseUrl> <page.json> <outDir> [--mode before|after] [--layout-only]");
    process.exit(2);
  }
  const pageDef = JSON.parse(fs.readFileSync(pageJsonPath, "utf8"));
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const target = new URL(pageDef.path, baseUrl).toString();
  await page.goto(target, { waitUntil: "networkidle", timeout: 90_000 });

  const scenarioSteps = resolveScenarioSteps(pageDef);

  if (layoutOnly) {
    const lastStep = scenarioSteps[scenarioSteps.length - 1];
    await applyActions(page, lastStep.actions);
    await page.waitForTimeout(800);
    const layout = await extractViewportLayout(page);
    fs.writeFileSync(
      path.join(outDir, "layout.json"),
      `${JSON.stringify({ ...layout, slug: pageDef.slug, path: pageDef.path, captured_at: new Date().toISOString() }, null, 2)}\n`,
    );
    await browser.close();
    console.log(JSON.stringify({ ok: true, layout_path: path.join(outDir, "layout.json"), frames: layout.frames.length }));
    return;
  }

  const capturedSteps = [];
  for (const step of scenarioSteps) {
    if (!step.capture) {
      await applyActions(page, step.actions);
      await page.waitForTimeout(400);
      continue;
    }
    const captured = await captureScenarioStep(page, pageDef, step, outDir, mode);
    capturedSteps.push(captured);
  }

  if (capturedSteps.length === 0) {
    console.error(JSON.stringify({ ok: false, error: "NO_CAPTURED_STEPS" }));
    await browser.close();
    process.exit(1);
  }

  const finalStep = capturedSteps[capturedSteps.length - 1];
  const shotName = mode === "after" ? "after.png" : "before.png";
  const jsonName = mode === "after" ? "after-page.json" : "page.json";
  const shotPath = path.join(outDir, shotName);
  fs.copyFileSync(finalStep.shotPath, shotPath);
  fs.copyFileSync(finalStep.pageJsonPath, path.join(outDir, jsonName));
  fs.writeFileSync(
    path.join(outDir, "layout.json"),
    fs.readFileSync(path.join(path.dirname(finalStep.pageJsonPath), "layout.json")),
  );
  writeDescription(outDir, finalStep.facts, mode);

  const scenarioSequence = {
    stepCount: capturedSteps.length,
    steps: capturedSteps.map((s) => ({
      index: s.index,
      label: s.label,
      screenshot: s.screenshot,
      pageJson: s.pageJson,
      layoutJson: s.layoutJson,
    })),
  };
  fs.writeFileSync(path.join(outDir, "scenario-sequence.json"), `${JSON.stringify(scenarioSequence, null, 2)}\n`);

  const facts = finalStep.facts;
  if (
    facts.scroll_height > 900 &&
    facts.screenshot_height > 0 &&
    facts.screenshot_height < facts.scroll_height * 0.9 &&
    !facts.capture_capped
  ) {
    console.error(
      JSON.stringify({
        ok: false,
        error: "FULLPAGE_SHOT_TOO_SHORT",
        scroll_height: facts.scroll_height,
        screenshot_height: facts.screenshot_height,
      }),
    );
    await browser.close();
    process.exit(1);
  }

  await browser.close();
  console.log(
    JSON.stringify({
      ok: true,
      screenshot_path: shotPath,
      page_json_path: path.join(outDir, jsonName),
      scenario_sequence_path: path.join(outDir, "scenario-sequence.json"),
      step_count: capturedSteps.length,
      screenshot_height: facts.screenshot_height,
      scroll_height: facts.scroll_height,
    }),
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
