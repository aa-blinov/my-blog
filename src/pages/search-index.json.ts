import { getCollection } from 'astro:content';
import { isAbout } from '../utils/series';
import { articleText } from '../utils/article-text';
import { isStopWord, normalizeWord, wordsIn } from '../utils/search-matching';
import { sortByDateDesc } from '../utils/date';

/**
 * Компактный инвертированный индекс v2 для /search/:
 * точное слово (без коллизий основ вроде «снова»/«снов») →
 * плоский список [дельтаИндексаСтатьи, числоВхождений, ...].
 */
export async function GET() {
  const articles = sortByDateDesc(await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id)));
  const docs = articles.map((entry) => entry.id);
  const postings = new Map<string, number[]>();
  const lastDoc = new Map<string, number>();

  for (let docIdx = 0; docIdx < articles.length; docIdx++) {
    const entry = articles[docIdx];
    const body = articleText(entry.rendered?.html ?? '');
    const counts = new Map<string, number>();
    for (const { value } of wordsIn(normalizeWord(body))) {
      if (value.length <= 2 || isStopWord(value)) continue;
      counts.set(value, (counts.get(value) ?? 0) + 1);
    }
    for (const [word, count] of counts.entries()) {
      let arr = postings.get(word);
      if (!arr) {
        arr = [];
        postings.set(word, arr);
        lastDoc.set(word, 0);
      }
      const prev = lastDoc.get(word)!;
      arr.push(docIdx - prev, count);
      lastDoc.set(word, docIdx);
    }
  }

  const words: Record<string, number[]> = {};
  for (const key of [...postings.keys()].sort()) {
    words[key] = postings.get(key)!;
  }

  return Response.json({ v: 2, docs, words });
}
