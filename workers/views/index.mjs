import { DurableObject } from 'cloudflare:workers';

const calendar = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Almaty', dateStyle: 'short' });
const articlePath = /^\/blog\/(?:[a-z0-9-]+\/){2,}$/;
// Шаблон пропускает любой путь правильной формы, и без потолка поддельные запросы раздували бы таблицу без конца.
// Статей в блоге около двухсот, так что запас большой; сверх потолка растут только общие числа
const MAX_ARTICLES = 2000;
// Глубина прокрутки считается корзинами: сколько загрузок статьи дошли до четверти, половины и так далее
const DEPTHS = [25, 50, 75, 100];

export class ViewCounts extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS counts (
      key TEXT PRIMARY KEY, views INTEGER NOT NULL, first_day TEXT NOT NULL
    )`);
  }

  record(article) {
    const day = calendar.format(new Date());
    const increment = (key) => this.sql.exec(`
      INSERT INTO counts (key, views, first_day) VALUES (?, 1, ?)
      ON CONFLICT (key) DO UPDATE SET views = views + 1
      RETURNING views, first_day
    `, key, day).one();

    // Все числа в ответе относятся к одному просмотру, даже если запросы пришли одновременно.
    return this.ctx.storage.transactionSync(() => {
      const site = increment('site');
      const today = increment(`day:${day}`).views;
      const counted = article && (
        this.sql.exec('SELECT 1 FROM counts WHERE key = ?', article).toArray().length > 0 ||
        this.sql.exec(`SELECT COUNT(*) AS n FROM counts WHERE key LIKE '/%'`).one().n < MAX_ARTICLES
      );
      const articleViews = counted ? increment(article).views : null;
      return { total: site.views, today, started: site.first_day, article: articleViews };
    });
  }

  // Глубину пишем только статье, у которой уже есть счётчик просмотров: поддельные пути не плодят строки
  depth(article, bucket) {
    const known = this.sql.exec('SELECT 1 FROM counts WHERE key = ?', article).toArray().length > 0;
    if (!known) return false;
    this.sql.exec(`
      INSERT INTO counts (key, views, first_day) VALUES (?, 1, ?)
      ON CONFLICT (key) DO UPDATE SET views = views + 1
    `, `depth:${article}:${bucket}`, calendar.format(new Date()));
    return true;
  }

  // Сводка для автора: просмотры и доли дошедших до каждой корзины, самые читаемые статьи первыми
  report() {
    const rows = this.sql.exec(`SELECT key, views FROM counts WHERE key LIKE '/%' OR key LIKE 'depth:/%'`).toArray();
    const byArticle = new Map();
    for (const { key, views } of rows) {
      const m = key.match(/^depth:(.+):(\d+)$/);
      const path = m ? m[1] : key;
      const entry = byArticle.get(path) ?? { path, views: 0, depth: {} };
      if (m) entry.depth[m[2]] = views; else entry.views = views;
      byArticle.set(path, entry);
    }
    return [...byArticle.values()].sort((a, b) => b.views - a.views);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin');
    const isDepth = url.pathname === '/views/depth';
    if (url.pathname !== '/views' && !isDepth) return new Response(null, { status: 404 });
    if (!origin || origin !== env.SITE_ORIGIN) return new Response(null, { status: 403 });

    const headers = {
      'Access-Control-Allow-Origin': origin,
      'Cache-Control': 'no-store',
      Vary: 'Origin',
    };
    const stub = env.VIEWS.getByName('blog');
    if (isDepth && request.method === 'GET') return Response.json(await stub.report(), { headers });
    if (request.method !== 'POST') {
      return new Response(null, { status: 405, headers: { ...headers, Allow: isDepth ? 'GET, POST' : 'POST' } });
    }

    const article = url.searchParams.get('article');
    if (article !== null && (article.length > 240 || !articlePath.test(article))) {
      return new Response(null, { status: 400, headers });
    }
    if (isDepth) {
      const bucket = Number(url.searchParams.get('depth'));
      if (!article || !DEPTHS.includes(bucket)) return new Response(null, { status: 400, headers });
      return Response.json({ ok: await stub.depth(article, bucket) }, { headers });
    }

    const counts = await stub.record(article);
    return Response.json(counts, { headers });
  },
};
