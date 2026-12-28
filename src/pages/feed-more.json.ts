import { getCollection } from 'astro:content';
import { sortByDateDesc } from '../utils/date';
import { buildFeedRows, serializeFeedRow } from '../utils/feed-rows';
import { getAllSeries, isAbout, seriesOf } from '../utils/series';

const FEED_PAGE = 10;

export async function GET() {
  const articles = await getCollection('blog', (entry) => !isAbout(entry.id) && !entry.data.draft);
  const posts = sortByDateDesc(articles);
  const series = await getAllSeries({ includeDrafts: false });
  const seriesTitles = Object.fromEntries(series.map(({ folder, title }) => [folder, title]));
  const courseFolders = new Set(series.filter((item) => item.kind === 'course').map((item) => item.folder));

  const newest = posts[0];
  const newestSeriesFolder = newest ? seriesOf(newest) : null;
  const heroSeries = newestSeriesFolder
    ? (series.find((s) => s.folder === newestSeriesFolder && s.parts.length >= 2 && s.kind !== 'course') ?? null)
    : null;

  const allRows = buildFeedRows(posts, seriesTitles, courseFolders, {
    groupSeries: true,
    heroFolder: heroSeries?.folder,
  });
  const rest = allRows.slice(FEED_PAGE).map((row) => serializeFeedRow(row, seriesTitles));
  return Response.json(rest);
}
