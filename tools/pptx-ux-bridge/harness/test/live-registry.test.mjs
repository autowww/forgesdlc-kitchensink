import test from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readJson, loadCatalog, loadRegistry, resolveDefaultRegistry, planIR } from '../src/core.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const examplePath = path.resolve(here, '../../examples/queue-workbench.ksux.json');
const ir = readJson(examplePath);
const catalog = loadCatalog();

test('resolveDefaultRegistry finds KS generated registry', () => {
  const regPath = resolveDefaultRegistry(path.resolve(here, '../..'));
  assert.ok(regPath, 'expected live registry path from tools/pptx-ux-bridge');
  assert.match(regPath, /visual-registry\.generated\.json$/);
});

test('web plan verifies Fqw against live registry when present', () => {
  const regPath = resolveDefaultRegistry(path.resolve(here, '../..'));
  if (!regPath) {
    console.log('skip: live registry not found');
    return;
  }
  const registry = loadRegistry(regPath);
  const plan = planIR(ir, 'web', { catalog, registry });
  assert.equal(plan.registry.verified, true);
  assert.equal(plan.screens[0].composition.hash, 'Fqw');
});
