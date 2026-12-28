import { getCollection } from 'astro:content';
import { isAbout, seriesOf, type BlogEntry } from './series';

interface OrderBlock {
  sortTime: number;
  sortKey: string;
  items: BlogEntry[];
}

/**
 * Единая последовательность чтения сверху вниз: свежие сверху, как на главной и в /blog/.
 * Многочастные серии стоят целиком на дате своей самой свежей части, а внутри идут с части 1 к M,
 * чтобы переход из ленты начинал серию с начала и не обрывался посередине.
 */
export function buildReadingOrder(entries: BlogEntry[]): BlogEntry[] {
  const published = entries.filter((entry) => !entry.data.draft && !isAbout(entry.id));
  const seriesMap = new Map<string, BlogEntry[]>();
  const blocks: OrderBlock[] = [];

  for (const entry of published) {
    const folder = seriesOf(entry);
    if (folder) {
      const list = seriesMap.get(folder) ?? [];
      list.push(entry);
      seriesMap.set(folder, list);
    } else {
      blocks.push({
        sortTime: entry.data.date.getTime(),
        sortKey: entry.id,
        items: [entry],
      });
    }
  }

  for (const [folder, parts] of seriesMap.entries()) {
    const sortedParts = [...parts].sort((a, b) => a.data.part! - b.data.part! || a.id.localeCompare(b.id));
    const sortTime = Math.max(...sortedParts.map((part) => part.data.date.getTime()));
    blocks.push({ sortTime, sortKey: folder, items: sortedParts });
  }

  blocks.sort((a, b) => b.sortTime - a.sortTime || a.sortKey.localeCompare(b.sortKey));
  return blocks.flatMap((block) => block.items);
}

let cachedOrder: Promise<BlogEntry[]> | null = null;

/** При статической сборке порядок вычисляется один раз на все 589 статей. */
export async function getPublishedReadingOrder(): Promise<BlogEntry[]> {
  if (import.meta.env.DEV) {
    return buildReadingOrder(await getCollection('blog'));
  }
  if (!cachedOrder) {
    cachedOrder = getCollection('blog').then(buildReadingOrder);
  }
  return cachedOrder;
}

export function getAdjacentArticles(
  order: BlogEntry[],
  currentId: string,
): { next: BlogEntry | null; prev: BlogEntry | null; loopedToNewest: boolean } {
  const idx = order.findIndex((entry) => entry.id === currentId);
  if (idx < 0 || order.length <= 1) {
    return { next: null, prev: null, loopedToNewest: false };
  }
  const prev = idx > 0 ? order[idx - 1] : null;
  if (idx < order.length - 1) {
    return { next: order[idx + 1], prev, loopedToNewest: false };
  }
  return { next: order[0], prev, loopedToNewest: true };
}
