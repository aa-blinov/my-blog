# Шаг 10. Публикация

Только по явной просьбе («запушь», «публикуй»). Поток должен быть в состоянии `ready`.

```bash
set -euo pipefail
npm run flow -- publish <slug>
git add src/content/blog/<секция>/<файл>.md \
  src/content/blog/<секция>/_sources/<slug>/brief.json \
  public/covers/<секция>/<slug>.svg \
  drafts/articles/<slug>/flow.json \
  drafts/articles/<slug>/input.md \
  drafts/articles/<slug>/reader/
git commit -m "post: <заголовок статьи>"
git push origin master
```

`article_flow.py publish` (или `npm run flow -- publish-batch <slug1> <slug2> ...` для нескольких готовых статей за одну сборку) сначала запускает gate на черновике, затем меняет только `draft: true` на `draft: false`, обновляет ревизию в brief и хешах, повторно запускает gate и после этого выполняет `npm run check`, `npm run build` и `npm run check:links`. Если любая проверка падает, статья и brief возвращаются в исходное состояние, поток остаётся `ready`. Не менять `draft` вручную и не публиковать старым `publish_gate.py --finalize` в обход flow.

До финализации статья остаётся в `draft: true`. Humanizer, `blog-review` и внешние ссылки уже проверены. До человеческой калибровки проверка `quality` имеет статус `diagnostic`, `calibrated: false` и явное `approved_by: author`; после калибровки допустим `pass` с `calibrated: true`, а `exception` остаётся явным исключением автора. Каждая обязательная проверка в `brief.json` содержит `revision` текущей статьи; хеши статьи, claims, evidence и снимков совпадают.

Сборка и внутренние ссылки идут после финализации, иначе статья-черновик не попадает в маршруты и проверка ничего не доказывает. `set -euo pipefail` останавливает публикацию на первой ошибке; не пропускать команды через `grep` или `tail`, чтобы не скрыть код выхода.

Перед коммитом проверь, что обложка `public/covers/<секция>/<slug>.svg` нарисована по шагу `parts/09-cover.md` и типовому SVG-промпту из `docs/visual-identity.md`, прошла проверку через `python3 scripts/pack-cover.py --svg-stdin <секция>/<slug>` и `python3 scripts/pack-cover.py --verify-svg <секция>/<slug>` (viewBox `0 0 960 540`, палитра блога, чистый фон `#F7F4EC` по углам и полям, без текста) и просмотрена глазами. `article_flow.py` автоматически проверяет наличие и валидность `public/covers/<секция>/<slug>.{svg,webp}` при переходе в `ready` и при `publish`; файл обложки не меняет хеши в `flow.json` / `brief.json`.

Локальные снимки источников и их текстовые версии лежат рядом в `_sources/<slug>/sources/` и в Git не попадают. Изменение снимка переводит источник в `needs_review`, изменение статьи или claim ломает хеш и блокирует gate. Пакеты reader round также локальные; manifest, ответы и отчёт остаются в потоке.

После пуша GitHub Actions выкатывает сайт примерно за минуту. Ссылку дать в ответе: `https://blinov.monster/blog/<секция>/<файл>/`.

Локально используется Node 26.13.0. Нужна другая версия, `npm i node@26.13.0 --prefix <временная папка>` и PATH на её `node_modules/.bin`.
