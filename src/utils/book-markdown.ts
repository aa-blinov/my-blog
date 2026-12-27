// Pure TypeScript Markdown converters (XHTML & FB2 XML) and minimal spec-compliant ZIP builder.
// Zero npm dependencies so the client-side Custom Book Builder stays light and works offline.

export interface BookSource {
  num: number;
  url: string;
  tip: string;
}

export interface BookArticle {
  id: string;
  title: string;
  date: string;
  dateStr: string;
  minutes: number;
  topSection: string;
  sectionKey: string;
  sectionTitle: string;
  seriesFolder: string | null;
  seriesTitle: string | null;
  seriesPart: number | null;
  seriesTotal: number | null;
  partGroup: string | null;
  myth: boolean;
  cover: string | null;
  md: string;
  sources: BookSource[];
  interactiveNote: string | null;
}

export interface BookChapter {
  key: string;
  kind: 'folder' | 'series' | 'course';
  title: string;
  cover: string | null;
  count: number;
  articleIds: string[];
}

export interface BookPart {
  key: string;
  order: number;
  title: string;
  chapters: BookChapter[];
}

export interface BookCorpus {
  editionDate: string;
  editionDateRu?: string;
  articlesCount: number;
  seriesCount: number;
  tree: BookPart[];
  articles: BookArticle[];
}

const RU_PREP_RE = /(?<=[\s«„"(\[>])(а|в|во|до|за|и|из|к|ко|на|не|ни|но|о|об|от|по|с|со|у|я)[ \t]+(?=[\w\u0400-\u04ff«„"(\[])/gi;
const RU_PREP_START_RE = /^(а|в|во|до|за|и|из|к|ко|на|не|ни|но|о|об|от|по|с|со|у|я)[ \t]+(?=[\w\u0400-\u04ff«„"(\[])/gi;
const RU_PARTICLE_RE = /(?<=[\w\u0400-\u04ff])[ \t]+(ли|бы|же|ль)(?=[\s.,!?;:»”)\]<]|$)/gi;
const RU_DASH_RE = /[ \t]+([\u2014\u2013]) /g;
const RU_NUM_UNIT_RE = /(?<=\d)[ \t]+(%|°C|°F|°|мм|см|км|м|кг|мг|мкг|г|т|мл|л|сек|мин|мс|мкс|с|ч|гг\.|г\.|вв\.|в\.|лет|года|году|год|раз|раза|тыс\.|млн|млрд|КБ|МБ|ГБ|ТБ|кГц|МГц|ГГц|Гц|кВт|Вт|Па|бар|атм|ккал|кал|нм|мкм|px|pt|mm|ms|Hz|KB|MB|GB|TB|UTC|GMT)(?=[\s.,!?;:»”)\]<]|$)/g;
const RU_SIGN_RE = /([№§])[ \t]*(?=\d)/g;
const RU_INIT2_RE = /([А-ЯЁ]\.)[ \t]*([А-ЯЁ]\.)[ \t]+([А-ЯЁ][а-яё]+)/g;
const RU_INIT1_RE = /([А-ЯЁ]\.)[ \t]+([А-ЯЁ][а-яё]+)/g;
const TYPO_SKIP_RE = /(<pre[\s\S]*?<\/pre>|<code[\s\S]*?<\/code>|<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<[^>]+>)/g;

function applyRuTypoPlain(s: string): string {
  let r = s
    .replace(RU_INIT2_RE, '$1\u00a0$2\u00a0$3')
    .replace(RU_INIT1_RE, '$1\u00a0$2')
    .replace(RU_SIGN_RE, '$1\u00a0')
    .replace(RU_NUM_UNIT_RE, '\u00a0$1')
    .replace(RU_PARTICLE_RE, '\u00a0$1');
  for (let i = 0; i < 2; i++) {
    r = r.replace(RU_PREP_START_RE, '$1\u00a0').replace(RU_PREP_RE, '$1\u00a0');
  }
  return r.replace(RU_DASH_RE, '\u00a0$1 ');
}

export function applyRuTypography(text: string, isHtml = true): string {
  if (!text) return text;
  if (!isHtml) return applyRuTypoPlain(text);
  const parts = text.split(TYPO_SKIP_RE);
  for (let i = 0; i < parts.length; i += 2) {
    parts[i] = applyRuTypoPlain(parts[i]);
  }
  return parts.join('');
}

export function escXml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function safeAnchor(prefix: string, key: string): string {
  return `${prefix}-${key.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')}`;
}

export function pluralRu(n: number, one: string, few: string, many: string): string {
  const n100 = Math.abs(n) % 100;
  const n10 = n100 % 10;
  if (n100 >= 11 && n100 <= 19) return many;
  if (n10 === 1) return one;
  if (n10 >= 2 && n10 <= 4) return few;
  return many;
}

export function formatTotalTime(totalMinutes: number): string {
  const h = Math.floor(totalMinutes / 60);
  const m = totalMinutes % 60;
  if (h === 0) return `${m} мин`;
  if (m === 0) return `${h} ч`;
  return `${h} ч ${m} мин`;
}

const SITE_URL = 'https://blinov.monster';

function rewriteUrl(
  url: string,
  includedAnchors: Map<string, string>,
  mode: 'md' | 'html' | 'epub' | 'fb2',
  stripExternal: boolean,
  epubHrefs?: Map<string, string>,
): string | null {
  const clean = url.trim();
  if (clean.startsWith('#')) return clean;
  if (clean.startsWith('mailto:') || clean.startsWith('tel:')) return stripExternal ? null : clean;
  let pathPart = clean;
  if (clean.startsWith(SITE_URL)) {
    pathPart = clean.slice(SITE_URL.length) || '/';
  } else if (!clean.startsWith('/')) {
    return stripExternal ? null : clean;
  }
  const m = /^\/blog\/(.+?)\/?(#[^)]+)?$/.exec(pathPart);
  if (m) {
    const targetId = m[1];
    if (includedAnchors.has(targetId)) {
      if (mode === 'epub' && epubHrefs?.has(targetId)) return epubHrefs.get(targetId)!;
      return `#${includedAnchors.get(targetId)}`;
    }
  }
  return stripExternal ? null : `${SITE_URL}${pathPart}`;
}

export function stripInlineRefs(md: string, sources: BookSource[]): string {
  const valid = new Set(sources.map((s) => s.num));
  let fence: string | null = null;
  return md
    .split('\n')
    .filter((line) => !/^\s*\[Источники уровня\]\([^)]+\)\.?\s*$/.test(line))
    .map((line) => {
      const fm = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(line);
      if (fm) {
        if (!fence) fence = fm[1];
        else if (fm[1].startsWith(fence[0]) && fm[1].length >= fence.length && !fm[2].trim()) fence = null;
        return line;
      }
      if (fence || !valid.size) return line;
      const codes: string[] = [];
      let s = line.replace(/`[^`]+`/g, (m) => {
        const idx = codes.push(m) - 1;
        return `\u0000C${idx}\u0000`;
      });
      s = s.replace(/\s*\[(\d+)\](?!\()/g, (m, numStr: string) => (valid.has(Number(numStr)) ? '' : m));
      s = s.replace(/[ \t]+([.,;:!?…])/g, '$1');
      s = s.replace(/([(\[«])[ \t]+/g, '$1');
      s = s.replace(/  +/g, ' ');
      return s.replace(/\u0000C(\d+)\u0000/g, (_, i) => codes[Number(i)]);
    })
    .join('\n')
    .trim();
}

function renderInlineHtml(
  raw: string,
  sources: Set<number>,
  artAnchor: string,
  includedAnchors: Map<string, string>,
  mode: 'html' | 'epub',
  seenRefs: Set<number>,
  epubHrefs?: Map<string, string>,
): string {
  // Extract inline code first so markdown tokens inside backticks stay untouched
  const codes: string[] = [];
  let s = raw.replace(/`([^`]+)`/g, (_, code: string) => {
    const idx = codes.push(`<code>${escXml(code)}</code>`) - 1;
    return `\u0000CODE${idx}\u0000`;
  });

  // Images inline (rare)
  const imgs: string[] = [];
  s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_, alt: string, src: string) => {
    const full = src.startsWith('/') ? `${SITE_URL}${src}` : src;
    const idx = imgs.push(`<img src="${escXml(full)}" alt="${escXml(alt)}" />`) - 1;
    return `\u0000IMG${idx}\u0000`;
  });

  // Links
  const links: string[] = [];
  const stripExternal = sources.size === 0;
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label: string, url: string) => {
    const target = rewriteUrl(url, includedAnchors, mode, stripExternal, epubHrefs);
    const idx = links.push(target ? `<a href="${escXml(target)}">${escXml(label)}</a>` : escXml(label)) - 1;
    return `\u0000LNK${idx}\u0000`;
  });

  s = applyRuTypography(escXml(s), false);
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/__([^_]+)__/g, '<strong>$1</strong>');
  s = s.replace(/(?<!\w)\*([^*\n]+)\*(?!\w)/g, '<em>$1</em>');
  s = s.replace(/~~([^~]+)~~/g, '<del>$1</del>');

  if (sources.size > 0) {
    s = s.replace(/\[(\d+)\]/g, (full, numStr: string) => {
      const n = Number(numStr);
      if (!sources.has(n)) return full;
      let idAttr = '';
      if (mode === 'epub' && !seenRefs.has(n)) {
        seenRefs.add(n);
        idAttr = ` id="ref-${artAnchor}-${n}"`;
      }
      return `<a class="ref"${idAttr} href="#src-${artAnchor}-${n}">[${n}]</a>`;
    });
  }

  s = s.replace(/\u0000LNK(\d+)\u0000/g, (_, i) => links[Number(i)]);
  s = s.replace(/\u0000IMG(\d+)\u0000/g, (_, i) => imgs[Number(i)]);
  s = s.replace(/\u0000CODE(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  return s;
}

export function mdToXhtml(
  md: string,
  sources: BookSource[],
  artAnchor: string,
  includedAnchors: Map<string, string>,
  mode: 'html' | 'epub',
  headingOffset = 1,
  epubHrefs?: Map<string, string>,
): string {
  const validNums = new Set(sources.map((s) => s.num));
  const seenRefs = new Set<number>();
  const inline = (t: string) => renderInlineHtml(t, validNums, artAnchor, includedAnchors, mode, seenRefs, epubHrefs);

  const lines = md.split('\n');
  const out: string[] = [];
  let i = 0;

  while (i < lines.length) {
    const ln = lines[i];
    const stripped = ln.trim();
    if (!stripped) {
      i++;
      continue;
    }

    const fence = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(ln);
    if (fence) {
      const marker = fence[1];
      const lang = fence[2].trim().toLowerCase();
      i++;
      const buf: string[] = [];
      if (lang === 'mermaid') buf.push('[Схема Mermaid — интерактивный вид доступен на сайте]');
      while (i < lines.length) {
        const end = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(lines[i]);
        if (end && end[1].startsWith(marker[0]) && end[1].length >= marker.length && !end[2].trim()) {
          i++;
          break;
        }
        buf.push(lines[i]);
        i++;
      }
      out.push(`<pre><code>${escXml(buf.join('\n'))}</code></pre>`);
      continue;
    }

    const hm = /^(#{1,6})\s+(.*)$/.exec(stripped);
    if (hm) {
      const lvl = Math.min(6, hm[1].length + headingOffset);
      out.push(`<h${lvl}>${inline(hm[2])}</h${lvl}>`);
      i++;
      continue;
    }

    const im = /^!\[([^\]]*)\]\(([^)\s]+)\)$/.exec(stripped);
    if (im) {
      const full = im[2].startsWith('/') ? `${SITE_URL}${im[2]}` : im[2];
      out.push(`<figure><img src="${escXml(full)}" alt="${escXml(im[1])}" /></figure>`);
      i++;
      continue;
    }

    if (stripped.startsWith('|') && i + 1 < lines.length && /^\s*\|[\s:\-|]+\|\s*$/.test(lines[i + 1])) {
      const splitRow = (r: string) => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
      const head = splitRow(stripped);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(splitRow(lines[i]));
        i++;
      }
      const thead = `<thead><tr>${head.map((c) => `<th>${inline(c)}</th>`).join('')}</tr></thead>`;
      const tbody = `<tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`).join('')}</tbody>`;
      out.push(`<table>${thead}${tbody}</table>`);
      continue;
    }

    if (stripped.startsWith('>')) {
      const q: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        q.push(lines[i].trim().replace(/^>\s?/, ''));
        i++;
      }
      out.push(`<blockquote><p>${inline(q.join(' '))}</p></blockquote>`);
      continue;
    }

    if (/^[-*+]\s+/.test(stripped)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(`<li>${inline(lines[i].trim().replace(/^[-*+]\s+/, ''))}</li>`);
        i++;
      }
      out.push(`<ul>${items.join('')}</ul>`);
      continue;
    }

    if (/^\d+\.\s+/.test(stripped)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(`<li>${inline(lines[i].trim().replace(/^\d+\.\s+/, ''))}</li>`);
        i++;
      }
      out.push(`<ol>${items.join('')}</ol>`);
      continue;
    }

    if (/^[-*_]{3,}$/.test(stripped)) {
      out.push('<hr />');
      i++;
      continue;
    }

    const pBuf: string[] = [stripped];
    i++;
    while (i < lines.length) {
      const nxt = lines[i].trim();
      if (!nxt || /^(#{1,6}\s|\||>|```|~~~|[-*+]\s|\d+\.\s)/.test(nxt) || /^!\[.*\]\(.*\)$/.test(nxt)) break;
      pBuf.push(nxt);
      i++;
    }
    out.push(`<p>${inline(pBuf.join(' '))}</p>`);
  }

  return applyRuTypography(out.join('\n'), true);
}

function renderInlineFb2(
  raw: string,
  sources: Set<number>,
  artAnchor: string,
  includedAnchors: Map<string, string>,
): string {
  const codes: string[] = [];
  let s = raw.replace(/`([^`]+)`/g, (_, code: string) => {
    const idx = codes.push(`<code>${escXml(code)}</code>`) - 1;
    return `\u0000CODE${idx}\u0000`;
  });

  // Drop inline image markdown in running text for strict FB2
  s = s.replace(/!\[([^\]]*)\]\([^)]+\)/g, '$1');

  const links: string[] = [];
  const stripExternal = sources.size === 0;
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label: string, url: string) => {
    const target = rewriteUrl(url, includedAnchors, 'fb2', stripExternal);
    const idx = links.push(target ? `<a l:href="${escXml(target)}">${escXml(label)}</a>` : escXml(label)) - 1;
    return `\u0000LNK${idx}\u0000`;
  });

  s = applyRuTypography(escXml(s), false);
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/__([^_]+)__/g, '<strong>$1</strong>');
  s = s.replace(/(?<!\w)\*([^*\n]+)\*(?!\w)/g, '<emphasis>$1</emphasis>');
  s = s.replace(/~~([^~]+)~~/g, '<strikethrough>$1</strikethrough>');

  if (sources.size > 0) {
    s = s.replace(/\[(\d+)\]/g, (full, numStr: string) => {
      const n = Number(numStr);
      if (!sources.has(n)) return full;
      return `<a l:href="#n-${artAnchor}-${n}" type="note">[${n}]</a>`;
    });
  }

  s = s.replace(/\u0000LNK(\d+)\u0000/g, (_, i) => links[Number(i)]);
  s = s.replace(/\u0000CODE(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  return s;
}

export function mdToFb2(
  md: string,
  sources: BookSource[],
  artAnchor: string,
  includedAnchors: Map<string, string>,
): string {
  const validNums = new Set(sources.map((s) => s.num));
  const inline = (t: string) => renderInlineFb2(t, validNums, artAnchor, includedAnchors);
  const lines = md.split('\n');
  const out: string[] = [];
  let i = 0;

  while (i < lines.length) {
    const ln = lines[i];
    const stripped = ln.trim();
    if (!stripped) {
      i++;
      continue;
    }

    const fence = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(ln);
    if (fence) {
      const marker = fence[1];
      const lang = fence[2].trim().toLowerCase();
      i++;
      out.push('<empty-line/>');
      if (lang === 'mermaid') out.push('<p><code>[Схема Mermaid — интерактивный вид доступен на сайте]</code></p>');
      while (i < lines.length) {
        const end = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(lines[i]);
        if (end && end[1].startsWith(marker[0]) && end[1].length >= marker.length && !end[2].trim()) {
          i++;
          break;
        }
        out.push(`<p><code>${lines[i] ? escXml(lines[i]) : ' '}</code></p>`);
        i++;
      }
      out.push('<empty-line/>');
      continue;
    }

    const hm = /^#{1,6}\s+(.*)$/.exec(stripped);
    if (hm) {
      out.push(`<subtitle>${inline(hm[1])}</subtitle>`);
      i++;
      continue;
    }

    if (/^!\[[^\]]*\]\([^)]+\)$/.test(stripped)) {
      i++;
      continue;
    }

    if (stripped.startsWith('|') && i + 1 < lines.length && /^\s*\|[\s:\-|]+\|\s*$/.test(lines[i + 1])) {
      const splitRow = (r: string) => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
      const head = splitRow(stripped);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(splitRow(lines[i]));
        i++;
      }
      const trs = [
        `<tr>${head.map((c) => `<th>${inline(c)}</th>`).join('')}</tr>`,
        ...rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`),
      ];
      out.push(`<table>${trs.join('')}</table>`);
      continue;
    }

    if (stripped.startsWith('>')) {
      const q: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        q.push(lines[i].trim().replace(/^>\s?/, ''));
        i++;
      }
      out.push(`<cite><p>${inline(q.join(' '))}</p></cite>`);
      continue;
    }

    if (/^(?:[-*+]|\d+\.)\s+/.test(stripped)) {
      while (i < lines.length && /^\s*(?:[-*+]|\d+\.)\s+/.test(lines[i])) {
        const cleaned = lines[i].trim().replace(/^[-*+]\s+/, '- ');
        out.push(`<p>${inline(cleaned)}</p>`);
        i++;
      }
      continue;
    }

    if (/^[-*_]{3,}$/.test(stripped)) {
      out.push('<empty-line/>');
      i++;
      continue;
    }

    const pBuf: string[] = [stripped];
    i++;
    while (i < lines.length) {
      const nxt = lines[i].trim();
      if (!nxt || /^(#{1,6}\s|\||>|```|~~~|[-*+]\s|\d+\.\s)/.test(nxt) || /^!\[.*\]\(.*\)$/.test(nxt)) break;
      pBuf.push(nxt);
      i++;
    }
    out.push(`<p>${inline(pBuf.join(' '))}</p>`);
  }

  return out.join('\n');
}

export function rewriteMdLinks(
  md: string,
  includedAnchors: Map<string, string>,
  headingOffset = 4,
  stripExternal = true,
): string {
  let fence: string | null = null;
  return md
    .split('\n')
    .map((line) => {
      const fm = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(line);
      if (fm) {
        const marker = fm[1];
        const rest = fm[2].trim();
        if (!fence) {
          fence = marker;
          if (rest.toLowerCase() === 'mermaid') {
            return '```text\n[Схема Mermaid — интерактивный вид доступен на blinov.monster]';
          }
          return line;
        }
        if (marker.startsWith(fence[0]) && marker.length >= fence.length && !rest) {
          fence = null;
          return '```';
        }
        return line;
      }
      if (fence) return line;
      let s = line.replace(/^(#{1,6})(?=\s)/, (h) => '#'.repeat(Math.min(6, h.length + headingOffset)));
      s = s.replace(/!\[([^\]]*)\]\((\/(?!\/)[^)\s]+)\)/g, (_, alt: string, p: string) => `![${alt}](${SITE_URL}${p})`);
      s = s.replace(/(?<!!)\[([^\]]+)\]\(([^)\s]+)\)/g, (_, lbl: string, url: string) => {
        const target = rewriteUrl(url, includedAnchors, 'md', stripExternal);
        return target ? `[${lbl}](${target})` : lbl;
      });
      return s;
    })
    .join('\n')
    .trim();
}

// ---------------------------------------------------------------------------
// Minimal spec-compliant ZIP builder (CRC-32 + optional deflate-raw via CompressionStream)
// ---------------------------------------------------------------------------
export interface ZipEntry {
  name: string;
  data: Uint8Array;
  store?: boolean;
}

const CRC_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i++) {
  let c = i;
  for (let j = 0; j < 8; j++) {
    c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
  }
  CRC_TABLE[i] = c >>> 0;
}

function crc32(bytes: Uint8Array): number {
  let crc = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    crc = CRC_TABLE[(crc ^ bytes[i]) & 0xff] ^ (crc >>> 8);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

async function deflateRaw(data: Uint8Array): Promise<Uint8Array | null> {
  if (typeof CompressionStream === 'undefined') return null;
  try {
    const cs = new CompressionStream('deflate-raw');
    const copy = new Uint8Array(data.byteLength);
    copy.set(data);
    // Start draining readable before writing/closing so payloads larger than the stream buffer cannot deadlock
    const resPromise = new Response(cs.readable).arrayBuffer();
    const writer = cs.writable.getWriter();
    await writer.write(copy);
    await writer.close();
    const res = await resPromise;
    return new Uint8Array(res);
  } catch {
    return null;
  }
}

export async function buildZip(entries: ZipEntry[]): Promise<Blob> {
  const enc = new TextEncoder();
  const localParts: Uint8Array[] = [];
  const centralParts: Uint8Array[] = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBytes = enc.encode(entry.name);
    const crc = crc32(entry.data);
    let method = 0;
    let payload = entry.data;
    if (!entry.store && entry.data.length > 64) {
      const deflated = await deflateRaw(entry.data);
      if (deflated && deflated.length < entry.data.length) {
        method = 8;
        payload = deflated;
      }
    }

    const lh = new ArrayBuffer(30);
    const lv = new DataView(lh);
    lv.setUint32(0, 0x04034b50, true);
    lv.setUint16(4, 20, true);
    lv.setUint16(6, 0x0800, true); // UTF-8
    lv.setUint16(8, method, true);
    lv.setUint16(10, 0, true);
    lv.setUint16(12, 0x5621, true);
    lv.setUint32(14, crc, true);
    lv.setUint32(18, payload.length, true);
    lv.setUint32(22, entry.data.length, true);
    lv.setUint16(26, nameBytes.length, true);
    lv.setUint16(28, 0, true);
    localParts.push(new Uint8Array(lh), nameBytes, payload);

    const ch = new ArrayBuffer(46);
    const cv = new DataView(ch);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint16(8, 0x0800, true);
    cv.setUint16(10, method, true);
    cv.setUint16(12, 0, true);
    cv.setUint16(14, 0x5621, true);
    cv.setUint32(16, crc, true);
    cv.setUint32(20, payload.length, true);
    cv.setUint32(24, entry.data.length, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint16(30, 0, true);
    cv.setUint16(32, 0, true);
    cv.setUint16(34, 0, true);
    cv.setUint16(36, 0, true);
    cv.setUint32(38, 0, true);
    cv.setUint32(42, offset, true);
    centralParts.push(new Uint8Array(ch), nameBytes);

    offset += 30 + nameBytes.length + payload.length;
  }

  let cdSize = 0;
  for (const p of centralParts) cdSize += p.length;

  const end = new ArrayBuffer(22);
  const ev = new DataView(end);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(4, 0, true);
  ev.setUint16(6, 0, true);
  ev.setUint16(8, entries.length, true);
  ev.setUint16(10, entries.length, true);
  ev.setUint32(12, cdSize, true);
  ev.setUint32(16, offset, true);
  ev.setUint16(20, 0, true);

  const blobParts: BlobPart[] = [
    ...localParts.map((u) => new Uint8Array(u)),
    ...centralParts.map((u) => new Uint8Array(u)),
    new Uint8Array(end),
  ];
  return new Blob(blobParts, { type: 'application/zip' });
}
