// Сводка глубины чтения по статьям: просмотры и доля дошедших до половины и до конца.
// Запуск: node scripts/read-depth.mjs https://<worker>/views [минимум просмотров, по умолчанию 20]
const [endpoint, min = '20'] = process.argv.slice(2);
if (!endpoint) {
  console.error('Нужен адрес счётчика: node scripts/read-depth.mjs https://<worker>/views');
  process.exit(1);
}
const origin = process.env.SITE_ORIGIN ?? 'https://blinov.monster';
const response = await fetch(`${endpoint.replace(/\/$/, '')}/depth`, { headers: { Origin: origin } });
if (!response.ok) {
  console.error(`Счётчик ответил ${response.status}`);
  process.exit(1);
}
const pct = (n, of) => (of ? `${Math.round((100 * (n ?? 0)) / of)}%` : '-');
// Мелкие выборки пропускаем: на пяти просмотрах доли врут
const rows = (await response.json()).filter((r) => r.views >= Number(min));
console.log('просмотров  25%   50%   75%  100%  статья');
for (const r of rows) {
  const d = r.depth;
  console.log(`${String(r.views).padStart(10)}  ${[25, 50, 75, 100].map((b) => pct(d[b], r.views).padStart(4)).join('  ')}  ${r.path}`);
}
if (!rows.length) console.log(`Статей с ${min}+ просмотрами пока нет`);
