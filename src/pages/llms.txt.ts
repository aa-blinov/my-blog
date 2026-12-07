import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { SITE, sectionTitle } from '../config';
import { articleSummary } from '../utils/article-summary';
import { sortByDateDesc } from '../utils/date';
import { siteUrl, terminalArticles } from '../utils/terminal';

// Карта блога для агентов: markdown по соглашению llms.txt. Ссылки ведут на текстовые версии без вёрстки.
export const GET: APIRoute = async ({ url }) => {
  const [articles, notes] = await Promise.all([
    terminalArticles(),
    getCollection('notes', (entry) => !entry.data.draft),
  ]);
  const bySection = Map.groupBy(sortByDateDesc(articles), (entry) => entry.id.split('/')[0]);
  const sections = [...bySection].map(([slug, entries]) => [
    `## ${sectionTitle(slug)}`,
    ...entries.map((entry) => `- [${entry.data.title}](${siteUrl(`blog/${entry.id}.txt`, url)}): ${articleSummary(entry, 160)}`),
  ].join('\n'));

  const body = [
    `# ${SITE.title}`,
    `> ${SITE.description}`,
    `Язык: русский. Автор: ${SITE.author}. Научпоп в формате «вопрос и ответ»: ответ в первых абзацах, у каждого утверждения ссылка на источник. Каждая статья доступна текстом без вёрстки (адрес статьи плюс .txt), список источников есть и в разметке schema.org (citation).`,
    [
      '## Основное',
      `- [Об авторе](${siteUrl('about-me.txt', url)})`,
      notes.length ? `- [Заметки](${siteUrl('notes.txt', url)}): короткие мысли между статьями` : '',
      `- [Оглавление текстом](${siteUrl('txt', url)}): все статьи от новых к старым`,
      `- [Карта сайта](${siteUrl('sitemap-index.xml', url)})`,
      `- [RSS статей](${siteUrl('rss.xml', url)})`,
    ].filter(Boolean).join('\n'),
    ...sections,
  ].join('\n\n');

  return new Response(`${body}\n`, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
