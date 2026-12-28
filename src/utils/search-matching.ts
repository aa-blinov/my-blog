export interface SearchWord {
  value: string;
  start: number;
  end: number;
}

export interface MatchRange {
  start: number;
  end: number;
}

const suffixes = [
  'ующими', 'ющими', 'ющего', 'ющем', 'ующую', 'ющую',
  'иями', 'ями', 'ами', 'ого', 'его', 'ому', 'ему', 'ыми', 'ими',
  'иях', 'иям', 'ией', 'ием', 'ию', 'ии', 'ия', 'остью', 'ости', 'ость',
  'ешься', 'ишься', 'ется', 'утся', 'ются', 'ятся', 'ится', 'атся', 'яться', 'аться', 'иться',
  'авший', 'явший', 'ивший', 'ывший', 'овать', 'евать', 'ировать',
  'ение', 'ения', 'ению', 'ением',
  'ала', 'яла', 'ила', 'ела', 'али', 'яли', 'или', 'ели', 'ало', 'яло', 'ило', 'ело',
  'ую', 'юю', 'ая', 'яя', 'ое', 'ее', 'ые', 'ие', 'ый', 'ий', 'ой',
  'ам', 'ям', 'ах', 'ях', 'ов', 'ев', 'ей', 'ом', 'ем', 'ым', 'им',
  'ать', 'ять', 'ить', 'еть', 'оть', 'уть', 'ыть', 'ут', 'ют', 'ат', 'ят', 'ет', 'ит', 'ал', 'ял', 'ил', 'ел',
  'а', 'я', 'ы', 'и', 'е', 'у', 'ю', 'о', 'ь', 'ся',
].sort((a, b) => b.length - a.length);

const stopWords = new Set([
  'как', 'что', 'это', 'для', 'или', 'при', 'про', 'над', 'под', 'без',
  'где', 'кто', 'все', 'всё', 'они', 'она', 'его', 'ему', 'ее', 'ещё', 'еще',
  'чем', 'так', 'уже', 'тоже', 'есть',
]);

// 88-char JSON-safe ASCII alphabet (excludes quotes, backslash, tab, newline, and '~' count marker).
const POSTING_ALPHA = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()+,-./:;<=>?@[]^_`{|}';
const POSTING_BASE = POSTING_ALPHA.length; // 88
const POSTING_SINGLE = 64;
const POSTING_MAX = POSTING_SINGLE + (POSTING_BASE - POSTING_SINGLE) * POSTING_BASE - 1; // 2175
const POSTING_CODE = new Map<string, number>();
for (let i = 0; i < POSTING_ALPHA.length; i++) POSTING_CODE.set(POSTING_ALPHA[i], i);

function encodePostingNum(n: number): string {
  const clamped = Math.max(0, Math.min(n, POSTING_MAX));
  if (clamped < POSTING_SINGLE) return POSTING_ALPHA[clamped];
  const v = clamped - POSTING_SINGLE;
  return POSTING_ALPHA[POSTING_SINGLE + Math.floor(v / POSTING_BASE)] + POSTING_ALPHA[v % POSTING_BASE];
}

export function encodePostings(docCounts: Map<number, number>): string {
  const docs = [...docCounts.keys()].sort((a, b) => a - b);
  let out = '';
  let prev = 0;
  for (const doc of docs) {
    out += encodePostingNum(doc - prev);
    const count = docCounts.get(doc) ?? 1;
    if (count > 1) out += '~' + encodePostingNum(count);
    prev = doc;
  }
  return out;
}

export function decodePostingsInto(encoded: string, target: Map<number, number>): void {
  let i = 0;
  let doc = 0;
  const len = encoded.length;
  while (i < len) {
    const c1 = POSTING_CODE.get(encoded[i++]);
    if (c1 === undefined) break;
    const delta = c1 < POSTING_SINGLE
      ? c1
      : POSTING_SINGLE + (c1 - POSTING_SINGLE) * POSTING_BASE + (POSTING_CODE.get(encoded[i++]) ?? 0);
    doc += delta;
    let count = 1;
    if (i < len && encoded[i] === '~') {
      i++;
      const k1 = POSTING_CODE.get(encoded[i++]);
      if (k1 !== undefined) {
        count = k1 < POSTING_SINGLE
          ? k1
          : POSTING_SINGLE + (k1 - POSTING_SINGLE) * POSTING_BASE + (POSTING_CODE.get(encoded[i++]) ?? 0);
      }
    }
    target.set(doc, (target.get(doc) ?? 0) + count);
  }
}

export function decodeFrontCodedIndex(packed: string): { words: Map<string, string>; wordKeys: string[] } {
  const words = new Map<string, string>();
  const wordKeys: string[] = [];
  if (!packed) return { words, wordKeys };
  let prev = '';
  const lines = packed.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const tab = line.indexOf('\t');
    if (tab < 1) continue;
    const shared = parseInt(line[0], 36);
    const key = prev.slice(0, shared) + line.slice(1, tab);
    const posting = line.slice(tab + 1);
    words.set(key, posting);
    wordKeys.push(key);
    prev = key;
  }
  return { words, wordKeys };
}

/** Нижний регистр и «е» вместо «ё»: так пишут запросы, и так же сделаны ключи таблицы словоформ. */
export function normalizeWord(text: string): string {
  return text.replaceAll('İ', 'I').toLowerCase().replaceAll('ё', 'е');
}

export interface LemmaTable {
  lemmas: string[];
  forms: Record<string, number | number[]>;
}

export function unpackLemmaTable(raw: unknown): LemmaTable | null {
  if (!raw || typeof raw !== 'object') return null;
  const obj = raw as { v?: number; p?: string; lemmas?: string[]; forms?: Record<string, number | number[]> };
  if (obj.v === 2 && typeof obj.p === 'string') {
    const lemmas: string[] = [];
    const forms: Record<string, number | number[]> = {};
    if (!obj.p) return { lemmas, forms };
    const lines = obj.p.split('\n');
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const colon = line.indexOf(':');
      if (colon < 1) continue;
      const lemma = line.slice(0, colon);
      const id = lemmas.length;
      lemmas.push(lemma);
      const rest = line.slice(colon + 1);
      if (!rest) continue;
      const parts = rest.split(',');
      for (let j = 0; j < parts.length; j++) {
        const part = parts[j];
        if (!part) continue;
        const shared = parseInt(part[0], 36);
        const form = lemma.slice(0, shared) + part.slice(1);
        const existing = forms[form];
        if (existing === undefined) forms[form] = id;
        else if (Array.isArray(existing)) existing.push(id);
        else forms[form] = [existing, id];
      }
    }
    return { lemmas, forms };
  }
  if (Array.isArray(obj.lemmas) && obj.forms && typeof obj.forms === 'object') {
    return { lemmas: obj.lemmas, forms: obj.forms };
  }
  return null;
}

// Таблицу собирает сборка (search-shards/*.json + cross-map в search.astro); пока шарды не приехали, работает только обрезка окончаний
let lemmaTable: LemmaTable | null = null;

export function useLemmas(table: LemmaTable | null): void {
  lemmaTable = table;
}

/** ASCII-ключ шарда по первой букве нормализованного слова (ё → е). */
export function shardKey(word: string): string {
  const ch = normalizeWord(word)[0] ?? '';
  if (ch >= 'а' && ch <= 'я') {
    return 'r' + String(ch.charCodeAt(0) - 0x0430).padStart(2, '0');
  }
  if (ch >= 'a' && ch <= 'z') return 'lat';
  if (ch >= '0' && ch <= '9') return 'num';
  return 'etc';
}

export function mergePackedLemmasInto(
  packed: string,
  target: LemmaTable,
  reverse: Map<string, string[]>,
): void {
  if (!packed) return;
  const lines = packed.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const colon = line.indexOf(':');
    if (colon < 1) continue;
    const lemma = line.slice(0, colon);
    const id = target.lemmas.length;
    target.lemmas.push(lemma);
    const revSet = new Set<string>(reverse.get(lemma) ?? [lemma]);
    const rest = line.slice(colon + 1);
    if (rest) {
      const parts = rest.split(',');
      for (let j = 0; j < parts.length; j++) {
        const part = parts[j];
        if (!part) continue;
        const shared = parseInt(part[0], 36);
        const form = lemma.slice(0, shared) + part.slice(1);
        revSet.add(form);
        const existing = target.forms[form];
        if (existing === undefined) target.forms[form] = id;
        else if (Array.isArray(existing)) {
          if (!existing.includes(id)) existing.push(id);
        } else if (existing !== id) {
          target.forms[form] = [existing, id];
        }
      }
    }
    reverse.set(lemma, [...revSet]);
  }
}

export function parseCrossMap(packed: string): Map<string, string[]> {
  const out = new Map<string, string[]>();
  if (!packed) return out;
  const lines = packed.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const eq = line.indexOf('=');
    if (eq < 1) continue;
    const form = line.slice(0, eq);
    const lemmas = line.slice(eq + 1).split(',').filter(Boolean);
    if (lemmas.length) out.set(form, lemmas);
  }
  return out;
}

function lemmasOf(word: string): string[] {
  const ids = lemmaTable?.forms[word];
  if (ids === undefined) return [word];
  return (Array.isArray(ids) ? ids : [ids]).map((id) => lemmaTable!.lemmas[id]);
}

export function wordsIn(text: string): SearchWord[] {
  return [...text.matchAll(/[a-z0-9а-я]+/gi)].map((match) => ({
    value: match[0].toLowerCase(),
    start: match.index ?? 0,
    end: (match.index ?? 0) + match[0].length,
  }));
}

export function queryWords(text: string): string[] {
  return [...new Set(wordsIn(text).map(({ value }) => value).filter((word) => word.length > 2 && !stopWords.has(word)))];
}

export function stemWord(word: string): string {
  for (const suffix of suffixes) {
    if (word.endsWith(suffix) && word.length - suffix.length >= 3) {
      return word.slice(0, -suffix.length);
    }
  }
  return word;
}

const stem = stemWord;

export function isStopWord(word: string): boolean {
  return stopWords.has(word);
}

export function lemmasOfWord(word: string): string[] {
  return lemmasOf(word);
}

/** Обратный индекс «начальная форма → точные словоформы словаря» (без коллизий основ вроде «снова»/«снов»). */
export function buildLemmaReverseIndex(table: LemmaTable | null): Map<string, string[]> {
  const reverse = new Map<string, Set<string>>();
  if (!table) return new Map();
  const add = (lemma: string, form: string) => {
    let bucket = reverse.get(lemma);
    if (!bucket) {
      bucket = new Set();
      bucket.add(lemma);
      reverse.set(lemma, bucket);
    }
    bucket.add(form);
  };
  for (const [form, ids] of Object.entries(table.forms)) {
    if (Array.isArray(ids)) {
      for (const id of ids) add(table.lemmas[id], form);
    } else {
      add(table.lemmas[ids], form);
    }
  }
  const out = new Map<string, string[]>();
  for (const [lemma, forms] of reverse.entries()) out.set(lemma, [...forms]);
  return out;
}

const wordChar = /[a-z0-9а-я]/i;

/** Совпадение фразы засчитывается только с начала слова: иначе «сон» находился в «Олсон» и «персонаже»
    и вытеснял наверх статьи, где о сне нет ни слова. Окончание слова не проверяем, «сахар» находит «сахарный». */
export function indexAtWordStart(text: string, query: string): number {
  if (!query) return -1;
  // Запрос в три буквы как начало слова слишком широк: «сна» находило «сначала». Такой запрос совпадает
  // только со словом целиком, а его формы ловит словарь
  const whole = query.length <= 3 && !/\s/.test(query);
  for (let at = text.indexOf(query); at >= 0; at = text.indexOf(query, at + 1)) {
    const end = at + query.length;
    if ((at === 0 || !wordChar.test(text[at - 1])) && (!whole || end === text.length || !wordChar.test(text[end]))) return at;
  }
  return -1;
}

function buildTermMatcher(queryWord: string): (textWord: string) => boolean {
  const queryStem = stem(queryWord);
  const canPrefixStem = queryStem.length >= 4;
  const hasLemmas = !!lemmaTable;
  const queryLemmaSet = hasLemmas ? new Set(lemmasOf(queryWord)) : null;
  // Уникальных слов в словаре в десятки раз меньше, чем токенов во всех статьях:
  // мемоизация снимает повторный вызов stem() и поиск по леммам на каждый токен
  const cache = new Map<string, boolean>();
  return (textWord: string): boolean => {
    if (textWord === queryWord) return true;
    const cached = cache.get(textWord);
    if (cached !== undefined) return cached;
    const textStem = stem(textWord);
    let matched = queryStem === textStem || (canPrefixStem && textStem.startsWith(queryStem));
    if (!matched && queryLemmaSet) {
      const ids = lemmaTable?.forms[textWord];
      if (ids === undefined) {
        matched = queryLemmaSet.has(textWord);
      } else if (Array.isArray(ids)) {
        for (const id of ids) {
          if (queryLemmaSet.has(lemmaTable!.lemmas[id])) {
            matched = true;
            break;
          }
        }
      } else {
        matched = queryLemmaSet.has(lemmaTable!.lemmas[ids]);
      }
    }
    cache.set(textWord, matched);
    return matched;
  };
}

export function compileTermMatchers(terms: string[]): ((textWord: string) => boolean)[] {
  return terms.map(buildTermMatcher);
}

/** Сколько слов текста совпало с запросом: статья, где тема проходит через весь текст, стоит выше той, где слово мелькнуло раз. */
export function countWordMatches(words: SearchWord[], terms: string[], matchers?: ((textWord: string) => boolean)[]): number {
  if (!terms.length) return 0;
  const tests = matchers ?? compileTermMatchers(terms);
  let count = 0;
  for (let i = 0; i < words.length; i++) {
    const value = words[i].value;
    for (let j = 0; j < tests.length; j++) {
      if (tests[j](value)) {
        count++;
        break;
      }
    }
  }
  return count;
}

export function findWordMatches(words: SearchWord[], terms: string[], matchers?: ((textWord: string) => boolean)[]): MatchRange[] | null {
  if (!terms.length) return null;
  const tests = matchers ?? compileTermMatchers(terms);
  const matches: MatchRange[] = [];
  for (let j = 0; j < tests.length; j++) {
    const test = tests[j];
    let found: SearchWord | undefined;
    for (let i = 0; i < words.length; i++) {
      if (test(words[i].value)) {
        found = words[i];
        break;
      }
    }
    if (!found) return null;
    if (!matches.some(({ start, end }) => start === found!.start && end === found!.end)) {
      matches.push({ start: found.start, end: found.end });
    }
  }
  return matches.sort((a, b) => a.start - b.start);
}

/** Один проход по словам статьи: возвращает первые совпадения каждого термина и общее число попаданий. */
export function matchWordsOnce(words: SearchWord[], matchers: ((textWord: string) => boolean)[]): { first: MatchRange[] | null; hits: number } {
  const termCount = matchers.length;
  if (!termCount) return { first: null, hits: 0 };
  const firstByTerm: (SearchWord | undefined)[] = new Array(termCount);
  let remaining = termCount;
  let hits = 0;
  for (let i = 0; i < words.length; i++) {
    const word = words[i];
    const value = word.value;
    let matchedAny = false;
    for (let j = 0; j < termCount; j++) {
      if (matchers[j](value)) {
        matchedAny = true;
        if (!firstByTerm[j]) {
          firstByTerm[j] = word;
          remaining--;
        }
      }
    }
    if (matchedAny) hits++;
  }
  if (remaining > 0) return { first: null, hits };
  const matches: MatchRange[] = [];
  for (const word of firstByTerm) {
    if (!word) continue;
    if (!matches.some(({ start, end }) => start === word.start && end === word.end)) {
      matches.push({ start: word.start, end: word.end });
    }
  }
  return { first: matches.sort((a, b) => a.start - b.start), hits };
}
