import path from 'node:path';
import fs from 'node:fs/promises';

import { aiRuleIdsInPack } from '../../studio-ux-pdca/lib/load-ruleset.mjs';
import { inventoryRepo } from './repo-inventory.js';
import { normalizeAiPrincipleId } from './ai-rule-ids.js';
import { compareFindingSeverity, isMajorPlus, legacySeverityFrom, severityRank, summarizeBySeverity } from './severity.js';

const KNOWN_SEVERITIES = new Set(['blocker', 'critical', 'major', 'warn', 'minor', 'trivial', 'cosmetic']);

/** Emitted on AI batch manifests so runners and agents share one contract. */
export const MARKETING_AI_PRINCIPLE_IDS = [
  'AI.PREMIUM.ENTERPRISE_FEEL',
  'AI.VISUAL.HIERARCHY',
  'AI.CONTEXT.COGNITIVE_CLARITY',
  'AI.VISUAL.PRODUCT_EXPLANATORY_VALUE',
  'AI.CREDIBILITY.NO_OVERCLAIM',
  'AI.CONTRACT.IMPLEMENTATION_USEFULNESS',
];

export const AI_REVIEW_CONTRACT = {
  schemaVersion: 1,
  principlesDocRelative: 'docs/design/ux-audit/ai-enabled-design-principles.md',
  principleIds: MARKETING_AI_PRINCIPLE_IDS,
  requiredFindingMetadata: [
    'principleId',
    'severity',
    'deterministicCoverage',
    'candidateDeterministicRule',
    'hashesOrContractsAffected',
    'screenshotOrDomEvidence',
    'confidence',
    'recommendedFixScope',
    'sourceFilesLikelyAffected',
  ],
};

/**
 * Studio app scope uses the closed enterprise-app pack AI ids (not marketing six).
 * @param {string} [rulesScope] `app` | `marketing` — defaults to env FORGE_UX_RULES_SCOPE or marketing
 */
export function resolveAiReviewContract(rulesScope) {
  const scope = String(rulesScope || process.env.FORGE_UX_RULES_SCOPE || 'marketing').trim().toLowerCase();
  if (scope === 'app') {
    return {
      ...AI_REVIEW_CONTRACT,
      principlesDocRelative: 'docs/design/ux-audit/enterprise-app-ux-rules.md',
      principleIds: aiRuleIdsInPack(),
    };
  }
  return AI_REVIEW_CONTRACT;
}

/** Default minimum confidence (0–1) for AI findings to affect quality gate / audit-data merge. */
export const DEFAULT_AI_SCORE_CONFIDENCE_MIN = 0.65;

/**
 * @param {object} [env]
 */
export function loadAiScoreGateOptionsFromEnv(env = process.env) {
  const raw = String(env.FORGE_UX_AI_SCORE_CONFIDENCE_MIN ?? '').trim();
  const minConfidence =
    raw && Number.isFinite(Number(raw))
      ? Math.min(1, Math.max(0, Number(raw)))
      : DEFAULT_AI_SCORE_CONFIDENCE_MIN;
  const mergeIntoAuditData =
    String(env.FORGE_UX_AI_MERGE_INTO_SCORE ?? env.FORGE_UX_AI_MERGE_INTO_AUDIT ?? '0') === '1';
  return { minConfidence, mergeIntoAuditData };
}

/**
 * AI findings merge into score/gate only when confidence is high enough and deterministic
 * coverage is not already full.
 * @param {object} finding normalized AI finding
 * @param {{ minConfidence?: number }} [opts]
 */
export function shouldMergeAiFindingForScoreGate(finding, opts = {}) {
  if (!finding || typeof finding !== 'object') return false;
  const minConfidence = opts.minConfidence ?? DEFAULT_AI_SCORE_CONFIDENCE_MIN;
  const coverage = normalizeDeterministicCoverage(finding.deterministicCoverage);
  if (coverage === 'covered') return false;
  const confidence = normalizeAiConfidence(finding.confidence);
  if (confidence < minConfidence) return false;
  return true;
}

/**
 * @param {object[]} findings
 * @param {{ minConfidence?: number }} [opts]
 */
export function filterScoreableAiFindings(findings, opts = {}) {
  return (findings || []).filter((f) => shouldMergeAiFindingForScoreGate(f, opts));
}

/**
 * Map normalized AI finding into audit-data finding shape for gate/scorer.
 * @param {object} f
 */
export function aiFindingToAuditDataFinding(f) {
  const principleId = f.principleId || '';
  return {
    url: f.url || '',
    severity: f.severity || 'minor',
    legacySeverity: f.legacySeverity,
    area: f.guardrail || 'ai-judgment',
    guardrail: f.guardrail || '',
    principleId,
    ruleId: principleId,
    checkId: principleId,
    deterministicCoverage: f.deterministicCoverage,
    candidateDeterministicRule: f.candidateDeterministicRule || '',
    hashesOrContractsAffected: f.hashesOrContractsAffected || [],
    screenshotOrDomEvidence: f.screenshotOrDomEvidence || '',
    message: f.title || f.evidence || '',
    title: f.title || '',
    evidence: f.evidence || '',
    remediation: f.remediation || '',
    confidence: f.confidence,
    recommendedFixScope: f.recommendedFixScope || '',
    sourceFiles: f.sourceFiles || [],
    sourceFilesLikelyAffected: f.sourceFilesLikelyAffected || f.sourceFiles || [],
    source: 'ai-assisted',
    lane: 'ai',
  };
}

/**
 * @param {object} auditData
 * @param {object[]} findings normalized AI findings
 * @param {{ minConfidence?: number, onlyScoreable?: boolean }} [opts]
 */
export function mergeAiFindingsIntoAuditData(auditData, findings, opts = {}) {
  const onlyScoreable = opts.onlyScoreable !== false;
  const list = onlyScoreable
    ? filterScoreableAiFindings(findings, opts)
    : (findings || []).map((f) => (f.principleId ? f : normalizeAiFinding(f))).filter(Boolean);
  const target = auditData.findings || (auditData.findings = []);
  let added = 0;
  for (const f of list) {
    const n = f.principleId ? f : normalizeAiFinding(f);
    if (!n) continue;
    target.push(aiFindingToAuditDataFinding(n));
    added += 1;
  }
  auditData.aiFindingsMerged = {
    ...(auditData.aiFindingsMerged || {}),
    added,
    at: new Date().toISOString(),
    onlyScoreable,
    minConfidence: opts.minConfidence ?? DEFAULT_AI_SCORE_CONFIDENCE_MIN,
  };
  return auditData;
}

const TOOL_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const GENERATED_REGISTRY_PATH = path.resolve(TOOL_ROOT, 'design-rules/registry.generated.json');

const DETERMINISTIC_COVERAGE = new Set(['covered', 'partially-covered', 'not-covered']);
const STOP_TOKENS = new Set([
  'html', 'htm', 'md', 'mdx', 'index', 'docs', 'doc', 'page', 'pages', 'content',
  'guide', 'start', 'learn', 'build', 'operate', 'reference', 'handbook', 'home',
]);

function uniqueStrings(items) {
  return [...new Set((items || []).map((x) => String(x || '')).filter(Boolean))];
}

function toRelative(repoRoot, maybePath) {
  if (!maybePath) return null;
  const abs = path.resolve(String(maybePath));
  const root = path.resolve(String(repoRoot || '.'));
  const rel = path.relative(root, abs).replaceAll(path.sep, '/');
  return rel && !rel.startsWith('..') ? rel : maybePath;
}

export function normalizeAiSeverity(level) {
  const sev = String(level || '').trim().toLowerCase();
  if (KNOWN_SEVERITIES.has(sev)) return sev;
  if (sev === 'high') return 'critical';
  if (sev === 'medium') return 'major';
  if (sev === 'low') return 'minor';
  return 'minor';
}

export function normalizeDeterministicCoverage(value) {
  const v = String(value || '').trim().toLowerCase().replaceAll('_', '-');
  if (v === 'partiallycovered') return 'partially-covered';
  if (v === 'notcovered') return 'not-covered';
  if (DETERMINISTIC_COVERAGE.has(v)) return v;
  return 'not-covered';
}

export function normalizeAiConfidence(raw) {
  if (raw == null || raw === '') return 0.5;
  if (typeof raw === 'number' && Number.isFinite(raw)) return Math.min(1, Math.max(0, raw));
  const s = String(raw).trim().toLowerCase();
  if (s === 'high') return 0.85;
  if (s === 'medium') return 0.5;
  if (s === 'low') return 0.2;
  const n = Number(s);
  if (Number.isFinite(n)) return Math.min(1, Math.max(0, n));
  return 0.5;
}

function urlPathname(url) {
  try {
    return new URL(String(url || '')).pathname || '/';
  } catch {
    return '/';
  }
}

function urlTokens(url) {
  const pathname = urlPathname(url);
  return uniqueStrings(
    pathname
      .toLowerCase()
      .split(/[^a-z0-9]+/g)
      .map((x) => x.trim())
      .filter((x) => x && !STOP_TOKENS.has(x) && x.length >= 2),
  );
}

function deterministicPageSummary(page) {
  const findings = [...(page?.findings || [])].sort(compareFindingSeverity);
  const top = findings.slice(0, 6).map((f) => ({
    severity: f.severity,
    area: f.area || '',
    checkId: f.checkId || '',
    message: f.message || '',
    evidence: f.evidence || '',
  }));
  return {
    url: page?.url || '',
    title: page?.metrics?.title || '',
    wave: page?.auditWave || 'crawl',
    findingCount: findings.length,
    majorPlusCount: findings.filter((f) => isMajorPlus(f.severity)).length,
    deterministicTopFindings: top,
    screenshot: page?.screenshot || null,
    mobileScreenshot: page?.mobileScreenshot || null,
  };
}

function candidateScore(file, tokens, page, inventory) {
  const rel = String(file || '').toLowerCase();
  let score = 0;
  if (!rel) return score;
  if (inventory.pageFiles.includes(file)) score += 14;
  if (inventory.componentFiles.includes(file)) score += 9;
  if (inventory.navCandidates.includes(file)) score += 8;
  if (inventory.styleFiles.includes(file)) score += 6;
  if (page?.url && (urlPathname(page.url) === '/' || urlPathname(page.url) === '/index.html')) {
    if (/nav|header|sidebar|menu|layout|shell/i.test(file)) score += 5;
    if (/index|home|landing|hero/i.test(file)) score += 5;
  }
  for (const token of tokens) {
    if (rel.includes(`/${token}.`) || rel.endsWith(`/${token}`)) score += 8;
    else if (rel.includes(token)) score += 4;
  }
  return score;
}

export function selectLikelySourceFiles(page, inventory, limit = 12) {
  const tokens = urlTokens(page?.url || '');
  const pool = uniqueStrings([
    ...(inventory.pageFiles || []),
    ...(inventory.componentFiles || []),
    ...(inventory.navCandidates || []),
    ...(inventory.styleFiles || []),
  ]);
  const ranked = pool
    .map((file) => ({ file, score: candidateScore(file, tokens, page, inventory) }))
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score || a.file.localeCompare(b.file));
  const picked = ranked.slice(0, limit).map((x) => x.file);
  if (picked.length >= limit) return picked;
  const filler = pool.filter((f) => !picked.includes(f)).slice(0, Math.max(0, limit - picked.length));
  return picked.concat(filler);
}

function chunk(items, size) {
  const out = [];
  const batchSize = Math.max(1, Math.floor(Number(size) || 1));
  for (let i = 0; i < items.length; i += batchSize) out.push(items.slice(i, i + batchSize));
  return out;
}

export function buildAiAuditBatches({
  auditData,
  inventory,
  repoRoot,
  designStandardPath,
  batchSize = 1,
  homepageFirst = true,
  aiReviewContract = AI_REVIEW_CONTRACT,
  aiRulePrompts = [],
  registryFingerprint = null,
  registryPath = GENERATED_REGISTRY_PATH,
  designTheme = null,
}) {
  const pages = (auditData?.pages || []).filter((p) => p?.url && !p?.error);
  const homepage = pages.filter((p) => {
    const pathname = urlPathname(p.url);
    return pathname === '/' || pathname === '/index.html';
  });
  const rest = pages.filter((p) => !homepage.includes(p));
  const ordered = homepageFirst ? homepage.concat(rest) : pages;
  const groups = homepageFirst && homepage.length > 0
    ? [homepage.slice(0, 1), ...chunk(rest, batchSize)]
    : chunk(ordered, batchSize);

  const batches = groups
    .filter((items) => items.length > 0)
    .map((items, idx) => {
      const pageSummaries = items.map((page) => deterministicPageSummary(page));
      const likelySourceFiles = uniqueStrings(
        items.flatMap((page) => selectLikelySourceFiles(page, inventory, 8)),
      ).slice(0, 20);
      return {
        batchId: `ai-batch-${String(idx).padStart(2, '0')}`,
        label: idx === 0 && homepageFirst && homepage.length > 0 ? 'homepage' : `pages-${idx + 1}`,
        pageCount: items.length,
        urls: items.map((p) => p.url),
        likelySourceFiles,
        pageSummaries,
        designStandardPath: toRelative(repoRoot, designStandardPath),
        designTheme,
        aiReviewContract,
        aiRulePrompts,
      };
    });

  return {
    schemaVersion: 1,
    repoRoot: path.resolve(String(repoRoot || '.')),
    auditRunId: auditData?.auditRunId || null,
    generatedAt: new Date().toISOString(),
    aiReviewContract,
    aiRulePrompts,
    totalVisitedPages: pages.length,
    totalBatches: batches.length,
    batchSize: Math.max(1, Math.floor(Number(batchSize) || 1)),
    homepageFirst,
    designRulesRegistryFingerprint: registryFingerprint,
    designRulesRegistryPath: registryPath,
    designTheme,
    inventory: {
      framework: inventory?.framework || 'unknown',
      pageFiles: (inventory?.pageFiles || []).slice(0, 80),
      componentFiles: (inventory?.componentFiles || []).slice(0, 80),
      navCandidates: (inventory?.navCandidates || []).slice(0, 80),
      styleFiles: (inventory?.styleFiles || []).slice(0, 50),
    },
    batches,
  };
}

async function loadGeneratedAiRuleData(rulesScope) {
  const contract = resolveAiReviewContract(rulesScope);
  try {
    const parsed = JSON.parse(await fs.readFile(GENERATED_REGISTRY_PATH, 'utf8'));
    const aiRules = Array.isArray(parsed?.aiRules) ? parsed.aiRules : [];
    const allowed = new Set(contract.principleIds);
    const filtered = aiRules.filter((r) => allowed.has(r?.id));
    const principleIds = filtered.map((r) => r?.id).filter(Boolean);
    const promptRefs = filtered
      .filter((r) => r?.promptPath)
      .map((r) => ({
        id: r.id,
        promptPath: r.promptPath,
        sourceRule: r.sourceRule || null,
        status: r.status || 'needs-triage',
      }));
    return {
      aiReviewContract: {
        ...contract,
        principleIds: principleIds.length ? principleIds : contract.principleIds,
      },
      aiRulePrompts: promptRefs,
      registryFingerprint: parsed?.fingerprint || null,
      registryPath: GENERATED_REGISTRY_PATH,
    };
  } catch {
    return {
      aiReviewContract: contract,
      aiRulePrompts: [],
      registryFingerprint: null,
      registryPath: GENERATED_REGISTRY_PATH,
    };
  }
}

export async function buildAiAuditBatchManifest({
  auditData,
  repoRoot,
  designStandardPath,
  batchSize = 5,
  homepageFirst = true,
  rulesScope,
}) {
  const inventory = await inventoryRepo(repoRoot);
  const generated = await loadGeneratedAiRuleData(rulesScope);
  const designTheme = auditData?.designTheme || null;
  return buildAiAuditBatches({
    auditData,
    inventory,
    repoRoot,
    designStandardPath,
    batchSize,
    homepageFirst,
    aiReviewContract: generated.aiReviewContract,
    aiRulePrompts: generated.aiRulePrompts,
    registryFingerprint: generated.registryFingerprint,
    registryPath: generated.registryPath,
    designTheme,
  });
}

export function extractJsonFromAgentText(rawText) {
  const raw = String(rawText || '').trim();
  if (!raw) return null;
  const fenced = raw.match(/```json\s*([\s\S]*?)```/i);
  if (fenced) {
    try {
      return JSON.parse(fenced[1]);
    } catch {}
  }
  const start = raw.indexOf('{');
  const end = raw.lastIndexOf('}');
  if (start >= 0 && end > start) {
    try {
      return JSON.parse(raw.slice(start, end + 1));
    } catch {}
  }
  return null;
}

function normalizeSourceFiles(list) {
  return uniqueStrings((list || []).map((x) => String(x || '').trim()).filter(Boolean)).slice(0, 20);
}

function normalizeHashesOrContracts(list) {
  return uniqueStrings((list || []).map((x) => String(x || '').trim()).filter(Boolean)).slice(0, 40);
}

export function normalizeAiFinding(rawFinding, fallbackUrl = '') {
  if (!rawFinding || typeof rawFinding !== 'object') return null;
  const severity = normalizeAiSeverity(rawFinding.severity);
  const screenshotOrDomEvidence = String(
    rawFinding.screenshotOrDomEvidence || rawFinding.screenshot_or_dom_evidence || '',
  ).trim();
  const evidence = String(rawFinding.evidence || '').trim();
  const rawPrincipleId = String(rawFinding.principleId || rawFinding.principle_id || '').trim();
  const principleId = normalizeAiPrincipleId(rawPrincipleId);
  return {
    url: String(rawFinding.url || fallbackUrl || '').trim(),
    severity,
    legacySeverity: legacySeverityFrom(severity),
    guardrail: String(rawFinding.guardrail || rawFinding.area || '').trim(),
    principleId,
    ...(rawPrincipleId && rawPrincipleId !== principleId ? { principleIdAlias: rawPrincipleId } : {}),
    deterministicCoverage: normalizeDeterministicCoverage(rawFinding.deterministicCoverage || rawFinding.deterministic_coverage),
    candidateDeterministicRule: String(rawFinding.candidateDeterministicRule || rawFinding.candidate_deterministic_rule || '').trim(),
    hashesOrContractsAffected: normalizeHashesOrContracts(
      rawFinding.hashesOrContractsAffected || rawFinding.hashes_or_contracts_affected,
    ),
    screenshotOrDomEvidence: screenshotOrDomEvidence || evidence,
    title: String(rawFinding.title || rawFinding.message || '').trim(),
    evidence,
    whyMissedByDeterministic: String(rawFinding.whyMissedByDeterministic || '').trim(),
    remediation: String(rawFinding.remediation || '').trim(),
    confidence: normalizeAiConfidence(rawFinding.confidence),
    recommendedFixScope: String(
      rawFinding.recommendedFixScope || rawFinding.recommended_fix_scope || '',
    ).trim(),
    sourceFiles: normalizeSourceFiles(
      rawFinding.sourceFiles || rawFinding.sourceFilesLikelyAffected || rawFinding.source_files_likely_affected,
    ),
    sourceFilesLikelyAffected: normalizeSourceFiles(
      rawFinding.sourceFilesLikelyAffected ||
        rawFinding.source_files_likely_affected ||
        rawFinding.sourceFiles,
    ),
    source: 'ai-assisted',
  };
}

export function aggregateAiAuditResults({
  auditData,
  manifest,
  batchArtifacts,
  generatedAt = new Date().toISOString(),
  stopReason = null,
  batchesPlanned = null,
}) {
  const results = [];
  const parseErrors = [];
  for (const artifact of batchArtifacts || []) {
    const parsed = extractJsonFromAgentText(artifact.rawOutput || '');
    if (!parsed || typeof parsed !== 'object') {
      parseErrors.push({
        batchId: artifact.batchId,
        transcriptPath: artifact.transcriptPath || null,
        error: 'Could not parse JSON result from agent output.',
      });
      results.push({
        batchId: artifact.batchId,
        ok: false,
        transcriptPath: artifact.transcriptPath || null,
        urls: artifact.urls || [],
        findings: [],
        summary: '',
      });
      continue;
    }
    const normalized = (parsed.findings || [])
      .map((item) => normalizeAiFinding(item))
      .filter(Boolean)
      .filter((f) => f.url && f.title);
    results.push({
      batchId: artifact.batchId,
      ok: true,
      transcriptPath: artifact.transcriptPath || null,
      urls: uniqueStrings([...(artifact.urls || []), ...(parsed.inspectedUrls || [])]),
      summary: String(parsed.summary || '').trim(),
      findings: normalized,
    });
  }

  const findings = results.flatMap((x) => x.findings.map((f) => ({ ...f, batchId: x.batchId })));
  findings.sort((a, b) => compareFindingSeverity(a, b) || String(a.title || '').localeCompare(String(b.title || '')));
  const scoreGateOpts = loadAiScoreGateOptionsFromEnv();
  const scoreableFindings = filterScoreableAiFindings(findings, scoreGateOpts);
  const bySeverity = summarizeBySeverity(findings);
  const scoreableBySeverity = summarizeBySeverity(scoreableFindings);

  const processedBatchCount = (manifest?.batches || []).length;
  const plannedBatchTotal =
    batchesPlanned != null ? Math.max(0, Math.floor(Number(batchesPlanned))) : processedBatchCount;
  const skippedBatches =
    batchesPlanned != null && plannedBatchTotal > processedBatchCount
      ? plannedBatchTotal - processedBatchCount
      : 0;

  const data = {
    schemaVersion: 1,
    kind: 'forge-ai-assisted-ux-audit',
    generatedAt,
    sourceAuditRunId: auditData?.auditRunId || null,
    deterministicAuditGeneratedAt: auditData?.generatedAt || null,
    totalFindings: findings.length,
    majorPlusFindingCount: findings.filter((f) => isMajorPlus(f.severity)).length,
    scoreableFindingCount: scoreableFindings.length,
    scoreableMajorPlusFindingCount: scoreableFindings.filter((f) => isMajorPlus(f.severity)).length,
    scoreGate: {
      minConfidence: scoreGateOpts.minConfidence,
      mergeIntoAuditData: scoreGateOpts.mergeIntoAuditData,
      excludedFromScoreGate: Math.max(0, findings.length - scoreableFindings.length),
    },
    findingsBySeverity: bySeverity,
    scoreableFindingsBySeverity: scoreableBySeverity,
    scoreableFindings,
    parseErrors,
    ...(batchesPlanned != null && skippedBatches > 0
      ? {
          batchesPlanned: plannedBatchTotal,
          batchesProcessed: processedBatchCount,
          batchesSkippedFromPlan: skippedBatches,
        }
      : {}),
    ...(stopReason ? { stopReason: String(stopReason) } : {}),
    batches: results.map((x) => ({
      batchId: x.batchId,
      ok: x.ok,
      urlCount: x.urls.length,
      findingCount: x.findings.length,
      transcriptPath: x.transcriptPath,
      summary: x.summary,
    })),
    findings,
  };

  const lines = [
    '# AI-assisted UX audit',
    '',
    ...(stopReason === 'major_plus_threshold' && skippedBatches > 0
      ? [
          `> **Early stop:** cumulative AI Major+ reached the configured threshold; **${skippedBatches}** planned batch(es) were not run.`,
          '',
        ]
      : []),
    `- Generated at: \`${generatedAt}\``,
    `- Source deterministic audit run: \`${auditData?.auditRunId || 'unknown'}\``,
    `- Batches: **${results.length}**`,
    `- AI findings: **${findings.length}**`,
    `- AI Major+: **${data.majorPlusFindingCount}**`,
    '',
    '## Severity summary',
    '',
    ...Object.entries(bySeverity).sort((a, b) => severityRank(a[0]) - severityRank(b[0])).map(([sev, count]) => `- **${sev}**: ${count}`),
  ];
  if (!Object.keys(bySeverity).length) lines.push('- No AI findings were parsed.');
  if (parseErrors.length) {
    lines.push('', '## Parse issues', '');
    for (const err of parseErrors) {
      lines.push(`- \`${err.batchId}\`: ${err.error}${err.transcriptPath ? ` (\`${err.transcriptPath}\`)` : ''}`);
    }
  }
  lines.push('', '## Findings', '');
  if (!findings.length) {
    lines.push('- No AI-assisted findings were captured.');
  } else {
    for (const f of findings) {
      lines.push(`### ${f.severity.toUpperCase()} — ${f.title}`);
      lines.push(`- URL: \`${f.url}\``);
      lines.push(`- Guardrail: ${f.guardrail || '—'}`);
      if (f.principleId) {
        lines.push(
          f.principleIdAlias
            ? `- Principle: \`${f.principleId}\` (alias from \`${f.principleIdAlias}\`)`
            : `- Principle: \`${f.principleId}\``,
        );
      }
      lines.push(`- Deterministic coverage: ${f.deterministicCoverage || 'not-covered'}`);
      if (f.candidateDeterministicRule) lines.push(`- Candidate deterministic rule: ${f.candidateDeterministicRule}`);
      if (f.hashesOrContractsAffected?.length) {
        lines.push(`- Hashes/contracts: ${f.hashesOrContractsAffected.map((x) => `\`${x}\``).join(', ')}`);
      }
      if (f.screenshotOrDomEvidence) lines.push(`- Screenshot/DOM evidence: ${f.screenshotOrDomEvidence}`);
      lines.push(`- Confidence: ${f.confidence}`);
      if (f.sourceFiles.length) lines.push(`- Likely source files: ${f.sourceFiles.map((x) => `\`${x}\``).join(', ')}`);
      if (f.evidence) lines.push(`- Evidence: ${f.evidence}`);
      if (f.whyMissedByDeterministic) lines.push(`- Why missed by deterministic pass: ${f.whyMissedByDeterministic}`);
      if (f.remediation) lines.push(`- Suggested remediation: ${f.remediation}`);
      lines.push('');
    }
  }

  return { data, markdown: `${lines.join('\n').trim()}\n` };
}
