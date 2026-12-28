#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { readJson, loadCatalog, loadRegistry, resolveDefaultRegistry, validateIR, planIR, auditPlan, generatePrompt, formatFindings } from '../src/core.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const pythonDir = path.resolve(here, '../python');
const repoRoot = path.resolve(here, '../../..');

function resolvePython() {
  if (process.env.PYTHON) return process.env.PYTHON;
  const venvPy = path.join(repoRoot, '.venv/bin/python3');
  if (fs.existsSync(venvPy)) return venvPy;
  return 'python3';
}

function resolveRegistry(options) {
  if (options.registry) return loadRegistry(options.registry);
  const defaultPath = resolveDefaultRegistry(repoRoot);
  return defaultPath ? loadRegistry(defaultPath) : null;
}

function runPython(scriptName, args) {
  const python = resolvePython();
  const script = path.join(pythonDir, scriptName);
  const result = spawnSync(python, [script, ...args], { encoding: 'utf8' });
  if (result.status !== 0) {
    console.error((result.stderr || result.stdout || `Python ${scriptName} failed`).trim());
    process.exitCode = 2;
    return null;
  }
  return result.stdout;
}

function usage() {
  console.error(`Usage:
  ksux inspect <deck.pptx> [--out file]
  ksux validate <deck.ksux.json>
  ksux plan <deck.ksux.json> --target <web|electron|mobile-web|native-mobile> [--registry file] [--out file]
  ksux audit <plan.json>
  ksux prompt <deck.ksux.json> --target <target> [--mode create|update|refactor] [--registry file] [--out file]
  ksux generate <deck.ksux.json> --out <deck.pptx> [--extras-json file] [--render-mode schematic|hybrid|capture] [--screenshot-pack dir] [--screenshot-map file]
  ksux from-interface --hash <HASH> --out <deck.ksux.json> [--pptx <deck.pptx>]`);
}

function parseArgs(argv) {
  const positional = [];
  const options = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token.startsWith('--')) {
      const key = token.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith('--')) { options[key] = next; i += 1; }
      else options[key] = true;
    } else positional.push(token);
  }
  return { positional, options };
}

function writeOutput(value, outPath, asJson = true) {
  const text = asJson ? `${JSON.stringify(value, null, 2)}\n` : String(value);
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, text, 'utf8');
    console.error(`Wrote ${outPath}`);
  } else process.stdout.write(text);
}

async function main() {
  const { positional, options } = parseArgs(process.argv.slice(2));
  const [command, input] = positional;
  if (!command) { usage(); process.exitCode = 2; return; }

  if (command === 'from-interface') {
    if (!options.hash || !options.out) throw new Error('--hash and --out are required for from-interface.');
    const args = ['--hash', options.hash, '--out', options.out];
    if (options.pptx) args.push('--pptx', options.pptx);
    const stdout = runPython('from_interface.py', args);
    if (stdout) process.stdout.write(stdout.endsWith('\n') ? stdout : `${stdout}\n`);
    return;
  }

  if (command === 'generate') {
    if (!input || !options.out) throw new Error('generate requires <deck.ksux.json> and --out <deck.pptx>.');
    const args = [input, '--out', options.out];
    if (options['extras-json']) args.push('--extras-json', options['extras-json']);
    if (options['render-mode']) args.push('--render-mode', options['render-mode']);
    if (options['screenshot-pack']) {
      args.push('--screenshot-pack', options['screenshot-pack']);
      if (options['screenshot-map']) args.push('--screenshot-map', options['screenshot-map']);
    }
    const stdout = runPython('generate_pptx.py', args);
    if (stdout) process.stdout.write(stdout.endsWith('\n') ? stdout : `${stdout}\n`);
    return;
  }

  if (!input) { usage(); process.exitCode = 2; return; }

  const catalog = loadCatalog(options.catalog);
  const registry = resolveRegistry(options);

  if (command === 'inspect') {
    try {
      const { inspectPptx } = await import('../src/pptx.mjs');
      const ir = await inspectPptx(input);
      writeOutput(ir, options.out, true);
    } catch (error) {
      const missingNodeDependency = error?.code === 'ERR_MODULE_NOT_FOUND' || /Cannot find package/.test(error.message || '');
      if (!missingNodeDependency) {
        console.error(`PPTX inspect failed: ${error.message}`);
        process.exitCode = 2;
        return;
      }
      const pythonScript = path.join(pythonDir, 'inspect_pptx.py');
      const python = resolvePython();
      const result = spawnSync(python, [pythonScript, input], { encoding: 'utf8' });
      if (result.status !== 0) {
        console.error((result.stderr || `Python PPTX fallback exited ${result.status}`).trim());
        console.error('Install Node dependencies with npm install, or install Python 3 with optional PyYAML for notes metadata.');
        process.exitCode = 2;
        return;
      }
      try {
        writeOutput(JSON.parse(result.stdout), options.out, true);
      } catch (parseError) {
        console.error(`Python PPTX fallback returned invalid JSON: ${parseError.message}`);
        process.exitCode = 2;
      }
    }
    return;
  }

  if (command === 'validate') {
    const findings = validateIR(readJson(input));
    console.log(formatFindings(findings));
    process.exitCode = findings.some((f) => f.severity === 'error') ? 1 : 0;
    return;
  }

  if (command === 'plan') {
    if (!options.target) throw new Error('--target is required for plan.');
    const plan = planIR(readJson(input), options.target, { catalog, registry });
    writeOutput(plan, options.out, true);
    return;
  }

  if (command === 'audit') {
    const findings = auditPlan(readJson(input), { catalog });
    console.log(formatFindings(findings));
    process.exitCode = findings.some((f) => f.severity === 'error') ? 1 : 0;
    return;
  }

  if (command === 'prompt') {
    if (!options.target) throw new Error('--target is required for prompt.');
    const prompt = generatePrompt(readJson(input), options.target, { mode: options.mode || 'create', catalog, registry });
    writeOutput(prompt, options.out, false);
    return;
  }

  usage();
  process.exitCode = 2;
}

main().catch((error) => {
  console.error(error.message);
  if (error.findings) console.error(formatFindings(error.findings));
  process.exitCode = 2;
});
