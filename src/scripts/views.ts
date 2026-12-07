import { plural } from '../utils/date';

const endpoint = import.meta.env.PUBLIC_VIEWS_ENDPOINT ||
  (import.meta.env.DEV ? 'http://127.0.0.1:8787/views' : '');
const number = new Intl.NumberFormat('ru-RU');

interface ViewCounts {
  total: number;
  today: number;
  article: number | null;
}

// Корзины глубины, пришедшие раньше, чем счётчик завёл строку статьи, ждут здесь
const pendingDepth = new Set<number>();
let counted = false;

// Старый воркер не знает /views/depth и отвечает без CORS-заголовков: красные ошибки в консоли у каждого читателя.
// Пока воркер не обновлён, глубину не шлём; в разработке включена всегда
const depthEnabled = import.meta.env.PUBLIC_VIEWS_DEPTH === '1' || import.meta.env.DEV;

function sendDepth(bucket: number) {
  const article = document.body.dataset.viewArticle;
  if (!depthEnabled || !endpoint || !article) return;
  const url = new URL(`${endpoint.replace(/\/$/, '')}/depth`);
  url.searchParams.set('article', article);
  url.searchParams.set('depth', String(bucket));
  void fetch(url, { method: 'POST', credentials: 'omit', referrerPolicy: 'no-referrer', keepalive: true }).catch(() => {});
}

window.addEventListener('read-depth', (event) => {
  const bucket = (event as CustomEvent<number>).detail;
  if (counted) sendDepth(bucket);
  else pendingDepth.add(bucket);
});

async function recordView() {
  const url = new URL(endpoint);
  const article = document.body.dataset.viewArticle;
  if (article) url.searchParams.set('article', article);

  const response = await fetch(url, {
    method: 'POST',
    credentials: 'omit',
    referrerPolicy: 'no-referrer',
  });
  if (!response.ok) return;
  const counts: ViewCounts = await response.json();
  counted = true;
  pendingDepth.forEach(sendDepth);
  pendingDepth.clear();

  const site = document.querySelector<HTMLElement>('[data-site-views]');
  const total = site?.querySelector('[data-view-total]');
  const today = site?.querySelector('[data-view-today]');
  if (site && total && today && Number.isSafeInteger(counts.total) && Number.isSafeInteger(counts.today)) {
    total.textContent = number.format(counts.total);
    today.textContent = `+${number.format(counts.today)}`;
    site.hidden = false;
  }

  const articleViews = document.querySelector<HTMLElement>('[data-article-views]');
  const label = articleViews?.querySelector('[data-view-label]');
  if (articleViews && label && counts.article !== null && Number.isSafeInteger(counts.article)) {
    label.textContent = `${number.format(counts.article)} ${plural(counts.article, 'просмотр', 'просмотра', 'просмотров')}`;
    articleViews.hidden = false;
  }
}

if (endpoint && document.body.hasAttribute('data-count-view')) {
  const count = () => { void recordView().catch(() => {}); };
  const doc: Document & { prerendering?: boolean } = document;
  if (doc.prerendering) doc.addEventListener('prerenderingchange', count, { once: true });
  else count();
}
