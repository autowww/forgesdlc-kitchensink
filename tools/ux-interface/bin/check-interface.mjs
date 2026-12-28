#!/usr/bin/env node
/**
 * Validate ks.interface/1 documents and pair an as-is file with a to-be file.
 *
 *   node tools/ux-interface/bin/check-interface.mjs --as-is <a.json> --to-be <b.json>
 *   node tools/ux-interface/bin/check-interface.mjs --self-test
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SPOKES = ['web', 'desktop', 'mobile'];
const TIERS = new Set(['essential', 'optional', 'probe', 'redirect']);
const DISPOSITIONS = new Set(['keep', 'replace', 'fold', 'stay-optional', 'leave']);
const HEX = /^#[0-9A-Fa-f]{6}$/;
const PALETTE_ROLES = ['bg', 'surface', 'text', 'muted', 'accent', 'border'];

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function channel(hex, index) {
  const value = parseInt(hex.slice(1 + index * 2, 3 + index * 2), 16) / 255;
  return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
}

function luminance(hex) {
  return 0.2126 * channel(hex, 0) + 0.7152 * channel(hex, 1) + 0.0722 * channel(hex, 2);
}

function contrast(a, b) {
  const hi = Math.max(luminance(a), luminance(b));
  const lo = Math.min(luminance(a), luminance(b));
  return (hi + 0.05) / (lo + 0.05);
}

function validateTheme(doc, fail) {
  const theme = doc.theme;
  if (!theme || typeof theme !== 'object') {
    fail('theme is required');
    return;
  }
  const modes = theme.modes;
  const modeSet = new Set(Array.isArray(modes) ? modes : []);
  if (!Array.isArray(modes) || modes.length !== 2 || modeSet.size !== 2 || !modeSet.has('light') || !modeSet.has('dark')) {
    fail('theme.modes must be exactly light and dark');
  }
  const colors = theme.colors || {};
  for (const mode of ['light', 'dark']) {
    const palette = colors[mode];
    if (!palette || typeof palette !== 'object') {
      fail(`theme.colors.${mode} is required`);
      continue;
    }
    let rolesOk = true;
    for (const role of PALETTE_ROLES) {
      if (typeof palette[role] !== 'string' || !HEX.test(palette[role])) {
        fail(`theme.colors.${mode}.${role} must be #RRGGBB`);
        rolesOk = false;
      }
    }
    if (!rolesOk) continue;
    const bgL = luminance(palette.bg);
    if (bgL >= 0.12 && bgL < 0.75) fail(`theme.colors.${mode}.bg is a gray canvas`);
    if (mode === 'light' && bgL < 0.75) fail('theme.colors.light.bg must be a light canvas');
    if (mode === 'dark' && bgL > 0.12) fail('theme.colors.dark.bg must be a dark canvas');
    const textL = luminance(palette.text);
    if (mode === 'light' && textL > 0.2) fail('theme.colors.light.text must be dark');
    if (mode === 'dark' && textL < 0.7) fail('theme.colors.dark.text must be light');
    const surfaceL = luminance(palette.surface);
    if (mode === 'light' && surfaceL < 0.8) fail('theme.colors.light.surface must be light');
    if (mode === 'dark' && surfaceL > 0.2) fail('theme.colors.dark.surface must be dark');
    if (contrast(palette.text, palette.bg) < 7) {
      fail(`theme.colors.${mode}.text contrast on bg is below 7:1`);
    }
    if (contrast(palette.muted, palette.bg) < 4.5) {
      fail(`theme.colors.${mode}.muted contrast on bg is below 4.5:1`);
    }
  }
}

function sameSpokes(list) {
  if (!Array.isArray(list) || list.length !== 3) return false;
  const set = new Set(list);
  return SPOKES.every((s) => set.has(s));
}

function validateDoc(doc, label) {
  const errors = [];
  const fail = (msg) => errors.push(`${label}: ${msg}`);
  if (!doc || typeof doc !== 'object') {
    fail('not an object');
    return errors;
  }
  if (doc.schema !== 'ks.interface/1') fail('schema must be ks.interface/1');
  if (doc.revision !== 'as-is' && doc.revision !== 'to-be') fail('revision must be as-is or to-be');
  if (!sameSpokes(doc.spokes)) fail('spokes must be exactly web, desktop, mobile');
  validateTheme(doc, fail);
  const product = doc.product || {};
  for (const key of ['id', 'title', 'repo']) {
    if (typeof product[key] !== 'string' || !product[key].trim()) fail(`product.${key} is required`);
  }
  const shell = doc.shell || {};
  if (!Array.isArray(shell.rail) || shell.rail.length < 1) fail('shell.rail is required');
  if (!Array.isArray(shell.gear)) fail('shell.gear is required');
  for (const item of shell.rail || []) {
    if (!item.id || !item.label || !item.route) fail('each rail item needs id, label, route');
  }
  if (!Array.isArray(doc.screens) || doc.screens.length < 1) fail('screens must be a non-empty array');
  const ids = new Set();
  for (const screen of doc.screens || []) {
    if (!screen.id) {
      fail('screen missing id');
      continue;
    }
    if (ids.has(screen.id)) fail(`duplicate screen id ${screen.id}`);
    ids.add(screen.id);
    for (const key of ['title', 'archetype', 'primaryJob', 'route', 'rail', 'page']) {
      if (typeof screen[key] !== 'string' || !screen[key].trim()) fail(`${screen.id} missing ${key}`);
    }
    if (!TIERS.has(screen.tier)) fail(`${screen.id} has an unknown tier`);
    if (!Array.isArray(screen.states) || screen.states.length < 1) fail(`${screen.id} needs states`);
    if (!Array.isArray(screen.elements) || screen.elements.length < 1) fail(`${screen.id} needs elements`);
    for (const el of screen.elements || []) {
      if (!el.id || !el.role) fail(`${screen.id} element needs id and role`);
    }
    if (!Array.isArray(screen.components)) fail(`${screen.id} components must be an array`);
    for (const component of screen.components || []) {
      if (!component.name || !component.file || !component.purpose) {
        fail(`${screen.id} component needs name, file, purpose`);
      }
    }
  }
  if (doc.revision === 'as-is' && Array.isArray(doc.moves) && doc.moves.length > 0) {
    fail('as-is documents do not carry moves');
  }
  if (doc.revision === 'to-be') {
    if (!Array.isArray(doc.moves) || doc.moves.length < 1) fail('to-be documents require moves');
    const seen = new Set();
    for (const move of doc.moves || []) {
      if (!DISPOSITIONS.has(move.disposition)) fail(`unknown disposition for ${move.from}`);
      if (typeof move.from !== 'string' || !move.from) fail('move missing from');
      if (move.targetSlot !== null && typeof move.targetSlot !== 'string') {
        fail(`${move.from} targetSlot must be a string or null`);
      }
      if (seen.has(move.from)) fail(`duplicate move for ${move.from}`);
      seen.add(move.from);
    }
  }
  return errors;
}

function pair(asIs, toBe) {
  const errors = [];
  const asIds = new Set((asIs.screens || []).map((s) => s.id));
  const essential = new Set(
    (asIs.screens || []).filter((s) => s.tier === 'essential').map((s) => s.id),
  );
  const seen = new Set();
  for (const move of toBe.moves || []) {
    if (!asIds.has(move.from)) errors.push(`to-be move cites unknown as-is id ${move.from}`);
    seen.add(move.from);
    if (essential.has(move.from) && move.disposition === 'leave') {
      errors.push(`essential screen ${move.from} cannot be leave`);
    }
  }
  for (const id of asIds) {
    if (!seen.has(id)) errors.push(`as-is screen ${id} has no move`);
  }
  return errors;
}

function checkPair(asIsPath, toBePath) {
  const asIs = readJson(asIsPath);
  const toBe = readJson(toBePath);
  const errors = [
    ...validateDoc(asIs, asIsPath),
    ...validateDoc(toBe, toBePath),
  ];
  if (asIs.revision !== 'as-is') errors.push(`${asIsPath}: revision must be as-is`);
  if (toBe.revision !== 'to-be') errors.push(`${toBePath}: revision must be to-be`);
  if (errors.length === 0) errors.push(...pair(asIs, toBe));
  return errors;
}

function selfTest(here) {
  const examples = path.resolve(here, '../examples');
  const ok = checkPair(
    path.join(examples, 'minimal.as-is.json'),
    path.join(examples, 'minimal.to-be.json'),
  );
  const bad = checkPair(
    path.join(examples, 'minimal.as-is.json'),
    path.join(examples, 'dangling.to-be.json'),
  );
  const errors = [];
  if (ok.length) errors.push(...ok.map((e) => `minimal pair: ${e}`));
  if (bad.length === 0) errors.push('dangling pair was expected to fail');
  const danglingHit = bad.some((e) => e.includes('unknown as-is id'));
  if (bad.length && !danglingHit) errors.push(`dangling pair failed for the wrong reason: ${bad.join('; ')}`);
  const gray = validateDoc(readJson(path.join(examples, 'gray.as-is.json')), 'gray.as-is.json');
  const grayHit = gray.some((e) => e.includes('gray canvas'));
  if (!grayHit) errors.push(`gray fixture was expected to fail the theme check: ${gray.join('; ') || 'no errors'}`);
  return errors;
}

function usage() {
  console.error(`Usage:
  node tools/ux-interface/bin/check-interface.mjs --as-is <as-is.json> --to-be <to-be.json>
  node tools/ux-interface/bin/check-interface.mjs --self-test`);
}

function main() {
  const here = path.dirname(fileURLToPath(import.meta.url));
  const args = process.argv.slice(2);
  if (args.includes('--self-test')) {
    const errors = selfTest(here);
    if (errors.length) {
      for (const error of errors) console.error(error);
      process.exit(1);
    }
    console.log('check-interface self-test OK');
    return;
  }
  let asIsPath = '';
  let toBePath = '';
  for (let i = 0; i < args.length; i += 1) {
    if (args[i] === '--as-is') asIsPath = args[i + 1] || '';
    if (args[i] === '--to-be') toBePath = args[i + 1] || '';
  }
  if (!asIsPath || !toBePath) {
    usage();
    process.exit(2);
  }
  const errors = checkPair(path.resolve(asIsPath), path.resolve(toBePath));
  if (errors.length) {
    for (const error of errors) console.error(error);
    process.exit(1);
  }
  console.log(`check-interface OK ${asIsPath} -> ${toBePath}`);
}

main();
