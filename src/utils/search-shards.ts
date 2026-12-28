import { getCollection } from 'astro:content';
import { isAbout } from './series';
import { articleText } from './article-text';
import { getAzMorph, lemmatizeWithAz } from './az-morph';
import { encodePostings, isStopWord, normalizeWord, shardKey, stemWord, wordsIn } from './search-matching';
import { sortByDateDesc } from './date';

export interface SearchShardPayload {
  v: 4;
  p: string;
  l: string;
}

export interface BuiltSearchShards {
  shardKeys: string[];
  shards: Record<string, SearchShardPayload>;
  crossPacked: string;
}

let cachedPromise: Promise<BuiltSearchShards> | null = null;

/**
 * Единая мемоизированная сборка шардированного индекса поиска v4:
 * OpenCorpora (az) прогоняется один раз за build для search.astro и /search-shards/*.json.
 */
export function buildSearchShards(): Promise<BuiltSearchShards> {
  if (!cachedPromise) cachedPromise = computeSearchShards();
  return cachedPromise;
}

async function computeSearchShards(): Promise<BuiltSearchShards> {
  const Morph = await getAzMorph();
  const articles = sortByDateDesc(await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id)));

  const lemmaCache = new Map<string, string[]>();
  const getLemmas = (word: string): string[] => {
    if (!/[а-я]/.test(word)) return [word];
    const cached = lemmaCache.get(word);
    if (cached) return cached;
    const found = lemmatizeWithAz(Morph, word);
    const out = found.length ? found : [word];
    lemmaCache.set(word, out);
    return out;
  };

  const postingsByShard = new Map<string, Map<string, Map<number, number>>>();
  const allForms = new Set<string>();

  for (let docIdx = 0; docIdx < articles.length; docIdx++) {
    const entry = articles[docIdx];
    const title = entry.data.title;
    const summary = entry.data.summary ?? '';
    const body = articleText(entry.rendered?.html ?? '');

    for (const { value } of wordsIn(normalizeWord(title))) {
      if (value.length > 2 && /[а-я]/.test(value)) allForms.add(value);
    }

    const counts = new Map<string, number>();
    const searchable = summary ? `${summary} ${body}` : body;
    for (const { value } of wordsIn(normalizeWord(searchable))) {
      if (value.length > 2 && /[а-я]/.test(value)) allForms.add(value);
      if (value.length <= 2 || isStopWord(value)) continue;
      counts.set(value, (counts.get(value) ?? 0) + 1);
    }

    for (const [word, count] of counts.entries()) {
      for (const lemma of getLemmas(word)) {
        const sk = shardKey(lemma);
        let shardMap = postingsByShard.get(sk);
        if (!shardMap) {
          shardMap = new Map();
          postingsByShard.set(sk, shardMap);
        }
        let bucket = shardMap.get(lemma);
        if (!bucket) {
          bucket = new Map();
          shardMap.set(lemma, bucket);
        }
        bucket.set(docIdx, (bucket.get(docIdx) ?? 0) + count);
      }
    }
  }

  // Нерегулярные чередования раскладываем по шарду начальной формы; формы с другой первой буквой
  // (например «людей» → «человек») кладём в кросс-карту для встраивания в search.astro.
  const lemmaToForms = new Map<string, Set<string>>();
  for (const form of [...allForms].sort()) {
    const found = lemmatizeWithAz(Morph, form);
    for (const lemma of found) {
      let bucket = lemmaToForms.get(lemma);
      if (!bucket) {
        bucket = new Set();
        lemmaToForms.set(lemma, bucket);
      }
      bucket.add(form);
    }
  }

  const lemmaLinesByShard = new Map<string, string[]>();
  const crossFormToLemmas = new Map<string, Set<string>>();

  for (const lemma of [...lemmaToForms.keys()].sort()) {
    const formList = [...lemmaToForms.get(lemma)!];
    const lemmaStem = stemWord(lemma);
    if (!formList.some((form) => stemWord(form) !== lemmaStem)) continue;

    const sk = shardKey(lemma);
    const packedForms = formList
      .filter((form) => form !== lemma)
      .sort()
      .map((form) => {
        if (shardKey(form) !== sk) {
          let crossSet = crossFormToLemmas.get(form);
          if (!crossSet) {
            crossSet = new Set();
            crossFormToLemmas.set(form, crossSet);
          }
          crossSet.add(lemma);
        }
        let shared = 0;
        const limit = Math.min(lemma.length, form.length, 35);
        while (shared < limit && lemma[shared] === form[shared]) shared++;
        return `${shared.toString(36)}${form.slice(shared)}`;
      });

    if (packedForms.length) {
      let lines = lemmaLinesByShard.get(sk);
      if (!lines) {
        lines = [];
        lemmaLinesByShard.set(sk, lines);
      }
      lines.push(`${lemma}:${packedForms.join(',')}`);
    }
  }

  const allKeys = [...new Set([...postingsByShard.keys(), ...lemmaLinesByShard.keys()])].sort();
  const shards: Record<string, SearchShardPayload> = {};

  for (const sk of allKeys) {
    const postings = postingsByShard.get(sk);
    const pLines: string[] = [];
    if (postings) {
      const sortedWords = [...postings.keys()].sort();
      let prevKey = '';
      for (let i = 0; i < sortedWords.length; i++) {
        const key = sortedWords[i];
        let shared = 0;
        const limit = Math.min(prevKey.length, key.length, 35);
        while (shared < limit && prevKey[shared] === key[shared]) shared++;
        pLines.push(`${shared.toString(36)}${key.slice(shared)}\t${encodePostings(postings.get(key)!)}`);
        prevKey = key;
      }
    }
    shards[sk] = {
      v: 4,
      p: pLines.join('\n'),
      l: (lemmaLinesByShard.get(sk) ?? []).join('\n'),
    };
  }

  const crossLines = [...crossFormToLemmas.keys()]
    .sort()
    .map((form) => `${form}=${[...crossFormToLemmas.get(form)!].sort().join(',')}`);

  return {
    shardKeys: allKeys,
    shards,
    crossPacked: crossLines.join('\n'),
  };
}
