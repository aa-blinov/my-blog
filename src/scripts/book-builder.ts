import {
  applyRuTypography,
  buildZip,
  escXml,
  formatTotalTime,
  mdToFb2,
  mdToXhtml,
  pluralRu,
  rewriteMdLinks,
  safeAnchor,
  stripInlineRefs,
  type BookArticle,
  type BookCorpus,
  type ZipEntry,
} from '../utils/book-markdown';

const SITE_URL = 'https://blinov.monster';
const BOOK_TITLE = 'Блог Александра Блинова';
const BOOK_AUTHOR = 'Александр Блинов';
const BOOK_SUBTITLE = 'Наука, ИИ, тело и код';
const BOOK_AUTHOR_BIO = [
  'Александр Блинов — технический директор EORA. Руководит разработкой платформ для ИИ-агентов и поиска по внутренним документам компаний, а в НГТУ делает серверную часть университетской системы и приложения YourNETI.',
  'В блоге разбирает, как устроены технологии, тело, психика и наука вокруг: опирается на исследования и старается объяснять ход мысли так, чтобы читать можно было без специальной подготовки.',
];

function formatEditionDate(corpus: BookCorpus): string {
  if (corpus.editionDateRu) return corpus.editionDateRu;
  const parts = corpus.editionDate.split('-').map(Number);
  if (parts.length === 3 && parts.every((n) => !Number.isNaN(n))) {
    const months = ['', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
    return `${parts[2]} ${months[parts[1]] ?? ''} ${parts[0]}`.trim();
  }
  return corpus.editionDate;
}

type FormatId = 'md' | 'pdf' | 'epub' | 'fb2' | 'html';
type OrderId = 'topic' | 'newest' | 'oldest';

interface ManifestFile {
  url: string;
  bytes: number;
  sizeLabel: string;
  pages?: number;
}

interface BookManifest {
  generatedAt: string;
  articlesCount: number;
  seriesCount: number;
  mythsCount: number;
  totalMinutes: number;
  pdfPages: number;
  files: {
    pdf: ManifestFile;
    md: ManifestFile;
    epub: ManifestFile;
    fb2: ManifestFile;
    corpus: ManifestFile;
  };
}

function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

function bytesToBase64(bytes: Uint8Array): string {
  let bin = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

async function fetchCoverAsJpeg(url: string, width = 720, height = 405): Promise<Uint8Array | null> {
  try {
    const resp = await fetch(url);
    if (!resp.ok) return null;
    const blob = await resp.blob();
    const imgUrl = URL.createObjectURL(blob);
    try {
      const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const el = new Image();
        el.onload = () => resolve(el);
        el.onerror = () => reject(new Error('image decode failed'));
        el.src = imgUrl;
      });
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      if (!ctx) return null;
      ctx.fillStyle = '#f7f4ec';
      ctx.fillRect(0, 0, width, height);
      const iw = img.naturalWidth || width;
      const ih = img.naturalHeight || height;
      const scale = Math.min(width / iw, height / ih);
      const dw = iw * scale;
      const dh = ih * scale;
      ctx.drawImage(img, (width - dw) / 2, (height - dh) / 2, dw, dh);
      const jpegBlob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.82));
      if (!jpegBlob) return null;
      return new Uint8Array(await jpegBlob.arrayBuffer());
    } finally {
      URL.revokeObjectURL(imgUrl);
    }
  } catch {
    return null;
  }
}

const COVER_ART_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="640" height="360">'
  + '<rect x="0" y="0" width="640" height="360" fill="#F7F4EC"/>'
  + '<circle cx="320" cy="176" r="136" fill="#F0ECE0"/>'
  + '<circle cx="222" cy="136" r="54" fill="#B7D4D8" opacity="0.55"/>'
  + '<circle cx="426" cy="146" r="46" fill="#EED29A" opacity="0.6"/>'
  + '<circle cx="364" cy="112" r="34" fill="#A7C4A8" opacity="0.55"/>'
  + '<ellipse cx="320" cy="296" rx="196" ry="18" fill="#EAE3D2"/>'
  + '<ellipse cx="320" cy="296" rx="142" ry="10" fill="#D6CEBC"/>'
  + '<path d="M138 192 Q210 64 320 62 Q430 64 502 192" fill="none" stroke="#2B3542" stroke-width="1.3" stroke-dasharray="4 6" stroke-linecap="round"/>'
  + '<path d="M174 206 Q256 122 320 120 Q384 122 466 206" fill="none" stroke="#5A8E96" stroke-width="1.2" stroke-dasharray="2 5" stroke-linecap="round"/>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<circle cx="196" cy="126" r="34" fill="#88B8BE" stroke-width="2.4"/><circle cx="196" cy="126" r="24" fill="#F7F4EC" stroke-width="1.6"/>'
  + '<ellipse cx="196" cy="126" rx="34" ry="12" transform="rotate(-26 196 126)" fill="none" stroke-width="1.6"/>'
  + '<circle cx="196" cy="126" r="8" fill="#E2B86B" stroke-width="1.8"/><circle cx="223" cy="109" r="5" fill="#C96A4A" stroke-width="1.6"/><circle cx="166" cy="144" r="3.5" fill="#78A27A" stroke-width="1.4"/></g>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<path d="M312 184 C312 146 306 112 318 76" fill="none" stroke-width="2.2"/>'
  + '<path d="M310 148 C286 144 274 128 278 112 C294 114 308 128 310 148 Z" fill="#78A27A" stroke-width="2"/>'
  + '<path d="M312 132 C336 126 350 110 348 92 C330 94 316 110 312 132 Z" fill="#A7C4A8" stroke-width="2"/>'
  + '<path d="M314 102 C296 94 290 78 298 64 C312 72 318 86 314 102 Z" fill="#537C55" stroke-width="2"/>'
  + '<path d="M318 76 C332 70 338 56 332 46 C320 52 314 64 318 76 Z" fill="#78A27A" stroke-width="1.8"/></g>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<path d="M396 120 L432 92 L470 116 L444 156 Z" fill="#B7D4D8" stroke-width="2"/>'
  + '<line x1="396" y1="120" x2="470" y2="116" stroke-width="1.4"/><line x1="432" y1="92" x2="444" y2="156" stroke-width="1.4"/>'
  + '<circle cx="396" cy="120" r="6.5" fill="#E2B86B" stroke-width="1.8"/><circle cx="432" cy="92" r="7.5" fill="#C96A4A" stroke-width="1.8"/>'
  + '<circle cx="470" cy="116" r="6" fill="#5A8E96" stroke-width="1.8"/><circle cx="444" cy="156" r="6.5" fill="#78A27A" stroke-width="1.8"/></g>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<path d="M126 196 L154 196 L154 226 L126 226 Z" fill="#EED29A" stroke-width="2"/><path d="M126 196 L140 176 L154 196 Z" fill="#C96A4A" stroke-width="2"/>'
  + '<rect x="135" y="206" width="10" height="20" rx="5" fill="#F7F4EC" stroke-width="1.4"/></g>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<rect x="484" y="190" width="32" height="36" fill="#DF9A82" stroke-width="2"/><path d="M478 190 Q500 162 522 190 Z" fill="#C96A4A" stroke-width="2"/>'
  + '<path d="M493 226 L493 209 Q500 201 507 209 L507 226 Z" fill="#F7F4EC" stroke-width="1.5"/></g>'
  + '<g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">'
  + '<path d="M128 242 L298 258 L320 278 L342 258 L512 242 L512 282 L338 296 Q320 302 302 296 L128 282 Z" fill="#C96A4A" stroke-width="2.5"/>'
  + '<path d="M138 232 L302 246 L320 264 L338 246 L502 232 L502 272 L336 286 Q320 290 304 286 L138 272 Z" fill="#EAE3D2" stroke-width="2"/>'
  + '<path d="M144 224 C196 206 258 208 320 248 L320 276 C258 244 196 244 144 260 Z" fill="#F7F4EC" stroke-width="2.4"/>'
  + '<path d="M496 224 C444 206 382 208 320 248 L320 276 C382 244 444 244 496 260 Z" fill="#F0ECE0" stroke-width="2.4"/>'
  + '<path d="M320 250 L314 316 L322 308 L330 318 L325 250 Z" fill="#9E4B31" stroke-width="1.8"/></g>'
  + '</svg>';

async function makeCoverJpeg(count: number, totalMin: number, editionDate: string): Promise<Uint8Array> {
  const W = 900;
  const H = 1280;
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#f7f4ec';
  ctx.fillRect(0, 0, W, H);

  // Editorial hairline frame
  ctx.strokeStyle = '#d6cebc';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.roundRect(52, 52, W - 104, H - 118, 12);
  ctx.stroke();

  // Monogram [Б]
  ctx.save();
  ctx.translate(92, 92);
  ctx.strokeStyle = '#d6cebc';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.roundRect(0, 0, 74, 74, 15);
  ctx.stroke();
  ctx.fillStyle = '#2b3542';
  ctx.font = '700 36px "JetBrains Mono Variable", monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('Б', 37, 39);
  ctx.strokeStyle = '#2b3542';
  ctx.lineWidth = 4.2;
  ctx.beginPath();
  ctx.moveTo(19, 17);
  ctx.lineTo(12, 17);
  ctx.lineTo(12, 57);
  ctx.lineTo(19, 57);
  ctx.moveTo(55, 17);
  ctx.lineTo(62, 17);
  ctx.lineTo(62, 57);
  ctx.lineTo(55, 57);
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = '#2b3542';
  ctx.font = '700 22px "JetBrains Mono Variable", monospace';
  ctx.fillText('blinov.monster', 186, 137);

  ctx.fillStyle = '#6b6860';
  ctx.font = '400 18px "JetBrains Mono Variable", monospace';
  ctx.textAlign = 'right';
  ctx.fillText(`ПОДБОРКА ${editionDate.slice(0, 4)}`, W - 92, 137);
  ctx.textAlign = 'left';

  // Draw bespoke mid-century editorial illustration
  const svgUrl = URL.createObjectURL(new Blob([COVER_ART_SVG], { type: 'image/svg+xml' }));
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error('svg cover load failed'));
      el.src = svgUrl;
    });
    ctx.drawImage(img, 80, 210, W - 160, (W - 160) * (360 / 640));
  } catch {
    // Graceful skip if SVG canvas draw is unavailable
  } finally {
    URL.revokeObjectURL(svgUrl);
  }

  ctx.textAlign = 'center';
  ctx.fillStyle = '#2b3542';
  ctx.font = '700 68px "Literata Variable", Georgia, serif';
  ctx.fillText('Блог Александра', W / 2, 748);
  ctx.fillText('Блинова', W / 2, 826);

  ctx.fillStyle = '#6b6860';
  ctx.font = '400 28px "Onest Variable", sans-serif';
  ctx.fillText(BOOK_SUBTITLE, W / 2, 888);

  // Pastel dot-free topic pills matching the PDF cover
  const coverPills = [
    { label: 'Научпоп', bg: '#e3f2f6', ink: '#1b6b7f' },
    { label: 'ИИ', bg: '#e6f2e4', ink: '#2b6a2e' },
    { label: 'Разработка', bg: '#fbf0dc', ink: '#8a5610' },
    { label: 'Мифы', bg: '#f9e6df', ink: '#9a3b1f' },
  ];
  ctx.font = '600 20px "Onest Variable", sans-serif';
  const pillPadX = 20;
  const pillH = 40;
  const pillGap = 14;
  const pillWidths = coverPills.map((p) => Math.ceil(ctx.measureText(p.label).width) + pillPadX * 2);
  const totalPillW = pillWidths.reduce((a, b) => a + b, 0) + pillGap * (coverPills.length - 1);
  let px = (W - totalPillW) / 2;
  const py = 932;
  for (let i = 0; i < coverPills.length; i++) {
    const p = coverPills[i];
    const pw = pillWidths[i];
    ctx.fillStyle = p.bg;
    ctx.beginPath();
    ctx.roundRect(px, py, pw, pillH, pillH / 2);
    ctx.fill();
    ctx.fillStyle = p.ink;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(p.label, px + pw / 2, py + pillH / 2 + 1);
    px += pw + pillGap;
  }
  ctx.textBaseline = 'alphabetic';

  ctx.strokeStyle = '#d6cebc';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(92, 1110);
  ctx.lineTo(W - 92, 1110);
  ctx.stroke();

  ctx.textAlign = 'left';
  ctx.fillStyle = '#2b3542';
  ctx.font = '600 24px "Onest Variable", sans-serif';
  ctx.fillText(BOOK_AUTHOR, 92, 1162);

  ctx.fillStyle = '#6b6860';
  ctx.font = '400 20px "JetBrains Mono Variable", monospace';
  ctx.textAlign = 'right';
  const meta = `${count} ${pluralRu(count, 'статья', 'статьи', 'статей')} - ${formatTotalTime(totalMin)}`;
  ctx.fillText(meta, W - 92, 1162);
  ctx.textAlign = 'left';

  ctx.fillStyle = '#c96a4a';
  ctx.fillRect(0, H - 22, W, 22);

  const blob = await new Promise<Blob>((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('cover blob failed'))), 'image/jpeg', 0.88),
  );
  return new Uint8Array(await blob.arrayBuffer());
}

const EPUB_CSS = `
body { font-family: Georgia, serif; line-height: 1.58; margin: 0; padding: 0 2%; }
h1, h2, h3, h4 { font-family: sans-serif; line-height: 1.25; margin-top: 1.2em; margin-bottom: 0.45em; text-align: left; hyphens: none; }
p, li { margin: 0.55em 0; text-align: justify; hyphens: auto; -webkit-hyphens: auto; }
.eyebrow { font-family: sans-serif; font-size: 0.78em; font-weight: bold; opacity: 0.8; margin-bottom: 0.25em; text-align: left; hyphens: none; }
.meta { font-family: sans-serif; font-size: 0.82em; opacity: 0.75; margin-top: 0; margin-bottom: 1em; text-align: left; hyphens: none; }
.cover-fig { margin: 0.8em 0 1.2em; text-align: center; }
.cover-fig img { max-width: 100%; height: auto; border-radius: 6px; }
.note-box { border-left: 3px solid #c96a4a; padding: 0.5em 0.8em; margin: 1em 0; font-family: sans-serif; font-size: 0.88em; text-align: left; hyphens: none; }
.ref { font-family: monospace; font-size: 0.74em; vertical-align: super; text-decoration: none; margin-left: 1px; }
pre { font-family: monospace; font-size: 0.82em; white-space: pre-wrap; word-wrap: break-word; padding: 0.6em; border: 1px solid #888; border-radius: 4px; text-align: left; hyphens: none; }
code { font-family: monospace; font-size: 0.86em; padding: 0 2px; border-radius: 3px; }
hr { border: 0; border-top: 1px solid #c9c2b2; width: 32%; margin: 1.4em auto; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; font-size: 0.86em; text-align: left; hyphens: none; }
th, td { border: 1px solid #999; padding: 0.35em 0.5em; text-align: left; hyphens: none; }
blockquote { border-left: 3px solid #c96a4a; margin: 0.9em 0; padding: 0.4em 0.85em; opacity: 0.92; }
.sources { margin-top: 1.6em; padding-top: 0.8em; border-top: 1px solid #999; font-size: 0.84em; }
.toc-list { list-style: none; padding-left: 0; }
.toc-list ol { list-style: none; padding-left: 1.2em; }
.toc-list li { text-align: left; hyphens: none; }
.cover-page { text-align: center; }
.cover-page img { max-width: 100%; height: auto; }
`.trim();

function xhtmlDoc(title: string, body: string): string {
  return (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    + '<!DOCTYPE html>\n'
    + '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ru" xml:lang="ru">\n'
    + `<head><meta charset="utf-8" /><title>${escXml(title)}</title><link rel="stylesheet" type="text/css" href="styles.css" /></head>\n`
    + `<body>\n${body}\n</body>\n</html>\n`
  );
}

function groupSelected(corpus: BookCorpus, selected: BookArticle[], order: OrderId): { title: string; articles: BookArticle[] }[] {
  if (order === 'newest') {
    return [{
      title: 'Выборка (сначала новые)',
      articles: [...selected].sort((a, b) => b.date.localeCompare(a.date)),
    }];
  }
  if (order === 'oldest') {
    return [{
      title: 'Выборка (сначала старые)',
      articles: [...selected].sort((a, b) => a.date.localeCompare(b.date)),
    }];
  }
  const byId = new Map(selected.map((a) => [a.id, a]));
  const groups: { title: string; articles: BookArticle[] }[] = [];
  for (const part of corpus.tree) {
    for (const ch of part.chapters) {
      const arts = ch.articleIds.map((id) => byId.get(id)).filter((x): x is BookArticle => Boolean(x));
      if (arts.length) groups.push({ title: `${part.title} / ${ch.title}`, articles: arts });
    }
  }
  return groups;
}

function buildCustomMarkdown(
  corpus: BookCorpus,
  selected: BookArticle[],
  order: OrderId,
  withCovers: boolean,
  withSources: boolean,
): Blob {
  const totalMin = selected.reduce((acc, a) => acc + a.minutes, 0);
  const anchors = new Map(selected.map((a) => [a.id, safeAnchor('art', a.id)]));
  const groups = groupSelected(corpus, selected, order);
  const toc: string[] = ['## Оглавление', ''];
  const body: string[] = [];

  groups.forEach((g, gi) => {
    const gAnch = `sec-${gi + 1}`;
    if (order === 'topic') {
      toc.push(`- [${g.title} (${g.articles.length})](#${gAnch})`);
      body.push(`<a id="${gAnch}"></a>\n\n## ${g.title}`);
    }
    for (const a of g.articles) {
      const anch = anchors.get(a.id)!;
      const pref = a.seriesPart !== null ? `${a.seriesPart}. ` : '';
      toc.push(`${order === 'topic' ? '  ' : ''}- [${pref}${a.title}](#${anch})`);
      const meta = [
        ...(a.seriesPart !== null && a.seriesTotal !== null ? [`Часть ${a.seriesPart} из ${a.seriesTotal}`] : []),
        a.dateStr,
        `${a.minutes} ${pluralRu(a.minutes, 'минута', 'минуты', 'минут')}`,
      ].join(' - ');
      const chunks: string[] = [
        '---',
        `<a id="${anch}"></a>`,
        `### ${pref}${a.title}`,
        `_${meta}_`,
      ];
      if (withCovers && a.cover) chunks.push(`![Обложка: ${a.title}](${SITE_URL}${a.cover})`);
      if (a.interactiveNote) chunks.push(`> ${a.interactiveNote} (blinov.monster).`);
      const proseMd = withSources ? a.md : stripInlineRefs(a.md, a.sources);
      chunks.push(rewriteMdLinks(proseMd, anchors, 3, !withSources));
      if (withSources && a.sources.length) {
        const src = a.sources.map((s) => `${s.num}. [${s.tip.replace(/\[/g, '\\[').replace(/\]/g, '\\]')}](${s.url})`).join('\n');
        chunks.push(`#### Источники\n\n${src}`);
      }
      body.push(chunks.join('\n\n'));
    }
  });

  const dateRu = formatEditionDate(corpus);
  const md = [
    `# ${BOOK_TITLE} (подборка)`,
    `${BOOK_SUBTITLE}.`,
    `Автор: ${BOOK_AUTHOR} - ${SITE_URL}`,
    `Редакция: ${dateRu} - ${selected.length} ${pluralRu(selected.length, 'статья', 'статьи', 'статей')} - ${formatTotalTime(totalMin)} чтения`,
    toc.join('\n'),
    ...body,
    '---',
    '## Об авторе и издании',
    BOOK_AUTHOR_BIO[0],
    BOOK_AUTHOR_BIO[1],
    `Сайт: ${SITE_URL} - Лицензия MIT - ${BOOK_AUTHOR}, ${corpus.editionDate.slice(0, 4)}`,
  ].join('\n\n') + '\n';
  return new Blob([md], { type: 'text/markdown;charset=utf-8' });
}

async function buildCustomEpub(
  corpus: BookCorpus,
  selected: BookArticle[],
  order: OrderId,
  withCovers: boolean,
  withSources: boolean,
  onProgress: (msg: string) => void,
): Promise<Blob> {
  const enc = new TextEncoder();
  const totalMin = selected.reduce((acc, a) => acc + a.minutes, 0);
  const anchors = new Map(selected.map((a) => [a.id, safeAnchor('art', a.id)]));
  const hrefs = new Map(selected.map((a, idx) => [a.id, `ch-${String(idx + 1).padStart(3, '0')}.xhtml`]));
  const groups = groupSelected(corpus, selected, order);

  const entries: ZipEntry[] = [
    { name: 'mimetype', data: enc.encode('application/epub+zip'), store: true },
    {
      name: 'META-INF/container.xml',
      data: enc.encode(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        + '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        + '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml" /></rootfiles>'
        + '</container>\n',
      ),
    },
    { name: 'OEBPS/styles.css', data: enc.encode(EPUB_CSS) },
  ];

  const manifest: string[] = ['<item id="css" href="styles.css" media-type="text/css" />'];
  const spine: string[] = [];

  onProgress('Рисую обложку книги…');
  const bookCov = await makeCoverJpeg(selected.length, totalMin, corpus.editionDate);
  entries.push({ name: 'OEBPS/images/book-cover.jpg', data: bookCov });
  manifest.push('<item id="book-cover" href="images/book-cover.jpg" media-type="image/jpeg" properties="cover-image" />');
  entries.push({
    name: 'OEBPS/cover.xhtml',
    data: enc.encode(xhtmlDoc(BOOK_TITLE, `<div class="cover-page"><img src="images/book-cover.jpg" alt="${escXml(BOOK_TITLE)}" /></div>`)),
  });
  manifest.push('<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml" />');
  spine.push('<itemref idref="cover" />');

  const navLis: string[] = [];
  const ncxPts: string[] = [];
  let po = 1;
  let imgDone = 0;

  // Prepare cover cache sequentially in small batches to avoid saturating mobile network
  const coverMap = new Map<string, string>();
  if (withCovers) {
    const uniqCovers = [...new Set(selected.map((a) => a.cover).filter((c): c is string => Boolean(c)))];
    for (let i = 0; i < uniqCovers.length; i++) {
      onProgress(`Готовлю обложки: ${i + 1} из ${uniqCovers.length}…`);
      const jpg = await fetchCoverAsJpeg(uniqCovers[i]);
      if (jpg) {
        imgDone++;
        const href = `images/cov-${String(imgDone).padStart(3, '0')}.jpg`;
        entries.push({ name: `OEBPS/${href}`, data: jpg });
        manifest.push(`<item id="img-${imgDone}" href="${href}" media-type="image/jpeg" />`);
        coverMap.set(uniqCovers[i], href);
      }
    }
  }

  onProgress('Собираю EPUB…');
  spine.push('<itemref idref="nav" />');

  for (const g of groups) {
    const subNav: string[] = [];
    const subNcx: string[] = [];
    for (const a of g.articles) {
      const af = hrefs.get(a.id)!;
      const anch = anchors.get(a.id)!;
      const pref = a.seriesPart !== null ? `${a.seriesPart}. ` : '';
      const meta = [
        ...(a.seriesPart !== null && a.seriesTotal !== null ? [`Часть ${a.seriesPart} из ${a.seriesTotal}`] : []),
        a.dateStr,
        `${a.minutes} ${pluralRu(a.minutes, 'минута', 'минуты', 'минут')}`,
      ].join(' - ');
      const covHref = a.cover ? coverMap.get(a.cover) : undefined;
      const covHtml = covHref ? `<figure class="cover-fig"><img src="${covHref}" alt="${escXml(a.title)}" /></figure>` : '';
      const noteHtml = a.interactiveNote
        ? `<p class="note-box">${escXml(a.interactiveNote)} (blinov.monster).</p>`
        : '';
      const proseMd = withSources ? a.md : stripInlineRefs(a.md, a.sources);
      const bodyHtml = mdToXhtml(proseMd, withSources ? a.sources : [], anch, anchors, 'epub', 1, hrefs);
      const srcHtml = withSources && a.sources.length
        ? `<div class="sources"><h2>Источники</h2><ol>${a.sources.map((s) =>
            `<li id="src-${anch}-${s.num}" value="${s.num}"><a href="${escXml(s.url)}">${escXml(s.tip)}</a> <a href="#ref-${anch}-${s.num}">↩</a></li>`,
          ).join('')}</ol></div>`
        : '';
      entries.push({
        name: `OEBPS/${af}`,
        data: enc.encode(xhtmlDoc(
          a.title,
          `<p class="eyebrow">${escXml(a.sectionTitle)}</p><h1>${escXml(pref + a.title)}</h1><p class="meta">${escXml(meta)}</p>${covHtml}${noteHtml}${bodyHtml}${srcHtml}`,
        )),
      });
      manifest.push(`<item id="${anch}" href="${af}" media-type="application/xhtml+xml" />`);
      spine.push(`<itemref idref="${anch}" />`);
      subNav.push(`<li><a href="${af}">${escXml(pref + a.title)}</a></li>`);
      po++;
      subNcx.push(`<navPoint id="np-${po}" playOrder="${po}"><navLabel><text>${escXml(pref + a.title)}</text></navLabel><content src="${af}"/></navPoint>`);
    }
    if (order === 'topic') {
      const firstHref = hrefs.get(g.articles[0].id)!;
      navLis.push(`<li><a href="${firstHref}">${escXml(g.title)} (${g.articles.length})</a><ol>${subNav.join('')}</ol></li>`);
      po++;
      ncxPts.push(`<navPoint id="np-${po}" playOrder="${po}"><navLabel><text>${escXml(g.title)}</text></navLabel><content src="${firstHref}"/>${subNcx.join('')}</navPoint>`);
    } else {
      navLis.push(...subNav);
      ncxPts.push(...subNcx);
    }
  }

  const dateRu = formatEditionDate(corpus);
  const aboutHtml =
    '<p class="eyebrow">Об издании</p>'
    + '<h1>Об авторе и книге</h1>'
    + BOOK_AUTHOR_BIO.map((p) => `<p>${escXml(applyRuTypography(p, false))}</p>`).join('')
    + '<hr />'
    + `<p class="meta">blinov.monster - Редакция: ${escXml(dateRu)} - Лицензия MIT - ${escXml(BOOK_AUTHOR)}, ${corpus.editionDate.slice(0, 4)}</p>`;
  entries.push({ name: 'OEBPS/about.xhtml', data: enc.encode(xhtmlDoc('Об авторе и книге', aboutHtml)) });
  manifest.push('<item id="about" href="about.xhtml" media-type="application/xhtml+xml" />');
  spine.push('<itemref idref="about" />');
  navLis.push('<li><a href="about.xhtml">Об авторе и книге</a></li>');
  po++;
  ncxPts.push(`<navPoint id="np-${po}" playOrder="${po}"><navLabel><text>Об авторе и книге</text></navLabel><content src="about.xhtml"/></navPoint>`);

  entries.push({
    name: 'OEBPS/nav.xhtml',
    data: enc.encode(xhtmlDoc('Оглавление', `<nav epub:type="toc" id="toc"><h1>Оглавление</h1><ol class="toc-list">${navLis.join('')}</ol></nav>`)),
  });
  manifest.push('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav" />');

  const uid = `urn:uuid:${crypto.randomUUID()}`;
  entries.push({
    name: 'OEBPS/toc.ncx',
    data: enc.encode(
      '<?xml version="1.0" encoding="utf-8"?>\n'
      + '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
      + `<head><meta name="dtb:uid" content="${uid}" /><meta name="dtb:depth" content="2" /></head>`
      + `<docTitle><text>${escXml(BOOK_TITLE)}</text></docTitle><navMap>${ncxPts.join('')}</navMap></ncx>\n`,
    ),
  });
  manifest.push('<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml" />');

  const modified = new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
  entries.push({
    name: 'OEBPS/content.opf',
    data: enc.encode(
      '<?xml version="1.0" encoding="utf-8"?>\n'
      + '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="ru">'
      + '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
      + `<dc:identifier id="uid">${uid}</dc:identifier>`
      + `<dc:title>${escXml(BOOK_TITLE)} (подборка)</dc:title>`
      + `<dc:creator>${escXml(BOOK_AUTHOR)}</dc:creator>`
      + '<dc:language>ru</dc:language>'
      + `<meta property="dcterms:modified">${modified}</meta>`
      + '<meta name="cover" content="book-cover" />'
      + `</metadata><manifest>${manifest.join('')}</manifest><spine toc="ncx">${spine.join('')}</spine></package>\n`,
    ),
  });

  const zip = await buildZip(entries);
  return new Blob([zip], { type: 'application/epub+zip' });
}

async function buildCustomFb2Zip(
  corpus: BookCorpus,
  selected: BookArticle[],
  order: OrderId,
  withCovers: boolean,
  withSources: boolean,
  onProgress: (msg: string) => void,
): Promise<Blob> {
  const totalMin = selected.reduce((acc, a) => acc + a.minutes, 0);
  const anchors = new Map(selected.map((a) => [a.id, safeAnchor('art', a.id)]));
  const groups = groupSelected(corpus, selected, order);

  onProgress('Рисую обложку книги…');
  const binaries: string[] = [];
  const bookCov = await makeCoverJpeg(selected.length, totalMin, corpus.editionDate);
  binaries.push(`<binary id="book-cover.jpg" content-type="image/jpeg">${bytesToBase64(bookCov)}</binary>`);

  const coverMap = new Map<string, string>();
  if (withCovers) {
    const uniqCovers = [...new Set(selected.map((a) => a.cover).filter((c): c is string => Boolean(c)))];
    for (let i = 0; i < uniqCovers.length; i++) {
      onProgress(`Готовлю обложки: ${i + 1} из ${uniqCovers.length}…`);
      const jpg = await fetchCoverAsJpeg(uniqCovers[i]);
      if (jpg) {
        const bid = `cov-${String(i + 1).padStart(3, '0')}.jpg`;
        binaries.push(`<binary id="${bid}" content-type="image/jpeg">${bytesToBase64(jpg)}</binary>`);
        coverMap.set(uniqCovers[i], bid);
      }
    }
  }

  onProgress('Собираю FB2…');
  const bodySecs: string[] = [];
  const notesSecs: string[] = [];
  for (const g of groups) {
    const artXml: string[] = [];
    for (const a of g.articles) {
      const anch = anchors.get(a.id)!;
      const pref = a.seriesPart !== null ? `${a.seriesPart}. ` : '';
      const meta = [
        ...(a.seriesPart !== null && a.seriesTotal !== null ? [`Часть ${a.seriesPart} из ${a.seriesTotal}`] : []),
        a.dateStr,
        `${a.minutes} ${pluralRu(a.minutes, 'минута', 'минуты', 'минут')}`,
      ].join(' - ');
      const bid = a.cover ? coverMap.get(a.cover) : undefined;
      const covTag = bid ? `<image l:href="#${bid}"/>` : '';
      const noteTag = a.interactiveNote ? `<cite><p>${escXml(a.interactiveNote)} (blinov.monster).</p></cite>` : '';
      const proseMd = withSources ? a.md : stripInlineRefs(a.md, a.sources);
      const content = mdToFb2(proseMd, withSources ? a.sources : [], anch, anchors);
      artXml.push(`<section id="${anch}"><title><p>${escXml(pref + a.title)}</p></title><subtitle>${escXml(meta)}</subtitle>${covTag}${noteTag}${content}</section>`);
      if (withSources) {
        for (const s of a.sources) {
          notesSecs.push(`<section id="n-${anch}-${s.num}"><title><p>${s.num}</p></title><p>${escXml(s.tip)} (${escXml(s.url)})</p></section>`);
        }
      }
    }
    if (order === 'topic') {
      bodySecs.push(`<section><title><p>${escXml(g.title)}</p></title>${artXml.join('')}</section>`);
    } else {
      bodySecs.push(...artXml);
    }
  }

  const dateRu = formatEditionDate(corpus);
  const aboutFb2 =
    '<section id="about-edition"><title><p>Об авторе и книге</p></title>'
    + BOOK_AUTHOR_BIO.map((p) => `<p>${escXml(applyRuTypography(p, false))}</p>`).join('')
    + `<p>blinov.monster - Редакция: ${escXml(dateRu)} - Лицензия MIT - ${escXml(BOOK_AUTHOR)}, ${corpus.editionDate.slice(0, 4)}</p>`
    + '</section>';

  const fb2 =
    '<?xml version="1.0" encoding="utf-8"?>\n'
    + '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
    + '<description><title-info><genre>science</genre>'
    + '<author><first-name>Александр</first-name><last-name>Блинов</last-name></author>'
    + `<book-title>${escXml(BOOK_TITLE)} (подборка)</book-title>`
    + `<date value="${corpus.editionDate}">${escXml(dateRu)}</date>`
    + '<coverpage><image l:href="#book-cover.jpg"/></coverpage><lang>ru</lang>'
    + `</title-info><document-info><author><first-name>Александр</first-name><last-name>Блинов</last-name></author>`
    + `<date value="${corpus.editionDate}">${corpus.editionDate}</date><id>${crypto.randomUUID()}</id><version>1.0</version></document-info></description>`
    + `<body><title><p>${escXml(BOOK_TITLE)}</p></title>${bodySecs.join('')}${aboutFb2}</body>`
    + (notesSecs.length ? `<body name="notes"><title><p>Источники</p></title>${notesSecs.join('')}</body>` : '')
    + binaries.join('')
    + '</FictionBook>\n';

  const parsed = new DOMParser().parseFromString(fb2, 'application/xml');
  const parseErr = parsed.querySelector('parsererror');
  if (parseErr) throw new Error(`Ошибка XML FB2: ${parseErr.textContent?.slice(0, 120)}`);

  return buildZip([{ name: 'blinov-blog-custom.fb2', data: new TextEncoder().encode(fb2) }]);
}

const CHIP_PALETTE: Record<string, { bg: string; ink: string; darkBg: string; darkInk: string; label: string }> = {
  science: { bg: '#e3f2f6', ink: '#1b6b7f', darkBg: '#1e2d33', darkInk: '#8fd0de', label: 'Научпоп' },
  myths: { bg: '#f9e6df', ink: '#9a3b1f', darkBg: '#35231e', darkInk: '#f0a78e', label: 'Мифы' },
  ai: { bg: '#e6f2e4', ink: '#2b6a2e', darkBg: '#223022', darkInk: '#9bd19e', label: 'ИИ' },
  dev: { bg: '#fbf0dc', ink: '#8a5610', darkBg: '#352b1d', darkInk: '#edc17d', label: 'Разработка' },
  projects: { bg: '#eee9fa', ink: '#553c9a', darkBg: '#2b2538', darkInk: '#c6b5ef', label: 'Проекты' },
  neutral: { bg: '#f1eee7', ink: '#4d4942', darkBg: '#292622', darkInk: '#cdc6ba', label: 'Статья' },
};

const MONOGRAM_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="56" height="56" viewBox="0 0 64 64" aria-hidden="true">'
  + '<rect width="64" height="64" rx="14" fill="#f7f4ec"/>'
  + '<rect x="2" y="2" width="60" height="60" rx="12" fill="none" stroke="#d6cebc" stroke-width="1.6"/>'
  + '<path d="M16.5 14.5 H10.5 V49.5 H16.5" fill="none" stroke="#2b3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
  + '<path d="M47.5 14.5 H53.5 V49.5 H47.5" fill="none" stroke="#2b3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
  + '<path fill-rule="evenodd" d="M22 17.5 H41.2 V22.8 H27.8 V29.2 H33.6 C39.4 29.2 42.6 32.4 42.6 37.8 C42.6 43.2 39.2 46.5 33.2 46.5 H22 Z M27.8 34 V41.6 H32.6 C35.6 41.6 37.1 40.2 37.1 37.8 C37.1 35.4 35.6 34 32.6 34 Z" fill="#2b3542"/>'
  + '</svg>';

function chipTone(a: BookArticle): string {
  if (a.myth) return 'myths';
  return a.topSection in CHIP_PALETTE ? a.topSection : 'neutral';
}

async function buildBookHtmlString(
  corpus: BookCorpus,
  selected: BookArticle[],
  order: OrderId,
  withCovers: boolean,
  withSources: boolean,
  forPrint: boolean,
  onProgress: (msg: string) => void,
): Promise<string> {
  const totalMin = selected.reduce((acc, a) => acc + a.minutes, 0);
  const anchors = new Map(selected.map((a) => [a.id, safeAnchor('art', a.id)]));
  const groups = groupSelected(corpus, selected, order);

  const coverData = new Map<string, string>();
  if (withCovers && !forPrint) {
    const uniqCovers = [...new Set(selected.map((a) => a.cover).filter((c): c is string => Boolean(c)))];
    for (let i = 0; i < uniqCovers.length; i++) {
      onProgress(`Встраиваю обложки: ${i + 1} из ${uniqCovers.length}…`);
      const jpg = await fetchCoverAsJpeg(uniqCovers[i]);
      if (jpg) coverData.set(uniqCovers[i], `data:image/jpeg;base64,${bytesToBase64(jpg)}`);
    }
  }

  onProgress(forPrint ? 'Готовлю вёрстку для печати в PDF…' : 'Собираю офлайн-HTML…');
  const tocItems: string[] = [];
  const artBlocks: string[] = [];

  for (const g of groups) {
    const subLinks: string[] = [];
    for (const a of g.articles) {
      const anch = anchors.get(a.id)!;
      const pref = a.seriesPart !== null ? `${a.seriesPart}. ` : '';
      subLinks.push(`<li><a href="#${anch}">${escXml(pref + a.title)}</a></li>`);
      const meta = [
        ...(a.seriesPart !== null && a.seriesTotal !== null ? [`Часть ${a.seriesPart} из ${a.seriesTotal}`] : []),
        a.dateStr,
        `${a.minutes} ${pluralRu(a.minutes, 'минута', 'минуты', 'минут')}`,
      ].join(' - ');
      const tone = chipTone(a);
      const pillLabel = a.myth ? 'Мифы' : (a.topSection in CHIP_PALETTE ? CHIP_PALETTE[tone].label : a.sectionTitle);
      const pathTail = a.seriesTitle ?? (a.sectionTitle !== pillLabel ? a.sectionTitle : '');
      const covSrc = withCovers && a.cover
        ? (forPrint ? `${location.origin}${a.cover}` : (coverData.get(a.cover) ?? ''))
        : '';
      const covHtml = covSrc ? `<figure class="cover"><img src="${escXml(covSrc)}" alt="${escXml(a.title)}" /></figure>` : '';
      const noteHtml = a.interactiveNote
        ? `<p class="note-box">${escXml(a.interactiveNote)} (blinov.monster).</p>`
        : '';
      const proseMd = withSources ? a.md : stripInlineRefs(a.md, a.sources);
      const bodyHtml = mdToXhtml(proseMd, withSources ? a.sources : [], anch, anchors, 'html', 1);
      const srcHtml = withSources && a.sources.length
        ? `<div class="sources"><h2>Источники</h2><ol>${a.sources.map((s) =>
            `<li id="src-${anch}-${s.num}" value="${s.num}"><a href="${escXml(s.url)}">${escXml(s.tip)}</a></li>`,
          ).join('')}</ol></div>`
        : '';
      artBlocks.push(
        `<article id="${anch}"><div class="eyebrow"><span class="pill pill--${tone}">${escXml(pillLabel)}</span>`
        + `${pathTail ? `<span class="eyebrow-path">${escXml(pathTail)}</span>` : ''}</div>`
        + `<h1>${escXml(pref + a.title)}</h1><p class="meta">${escXml(meta)}</p>`
        + `${covHtml}${noteHtml}${bodyHtml}${srcHtml}</article>`,
      );
    }
    if (order === 'topic') {
      tocItems.push(`<li class="toc-grp"><strong>${escXml(g.title)} (${g.articles.length})</strong><ol>${subLinks.join('')}</ol></li>`);
    } else {
      tocItems.push(...subLinks);
    }
  }

  // Reuse built site stylesheets when printing to PDF so real Literata/Onest/JetBrains Mono load
  const fontLinks = forPrint
    ? [...document.querySelectorAll<HTMLLinkElement>('link[rel="stylesheet"]')]
        .map((lnk) => `<link rel="stylesheet" href="${escXml(lnk.href)}" />`)
        .join('\n')
    : '';

  const toolbar = forPrint
    ? '<div class="toolbar no-print"><span>Предпросмотр книги для PDF</span>'
      + '<div><button type="button" id="print-btn">Сохранить как PDF</button></div></div>'
    : '<div class="toolbar no-print"><span>' + escXml(BOOK_TITLE) + ' (офлайн)</span>'
      + '<div><button type="button" id="theme-btn">Сменить тему</button></div></div>';

  const script = forPrint
    ? '<script>document.getElementById("print-btn").onclick=()=>window.print();setTimeout(()=>{try{window.print()}catch{}},500);</script>'
    : '<script>document.getElementById("theme-btn").onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme==="dark"?"light":"dark";};</script>';

  const fontUi = forPrint ? "'Onest Variable', Onest, system-ui, sans-serif" : 'system-ui, -apple-system, sans-serif';
  const fontProse = forPrint ? "'Literata Variable', Literata, Georgia, serif" : 'Georgia, serif';
  const fontMono = forPrint ? "'JetBrains Mono Variable', 'JetBrains Mono', ui-monospace, monospace" : 'ui-monospace, monospace';

  return `<!doctype html><html lang="ru" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escXml(BOOK_TITLE)} — подборка</title>
${fontLinks}
<style>
:root { --bg:#fcfbfa; --ink:#242320; --heading:#141413; --muted:#6b6860; --line:#e7e3da; --accent:#2d6a4f; --paper:#f7f4ec; --border:#d6cebc; --bar:#c96a4a; }
html[data-theme="dark"] { --bg:#1a1917; --ink:#dcd7cd; --heading:#f3efe7; --muted:#9b958b; --line:#33302b; --accent:#e09f5a; --paper:#24221f; --border:#3b3730; }
* { box-sizing:border-box; }
body { margin:0; font:16px/1.62 ${fontProse}; background:var(--bg); color:var(--ink); }
.toolbar { position:sticky; top:0; z-index:10; display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 18px; background:var(--paper); border-bottom:1px solid var(--line); font:500 14px ${fontUi}; }
.toolbar button { margin:0; width:auto; padding:8px 16px; border-radius:999px; border:1px solid var(--accent); background:var(--accent); color:var(--bg); font:600 14px ${fontUi}; cursor:pointer; }
.wrap { max-width:46em; margin:0 auto; padding:24px 20px 64px; }
.title-page { position:relative; background:var(--paper); color:#2b3542; border:1px solid var(--border); border-radius:14px; padding:36px 28px 34px; overflow:hidden; margin-bottom:28px; text-align:center; }
html[data-theme="dark"] .title-page { color:var(--ink); }
.title-brand { display:flex; align-items:center; gap:14px; margin-bottom:22px; font:600 0.92rem ${fontMono}; color:var(--muted); text-align:left; }
.title-art { margin:8px 0 16px; text-align:center; }
.title-art svg { width:100%; max-width:520px; height:auto; display:inline-block; }
.title-page h1 { font:700 2.3rem/1.12 ${fontProse}; color:var(--heading); margin:0 0 12px; }
.title-page .title-sub { font:400 1rem/1.5 ${fontUi}; color:var(--muted); margin:0 auto 14px; max-width:34em; }
.title-pills { display:flex; flex-wrap:wrap; justify-content:center; gap:8px; margin:0 0 22px; }
.title-meta { border-top:1px solid var(--border); padding-top:12px; font:500 0.8rem ${fontMono}; color:var(--muted); margin:0; }
.title-bar { position:absolute; left:0; right:0; bottom:0; height:8px; background:var(--bar); }
.toc { margin:0 0 28px; padding-bottom:24px; border-bottom:1px solid var(--line); font:400 0.94rem/1.55 ${fontUi}; }
.toc h2 { font:700 1.35rem ${fontProse}; color:var(--heading); margin:0 0 12px; }
.toc ol { list-style:none; padding-left:0; margin:0; }
.toc ol ol { padding-left:18px; margin:4px 0 8px; }
.toc li { margin:3px 0; }
.toc a { color:var(--ink); text-decoration:none; }
.toc a:hover { color:var(--accent); text-decoration:underline; }
article { padding-top:28px; margin-top:28px; border-top:1px solid var(--line); break-before:page; scroll-margin-top:64px; }
article p, article li { text-align:justify; hyphens:auto; -webkit-hyphens:auto; }
article h1, article h2, article h3, article h4, article .meta, article .eyebrow, article .note-box { text-align:left; hyphens:none; }
article hr { border:0; border-top:1px solid var(--border); width:120px; margin:24px auto; }
article blockquote { margin:16px 0; padding:10px 16px; border-left:3px solid var(--bar); background:var(--paper); border-radius:0 6px 6px 0; }
.about-page { padding-top:32px; margin-top:36px; border-top:1px solid var(--line); break-before:page; font:400 0.95rem/1.6 ${fontUi}; color:var(--muted); }
.about-page h2 { font:700 1.45rem ${fontProse}; color:var(--heading); margin:0 0 14px; }
.about-page p { text-align:left; hyphens:none; margin:0 0 12px; }
.eyebrow { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin:0 0 10px; font:600 0.75rem ${fontUi}; }
.pill { display:inline-block; padding:2px 10px; border-radius:999px; font-weight:600; }
.pill--science { background:#e3f2f6; color:#1b6b7f; }
.pill--myths { background:#f9e6df; color:#9a3b1f; }
.pill--ai { background:#e6f2e4; color:#2b6a2e; }
.pill--dev { background:#fbf0dc; color:#8a5610; }
.pill--projects { background:#eee9fa; color:#553c9a; }
.pill--neutral { background:#f1eee7; color:#4d4942; }
html[data-theme="dark"] .pill--science { background:#1e2d33; color:#8fd0de; }
html[data-theme="dark"] .pill--myths { background:#35231e; color:#f0a78e; }
html[data-theme="dark"] .pill--ai { background:#223022; color:#9bd19e; }
html[data-theme="dark"] .pill--dev { background:#352b1d; color:#edc17d; }
html[data-theme="dark"] .pill--projects { background:#2b2538; color:#c6b5ef; }
html[data-theme="dark"] .pill--neutral { background:#292622; color:#cdc6ba; }
.eyebrow-path { color:var(--muted); font-weight:500; }
article h1 { font:700 1.65rem/1.22 ${fontProse}; color:var(--heading); margin:0 0 8px; }
.meta { font:400 0.85rem ${fontUi}; color:var(--muted); margin:0 0 16px; }
.cover { margin:0 0 18px; break-inside:avoid; }
.cover img { display:block; width:100%; max-height:360px; object-fit:contain; border-radius:10px; border:1px solid var(--line); background:var(--paper); }
.note-box { background:var(--paper); border-left:3px solid var(--bar); padding:10px 14px; font:400 0.9rem ${fontUi}; }
pre { background:#24292e; color:#e1e4e8; padding:12px 14px; border-radius:8px; overflow-x:auto; white-space:pre-wrap; font:0.84rem/1.45 ${fontMono}; text-align:left; hyphens:none; }
code { font:0.86em ${fontMono}; background:var(--paper); border:1px solid var(--line); padding:0 3px; border-radius:3px; hyphens:none; }
pre code { background:transparent; border:0; padding:0; }
table { width:100%; border-collapse:collapse; margin:16px 0; font:0.9rem ${fontUi}; text-align:left; hyphens:none; }
th, td { border:1px solid var(--line); padding:6px 8px; text-align:left; hyphens:none; }
.ref { font:0.72em ${fontMono}; vertical-align:super; text-decoration:none; color:var(--muted); background:var(--paper); border:1px solid var(--line); border-radius:3px; padding:0 3px; }
.sources { margin-top:24px; padding-top:12px; border-top:1px solid var(--line); font:0.84rem/1.45 ${fontUi}; color:var(--muted); }
.sources a { color:var(--accent); }
@page { size: 170mm 240mm; margin: 18mm 15mm 20mm; }
@media print {
  .no-print { display:none !important; }
  body { background:#fcfbfa !important; color:#242320 !important; font-size:9.4pt; }
  .wrap { max-width:none !important; padding:0 !important; margin:0 !important; }
  .title-page { border:none !important; border-radius:0 !important; background:#f7f4ec !important; min-height:202mm; display:flex; flex-direction:column; justify-content:space-between; text-align:center; }
  article, .about-page { border-top:none !important; margin-top:0 !important; padding-top:0 !important; }
}
</style></head><body>${toolbar}<div class="wrap">
<section class="title-page"><div><div class="title-brand">${MONOGRAM_SVG}<span>blinov.monster</span></div><div class="title-art">${COVER_ART_SVG}</div><h1>${escXml(BOOK_TITLE)}</h1><p class="title-sub">${escXml(BOOK_SUBTITLE)}</p><div class="title-pills"><span class="pill pill--science">Научпоп</span><span class="pill pill--ai">ИИ</span><span class="pill pill--dev">Разработка</span><span class="pill pill--myths">Мифы</span></div></div><p class="title-meta">${escXml(BOOK_AUTHOR)} - ${selected.length} ${pluralRu(selected.length, 'статья', 'статьи', 'статей')} - ${formatTotalTime(totalMin)} чтения - ${escXml(formatEditionDate(corpus))}</p><div class="title-bar"></div></section>
<nav class="toc"><h2>Оглавление</h2><ol>${tocItems.join('')}</ol></nav>
${artBlocks.join('\n')}
<section class="about-page"><h2>Об авторе и книге</h2>${BOOK_AUTHOR_BIO.map((p) => `<p>${escXml(applyRuTypography(p, false))}</p>`).join('')}<p class="meta">blinov.monster - Редакция: ${escXml(formatEditionDate(corpus))} - Лицензия MIT - ${escXml(BOOK_AUTHOR)}, ${corpus.editionDate.slice(0, 4)}</p></section>
</div>${script}</body></html>`;
}

function initBookPage(): void {
  const manifestEl = document.getElementById('book-page');
  if (!manifestEl) return;

  // Hydrate instant download file-size & page-count badges
  fetch('/book/book-manifest.json')
    .then((r) => (r.ok ? r.json() : null))
    .then((m: BookManifest | null) => {
      if (!m) return;
      const setTxt = (id: string, txt: string) => {
        const el = document.querySelector(`[data-book-meta="${id}"]`);
        if (el) el.textContent = txt;
      };
      setTxt('pdf', `${m.files.pdf.sizeLabel} - ${m.pdfPages} стр.`);
      setTxt('md', `${m.files.md.sizeLabel} - все статьи`);
      setTxt('epub', `${m.files.epub.sizeLabel} - EPUB 3`);
      setTxt('fb2', `${m.files.fb2.sizeLabel} - ZIP архив`);
    })
    .catch(() => {});

  const builder = document.getElementById('book-builder');
  if (!builder) return;

  const checkboxes = [...builder.querySelectorAll<HTMLInputElement>('input[data-chapter-key]')];
  const partToggles = [...builder.querySelectorAll<HTMLInputElement>('input[data-part-toggle]')];
  const mythToggle = builder.querySelector<HTMLInputElement>('input[name="only-myths"]');
  const optCovers = builder.querySelector<HTMLInputElement>('input[name="opt-covers"]');
  const optSources = builder.querySelector<HTMLInputElement>('input[name="opt-sources"]');
  const orderSelect = builder.querySelector<HTMLSelectElement>('select[name="opt-order"]');
  const summaryEl = builder.querySelector<HTMLElement>('[data-book-summary]');
  const statusEl = builder.querySelector<HTMLElement>('[data-book-status]');
  const buildBtn = builder.querySelector<HTMLButtonElement>('[data-book-build]');
  const formatInputs = [...builder.querySelectorAll<HTMLInputElement>('input[name="book-format"]')];

  const totalArticles = Number(builder.dataset.totalArticles ?? '0');
  let corpusCache: BookCorpus | null = null;
  let mythOnly = false;

  const setStatus = (msg: string) => {
    if (statusEl) statusEl.textContent = msg;
  };

  const syncPartCheckboxes = () => {
    for (const pt of partToggles) {
      const partKey = pt.dataset.partToggle!;
      const kids = checkboxes.filter((cb) => cb.dataset.partKey === partKey);
      const checkedCount = kids.filter((cb) => cb.checked).length;
      pt.checked = kids.length > 0 && checkedCount === kids.length;
      pt.indeterminate = checkedCount > 0 && checkedCount < kids.length;
    }
  };

  const updateSummary = () => {
    syncPartCheckboxes();
    let count = 0;
    let minutes = 0;
    if (mythOnly) {
      count = Number(builder.dataset.mythsCount ?? '0');
      minutes = Number(builder.dataset.mythsMinutes ?? '0');
    } else {
      for (const cb of checkboxes) {
        if (cb.checked) {
          count += Number(cb.dataset.count ?? '0');
          minutes += Number(cb.dataset.minutes ?? '0');
        }
      }
    }
    if (summaryEl) {
      summaryEl.textContent = count > 0
        ? `Выбрано: ${count} ${pluralRu(count, 'статья', 'статьи', 'статей')} - ${formatTotalTime(minutes)} чтения`
        : 'Ничего не выбрано: отметь хотя бы один раздел';
    }
    if (buildBtn) buildBtn.disabled = count === 0;
  };

  for (const pt of partToggles) {
    pt.addEventListener('change', () => {
      mythOnly = false;
      if (mythToggle) mythToggle.checked = false;
      const partKey = pt.dataset.partToggle!;
      for (const cb of checkboxes) {
        if (cb.dataset.partKey === partKey) cb.checked = pt.checked;
      }
      updateSummary();
    });
  }

  for (const cb of checkboxes) {
    cb.addEventListener('change', () => {
      mythOnly = false;
      if (mythToggle) mythToggle.checked = false;
      updateSummary();
    });
  }

  if (mythToggle) {
    mythToggle.addEventListener('change', () => {
      mythOnly = mythToggle.checked;
      if (mythOnly) {
        for (const cb of checkboxes) cb.checked = false;
      }
      updateSummary();
    });
  }

  for (const btn of builder.querySelectorAll<HTMLButtonElement>('[data-preset]')) {
    btn.addEventListener('click', () => {
      const preset = btn.dataset.preset;
      mythOnly = false;
      if (mythToggle) mythToggle.checked = false;
      if (preset === 'all') {
        checkboxes.forEach((cb) => { cb.checked = true; });
      } else if (preset === 'none') {
        checkboxes.forEach((cb) => { cb.checked = false; });
      } else if (preset === 'science') {
        checkboxes.forEach((cb) => { cb.checked = cb.dataset.partKey === 'science'; });
      } else if (preset === 'tech') {
        checkboxes.forEach((cb) => { cb.checked = cb.dataset.partKey === 'ai' || cb.dataset.partKey === 'dev'; });
      } else if (preset === 'series') {
        checkboxes.forEach((cb) => { cb.checked = cb.dataset.kind === 'series' || cb.dataset.kind === 'course'; });
      } else if (preset === 'myths') {
        checkboxes.forEach((cb) => { cb.checked = false; });
        mythOnly = true;
        if (mythToggle) mythToggle.checked = true;
      }
      updateSummary();
      setStatus('');
    });
  }

  updateSummary();

  const loadCorpus = async (): Promise<BookCorpus> => {
    if (corpusCache) return corpusCache;
    setStatus('Загружаю тексты статей…');
    const resp = await fetch('/book/book-corpus.json');
    if (!resp.ok) throw new Error(`Не удалось загрузить базу статей (${resp.status})`);
    corpusCache = (await resp.json()) as BookCorpus;
    return corpusCache;
  };

  buildBtn?.addEventListener('click', async () => {
    const format = (formatInputs.find((i) => i.checked)?.value ?? 'md') as FormatId;
    const withCovers = optCovers ? optCovers.checked : true;
    const withSources = optSources ? optSources.checked : false;
    const order = (orderSelect?.value ?? 'topic') as OrderId;

    const allChecked = !mythOnly && checkboxes.every((cb) => cb.checked);
    // Full blog PDF with defaults serves the pre-rendered WeasyPrint flagship edition immediately
    if (format === 'pdf' && allChecked && order === 'topic' && withCovers && !withSources) {
      setStatus('Открываю готовую книгу PDF…');
      const a = document.createElement('a');
      a.href = '/book/blinov-blog.pdf';
      a.download = 'blinov-blog.pdf';
      document.body.appendChild(a);
      a.click();
      a.remove();
      return;
    }

    buildBtn.disabled = true;
    try {
      const corpus = await loadCorpus();
      let selected: BookArticle[];
      if (mythOnly) {
        selected = corpus.articles.filter((a) => a.myth);
      } else {
        const pickedKeys = new Set(checkboxes.filter((cb) => cb.checked).map((cb) => cb.dataset.chapterKey!));
        const pickedIds = new Set<string>();
        for (const p of corpus.tree) {
          for (const ch of p.chapters) {
            if (pickedKeys.has(ch.key)) ch.articleIds.forEach((id) => pickedIds.add(id));
          }
        }
        selected = corpus.articles.filter((a) => pickedIds.has(a.id));
      }
      if (!selected.length) {
        setStatus('Ничего не выбрано.');
        return;
      }

      if (format === 'md') {
        setStatus('Собираю Markdown…');
        const blob = buildCustomMarkdown(corpus, selected, order, withCovers, withSources);
        triggerDownload(blob, selected.length === totalArticles ? 'blinov-blog.md' : 'blinov-blog-custom.md');
        setStatus(`Готово: Markdown на ${selected.length} ${pluralRu(selected.length, 'статью', 'статьи', 'статей')}.`);
      } else if (format === 'epub') {
        const blob = await buildCustomEpub(corpus, selected, order, withCovers, withSources, setStatus);
        triggerDownload(blob, 'blinov-blog-custom.epub');
        setStatus(`Готово: EPUB на ${selected.length} ${pluralRu(selected.length, 'статью', 'статьи', 'статей')}.`);
      } else if (format === 'fb2') {
        const blob = await buildCustomFb2Zip(corpus, selected, order, withCovers, withSources, setStatus);
        triggerDownload(blob, 'blinov-blog-custom.fb2.zip');
        setStatus(`Готово: FB2.zip на ${selected.length} ${pluralRu(selected.length, 'статью', 'статьи', 'статей')}.`);
      } else if (format === 'html') {
        const htmlStr = await buildBookHtmlString(corpus, selected, order, withCovers, withSources, false, setStatus);
        triggerDownload(new Blob([htmlStr], { type: 'text/html;charset=utf-8' }), 'blinov-blog-custom.html');
        setStatus(`Готово: офлайн-HTML на ${selected.length} ${pluralRu(selected.length, 'статью', 'статьи', 'статей')}.`);
      } else if (format === 'pdf') {
        const htmlStr = await buildBookHtmlString(corpus, selected, order, withCovers, withSources, true, setStatus);
        const blobUrl = URL.createObjectURL(new Blob([htmlStr], { type: 'text/html;charset=utf-8' }));
        const win = window.open(blobUrl, '_blank', 'noopener');
        if (!win) {
          // Popup blocked: print via hidden iframe
          const iframe = document.createElement('iframe');
          iframe.style.position = 'fixed';
          iframe.style.width = '0';
          iframe.style.height = '0';
          iframe.style.border = '0';
          iframe.src = blobUrl;
          document.body.appendChild(iframe);
          setStatus('Открыл печать подборки: выбери «Сохранить как PDF».');
        } else {
          setStatus('Открыл вёрстку в новой вкладке: нажми «Сохранить как PDF».');
        }
      }
    } catch (err) {
      setStatus(`Ошибка сборки: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      updateSummary();
    }
  });
}

initBookPage();
