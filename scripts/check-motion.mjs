// Тайминги движения живут только в токенах global.css, иначе система расползается с первой же новой схемы.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const files = ['src/styles', 'src/components', 'src/pages', 'src/layouts'].flatMap((dir) =>
  readdirSync(dir, { recursive: true }).filter((f) => /\.(css|astro)$/.test(f)).map((f) => join(dir, f)));

const bad = files.flatMap((file) =>
  readFileSync(file, 'utf8').replace(/\/\*.*?\*\//g, '').split('\n').flatMap((line, i) =>
    // заставка случайной статьи и подсветка заметки это отдельные сцены со своим таймингом
    /(^|\s)(transition|animation)(-duration|-timing-function)?\s*:/.test(line)
      && /(\d*\.?\d+m?s\b|cubic-bezier)/.test(line.replace(/var\([^)]*\)/g, ''))
      && !/animation: (rl-|note-arrive)|0\.01ms/.test(line)
      ? [`${file}:${i + 1}: ${line.trim()}`] : []));

if (bad.length) {
  console.error(`Тайминг мимо токенов --app-duration-* / --app-ease-*:\n${bad.join('\n')}`);
  process.exit(1);
}
console.log(`motion: ok (${files.length} файлов)`);
