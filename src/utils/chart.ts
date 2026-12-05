// Графики статей рисуются обычным HTML, без Mermaid. Автор пишет блок ```chart: первая
// строка это вид графика, дальше строки «ключ: значение», после «---» данные «подпись | число».
// Блок без известного языка Shiki отдаёт как plaintext: его и ищет theme.js, чужие тексты
// не трогаются, потому что разбор строгий. Вид выбирается под данные, а не один на все случаи:
//   bars     сравнение величин; ref: отметка нормы или ориентира, group: подзаголовок строк
//   dots     то же, но «леденцом» и со своей шкалой min..max, когда столбец от нуля лишний
//   columns  распределение по ячейкам (гистограмма)
//   line     значение по числовой оси x: строки «подпись | x | y»
//   strip    несколько точек на одной числовой прямой с подписями сверху и снизу
// Нормы и ориентиры не рисуются строками: они отметка на шкале, чтобы норма не читалась
// как ещё одно измерение.
const UNITS: Record<string, string> = { '%': '%', 'ккал': ' ккал', 'ppm': ' ppm', 'лет': ' лет', 'дней': ' дн.', 'люкс': ' лк', 'баллов': '', 'd': '' };

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = (n: number) => {
  const s = String(n).replace('.', ',');
  return Math.abs(n) >= 10000 ? s.replace(/\B(?=(\d{3})+(?!\d))/g, ' ') : s;
};
const pct = (n: number) => `${Math.min(Math.max(n, 0), 100).toFixed(1)}%`;

interface Spec {
  type: string;
  opts: Record<string, string>;
  refs: { value: number; label: string }[];
  rows: string[][];
}

function parse(source: string): Spec | null {
  const lines = source.trim().split('\n').map((l) => l.trim());
  const type = lines.shift() ?? '';
  const opts: Record<string, string> = {};
  const refs: Spec['refs'] = [];
  let i = 0;
  for (; i < lines.length && lines[i] !== '---'; i++) {
    const m = /^([a-z]+):\s*(.*)$/.exec(lines[i]);
    if (!m) return null;
    if (m[1] === 'ref') {
      const [v, ...label] = m[2].split('|');
      refs.push({ value: Number(v.replace(',', '.')), label: label.join('|').trim() });
    } else opts[m[1]] = m[2];
  }
  const rows = lines.slice(i + 1).filter(Boolean).map((l) => (l.startsWith('# ') ? [l] : l.split('|').map((c) => c.trim())));
  if (!['bars', 'dots', 'columns', 'line', 'strip'].includes(type) || !rows.length) return null;
  return { type, opts, refs, rows };
}

export function chartHtml(source: string): string | null {
  const spec = parse(source);
  if (!spec) return null;
  const { type, opts, refs, rows } = spec;
  const suffix = UNITS[opts.unit ?? ''] ?? '';
  const num = (s: string) => Number(s.replace(',', '.'));
  const data = rows.filter((r) => !r[0].startsWith('# '));
  const values = data.map((r) => num(r[type === 'line' ? 2 : 1]));
  if (values.some((v) => !Number.isFinite(v))) return null;
  const v = (n: number) => `${fmt(n)}${suffix}`;
  const min = opts.min !== undefined ? num(opts.min) : 0;
  const top = Math.max(...values, ...refs.map((r) => r.value));
  const max = opts.max !== undefined ? num(opts.max) : opts.unit === '%' ? 100 : top;
  // Доля шкалы 0..100; сколько из неё занимает столбец, решает --k в CSS: справа остаётся
  // место под число с единицей, и на телефоне его нужно больше
  const at = (n: number) => ((n - min) / (max - min)) * 100;
  const title = opts.title ?? '';

  let body = '';
  if (type === 'bars' || type === 'dots') {
    const refMarks = refs.map((r) => `<i class="chart-ref" style="--p:${at(r.value).toFixed(1)}"></i>`).join('');
    body =
      '<ul>' +
      rows
        .map((r) => {
          if (r[0].startsWith('# ')) return `<li class="chart-group">${esc(r[0].slice(2))}</li>`;
          const w = at(num(r[1])).toFixed(1);
          const mark = type === 'bars' ? `<span class="chart-fill" style="--p:${w}"></span>` : `<span class="chart-stem" style="--p:${w}"></span><i class="chart-dot"></i>`;
          return `<li><span class="chart-label">${esc(r[0])}</span><span class="chart-track">${refMarks}${mark}<b class="chart-value">${v(num(r[1]))}</b></span></li>`;
        })
        .join('') +
      '</ul>';
  } else if (type === 'columns') {
    body =
      '<ul class="chart-cols">' +
      data
        .map((r) => `<li><span class="chart-box"><b class="chart-value" style="bottom:calc(${pct((num(r[1]) / max) * 100)} + 0.3em)">${v(num(r[1]))}</b><span class="chart-col" style="height:${pct((num(r[1]) / max) * 100)}"></span></span><span class="chart-label">${esc(r[0])}</span></li>`)
        .join('') +
      '</ul>';
  } else if (type === 'line') {
    const xs = data.map((r) => num(r[1]));
    const x0 = Math.min(...xs);
    const x1 = Math.max(...xs);
    const px = (x: number) => 8 + ((x - x0) / (x1 - x0)) * 84;
    const py = (y: number) => 100 - 18 - (y / max) * 70;
    const pts = data.map((r) => `${px(num(r[1])).toFixed(1)},${py(num(r[2])).toFixed(1)}`).join(' ');
    body =
      `<div class="chart-plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline points="${pts}" /></svg>` +
      data
        .map((r) => `<span class="chart-point" style="left:${px(num(r[1])).toFixed(1)}%;top:${py(num(r[2])).toFixed(1)}%"><i class="chart-dot"></i><b class="chart-value">${v(num(r[2]))}</b></span><span class="chart-x${num(r[1]) === x0 ? ' chart-x-first' : num(r[1]) === x1 ? ' chart-x-last' : ''}" style="left:${px(num(r[1])).toFixed(1)}%">${esc(r[0])}</span>`)
        .join('') +
      '</div>';
  } else {
    const px = (n: number) => 4 + ((n - min) / (max - min)) * 92;
    const step = opts.step ? num(opts.step) : (max - min) / 4;
    let ticks = '';
    for (let t = min; t <= max + 1e-9; t += step) ticks += `<span class="chart-tick" style="left:${px(t).toFixed(1)}%">${fmt(Math.round(t * 100) / 100)}</span>`;
    body =
      `<div class="chart-numline"><i class="chart-axis"></i>${ticks}` +
      data
        .map((r, i) => {
          const p = px(num(r[1]));
          const side = p > 80 ? 'end' : p < 20 ? 'start' : 'mid';
          // Подписи рядом не помещаются в один ряд: чередуем верх и низ и поднимаем каждую вторую пару
          return `<i class="chart-dot chart-pt" style="left:${p.toFixed(1)}%"></i><span class="chart-mark chart-${i % 2 ? 'below' : 'above'} chart-${side}" style="left:${p.toFixed(1)}%;--lift:${i > 1 ? 1 : 0}"><span>${esc(r[0])}</span><b>${v(num(r[1]))}</b></span>`;
        })
        .join('') +
      '</div>';
  }

  const legend = refs.map((r) => `<span class="chart-key"><i class="chart-ref"></i>${esc(r.label)}: ${v(r.value)}</span>`).join('');
  const note = [legend, opts.note ? esc(opts.note) : ''].filter(Boolean).join(' ');
  const summary = data.map((r) => `${r[0]}: ${v(num(r[type === 'line' ? 2 : 1]))}`).join('; ') + refs.map((r) => `; ${r.label}: ${v(r.value)}`).join('');
  return `<figure class="chart chart-${type}" role="img" aria-label="${esc(`${title}. ${summary}`)}"><figcaption>${esc(title)}</figcaption><div aria-hidden="true">${body}</div>${note ? `<p class="chart-note">${note}</p>` : ''}</figure>`;
}
