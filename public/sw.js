// Офлайн-чтение: открытые страницы остаются в кэше. HTML берём из сети, чтобы правки статей доходили сразу,
// файлы из /_astro/ лежат под хешем в имени, поэтому им кэш первый.
const CACHE = 'blog-v3';

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

const OFFLINE = new Response(
  '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>Нет сети</title><body style="font:1.1rem sans-serif;background:#1a1917;color:#dcd7cd;padding:2rem">' +
    'Нет сети, и эту страницу вы ещё не открывали. Вернитесь, когда связь появится.',
  { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } },
);

async function put(request, response) {
  if (response.ok) (await caches.open(CACHE)).put(request, response.clone());
  return response;
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  // Счётчик просмотров и прочие чужие адреса не трогаем
  if (request.method !== 'GET' || url.origin !== location.origin) return;

  if (url.pathname.startsWith('/_astro/') || url.pathname.startsWith('/icons/') || url.pathname.startsWith('/covers/')) {
    event.respondWith(caches.match(request).then((hit) => hit || fetch(request).then((r) => put(request, r))));
    return;
  }

  // Случайная статья отвечает редиректом скриптом: в кэше от неё толку нет
  if (url.pathname.startsWith('/random/')) return;

  event.respondWith(
    fetch(request)
      .then((r) => put(request, r))
      .catch(() => caches.match(request).then((hit) => hit || (request.mode === 'navigate' ? OFFLINE : Response.error()))),
  );
});
