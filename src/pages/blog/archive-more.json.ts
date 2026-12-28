import { getCollection } from 'astro:content';
import { formatDate, sortByDateDesc } from '../../utils/date';
import { getSeries, isAbout } from '../../utils/series';
import {
  ARCHIVE_INITIAL_ROWS,
  buildArchiveRows,
  serializeArchiveRow,
  type CompactArchiveMonth,
} from '../../utils/archive-rows';

export async function GET() {
  const entries = sortByDateDesc(await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id)));
  const seriesFolders = [...new Set(
    entries.filter((entry) => entry.data.part !== undefined).map((entry) => entry.id.slice(0, entry.id.lastIndexOf('/'))),
  )];
  const series = (await Promise.all(seriesFolders.map((folder) => getSeries(folder)))).filter((item) => item !== null);
  const seriesTitles = Object.fromEntries(series.map((item) => [item.folder, item.title]));
  const courseFolders = new Set(series.filter((item) => item.kind === 'course').map((item) => item.folder));

  const cats: string[] = [];
  const catMap = new Map<string, number>();
  const catIndex = (label: string) => {
    const existing = catMap.get(label);
    if (existing !== undefined) return existing;
    const idx = cats.length;
    cats.push(label);
    catMap.set(label, idx);
    return idx;
  };

  const byYear = Map.groupBy(entries, (entry) => entry.data.date.getUTCFullYear());
  const months: CompactArchiveMonth[] = [];
  let seen = 0;

  for (const [, posts] of byYear) {
    const byMonth = Map.groupBy(posts, (entry) => formatDate(entry.data.date).slice(0, 7));
    for (const [key, monthPosts] of byMonth) {
      const rows = buildArchiveRows(monthPosts, seriesTitles, courseFolders);
      const skip = Math.max(0, ARCHIVE_INITIAL_ROWS - seen);
      seen += rows.length;
      if (skip >= rows.length) continue;
      const deferred = rows.slice(skip).map((row) => serializeArchiveRow(row, seriesTitles, catIndex));
      months.push({ id: `month-${key}`, rows: deferred });
    }
  }

  return Response.json({ v: 1, cats, months });
}
