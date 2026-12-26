import fs from 'node:fs';
import path from 'node:path';
import { BASE } from '../config';

const COVERS_DIR = path.resolve('public/covers');
const COVER_EXTS = ['svg', 'webp'] as const;

// Проверяем обложку по соглашению путей (public/covers/<slug>.svg или .webp), чтобы не трогать
// сами статьи и не сбивать хеши опубликованных ревизий в flow.json.
export function getCover(slug: string): string | null {
  const clean = slug.replace(/^\/+|\/+$/g, '');
  if (!clean) return null;
  for (const ext of COVER_EXTS) {
    const full = path.join(COVERS_DIR, `${clean}.${ext}`);
    if (fs.existsSync(full)) return `${BASE}covers/${clean}.${ext}`;
  }
  return null;
}

export function getArticleCover(id: string): string | null {
  return getCover(id);
}

export function getSeriesCover(folder: string): string | null {
  return getCover(folder);
}
