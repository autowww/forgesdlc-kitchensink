#!/usr/bin/env node
/**
 * Verify ks-component-map.json hashes against live visual registry.
 * Usage: node check-ks-component-map.mjs --registry docs/design/catalog/visual-registry.generated.json
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const TOOL_ROOT = path.dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const o = { registry: null, map: null, repo: null };
  for (let i = 2; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--registry') o.registry = path.resolve(argv[++i] || '');
    else if (a === '--map') o.map = path.resolve(argv[++i] || '');
    else if (a === '--repo') o.repo = path.resolve(argv[++i] || '');
  }
  if (!o.repo) o.repo = path.resolve(TOOL_ROOT, '../..');
  if (!o.registry) o.registry = path.join(o.repo, 'docs/design/catalog/visual-registry.generated.json');
  if (!o.map) o.map = path.join(TOOL_ROOT, 'catalog/ks-component-map.json');
  return o;
}

function collectHashes(node, out = new Set()) {
  if (node == null) return out;
  if (Array.isArray(node)) {
    for (const item of node) collectHashes(item, out);
    return out;
  }
  if (typeof node === 'object') {
    if (typeof node.hash === 'string' && node.hash.length === 3) out.add(node.hash);
    for (const value of Object.values(node)) collectHashes(value, out);
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv);
  const map = JSON.parse(fs.readFileSync(args.map, 'utf8'));
  const registry = JSON.parse(fs.readFileSync(args.registry, 'utf8'));
  const byHash = new Map(registry.entries.filter((e) => e.hash).map((e) => [e.hash, e]));
  const hashes = collectHashes(map);
  const errors = [];
  for (const hash of hashes) {
    const entry = byHash.get(hash);
    if (!entry) errors.push(`missing registry entry for hash ${hash}`);
    else if (entry.status !== 'active') errors.push(`hash ${hash} is ${entry.status}, not active`);
  }
  if (errors.length) {
    console.error(errors.join('\n'));
    process.exit(1);
  }
  console.log(`ks-component-map: ${hashes.size} hashed references verified against ${args.registry}`);
}

main();
