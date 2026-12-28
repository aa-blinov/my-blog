import { BASE, sectionTitle, topicTone } from '../config';
import { articleSummary } from './article-summary';
import { getArticleCover, getSeriesCover } from './covers';
import { formatDate, humanDayMonth, plural, readingMinutes } from './date';
import type { BlogEntry } from './series';

export type FeedRow =
  | { kind: 'post'; entry: BlogEntry }
  | { kind: 'series' | 'course'; folder: string; parts: BlogEntry[] };

export interface SerializedFeedRow {
  kind: 'post' | 'series' | 'course';
  count: number;
  href: string;
  title: string;
  chipLabel: string;
  chipTone: string;
  reading?: string;
  seriesLabel?: string;
  summary?: string;
  dateIso: string;
  dateLabel: string;
  cover: string | null;
  parts?: Array<{ num: string; title: string; href: string }>;
}

const SERIES_WINDOW = 7 * 24 * 3600 * 1000;

export function buildFeedRows(
  posts: BlogEntry[],
  seriesTitles: Record<string, string>,
  courseFolders: ReadonlySet<string>,
  options: { groupSeries?: boolean; heroFolder?: string } = {},
): FeedRow[] {
  const { groupSeries = false, heroFolder } = options;
  const folderOf = (entry: BlogEntry) => entry.id.slice(0, entry.id.lastIndexOf('/'));
  const seriesFolderOf = (entry: BlogEntry) =>
    entry.data.part !== undefined && seriesTitles[folderOf(entry)] ? folderOf(entry) : null;

  const rows: FeedRow[] = [];
  const openBatch = new Map<string, number>();
  for (const entry of posts) {
    const candidate = seriesFolderOf(entry);
    const course = candidate !== null && courseFolders.has(candidate);
    const folder = groupSeries || course ? candidate : null;
    const at = folder ? openBatch.get(folder) : undefined;
    if (folder && at !== undefined) {
      const row = rows[at];
      const newest = row.kind === 'post' ? row.entry : row.parts[0];
      if (row.kind === 'course' || newest.data.date.getTime() - entry.data.date.getTime() <= SERIES_WINDOW) {
        if (row.kind !== 'post') row.parts.push(entry);
        else rows[at] = { kind: 'series', folder, parts: [row.entry, entry] };
        continue;
      }
    }
    if (folder) openBatch.set(folder, rows.length);
    rows.push(folder && course ? { kind: 'course', folder, parts: [entry] } : { kind: 'post', entry });
  }

  return heroFolder === undefined
    ? rows
    : rows.filter((row) => !(row.kind === 'series' && row.folder === heroFolder));
}

export function serializeFeedRow(row: FeedRow, seriesTitles: Record<string, string>): SerializedFeedRow {
  if (row.kind === 'post') {
    const entry = row.entry;
    const minutes = readingMinutes(entry.body ?? '');
    const series = seriesTitles[entry.id.slice(0, entry.id.lastIndexOf('/'))];
    const summary = articleSummary(entry, 150);
    return {
      kind: 'post',
      count: 1,
      href: `${BASE}blog/${entry.id}/`,
      title: entry.data.title,
      chipLabel: entry.data.myth ? 'Мифы' : sectionTitle(entry.id.split('/')[0]),
      chipTone: entry.data.myth ? 'myths' : topicTone(entry.id.split('/')[0]),
      reading: `${minutes} ${plural(minutes, 'минута', 'минуты', 'минут')}`,
      seriesLabel: series && entry.data.part !== undefined ? `Серия «${series}», часть ${entry.data.part}` : undefined,
      summary: summary || undefined,
      dateIso: formatDate(entry.data.date),
      dateLabel: humanDayMonth(entry.data.date),
      cover: getArticleCover(entry.id),
    };
  }

  const topSlug = row.parts[0].id.split('/')[0];
  const cover = getSeriesCover(row.folder);
  const newest = row.parts[0];
  if (row.kind === 'course') {
    return {
      kind: 'course',
      count: row.parts.length,
      href: `${BASE}blog/${row.folder}/`,
      title: seriesTitles[row.folder],
      chipLabel: `Курс (${row.parts.length})`,
      chipTone: topicTone(topSlug),
      dateIso: formatDate(newest.data.date),
      dateLabel: humanDayMonth(newest.data.date),
      cover,
    };
  }

  const sortedParts = [...row.parts].sort((a, b) => (a.data.part ?? 0) - (b.data.part ?? 0));
  return {
    kind: 'series',
    count: row.parts.length,
    href: `${BASE}blog/${row.folder}/`,
    title: seriesTitles[row.folder],
    chipLabel: `Серия (${row.parts.length} ${plural(row.parts.length, 'часть', 'части', 'частей')})`,
    chipTone: topicTone(topSlug),
    dateIso: formatDate(newest.data.date),
    dateLabel: humanDayMonth(newest.data.date),
    cover,
    parts: sortedParts.map((part) => ({
      num: String(part.data.part ?? '').padStart(2, '0'),
      title: part.data.title,
      href: `${BASE}blog/${part.id}/`,
    })),
  };
}
