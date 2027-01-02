import { getCollection } from 'astro:content';
import { BASE, sectionTitle, topicTone } from '../config';
import { getArticleSections } from '../utils/breadcrumb';
import { getArticleCover } from '../utils/covers';
import { formatDate, sortByDateDesc } from '../utils/date';
import { getSeriesTitles, isAbout } from '../utils/series';
import { buildSearchShards } from '../utils/search-shards';

export async function GET() {
  const articles = sortByDateDesc(await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id)));
  const seriesTitles = await getSeriesTitles();
  const { shardKeys, crossPacked } = await buildSearchShards();

  // Компактный дедуплицированный каталог без summary вынесен из HTML поиска в отдельный JSON,
  // чтобы /search/ не тянул ~180 КБ данных в разметке при каждой загрузке страницы.
  const metaList: Array<[string, string, string, string]> = [];
  const metaMap = new Map<string, number>();
  const metaIdx = (section: string, trail: string, chipText: string, chipTone: string) => {
    const key = `${section}\0${trail}\0${chipText}\0${chipTone}`;
    const existing = metaMap.get(key);
    if (existing !== undefined) return existing;
    const idx = metaList.length;
    metaList.push([section, trail, chipText, chipTone]);
    metaMap.set(key, idx);
    return idx;
  };

  type CompactCatalogRow =
    | [string, string, number, string, 0 | 1 | 2 | string]
    | [string, string, number, string, 0 | 1 | 2 | string, string];

  const rows: CompactCatalogRow[] = articles.map((entry) => {
    const sections = getArticleSections(entry.id, seriesTitles);
    const section = sections.map(({ title }) => title).join(' → ');
    const topSlug = entry.id.split('/')[0];
    const chipText = entry.data.myth ? 'Мифы' : (sections[0]?.title ?? sectionTitle(topSlug));
    const chipTone = entry.data.myth ? 'myths' : topicTone(topSlug);
    const trail = entry.data.myth ? section : sections.slice(1).map(({ title }) => title).join(' → ');
    const coverPath = getArticleCover(entry.id);
    const cover: 0 | 1 | 2 | string = !coverPath
      ? 0
      : coverPath === `${BASE}covers/${entry.id}.svg`
        ? 1
        : coverPath === `${BASE}covers/${entry.id}.webp`
          ? 2
          : coverPath;
    const m = metaIdx(section, trail, chipText, chipTone);
    const alias = entry.data.section ?? '';
    const baseRow: [string, string, number, string, 0 | 1 | 2 | string] = [
      entry.id,
      entry.data.title,
      m,
      formatDate(entry.data.date),
      cover,
    ];
    return alias ? [...baseRow, alias] : baseRow;
  });

  return Response.json({ m: metaList, i: rows, s: shardKeys, x: crossPacked });
}
