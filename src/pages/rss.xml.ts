import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { getCollection } from 'astro:content';
import { SITE } from '../config';
import { articleSummary } from '../utils/article-summary';
import { sortByDateDesc } from '../utils/date';
import { isAbout, liveFolders, seriesOf } from '../utils/series';

// Ограничиваем фид последними 30 записями: полный HTML всех 600+ статей раздувал rss.xml до 14,5 МБ,
// и часть RSS-читалок и агрегаторов отбрасывает такие файлы по лимиту размера или таймауту.
const RSS_LIMIT = 30;

export async function GET(context: APIContext) {
  const published = (await getCollection('blog')).filter((p) => !p.data.draft);
  // Интро раздела без статей — анонс того, чего нет; читатель фида не должен такое получать.
  // Живые разделы и интро серий остаются: они объясняют, что внутри.
  const live = liveFolders(published);
  const folderOf = (id: string) => id.slice(0, id.lastIndexOf('/'));
  const courses = new Set(published.filter((p) => isAbout(p.id) && p.data.seriesKind === 'course').map((p) => folderOf(p.id)));
  const posts = sortByDateDesc(published.filter((p) => {
    if (isAbout(p.id)) return live.has(folderOf(p.id));
    const folder = seriesOf(p);
    return !folder || !courses.has(folder);
  }));
  const recent = posts.slice(0, RSS_LIMIT);
  const lastBuildDate = (recent[0]?.data.date ?? new Date()).toUTCString();

  return rss({
    title: SITE.title,
    description: 'Статьи',
    site: context.site ?? SITE.url,
    xmlns: { atom: 'http://www.w3.org/2005/Atom' },
    items: recent.map((p) => ({
      title: p.data.title,
      pubDate: p.data.date,
      description: p.data.summary?.trim() || articleSummary(p, 240),
      link: `/blog/${isAbout(p.id) && p.data.seriesKind === 'course' ? folderOf(p.id) : p.id}/`,
      // Полный текст читают в RSS-читалке: относительные ссылки там не открываются
      content: p.rendered?.html?.replace(/(src|href)="\//g, `$1="${SITE.url}/`),
    })),
    customData: `<language>ru</language><lastBuildDate>${lastBuildDate}</lastBuildDate><atom:link href="${SITE.url}/rss.xml" rel="self" type="application/rss+xml" />`,
  });
}
