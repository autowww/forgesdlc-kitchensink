import fs from 'node:fs';
import path from 'node:path';
import posixPath from 'node:path/posix';

function arr(value) {
  if (value == null) return [];
  return Array.isArray(value) ? value : [value];
}

function textOf(bytes, name, strFromU8) {
  const value = bytes[name];
  return value ? strFromU8(value) : null;
}

function resolvePart(basePart, target) {
  if (!target) return null;
  if (target.startsWith('/')) return target.slice(1);
  return posixPath.normalize(posixPath.join(posixPath.dirname(basePart), target));
}

function collectText(node, out = []) {
  if (node == null) return out;
  if (typeof node === 'string' || typeof node === 'number') return out;
  if (Array.isArray(node)) {
    for (const item of node) collectText(item, out);
    return out;
  }
  for (const [key, value] of Object.entries(node)) {
    if (key === 'a:t' || key.endsWith(':t')) {
      for (const item of arr(value)) if (typeof item === 'string' || typeof item === 'number') out.push(String(item));
    } else {
      collectText(value, out);
    }
  }
  return out;
}

function collectParagraphText(node, out = []) {
  if (node == null || typeof node !== 'object') return out;
  if (Array.isArray(node)) {
    for (const item of node) collectParagraphText(item, out);
    return out;
  }
  for (const [key, value] of Object.entries(node)) {
    if (key === 'a:p' || key.endsWith(':p')) {
      for (const paragraph of arr(value)) {
        const text = collectText(paragraph, []).join('');
        if (text.trim()) out.push(text.trim());
      }
    } else {
      collectParagraphText(value, out);
    }
  }
  return out;
}

function parseMetadataString(value) {
  if (!value || typeof value !== 'string') return {};
  const named = value.match(/^KSUX::([^:]+)::(.+)$/i);
  if (named) return { role: named[1], id: named[2] };
  const json = value.match(/^KSUX:\s*(\{[\s\S]*\})$/i);
  if (json) {
    try { return JSON.parse(json[1]); } catch { return {}; }
  }
  return {};
}

function mergeMeta(...values) {
  return Object.assign({}, ...values.filter(Boolean));
}

function getNonVisual(kind, node) {
  const map = {
    'p:sp': ['p:nvSpPr', 'p:cNvPr'],
    'p:pic': ['p:nvPicPr', 'p:cNvPr'],
    'p:graphicFrame': ['p:nvGraphicFramePr', 'p:cNvPr'],
    'p:grpSp': ['p:nvGrpSpPr', 'p:cNvPr'],
    'p:cxnSp': ['p:nvCxnSpPr', 'p:cNvPr']
  };
  const [outer, inner] = map[kind] || [];
  return outer ? node?.[outer]?.[inner] || {} : {};
}

function getPlaceholder(kind, node) {
  if (kind !== 'p:sp') return null;
  return node?.['p:nvSpPr']?.['p:nvPr']?.['p:ph']?.['@_type'] || null;
}

function getTransform(kind, node) {
  if (kind === 'p:graphicFrame') return node?.['p:xfrm'] || null;
  if (kind === 'p:grpSp') return node?.['p:grpSpPr']?.['a:xfrm'] || null;
  return node?.['p:spPr']?.['a:xfrm'] || null;
}

function normalizedBounds(transform, slideSize) {
  if (!transform || !slideSize.cx || !slideSize.cy) return null;
  const off = transform['a:off'] || {};
  const ext = transform['a:ext'] || {};
  const x = Number(off['@_x']);
  const y = Number(off['@_y']);
  const w = Number(ext['@_cx']);
  const h = Number(ext['@_cy']);
  if (![x, y, w, h].every(Number.isFinite)) return null;
  const clamp = (n) => Math.max(0, Math.min(1, n));
  return { x: clamp(x / slideSize.cx), y: clamp(y / slideSize.cy), w: clamp(w / slideSize.cx), h: clamp(h / slideSize.cy) };
}

function graphicType(node) {
  const uri = node?.['a:graphic']?.['a:graphicData']?.['@_uri'] || '';
  if (/chart/i.test(uri)) return 'chart';
  if (/table/i.test(uri)) return 'data-table';
  return 'graphic';
}

function inferRole({ kind, name, placeholder, text, graphic }) {
  const lowerName = String(name || '').toLowerCase();
  if (placeholder === 'title' || placeholder === 'ctrTitle') return 'screen-title';
  const patterns = [
    ['primary-action', /(primary|cta|submit|approve|create|save)/],
    ['secondary-action', /(secondary|cancel|export)/],
    ['filter', /(filter|search|facet)/],
    ['navigation', /(nav|sidebar|breadcrumb|tab)/],
    ['data-table', /(table|grid|list)/],
    ['chart', /(chart|graph|plot|kpi)/],
    ['workflow-stage', /(stage|workflow|pipeline)/],
    ['wizard-step', /(step|wizard)/],
    ['timeline', /(timeline|history|event)/],
    ['status', /(status|alert|banner)/],
    ['freshness', /(fresh|updated|refresh)/],
    ['inspector', /(inspect|detail|drawer|panel)/],
    ['review', /(review|diff|evidence)/],
    ['permission', /(permission|access|readonly|read-only)/],
    ['metric', /(metric|stat|count|score)/],
    ['hero', /(hero|headline)/],
    ['gallery', /(gallery|rail|carousel)/]
  ];
  for (const [role, pattern] of patterns) if (pattern.test(lowerName)) return role;
  if (kind === 'p:pic') return 'media';
  if (kind === 'p:graphicFrame') return graphic;
  if (text && text.length > 0) return 'content';
  return 'decorative';
}

function inferArchetype(elements) {
  const roles = new Set(elements.map((e) => e.role));
  const count = (role) => elements.filter((e) => e.role === role).length;
  if (roles.has('data-table') && roles.has('filter')) return 'queue-workbench';
  if (count('form-field') >= 2) return 'governed-form';
  if (roles.has('wizard-step')) return 'wizard';
  if (roles.has('chart') && (roles.has('metric') || count('chart') > 1)) return 'analytics';
  if (roles.has('timeline') && roles.has('workflow-stage')) return 'record-workspace';
  if (roles.has('review') && (roles.has('inspector') || roles.has('decision-action'))) return 'inspection-workspace';
  if (roles.has('hero') && roles.has('primary-action')) return 'marketing-landing';
  if (count('media') >= 3 || roles.has('gallery')) return 'gallery';
  return 'presentation-story';
}

function parseKsuxNotes(notesText, YAML) {
  const match = notesText.match(/\[KSUX\]([\s\S]*?)\[\\?\/KSUX\]/i);
  if (!match) return null;
  try {
    const value = YAML.parse(match[1]);
    return value && typeof value === 'object' ? value : null;
  } catch (error) {
    return { _parseError: error.message };
  }
}

export async function inspectPptx(filePath) {
  const [{ unzipSync, strFromU8 }, { XMLParser }, YAMLModule] = await Promise.all([
    import('fflate'), import('fast-xml-parser'), import('yaml')
  ]);
  const YAML = YAMLModule.default || YAMLModule;
  const bytes = unzipSync(new Uint8Array(fs.readFileSync(filePath)));
  const parser = new XMLParser({ ignoreAttributes: false, attributeNamePrefix: '@_', parseAttributeValue: false, trimValues: false });
  const parsePart = (name) => {
    const raw = textOf(bytes, name, strFromU8);
    return raw ? parser.parse(raw) : null;
  };

  const presentation = parsePart('ppt/presentation.xml');
  const presentationRels = parsePart('ppt/_rels/presentation.xml.rels');
  if (!presentation || !presentationRels) throw new Error('Invalid PPTX: missing presentation.xml or relationships.');

  const slideSizeNode = presentation?.['p:presentation']?.['p:sldSz'] || {};
  const slideSize = { cx: Number(slideSizeNode['@_cx']) || 1, cy: Number(slideSizeNode['@_cy']) || 1 };
  const relMap = new Map(arr(presentationRels?.Relationships?.Relationship).map((rel) => [rel['@_Id'], rel['@_Target']]));
  const slideIds = arr(presentation?.['p:presentation']?.['p:sldIdLst']?.['p:sldId']);
  const screens = [];

  for (const [index, slideIdNode] of slideIds.entries()) {
    const relId = slideIdNode['@_r:id'];
    const slidePart = resolvePart('ppt/presentation.xml', relMap.get(relId));
    if (!slidePart) continue;
    const slide = parsePart(slidePart);
    const tree = slide?.['p:sld']?.['p:cSld']?.['p:spTree'] || {};
    const elements = [];
    for (const kind of ['p:sp', 'p:pic', 'p:graphicFrame', 'p:grpSp', 'p:cxnSp']) {
      for (const node of arr(tree[kind])) {
        const nv = getNonVisual(kind, node);
        const shapeId = nv['@_id'] ?? null;
        const shapeName = nv['@_name'] ?? null;
        const altDescription = nv['@_descr'] ?? null;
        const altTitle = nv['@_title'] ?? null;
        const text = collectText(node, []).join(' ').replace(/\s+/g, ' ').trim();
        const meta = mergeMeta(parseMetadataString(shapeName), parseMetadataString(altTitle), parseMetadataString(altDescription));
        const placeholder = getPlaceholder(kind, node);
        const graphic = kind === 'p:graphicFrame' ? graphicType(node) : null;
        const role = meta.role || inferRole({ kind, name: shapeName, placeholder, text, graphic });
        const id = meta.id || `shape-${shapeId ?? elements.length + 1}`;
        elements.push({
          id,
          role,
          intent: meta.intent || null,
          text,
          sourceShapeId: shapeId,
          sourceShapeName: shapeName,
          altText: altDescription,
          bounds: normalizedBounds(getTransform(kind, node), slideSize),
          decorative: role === 'decorative',
          confidence: meta.role ? 0.95 : (placeholder || graphic || kind === 'p:pic' ? 0.75 : 0.45),
          ...(meta.componentHint ? { componentHint: meta.componentHint } : {}),
          ...(meta.action ? { action: meta.action } : {})
        });
      }
    }

    const slideRelsPart = posixPath.join(posixPath.dirname(slidePart), '_rels', `${posixPath.basename(slidePart)}.rels`);
    const slideRels = parsePart(slideRelsPart);
    let notesText = '';
    if (slideRels) {
      const notesRel = arr(slideRels?.Relationships?.Relationship).find((rel) => /notesSlide$/i.test(rel['@_Type'] || ''));
      const notesPart = notesRel ? resolvePart(slidePart, notesRel['@_Target']) : null;
      if (notesPart) {
        const notes = parsePart(notesPart);
        notesText = collectParagraphText(notes, []).join('\n');
      }
    }
    const noteMeta = parseKsuxNotes(notesText, YAML);
    const titleElement = elements.find((e) => e.role === 'screen-title' && e.text) || elements.find((e) => e.text);
    const title = noteMeta?.title || titleElement?.text || `Slide ${index + 1}`;
    const archetype = noteMeta?.archetype || inferArchetype(elements);
    const explicit = Boolean(noteMeta && !noteMeta._parseError);
    screens.push({
      id: noteMeta?.id || `slide-${index + 1}`,
      slideIndex: index + 1,
      slideId: slideIdNode['@_id'] ?? null,
      title,
      archetype,
      primaryJob: noteMeta?.primaryJob || title,
      entity: noteMeta?.entity || null,
      targets: noteMeta?.targets || undefined,
      states: noteMeta?.states || ['default'],
      interactions: noteMeta?.interactions || [],
      invariants: noteMeta?.invariants || [],
      elements,
      confidence: explicit ? 0.95 : 0.5,
      reviewRequired: !explicit,
      notesParseError: noteMeta?._parseError || null
    });
  }

  const targetSet = new Set();
  for (const screen of screens) for (const target of (screen.targets || [])) targetSet.add(target);
  return {
    version: 1,
    deck: {
      id: path.basename(filePath, path.extname(filePath)).replace(/[^a-zA-Z0-9_-]+/g, '-').toLowerCase(),
      title: path.basename(filePath, path.extname(filePath)),
      sourcePptx: path.basename(filePath),
      targets: targetSet.size ? [...targetSet] : ['web'],
      mode: 'mixed',
      themePack: 'enterprise',
      ksRevision: null,
      language: 'en'
    },
    screens
  };
}
