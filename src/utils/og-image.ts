import { createRequire } from 'node:module';
import path from 'node:path';
import { Resvg } from '@resvg/resvg-js';

/*
 * Картинка для превью ссылки в мессенджерах: 1200×630, как просят Telegram, Slack и VK.
 * Рисуем SVG руками и переводим в PNG при сборке. Шрифт моноширинный, поэтому ширина строки
 * считается по числу знаков, и для переноса заголовка не нужен движок вёрстки.
 */

const require = createRequire(import.meta.url);
const fontDir = path.dirname(require.resolve('@expo-google-fonts/jetbrains-mono/package.json'));
const fontFiles = [
  path.join(fontDir, '400Regular', 'JetBrainsMono_400Regular.ttf'),
  path.join(fontDir, '700Bold', 'JetBrainsMono_700Bold.ttf'),
];

const W = 1200;
const H = 630;
const PAD = 80;
const ADVANCE = 0.6; // ширина знака JetBrains Mono в долях кегля

// Тёплая журнальная палитра из docs/visual-identity.md и DESIGN.md: бумага, чернила, приглушённый текст и терракотовый акцент
const BG = '#f7f4ec';
const INK = '#2b3542';
const MUTED = '#6b6860';
const ACCENT = '#c96a4a';
const BORDER = '#d6cebc';

const MARK = `
  <rect width="64" height="64" rx="14" fill="${BG}"/>
  <rect x="2" y="2" width="60" height="60" rx="12" fill="none" stroke="${BORDER}" stroke-width="1.6"/>
  <path d="M16.5 14.5 H10.5 V49.5 H16.5" fill="none" stroke="${INK}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M47.5 14.5 H53.5 V49.5 H47.5" fill="none" stroke="${INK}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
  <path fill-rule="evenodd" d="M22 17.5 H41.2 V22.8 H27.8 V29.2 H33.6 C39.4 29.2 42.6 32.4 42.6 37.8 C42.6 43.2 39.2 46.5 33.2 46.5 H22 Z M27.8 34 V41.6 H32.6 C35.6 41.6 37.1 40.2 37.1 37.8 C37.1 35.4 35.6 34 32.6 34 Z" fill="${INK}"/>
`;

const escape = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function wrap(text: string, maxChars: number, maxLines: number): string[] {
  const lines: string[] = [];
  let line = '';
  for (const word of text.split(/\s+/)) {
    const next = line ? `${line} ${word}` : word;
    if (next.length <= maxChars) { line = next; continue; }
    if (line) lines.push(line);
    line = word.length > maxChars ? word.slice(0, maxChars - 1) + '…' : word;
  }
  if (line) lines.push(line);
  if (lines.length <= maxLines) return lines;
  const kept = lines.slice(0, maxLines);
  kept[maxLines - 1] = kept[maxLines - 1].replace(/\s*\S*$/, '') + '…';
  return kept;
}

/** Самый крупный кегль, при котором заголовок помещается в четыре строки. */
function fitTitle(title: string): { size: number; lines: string[] } {
  for (const size of [68, 60, 52, 46]) {
    const maxChars = Math.floor((W - PAD * 2) / (size * ADVANCE));
    const lines = wrap(title, maxChars, 4);
    if (!lines.at(-1)!.endsWith('…') || size === 46) return { size, lines };
  }
  return { size: 46, lines: wrap(title, Math.floor((W - PAD * 2) / (46 * ADVANCE)), 4) };
}

export function renderOgImage({ title, section }: { title: string; section?: string }): Buffer {
  const { size, lines } = fitTitle(title);
  const lineHeight = Math.round(size * 1.22);
  // Заголовок растёт вниз от строки разделов: если центровать его, три строки налезали на разделы
  const titleTop = 200;
  const sectionLine = section ? wrap(section, Math.floor((W - PAD * 2) / (26 * ADVANCE)), 1)[0] : '';

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
  <rect width="${W}" height="${H}" fill="${BG}"/>
  <g transform="translate(${PAD}, 66) scale(0.75)">${MARK}</g>
  <text x="${PAD + 64}" y="${PAD + 20}" font-family="JetBrains Mono" font-weight="700" font-size="30" fill="${INK}">blinov.monster</text>
  ${sectionLine ? `<text x="${PAD}" y="${PAD + 86}" font-family="JetBrains Mono" font-size="26" fill="${MUTED}">${escape(sectionLine)}</text>` : ''}
  ${lines.map((l, i) => `<text x="${PAD}" y="${titleTop + i * lineHeight + size}" font-family="JetBrains Mono" font-weight="700" font-size="${size}" fill="${INK}">${escape(l)}</text>`).join('\n  ')}
  <text x="${PAD}" y="${H - PAD + 6}" font-family="JetBrains Mono" font-size="26" fill="${MUTED}">Александр Блинов</text>
  <rect x="0" y="${H - 10}" width="${W}" height="10" fill="${ACCENT}"/>
</svg>`;

  return new Resvg(svg, {
    font: { fontFiles, loadSystemFonts: false, defaultFontFamily: 'JetBrains Mono' },
    fitTo: { mode: 'width', value: W },
  }).render().asPng();
}
