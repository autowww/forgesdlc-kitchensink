import test from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readJson, loadCatalog, loadRegistry, validateIR, planIR, auditPlan, generatePrompt } from '../src/core.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const examplePath = path.resolve(here, '../../examples/queue-workbench.ksux.json');
const ir = readJson(examplePath);
const catalog = loadCatalog();
const registry = loadRegistry(path.resolve(here, 'fixtures/registry.json'));

test('example KSUX validates', () => {
  const errors = validateIR(ir).filter((f) => f.severity === 'error');
  assert.deepEqual(errors, []);
});

test('web plan selects queue workbench', () => {
  const plan = planIR(ir, 'web', { catalog });
  assert.equal(plan.screens[0].composition.hash, 'Fqw');
  assert.equal(plan.screens[0].resolvedArchetype, 'queue-workbench');
});

test('mobile plan adapts table and inspector', () => {
  const plan = planIR(ir, 'mobile-web', { catalog });
  const table = plan.screens[0].components.find((c) => c.role === 'data-table');
  const inspector = plan.screens[0].components.find((c) => c.role === 'inspector');
  assert.match(table.choice.name, /priority list/i);
  assert.match(inspector.choice.name, /bottom-sheet|detail route/i);
});

test('example plan has no error-level bridge findings', () => {
  const plan = planIR(ir, 'web', { catalog });
  const errors = auditPlan(plan, { catalog }).filter((f) => f.severity === 'error');
  assert.deepEqual(errors, []);
});

test('prompt includes source and selected composition', () => {
  const prompt = generatePrompt(ir, 'electron', { mode: 'update', catalog });
  assert.match(prompt, /Invoice approval workbench/);
  assert.match(prompt, /ForgeQueueWorkbench/);
  assert.match(prompt, /Electron/);
});

test('native plan records substitutions instead of direct web reuse', () => {
  const plan = planIR(ir, 'native-mobile', { catalog });
  const screen = plan.screens[0];
  const status = screen.components.find((c) => c.role === 'status');
  const table = screen.components.find((c) => c.role === 'data-table');
  assert.equal(screen.composition.lane, 'native-adapter');
  assert.equal(screen.composition.semanticSource.hash, 'Fqw');
  assert.equal(status.choice.lane, 'native-adapter');
  assert.equal(status.choice.semanticSource.hash, 'Fsb');
  assert.equal(table.choice.lane, 'native-adapter');
  assert.match(table.choice.name, /native list|compact table/i);
  assert.equal(table.choice.semanticSource?.name, 'createDataTable');
  assert.ok(screen.components.every((c) => ['native-adapter', 'content-pattern', 'decorative'].includes(c.choice.lane)));
  assert.deepEqual(auditPlan(plan, { catalog }).filter((f) => f.severity === 'error'), []);
});

test('current-registry verification ignores non-catalog content patterns and verifies KS sources', () => {
  const plan = planIR(ir, 'native-mobile', { catalog, registry });
  const screen = plan.screens[0];
  const summary = screen.components.find((c) => c.role === 'summary');
  const status = screen.components.find((c) => c.role === 'status');
  assert.equal(plan.registry.verified, true);
  assert.equal(summary.choice.registryVerified, null);
  assert.equal(status.choice.registryVerified, true);
  assert.equal(status.choice.semanticSource.contractPath, 'docs/design/catalog/primitives/Fsb.md');
  assert.deepEqual(plan.unresolved, []);
  assert.deepEqual(auditPlan(plan, { catalog }).filter((f) => f.severity === 'error'), []);
});

