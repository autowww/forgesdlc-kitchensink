#!/usr/bin/env node
/**
 * Trace viewport layout JSON for pages listed in a YAML manifest (layout-only, no PNG).
 * Usage: node trace-pack-layouts.mjs <baseUrl> <manifest.yaml> <packDir> [--subdir ecosystem]
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const captureJs = path.join(__dirname, "capture-page.mjs");

function loadManifest(manifestPath) {
  const result = spawnSync(
    "python3",
    [
      "-c",
      "import json, yaml, sys; print(json.dumps(yaml.safe_load(open(sys.argv[1]))))",
      manifestPath,
    ],
    { encoding: "utf8" },
  );
  if (result.status !== 0) {
    throw new Error(result.stderr || `failed to read manifest ${manifestPath}`);
  }
  return JSON.parse(result.stdout);
}

function traceOne(baseUrl, pageDef, outDir) {
  fs.mkdirSync(outDir, { recursive: true });
  const pageJson = path.join(outDir, "_page.json");
  fs.writeFileSync(pageJson, JSON.stringify(pageDef));
  const result = spawnSync(
    process.execPath,
    [captureJs, baseUrl, pageJson, outDir, "--layout-only"],
    { encoding: "utf8", env: process.env },
  );
  fs.rmSync(pageJson, { force: true });
  if (result.status !== 0) {
    throw new Error((result.stderr || result.stdout || "trace failed").trim());
  }
}

function main() {
  const baseUrl = process.argv[2];
  const manifestPath = process.argv[3];
  const packDir = process.argv[4];
  const subdirIdx = process.argv.indexOf("--subdir");
  const subdir = subdirIdx !== -1 ? process.argv[subdirIdx + 1] : "";
  if (!baseUrl || !manifestPath || !packDir) {
    console.error("usage: trace-pack-layouts.mjs <baseUrl> <manifest.yaml> <packDir> [--subdir ecosystem]");
    process.exit(2);
  }
  const manifest = loadManifest(manifestPath);
  let fail = 0;
  for (const page of manifest.pages || []) {
    const slug = page.slug;
    const pageDir = path.join(packDir, subdir, "pages", slug);
    console.error(`[trace] ${subdir ? `${subdir}/` : ""}${slug}`);
    try {
      traceOne(baseUrl, page, pageDir);
    } catch (err) {
      console.error(`[trace] FAILED ${slug}: ${err.message}`);
      fail += 1;
    }
  }
  console.log(JSON.stringify({ ok: fail === 0, traced: (manifest.pages || []).length - fail, failed: fail }));
  process.exit(fail ? 1 : 0);
}

main();
