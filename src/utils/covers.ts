import fs from 'node:fs';
import path from 'node:path';
import { BASE } from '../config';

const COVERS_DIR = path.resolve('public/covers');

// Проверяем обложку по соглашению путей (public/covers/<slug>.webp), чтобы не трогать
// сами статьи и не сбивать хеши опубликованных ревизий в flow.json.
export function getCover(slug: string): string | null {
  const clean = slug.replace(/^\/+|\/+$/g, '');
  if (!clean) return null;
  const full = path.join(COVERS_DIR, `${clean}.webp`);
  return fs.existsSync(full) ? `${BASE}covers/${clean}.webp` : null;
}

export function getArticleCover(id: string): string | null {
  return getCover(id);
}

export function getSeriesCover(folder: string): string | null {
  return getCover(folder);
}
