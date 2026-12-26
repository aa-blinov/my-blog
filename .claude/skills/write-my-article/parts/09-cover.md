# Шаг 9а. Обложка статьи (обязательный шаг)

У каждой опубликованной статьи и серии блога есть обложка по пути `public/covers/<секция>/<slug>.svg` (поддерживаются также legacy-обложки `.webp`). Без валидной обложки конвейер `scripts/article_flow.py` не пропускает статью в состояния `ready` и `published`, а CI блокирует добавление новой статьи без обложки.

Обложка подхватывается автоматически в `src/utils/covers.ts` (сначала `.svg`, потом `.webp`). Саму статью и `brief.json` трогать не нужно, поэтому хеши ревизии в `flow.json` и `brief.json` не сбиваются.

## 1. Выбор визуальной метафоры

1. Прочитай готовый текст статьи и сформулируй одну конкретную физическую метафору главной мысли: бытовой предмет, разрез природного или анатомического объекта, спокойный архитектурный фрагмент, оптический или геометрический прибор, схема без подписей.
2. Посмотри соседние обложки в `public/covers/<секция>/` (при необходимости собери лист через `scripts/pack-cover.py --contact-sheet`), чтобы не повторять силуэт, ракурс и доминирующий цвет соседней статьи.
3. Избегай штампов: светящихся мозгов, шестерёнок в воздухе, лампочек над головой, человекоподобных роботов, неоновых потоков кода и скриншотов интерфейсов с текстом.

## 2. Генерация SVG по типовому промпту

Канонические правила и шаблон живут в `docs/visual-identity.md`. Используй этот готовый шаблон, подставив в `{SUBJECT_METAPHOR}` 2-3 конкретных предложения на английском:

```text
Draw ONE flat mid-century modern editorial print SVG illustration for blinov.monster (in the calm, intelligent spirit of Arzamas, The New Yorker, and Aeon).

Output ONLY raw valid SVG markup — no prose, no explanation, no markdown code fences:
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540" width="960" height="540">
  <rect x="0" y="0" width="960" height="540" fill="#F7F4EC"/>
  ...
</svg>

Strict rules (automated validator enforces every single one):
- First drawable element MUST be `<rect x="0" y="0" width="960" height="540" fill="#F7F4EC"/>`.
- Use ONLY these exact hex colors (case-insensitive):
  Canvas: #F7F4EC (edge-to-edge solid background)
  Paper shading: #F0ECE0, #EAE3D2, #D6CEBC
  Ink outlines: #2B3542
  Turquoise: #88B8BE (light #B7D4D8, dark #5A8E96)
  Terracotta: #C96A4A (light #DF9A82, dark #9E4B31)
  Ochre: #E2B86B (light #EED29A, dark #C39543)
  Sage: #78A27A (light #A7C4A8, dark #537C55)
- Use at least 3 distinct accent hues from turquoise/terracotta/ochre/sage/ink.
- Use flat matte fills (layered light/dark screenprint planes add depth with NO gradients).
- Outlines: stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round" with stroke-width="2.5" on outer contours and "1.4"-"1.8" on interior details.
- Safe zone: keep ALL drawn shapes comfortably inside x in [240, 720], y in [55, 485] (centered inside the 1:1 crop square with generous empty #F7F4EC margin on all four edges — NO frames, NO borders, NO corner blobs).
- Craftsmanship: use 28-65 thoughtful geometric primitives including smooth Bezier <path> curves (minimum 18 primitives and 4 <path> elements, target 10+ paths), overlapping planes, and subtle flat accents (echo arcs, dotted orbits, a flat #EAE3D2 or #D6CEBC ground oval beneath the subject) so it looks like a refined magazine spot illustration, NOT crude clipart.
- File size must stay between 1.5 KB and 45 KB (target 4-15 KB).
- Hard bans: NO <text>, <tspan>, <textPath>, letters, numbers, digits, <filter>, <linearGradient>, <radialGradient>, <image>, <script>, <foreignObject>, on* attributes, or external URLs.

Subject:
{SUBJECT_METAPHOR}
```

## 3. Проверка и сохранение

1. Структурная проверка и запись (отбрасывает `<text>`, градиенты, фильтры, чужие цвета, пустые файлы и примитивные квадраты):

```bash
python3 scripts/pack-cover.py --svg-stdin <секция>/<slug> < cover.svg
```

2. Пиксельная проверка в headless Chrome (углы, чистые поля `#F7F4EC`, заполненность центрального квадрата `1:1`):

```bash
python3 scripts/pack-cover.py --verify-svg <секция>/<slug>
```

3. Визуальный осмотр глазами:

```bash
python3 scripts/pack-cover.py --contact-sheet /tmp/cover-check.png --cols 1 <секция>/<slug>
```

Открой `/tmp/cover-check.png` и убедись, что композиция спокойная, хорошо читается как в `16:9` (в статье), так и в квадратном кропе `1:1` (в ленте на главной), без текста, рамок и обрезанных краёв. Если что-то не нравится, перерисуй и повтори шаги 1-3.

## 4. Серии и кэш сервис-воркера

- Если статья открывает новую серию из нескольких частей, сделай также обложку для самой папки серии: `public/covers/<папка-серии>.svg`.
- Не держи одновременно `<slug>.svg` и `<slug>.webp` — конвейер считает это дубликатом.
- Если заменяешь уже опубликованную обложку по тому же URL, подними `CACHE` в `public/sw.js`, чтобы старые посетители с офлайн-кэшем увидели новую картинку.
- В итоговом ответе назови путь к обложке, выбранную метафору и результат `scripts/pack-cover.py --verify-svg`.
