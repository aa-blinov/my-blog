// Столбчатые графики из статей рисуются обычным HTML, без Mermaid. Автор по-прежнему
// пишет их как ```mermaid с xychart-beta: источник остаётся прежним, а на странице вместо
// SVG выходит список строк с подписью, столбиком и числом. Подменяет их theme.js.
// Зачем: Mermaid подписывает столбцы числами разного кегля, не берёт акцент банки
// без скрипта и тянет отдельный чанк ради одной картинки.
const UNITS: Record<string, string> = { '%': '%', 'ккал': ' ккал', 'ppm': ' ppm', 'лет': ' лет', 'дней': ' дн.' };

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = (n: number) => String(n).replace('.', ',');

function parse(source: string) {
  const lines = source.trim().split('\n').map((l) => l.trim());
  if (!/^xychart-beta\b/.test(lines[0])) return null;
  const title = /^title\s+"(.*)"$/m.exec(lines.join('\n'))?.[1] ?? '';
  const labels = /^x-axis\s+\[(.*)\]$/m.exec(lines.join('\n'))?.[1];
  const bars = /^bar\s+\[(.*)\]$/m.exec(lines.join('\n'))?.[1];
  const unit = /^y-axis\s+"([^"]*)"/m.exec(lines.join('\n'))?.[1] ?? '';
  if (!labels || !bars) return null;
  const names = [...labels.matchAll(/"([^"]*)"/g)].map((m) => m[1]);
  const values = bars.split(',').map((v) => Number(v.trim()));
  if (names.length !== values.length || values.some((v) => !Number.isFinite(v))) return null;
  return { title, names, values, unit };
}

export function chartHtml(source: string): string | null {
  const chart = parse(source);
  if (!chart) return null;
  const { title, names, values, unit } = chart;
  // Проценты мерим по сотне, остальное по самому длинному столбцу. Нулевая база всегда:
  // обрезанная ось на столбцах врёт о соотношении
  const scale = unit === '%' ? 100 : Math.max(...values);
  const suffix = UNITS[unit] ?? '';
  const summary = names.map((n, i) => `${n}: ${fmt(values[i])}${suffix}`).join('; ');
  const rows = names
    .map((name, i) => {
      // Самый длинный столбец занимает 82% строки: справа остаётся место под число
      const width = Math.max((values[i] / scale) * 82, 0.8).toFixed(1);
      return `<li><span class="bars-label">${esc(name)}</span><span class="bars-track"><span class="bars-fill" style="width:${width}%"></span><b class="bars-value">${fmt(values[i])}${suffix}</b></span></li>`;
    })
    .join('');
  return `<figure class="bars" role="img" aria-label="${esc(`${title}. ${summary}`)}"><figcaption>${esc(title)}</figcaption><ul aria-hidden="true">${rows}</ul></figure>`;
}
