interface SummarizableArticle {
  body?: string;
  data: { summary?: string };
}

const unsuitableBlock = /^(?:#{1,6}\s|>\s?|```|~~~|\|)|^<(?:h[1-6]|blockquote|div|figure|ol|pre|table|ul)\b/i;

function plainText(markdown: string): string {
  return markdown
    // Номер источника [N] посреди описания читается как опечатка: чип убираем целиком, вместе с текстом
    .replace(/<a class="ref"[^>]*>.*?<\/a>/g, '')
    // Адрес может сам содержать скобки, как у Википедии «Доминанта_(физиология)»: один уровень вложенности
    .replace(/!\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)/g, '$1')
    .replace(/\[([^\]]+)\]\((?:[^()]|\([^()]*\))*\)/g, '$1')
    .replace(/\[([^\]]+)\]\[[^\]]*\]/g, '$1')
    .replace(/<[^>]*>/g, ' ')
    .replace(/`{1,3}/g, '')
    .replace(/\[\^[^\]]+\]/g, '')
    .replace(/[*_~]/g, '')
    .replace(/\s+/g, ' ')
    // После вырезания чипов источников [N] перед точкой или запятой оставался висячий пробел
    .replace(/\s+([.,;:!?»)])/g, '$1')
    .replace(/([«(])\s+/g, '$1')
    .trim();
}

function firstParagraph(body: string): string {
  for (const block of body.split(/\n\s*\n/)) {
    const trimmed = block.trim();
    if (!trimmed || unsuitableBlock.test(trimmed)) continue;
    const text = plainText(trimmed);
    if (text.length >= 40) return text;
  }
  return '';
}

function shorten(text: string, limit: number): string {
  if (text.length <= limit) return text;
  const slice = text.slice(0, limit);
  // Режем по концу предложения в разумном окне, чтобы анонс не обрывался на полуслове
  let sentenceEnd = -1;
  for (const m of slice.matchAll(/[.!?](?=\s|$)/g)) {
    if (m.index !== undefined && m.index >= limit * 0.5) sentenceEnd = m.index + 1;
  }
  if (sentenceEnd > 0) return slice.slice(0, sentenceEnd).trimEnd();
  const end = text.lastIndexOf(' ', limit - 1);
  return `${text.slice(0, end > limit * 0.65 ? end : limit).trimEnd()}…`;
}

export function sourceCount(body?: string): number {
  if (!body) return 0;
  const urls = new Set<string>();
  for (const m of body.matchAll(/<a class="ref"[^>]*\bhref="([^"]+)"/g)) urls.add(m[1]);
  return urls.size;
}

export function articleSummary(entry: SummarizableArticle, limit = 180): string {
  const summary = entry.data.summary?.trim() || firstParagraph(entry.body ?? '');
  return shorten(plainText(summary), limit);
}
