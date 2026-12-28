import { getCollection } from 'astro:content';
import { isAbout } from '../utils/series';
import { articleText } from '../utils/article-text';
import { getAzMorph, lemmatizeWithAz } from '../utils/az-morph';
import { normalizeWord, stemWord, wordsIn } from '../utils/search-matching';

/*
 * Компактная таблица v2 нерегулярных чередований «начальная форма:kСуффикс,...» для поиска.
 * Регулярные формы уже сводятся stemWord(), поэтому везём только леммы с беглыми гласными
 * и чередованиями («сон»/«сна», «человек»/«людей»).
 */
export async function GET() {
  const Morph = await getAzMorph();
  const articles = await getCollection('blog', (entry) => !entry.data.draft && !isAbout(entry.id));

  const forms = new Set<string>();
  for (const entry of articles) {
    const text = [entry.data.title, entry.data.summary ?? '', articleText(entry.rendered?.html ?? '')].join(' ');
    for (const { value } of wordsIn(normalizeWord(text))) {
      if (value.length > 2 && /[а-я]/.test(value)) forms.add(value);
    }
  }

  const lemmaToForms = new Map<string, Set<string>>();
  for (const form of [...forms].sort()) {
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

  const lines: string[] = [];
  for (const lemma of [...lemmaToForms.keys()].sort()) {
    const formList = [...lemmaToForms.get(lemma)!];
    const lemmaStem = stemWord(lemma);
    if (!formList.some((form) => stemWord(form) !== lemmaStem)) continue;
    const packedForms = formList
      .filter((form) => form !== lemma)
      .sort()
      .map((form) => {
        let shared = 0;
        const limit = Math.min(lemma.length, form.length, 35);
        while (shared < limit && lemma[shared] === form[shared]) shared++;
        return `${shared.toString(36)}${form.slice(shared)}`;
      });
    if (packedForms.length) lines.push(`${lemma}:${packedForms.join(',')}`);
  }

  return Response.json({ v: 2, p: lines.join('\n') });
}
