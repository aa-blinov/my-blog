// Иконки PWA и фавиконы из векторного знака [Б] (favicon.svg): файлы кладутся в public/ и коммитятся, на сборке их не рисуем.
// Запуск: node scripts/make-icons.mjs
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { Resvg } from '@resvg/resvg-js';

const MARK = [
  '<path d="M16.5 14.5 H10.5 V49.5 H16.5" fill="none" stroke="#2B3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>',
  '<path d="M47.5 14.5 H53.5 V49.5 H47.5" fill="none" stroke="#2B3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>',
  '<path fill-rule="evenodd" d="M22 17.5 H41.2 V22.8 H27.8 V29.2 H33.6 C39.4 29.2 42.6 32.4 42.6 37.8 C42.6 43.2 39.2 46.5 33.2 46.5 H22 Z M27.8 34 V41.6 H32.6 C35.6 41.6 37.1 40.2 37.1 37.8 C37.1 35.4 35.6 34 32.6 34 Z" fill="#2B3542"/>',
].join('');

// Для maskable и apple-touch-icon фон заливает весь квадрат без прозрачных углов, чтобы маска ОС не давала чёрной или белой каймы.
function svg(size, { fullBleed = false, scale = 1 } = {}) {
  const k = (size / 64) * scale;
  const off = (size - 64 * k) / 2;
  const bg = fullBleed
    ? `<rect width="${size}" height="${size}" fill="#F7F4EC"/>`
    : `<rect width="64" height="64" rx="14" fill="#F7F4EC"/><rect x="2" y="2" width="60" height="60" rx="12" fill="none" stroke="#D6CEBC" stroke-width="1.6"/>`;
  if (fullBleed) {
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">${bg}<g transform="translate(${off} ${off}) scale(${k})">${MARK}</g></svg>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 64 64">${bg}${MARK}</svg>`;
}

function renderPng(size, opts) {
  return Buffer.from(new Resvg(svg(size, opts), { fitTo: { mode: 'width', value: size } }).render().asPng());
}

// Формат ICO с вложенными PNG (поддерживается всеми современными браузерами и старыми закладками).
function buildIco(entries) {
  const header = Buffer.alloc(6);
  header.writeUInt16LE(0, 0);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(entries.length, 4);

  const dir = Buffer.alloc(16 * entries.length);
  let offset = header.length + dir.length;
  entries.forEach(({ size, data }, i) => {
    const base = i * 16;
    dir.writeUInt8(size >= 256 ? 0 : size, base);
    dir.writeUInt8(size >= 256 ? 0 : size, base + 1);
    dir.writeUInt8(0, base + 2);
    dir.writeUInt8(0, base + 3);
    dir.writeUInt16LE(1, base + 4);
    dir.writeUInt16LE(32, base + 6);
    dir.writeUInt32LE(data.length, base + 8);
    dir.writeUInt32LE(offset, base + 12);
    offset += data.length;
  });

  return Buffer.concat([header, dir, ...entries.map((e) => e.data)]);
}

const out = [
  ['favicon-32.png', 32, { fullBleed: false, scale: 1 }],
  ['icon-192.png', 192, { fullBleed: false, scale: 1 }],
  ['icon-512.png', 512, { fullBleed: false, scale: 1 }],
  ['icon-maskable-512.png', 512, { fullBleed: true, scale: 0.76 }],
  ['apple-touch-icon.png', 180, { fullBleed: true, scale: 0.9 }],
];

for (const [name, size, opts] of out) {
  writeFileSync(path.join('public/icons', name), renderPng(size, opts));
}

const ico = buildIco([
  { size: 16, data: renderPng(16, { fullBleed: false, scale: 1 }) },
  { size: 32, data: renderPng(32, { fullBleed: false, scale: 1 }) },
]);
writeFileSync(path.join('public', 'favicon.ico'), ico);
