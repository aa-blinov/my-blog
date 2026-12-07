// Иконки PWA из логотипа favicon.svg: PNG кладутся в public/icons и коммитятся, на сборке их не рисуем.
// Запуск: node scripts/make-icons.mjs
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { Resvg } from '@resvg/resvg-js';

const require = createRequire(import.meta.url);
const fontDir = path.dirname(require.resolve('@expo-google-fonts/jetbrains-mono/package.json'));
const fontFiles = [path.join(fontDir, '800ExtraBold', 'JetBrainsMono_800ExtraBold.ttf')];

// Рамка из favicon.svg; maskable обрезается маской до круга, поэтому знак сжат в безопасную зону 80%
function svg(size, scale) {
  const k = (size / 32) * scale;
  const off = (size - 32 * k) / 2;
  const rows = ['╔═══╗', '║/V\\║', '║MST║', '╚═══╝'];
  const text = rows
    .map((r, i) => `<text x="${off + 6 * k}" y="${off + (9 + 6 * i) * k}" font-family="JetBrains Mono" font-weight="800" font-size="${7 * k}" fill="#95D600" textLength="${20 * k}">${r.replace('\\', '&#92;')}</text>`)
    .join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}"><rect width="${size}" height="${size}" fill="#0a0a0a"/>${text}</svg>`;
}

const out = [
  ['icon-192.png', 192, 1],
  ['icon-512.png', 512, 1],
  ['icon-maskable-512.png', 512, 0.8],
  ['apple-touch-icon.png', 180, 1],
];
for (const [name, size, scale] of out) {
  const png = new Resvg(svg(size, scale), { font: { fontFiles, loadSystemFonts: false, defaultFontFamily: 'JetBrains Mono' } }).render().asPng();
  writeFileSync(path.join('public/icons', name), png);
}
