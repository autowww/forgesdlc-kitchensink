/**
 * Shared DET.STUDIO.JOB_BUDGET evaluator — PDCA page.json facts and website auditor checks.
 */

/**
 * @param {{ h2Count?: number, hasTablist?: boolean, visiblePeerJobRegions?: number }} input
 * @returns {Array<{ severity: string, message: string, evidence?: string }>}
 */
export function evaluateJobBudgetFindings(input) {
  const findings = [];
  const h2 = Number(input.h2Count ?? 0);
  const hasTabs = Boolean(input.hasTablist);
  const peerRegions = Number(input.visiblePeerJobRegions ?? 0);

  if (!hasTabs && peerRegions >= 2) {
    findings.push({
      severity: "major",
      message: `${peerRegions} peer job regions visible without mode tabs — competing jobs on one scroll`,
      evidence: `visible_peer_job_regions=${peerRegions}`,
    });
  }

  if (!hasTabs && h2 > 4) {
    findings.push({
      severity: "major",
      message: `${h2} H2 sections without tablist — competing jobs on one scroll`,
    });
  } else if (!hasTabs && h2 > 2) {
    findings.push({
      severity: "warn",
      message: `${h2} H2 sections without mode tabs`,
    });
  }

  return findings;
}

/**
 * Count visible peer job regions in a Studio workspace (browser context).
 * Inspector (Foi) beside a table is one job, not a peer region.
 */
export function countPeerJobRegionsScript() {
  return () => {
    const visible = (el) => {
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

    const regions = new Set();

    const main =
      document.querySelector("main.fc-main") ||
      document.querySelector("[data-studio-workspace]") ||
      document.querySelector("main");

    if (!main) return { visiblePeerJobRegions: 0, regionHints: [] };

    for (const table of main.querySelectorAll("table, [role='table']")) {
      if (!visible(table) || inHiddenPanel(table) || isInspector(table)) continue;
      if (table.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
      regions.add(`table:${table.id || table.className?.toString().slice(0, 24) || "anon"}`);
    }

    for (const form of main.querySelectorAll(
      "form[data-studio-job], [data-studio-ingest], [data-ingest-workspace], .fm-ingest-panel, .studio-ingest-workspace",
    )) {
      if (!visible(form) || inHiddenPanel(form)) continue;
      regions.add(`form:${form.id || "ingest"}`);
    }

    for (const canvas of main.querySelectorAll(
      "canvas[data-studio-graph], .fm-graph-canvas, [data-ks-type='graph-canvas']",
    )) {
      if (!visible(canvas) || inHiddenPanel(canvas)) continue;
      if (canvas.closest("[data-ks-hash='Foi'], .ks-fe-object-inspector")) continue;
      regions.add(`graph:${canvas.id || "canvas"}`);
    }

    return {
      visiblePeerJobRegions: regions.size,
      regionHints: [...regions].slice(0, 8),
    };
  };
}

export function isStudioShellPresent(doc) {
  return Boolean(
    doc?.querySelector?.("[data-studio-workspace]") ||
      doc?.querySelector?.("main.fc-main") ||
      doc?.querySelector?.(".fc-app-rail"),
  );
}
