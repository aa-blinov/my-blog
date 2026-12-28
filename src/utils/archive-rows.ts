import { BASE, sectionPagePath, sectionTitle } from '../config';
import { getArticleCover, getSeriesCover } from './covers';
import { formatDate, humanDayMonth } from './date';
import type { BlogEntry } from './series';

export const ARCHIVE_INITIAL_ROWS = 25;

export type ArchiveRow =
  | { kind: 'post'; entry: BlogEntry }
  | { kind: 'course'; folder: string; parts: BlogEntry[] };

/** Groups posts identically to ChronologyList when groupSeries=false (only courses collapse). */
export function buildArchiveRows(
  posts: BlogEntry[],
  seriesTitles: Record<string, string>,
  courseFolders: ReadonlySet<string>,
): ArchiveRow[] {
  const folderOf = (entry: BlogEntry) => entry.id.slice(0, entry.id.lastIndexOf('/'));
  const seriesFolderOf = (entry: BlogEntry) =>
    entry.data.part !== undefined && seriesTitles[folderOf(entry)] ? folderOf(entry) : null;

  const rows: ArchiveRow[] = [];
  const openBatch = new Map<string, number>();
  for (const entry of posts) {
    const candidate = seriesFolderOf(entry);
    const course = candidate !== null && courseFolders.has(candidate);
    const folder = course ? candidate : null;
    const at = folder ? openBatch.get(folder) : undefined;
    if (folder && at !== undefined) {
      const row = rows[at];
      if (row.kind === 'course') {
        row.parts.push(entry);
        continue;
      }
    }
    if (folder) openBatch.set(folder, rows.length);
    rows.push(folder ? { kind: 'course', folder, parts: [entry] } : { kind: 'post', entry });
  }
  return rows;
}

export function archiveCategoryLabel(entry: BlogEntry, seriesTitles: Record<string, string>): string {
  const folders = entry.id.split('/').slice(0, -1);
  return folders
    .flatMap((_, index) => {
      const path = folders.slice(0, index + 1).join('/');
      const mapped = sectionPagePath(path);
      const section = sectionTitle(mapped.split('/').at(-1) ?? mapped);
      const series = seriesTitles[path];
      return mapped !== path && series ? [section, series] : [series ?? section];
    })
    .join(' / ');
}

/** Encode cover path compactly: 0=none, 1=.svg, 2=.webp, or full path fallback. */
export function encodeCover(id: string, cover: string | null): 0 | 1 | 2 | string {
  if (!cover) return 0;
  if (cover === `${BASE}covers/${id}.svg`) return 1;
  if (cover === `${BASE}covers/${id}.webp`) return 2;
  return cover;
}

export interface CompactArchiveMonth {
  id: string;
  // [id, title, dateIso, dateLabel, catIdx (-1 if none), cover (0|1|2|str), isCourse (0|1)]
  rows: Array<[string, string, string, string, number, 0 | 1 | 2 | string, 0 | 1]>;
}

export function serializeArchiveRow(
  row: ArchiveRow,
  seriesTitles: Record<string, string>,
  catIndex: (label: string) => number,
): CompactArchiveMonth['rows'][number] {
  if (row.kind === 'course') {
    const newest = row.parts[0];
    const cat = sectionTitle(row.folder.split('/')[0]);
    return [
      row.folder,
      `Курс «${seriesTitles[row.folder]}»`,
      formatDate(newest.data.date),
      humanDayMonth(newest.data.date),
      catIndex(cat),
      encodeCover(row.folder, getSeriesCover(row.folder)),
      1,
    ];
  }
  const entry = row.entry;
  const cat = archiveCategoryLabel(entry, seriesTitles);
  return [
    entry.id,
    entry.data.title,
    formatDate(entry.data.date),
    humanDayMonth(entry.data.date),
    cat ? catIndex(cat) : -1,
    encodeCover(entry.id, getArticleCover(entry.id)),
    0,
  ];
}
