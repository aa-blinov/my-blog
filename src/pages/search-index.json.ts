import { getCollection } from 'astro:content';
import { isAbout } from '../utils/series';
import { articleText } from '../utils/article-text';
import { getAzMorph, lemmatizeWithAz } from '../utils/az-morph';
import { encodePostings, isStopWord, normalizeWord, wordsIn } from '../utils/search-matching';
import { sortByDateDesc } from '../utils/date';

/**
 * Компактный лемматизированный инвертированный индекс v3 для /search/:
 * словоформы сворачиваются в начальные формы OpenCorpora (без PrefixUnknown),
 * ключи кодируются front-coding'ом, постинг-листы — 1/2-байтовыми дельтами.
 */
export async function GET() {
  const Morph = await getAzMorph();
  const articles = sortByDateDesc(await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id)));
  const docs = articles.map((entry) => entry.id);
  const lemmaCache = new Map<string, string[]>();
  const postings = new Map<string, Map<number, number>>();

  const getLemmas = (word: string): string[] => {
    if (!/[а-я]/.test(word)) return [word];
    const cached = lemmaCache.get(word);
    if (cached) return cached;
    const found = lemmatizeWithAz(Morph, word);
    const out = found.length ? found : [word];
    lemmaCache.set(word, out);
    return out;
  };

  for (let docIdx = 0; docIdx < articles.length; docIdx++) {
    const entry = articles[docIdx];
    const body = articleText(entry.rendered?.html ?? '');
    const counts = new Map<string, number>();
    for (const { value } of wordsIn(normalizeWord(body))) {
      if (value.length <= 2 || isStopWord(value)) continue;
      counts.set(value, (counts.get(value) ?? 0) + 1);
    }
    for (const [word, count] of counts.entries()) {
      for (const lemma of getLemmas(word)) {
        let bucket = postings.get(lemma);
        if (!bucket) {
          bucket = new Map();
          postings.set(lemma, bucket);
        }
        bucket.set(docIdx, (bucket.get(docIdx) ?? 0) + count);
      }
    }
  }

  const sortedKeys = [...postings.keys()].sort();
  let prevKey = '';
  const lines: string[] = [];
  for (let i = 0; i < sortedKeys.length; i++) {
    const key = sortedKeys[i];
    let shared = 0;
    const limit = Math.min(prevKey.length, key.length, 35);
    while (shared < limit && prevKey[shared] === key[shared]) shared++;
    lines.push(`${shared.toString(36)}${key.slice(shared)}\t${encodePostings(postings.get(key)!)}`);
    prevKey = key;
  }

  return Response.json({ v: 3, d: docs, p: lines.join('\n') });
}
