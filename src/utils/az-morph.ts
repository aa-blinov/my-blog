import { createRequire } from 'node:module';
import path from 'node:path';
import { normalizeWord } from './search-matching';

type AzParse = { score: number; parser: string; normalize(): { word: string } };
type AzModule = { Morph: ((word: string) => AzParse[]) & { init(dicts: string, done: (error?: unknown) => void): void } };

const require = createRequire(import.meta.url);
let ready: Promise<AzModule['Morph']> | undefined;

export const AZ_MIN_SCORE = 0.1;
export const AZ_MAX_LEMMAS = 3;

export function getAzMorph(): Promise<AzModule['Morph']> {
  ready ??= new Promise((resolve, reject) => {
    const Az = require('az') as AzModule;
    const dicts = path.join(path.dirname(require.resolve('az/package.json')), 'dicts');
    Az.Morph.init(dicts, (error) => (error ? reject(error) : resolve(Az.Morph)));
  });
  return ready;
}

/** Return unique normalized lemmas for a word, filtering out low-score parses and PrefixUnknown guesses. */
export function lemmatizeWithAz(Morph: AzModule['Morph'], word: string): string[] {
  // PrefixUnknown отрезает от незнакомого слова «приставку» и читает остаток: из фамилии Уилсон
  // выходит «сон», и статья про скуку находится по запросу «сне». Такие догадки не берём.
  return [...new Set(
    Morph(word)
      .filter((parse) => parse.score >= AZ_MIN_SCORE && parse.parser !== 'PrefixUnknown')
      .map((parse) => normalizeWord(parse.normalize().word)),
  )].slice(0, AZ_MAX_LEMMAS);
}
