import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const defaultCatalogPath = path.resolve(here, '../../catalog/ks-component-map.json');

export function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, 'utf8'));
}

export function loadCatalog(filePath = defaultCatalogPath) {
  return readJson(filePath);
}

export function findKsRepoRoot(startDir = process.cwd()) {
  let dir = path.resolve(startDir);
  for (;;) {
    const candidate = path.join(dir, 'docs/design/catalog/visual-registry.generated.json');
    if (fs.existsSync(candidate)) return dir;
    const parent = path.dirname(dir);
    if (parent === dir) return null;
    dir = parent;
  }
}

export function resolveDefaultRegistry(startDir = process.cwd()) {
  const root = findKsRepoRoot(startDir);
  if (!root) return null;
  const regPath = path.join(root, 'docs/design/catalog/visual-registry.generated.json');
  return fs.existsSync(regPath) ? regPath : null;
}

export function loadRegistry(filePath) {
  if (!filePath) return null;
  const registry = readJson(filePath);
  if (!Array.isArray(registry.entries)) {
    throw new Error(`Registry ${filePath} does not contain an entries array.`);
  }
  const byHash = new Map();
  const byName = new Map();
  for (const entry of registry.entries) {
    if (entry.hash) byHash.set(String(entry.hash).toLowerCase(), entry);
    for (const key of [entry.name, entry.slug, ...(entry.source_symbols || [])]) {
      if (key) byName.set(String(key).toLowerCase(), entry);
    }
  }
  return { raw: registry, byHash, byName, path: filePath };
}

function finding(severity, ruleId, message, location = null, details = null) {
  return { severity, ruleId, message, location, details };
}

export function validateIR(ir) {
  const findings = [];
  if (!ir || typeof ir !== 'object' || Array.isArray(ir)) {
    return [finding('error', 'KSUX.SCHEMA.ROOT', 'KSUX root must be an object.')];
  }
  if (ir.version !== 1) findings.push(finding('error', 'KSUX.SCHEMA.VERSION', 'version must equal 1.', 'version'));
  if (!ir.deck || typeof ir.deck !== 'object') {
    findings.push(finding('error', 'KSUX.SCHEMA.DECK', 'deck is required.', 'deck'));
  } else {
    for (const key of ['id', 'title']) {
      if (!String(ir.deck[key] || '').trim()) findings.push(finding('error', `KSUX.SCHEMA.DECK_${key.toUpperCase()}`, `deck.${key} is required.`, `deck.${key}`));
    }
    const allowedTargets = new Set(['web', 'electron', 'mobile-web', 'native-mobile']);
    if (!Array.isArray(ir.deck.targets) || ir.deck.targets.length === 0) {
      findings.push(finding('error', 'KSUX.SCHEMA.TARGETS', 'deck.targets must be a non-empty array.', 'deck.targets'));
    } else {
      for (const target of ir.deck.targets) if (!allowedTargets.has(target)) findings.push(finding('error', 'KSUX.SCHEMA.TARGET', `Unsupported target: ${target}`, 'deck.targets'));
    }
  }
  if (!Array.isArray(ir.screens) || ir.screens.length === 0) {
    findings.push(finding('error', 'KSUX.SCHEMA.SCREENS', 'screens must be a non-empty array.', 'screens'));
    return findings;
  }
  const screenIds = new Set();
  ir.screens.forEach((screen, index) => {
    const loc = `screens[${index}]`;
    for (const key of ['id', 'title', 'archetype', 'primaryJob']) {
      if (!String(screen?.[key] || '').trim()) findings.push(finding('error', `KSUX.SCHEMA.SCREEN_${key.toUpperCase()}`, `${key} is required.`, `${loc}.${key}`));
    }
    if (screenIds.has(screen.id)) findings.push(finding('error', 'KSUX.SCHEMA.DUPLICATE_SCREEN_ID', `Duplicate screen id: ${screen.id}`, `${loc}.id`));
    screenIds.add(screen.id);
    if (!Array.isArray(screen.states) || screen.states.length === 0) findings.push(finding('error', 'KSUX.SCHEMA.STATES', 'states must be a non-empty array.', `${loc}.states`));
    if (!Array.isArray(screen.elements)) findings.push(finding('error', 'KSUX.SCHEMA.ELEMENTS', 'elements must be an array.', `${loc}.elements`));
    const elementIds = new Set();
    for (const [elementIndex, element] of (screen.elements || []).entries()) {
      const elLoc = `${loc}.elements[${elementIndex}]`;
      if (!String(element.id || '').trim()) findings.push(finding('error', 'KSUX.SCHEMA.ELEMENT_ID', 'element.id is required.', `${elLoc}.id`));
      if (!String(element.role || '').trim()) findings.push(finding('error', 'KSUX.SCHEMA.ELEMENT_ROLE', 'element.role is required.', `${elLoc}.role`));
      if (elementIds.has(element.id)) findings.push(finding('error', 'KSUX.SCHEMA.DUPLICATE_ELEMENT_ID', `Duplicate element id: ${element.id}`, `${elLoc}.id`));
      elementIds.add(element.id);
      if (element.bounds) {
        for (const key of ['x', 'y', 'w', 'h']) {
          const value = element.bounds[key];
          if (typeof value !== 'number' || value < 0 || value > 1) findings.push(finding('error', 'KSUX.SCHEMA.BOUNDS', `${elLoc}.bounds.${key} must be between 0 and 1.`, `${elLoc}.bounds.${key}`));
        }
      }
    }
  });
  return findings;
}

function unique(values) {
  return [...new Set(values.filter(Boolean))];
}

function choiceNeedsRegistry(choice) {
  return Boolean(choice?.hash || choice?.registryRequired === true);
}

function resolveChoice(choice, registry, unresolved, location) {
  if (!choice) return null;

  if (choice.semanticSource) {
    const semanticSource = resolveChoice(choice.semanticSource, registry, unresolved, `${location}.semanticSource`);
    return {
      ...choice,
      semanticSource,
      registryVerified: semanticSource?.registryVerified ?? null
    };
  }

  const needsRegistry = choiceNeedsRegistry(choice);
  const resolved = { ...choice, registryVerified: needsRegistry ? false : null };
  if (!registry || !needsRegistry) return resolved;

  let entry = null;
  if (choice.hash) entry = registry.byHash.get(String(choice.hash).toLowerCase());
  if (!entry && choice.name) entry = registry.byName.get(String(choice.name).toLowerCase());
  if (!entry) {
    unresolved.push({ location, reason: 'No matching entry in current KS registry.', requested: choice });
    return { ...resolved, registryError: 'not-found' };
  }
  if (entry.status !== 'active') {
    unresolved.push({ location, reason: `Registry entry is ${entry.status}, not active.`, requested: choice, entry });
  }
  return {
    ...resolved,
    hash: entry.hash || choice.hash,
    name: entry.name || choice.name,
    slug: entry.slug,
    type: entry.type,
    status: entry.status,
    sourceSymbols: entry.source_symbols || [],
    contractPath: entry.contract_path || entry.contract,
    registryVerified: entry.status === 'active'
  };
}

function nativeSubstitution(choice, role, catalog) {
  if (!choice || ['native-adapter', 'content-pattern', 'decorative'].includes(choice.lane)) return choice;
  const substitution = catalog.nativeSubstitutions?.[role] || {
    name: `native ${String(role || 'control').replace(/-/g, ' ')}`,
    lane: 'native-adapter'
  };
  return {
    ...substitution,
    lane: 'native-adapter',
    semanticSource: choice,
    selectionReason: `Native substitution for the KS semantic source ${choice.hash ? `${choice.hash} / ` : ''}${choice.name || role}.`
  };
}

function inferChoiceForElement(element, target, catalog) {
  const targetHint = element.targetOverrides?.[target]?.componentHint;
  const hint = targetHint || element.componentHint;
  if (hint) {
    const hinted = { ...hint, lane: targetHint ? 'explicit-target-hint' : 'explicit-hint', registryRequired: true, selectionReason: targetHint ? `Explicit ${target} component hint.` : 'Explicit PPTX/KSUX component hint.' };
    return target === 'native-mobile' ? nativeSubstitution(hinted, element.role, catalog) : hinted;
  }

  const role = element.role || 'content';
  const intent = String(element.intent || element.action?.intent || '').toLowerCase();
  const scope = String(element.action?.scope || '').toLowerCase();

  if (role === 'primary-action') {
    if (/(approve|reject|verify|rerun|commit)/.test(intent)) {
      const selected = { hash: 'Fda', name: 'ForgeDecisionActionBar', lane: 'react-primitive', selectionReason: 'Governed decision intent.' };
      return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected;
    }
    if (scope === 'selected' || /(bulk|selection)/.test(intent)) {
      const selected = { hash: 'Sab', name: 'createStickyActionBar', lane: 'js-factory', selectionReason: 'Selection-scoped persistent action.' };
      return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected;
    }
  }
  if (role === 'filter') {
    if (/(hierarchy|tree|org|account)/.test(intent)) { const selected = { hash: 'Tcb', name: 'createTreeCombobox', lane: 'js-factory', selectionReason: 'Hierarchical choice.' }; return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected; }
    if (/(search|long|combobox)/.test(intent)) { const selected = { hash: 'Gcb', name: 'createGovernedCombobox', lane: 'js-factory', selectionReason: 'Searchable flat choice.' }; return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected; }
    if (/(mode|segmented|two|three|four)/.test(intent)) { const selected = { hash: 'Svc', name: 'createSegmentedControl', lane: 'js-factory', selectionReason: 'Small immediate mode set.' }; return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected; }
    if (/(facet|chip|quick)/.test(intent)) { const selected = { hash: 'Fcs', name: 'createFilterChipScroller', lane: 'js-factory', selectionReason: 'Quick facet filtering.' }; return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected; }
  }
  if (role === 'workflow-stage' && element.userControlled === true) {
    const selected = { hash: 'Swz', name: 'createStepperWizard', lane: 'js-factory', selectionReason: 'User controls the transition, so this is a wizard rather than a lifecycle bar.' };
    return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected;
  }

  const mapping = catalog.roleMappings[role] || catalog.roleMappings.content;
  const targetOverride = mapping.targetOverrides?.[target];
  if (target === 'native-mobile' && targetOverride) {
    return {
      ...targetOverride,
      semanticSource: mapping.default,
      selectionReason: `Target-specific native-mobile substitution for the KS ${role} semantic contract.`
    };
  }
  const selected = { ...targetOverride || mapping.default, selectionReason: targetOverride ? `Target-specific ${target} transformation.` : `Semantic role mapping for ${role}.` };
  return target === 'native-mobile' ? nativeSubstitution(selected, role, catalog) : selected;
}

function isPageArchetype(archetype) {
  return new Set(['marketing-landing', 'product-architecture', 'docs-handbook', 'reference', 'listing', 'gallery', 'presentation-story']).has(archetype);
}

export function planIR(ir, target, { catalog = loadCatalog(), registry = null } = {}) {
  const validation = validateIR(ir);
  const errors = validation.filter((f) => f.severity === 'error');
  if (errors.length) {
    const error = new Error(`KSUX validation failed with ${errors.length} error(s).`);
    error.findings = validation;
    throw error;
  }
  if (!['web', 'electron', 'mobile-web', 'native-mobile'].includes(target)) throw new Error(`Unsupported target: ${target}`);

  const unresolved = [];
  const screens = [];
  const detRules = [];
  const aiRules = [];
  const a11yRules = ['DET.LANDMARKS.REQUIRED', 'DET.MOTION.PREFERS_REDUCED'];

  for (const screen of ir.screens) {
    if (screen.narrativeOnly) continue;
    const archetypeKey = catalog.archetypes[screen.archetype] ? screen.archetype : 'generic-screen';
    const spec = catalog.archetypes[archetypeKey];
    const targetSpec = spec.targets[target];
    const screenUnresolved = [];
    let shellChoice = targetSpec.shell;
    let compositionChoice = targetSpec.composition;
    if (target === 'native-mobile') {
      const sourceShell = spec.targets.web?.shell || spec.targets.electron?.shell || null;
      const sourceComposition = spec.targets.electron?.composition || spec.targets.web?.composition || null;
      if (shellChoice?.lane === 'native-adapter' && !shellChoice.semanticSource && sourceShell) shellChoice = { ...shellChoice, semanticSource: sourceShell };
      if (compositionChoice?.lane === 'native-adapter' && !compositionChoice.semanticSource && sourceComposition) compositionChoice = { ...compositionChoice, semanticSource: sourceComposition };
    }
    const shell = resolveChoice(shellChoice, registry, screenUnresolved, `${screen.id}.shell`);
    const composition = resolveChoice(compositionChoice, registry, screenUnresolved, `${screen.id}.composition`);
    const components = [];
    for (const element of screen.elements || []) {
      if (element.decorative || element.role === 'decorative') continue;
      const candidate = inferChoiceForElement(element, target, catalog);
      const resolved = resolveChoice(candidate, registry, screenUnresolved, `${screen.id}.${element.id}`);
      components.push({
        elementId: element.id,
        role: element.role,
        intent: element.intent || element.action?.intent || null,
        sourceShapeId: element.sourceShapeId ?? null,
        sourceShapeName: element.sourceShapeName ?? null,
        altSummary: element.altSummary ?? null,
        dataBinding: element.dataBinding ?? null,
        chartKind: element.chartKind ?? null,
        choice: resolved,
        targetOverride: element.targetOverrides?.[target] || null,
        confidence: (element.targetOverrides?.[target]?.componentHint || element.componentHint) ? 1 : (element.confidence ?? screen.confidence ?? 0.75)
      });
    }
    const ruleIds = spec.auditRules || [];
    for (const rule of ruleIds) {
      if (String(rule).startsWith('AI.')) aiRules.push(rule); else detRules.push(rule);
    }
    unresolved.push(...screenUnresolved.map((item) => ({ screenId: screen.id, ...item })));
    screens.push({
      screenId: screen.id,
      sourceSlideIndex: screen.slideIndex ?? null,
      sourceSlideId: screen.slideId ?? null,
      title: screen.title,
      primaryJob: screen.primaryJob,
      requestedArchetype: screen.archetype,
      resolvedArchetype: archetypeKey,
      pageOrApp: isPageArchetype(archetypeKey) ? 'page' : 'application-workspace',
      shell,
      composition,
      components,
      requiredStates: spec.requiredStates || [],
      suppliedStates: screen.states || [],
      invariants: screen.invariants || [],
      targetPolicies: catalog.targetPolicies[target] || [],
      unresolved: screenUnresolved
    });
  }

  return {
    version: 1,
    generatedAt: new Date().toISOString(),
    target,
    source: {
      deckId: ir.deck.id,
      deckTitle: ir.deck.title,
      sourcePptx: ir.deck.sourcePptx || null,
      themePack: ir.deck.themePack || null,
      requestedKsRevision: ir.deck.ksRevision || null
    },
    registry: registry ? {
      path: registry.path,
      schemaVersion: registry.raw.schemaVersion ?? null,
      entryCount: registry.raw.entries.length,
      verified: true
    } : {
      path: null,
      verified: false,
      note: 'Pass --registry to verify hashes against the current consumer checkout.'
    },
    screens,
    unresolved,
    auditProfile: {
      deterministic: unique(detRules),
      aiReview: unique(aiRules),
      accessibility: unique(a11yRules)
    }
  };
}

export function auditPlan(plan, { catalog = loadCatalog() } = {}) {
  const findings = [];
  if (!plan || plan.version !== 1) return [finding('error', 'KSUX.PLAN.VERSION', 'Plan version must equal 1.')];
  if (!plan.target) findings.push(finding('error', 'KSUX.PLAN.TARGET', 'Plan target is missing.'));

  for (const screen of plan.screens || []) {
    const loc = `screen:${screen.screenId}`;
    if (!String(screen.primaryJob || '').trim()) findings.push(finding('error', 'KSUX.JOB.ONE_PRIMARY', 'Screen has no primary job.', loc));
    const components = screen.components || [];
    const primaryActions = components.filter((c) => c.role === 'primary-action');
    const allVisibleActions = components.filter((c) => ['primary-action', 'secondary-action', 'decision-action'].includes(c.role));
    if (primaryActions.length > 1) findings.push(finding('error', 'DET.APP.PRIMARY_CTA', `Screen has ${primaryActions.length} primary actions; maximum is 1.`, loc));
    if (allVisibleActions.length > 3) findings.push(finding('warning', 'DET.BUTTON.GROUP.MAX', `Screen has ${allVisibleActions.length} peer actions; review grouping/disclosure.`, loc));

    const missingStates = (screen.requiredStates || []).filter((state) => !(screen.suppliedStates || []).includes(state));
    if (missingStates.length) findings.push(finding('error', 'DET.APP.EMPTY_LOADING_ERROR_SUCCESS', `Missing required states: ${missingStates.join(', ')}`, loc));

    const roles = new Set(components.map((c) => c.role));
    if (roles.has('form-field') && !roles.has('error-summary')) findings.push(finding('error', 'DET.FORM.LABEL_ERROR_SUMMARY', 'Form fields are present without an error-summary element.', loc));
    for (const component of components) {
      if (component.role === 'chart') {
        if (!component.altSummary && !component.targetOverride?.altSummary) findings.push(finding('warning', 'DET.CHART.ALT_SUMMARY', `Chart ${component.elementId} needs a text summary or accessible data equivalent.`, loc));
      }
      if (component.role === 'permission' && /badge/i.test(component.choice?.name || '')) findings.push(finding('error', 'DET.APP.DISABLED_REASON', 'Permission boundary cannot be represented by a badge.', loc));
      if (plan.target === 'mobile-web' && component.role === 'inspector' && component.choice?.hash === 'Foi') findings.push(finding('error', 'KSUX.MOBILE.INSPECTOR_ADAPT', 'Mobile inspector must adapt to a short bottom sheet or complex detail route.', loc));
      if (plan.target === 'native-mobile' && component.choice?.lane && !['native-adapter', 'decorative', 'content-pattern'].includes(component.choice.lane)) findings.push(finding('error', 'KSUX.NATIVE.NO_DIRECT_REUSE', `Native plan directly references web lane ${component.choice.lane}. Record a native substitution.`, loc));
      if (component.choice?.hash && component.choice.registryVerified === false && plan.registry?.verified) findings.push(finding('error', 'DET.KS.PRIMITIVE_VERSION_MATCH', `Component ${component.elementId} did not verify against the current registry.`, loc));
    }
    if (plan.target === 'electron' && /python-layout/.test(screen.shell?.lane || '')) findings.push(finding('error', 'KSUX.ELECTRON.SHELL_BOUNDARY', 'Electron must use the consumer Studio shell, not a KS Python page layout.', loc));
    if (screen.unresolved?.length) findings.push(finding('warning', 'KSUX.SELECTION.UNRESOLVED', `${screen.unresolved.length} component/shell decisions remain unresolved.`, loc, screen.unresolved));
  }

  return findings;
}

export function generatePrompt(ir, target, { mode = 'create', catalog = loadCatalog(), registry = null } = {}) {
  const plan = planIR(ir, target, { catalog, registry });
  const screenSections = plan.screens.map((screen) => {
    const components = screen.components.map((c) => {
      const semanticSource = c.choice?.semanticSource;
      const sourceText = semanticSource ? `; semantic-source=${semanticSource.hash ? `${semanticSource.hash} / ` : ''}${semanticSource.name || 'unresolved'} [${semanticSource.lane || 'unknown'}]` : '';
      return `- ${c.elementId} (${c.role}) → ${c.choice?.hash ? `${c.choice.hash} / ` : ''}${c.choice?.name || 'unresolved'} [${c.choice?.lane || 'unknown'}]${sourceText}${c.targetOverride ? `; override=${JSON.stringify(c.targetOverride)}` : ''}`;
    }).join('\n');
    return `### ${screen.title} (${screen.screenId})\nPrimary job: ${screen.primaryJob}\nArchetype: ${screen.resolvedArchetype}\nShell: ${screen.shell?.hash ? `${screen.shell.hash} / ` : ''}${screen.shell?.name}\nComposition: ${screen.composition?.hash ? `${screen.composition.hash} / ` : ''}${screen.composition?.name}\nRequired states: ${screen.requiredStates.join(', ')}\nInvariants:\n${screen.invariants.map((x) => `- ${x}`).join('\n') || '- None supplied'}\nComponents:\n${components || '- None'}`;
  }).join('\n\n');

  return `# KS PPTX UX ${mode} prompt — ${target}\n\nTreat the PowerPoint as UX intent and review media, not as a pixel-perfect implementation specification. Preserve the KSUX semantic model and resolve all hashed choices against the current Kitchen Sink registry. Prefer shipped whole-job compositions, then layouts, then primitives/factories, then governed adapters.\n\nTarget: **${target}**\nMode: **${mode}**\nSource deck: **${ir.deck.title}** (${ir.deck.id})\nSource PPTX: ${ir.deck.sourcePptx || 'not supplied'}\nKS registry verified: ${plan.registry.verified ? 'yes' : 'no — verify before implementation'}\n\n## Target policies\n${(catalog.targetPolicies[target] || []).map((x) => `- ${x}`).join('\n')}\n\n## Screen implementation contract\n\n${screenSections}\n\n## Required execution\n\n1. Inspect existing routes, components, data contracts, permissions, and tests before editing.\n2. Keep one primary job and at most one primary CTA per screen.\n3. Implement required states, recovery, freshness, selection scope, and accessibility behavior.\n4. Emit governed KS hash/type/name markers on current registry roots.\n5. Preserve source slide/shape → component → implementation-file traceability.\n6. Run the bridge audit plus applicable KS UX, Studio UX, and accessibility audits.\n7. Report resolved choices, target substitutions, changed files, state coverage, tests, remaining findings, and unresolved decisions.\n\n## Audit profile\nDeterministic: ${plan.auditProfile.deterministic.join(', ') || 'none'}\nAI review: ${plan.auditProfile.aiReview.join(', ') || 'none'}\nAccessibility: ${plan.auditProfile.accessibility.join(', ') || 'none'}\n\n## Unresolved decisions\n${plan.unresolved.length ? plan.unresolved.map((u) => `- ${u.screenId}: ${u.location} — ${u.reason}`).join('\n') : '- None in the semantic crosswalk; still verify the current source code and registry.'}\n`;
}

export function formatFindings(findings) {
  if (!findings.length) return 'No findings.';
  return findings.map((f) => `${f.severity.toUpperCase()} ${f.ruleId}${f.location ? ` [${f.location}]` : ''}: ${f.message}`).join('\n');
}
