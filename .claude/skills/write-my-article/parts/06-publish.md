# Шаг 10. Публикация

Только по явной просьбе («запушь», «публикуй»). Тогда из корня блога:

```bash
python3 .claude/skills/write-my-article/scripts/publish_gate.py \
  src/content/blog/<секция>/<файл>.md \
  src/content/blog/<секция>/_sources/<slug>/brief.json
npm run check 2>&1 | grep -E "errors"
npm run build 2>&1 | grep -E "page\(s\)|error"
npm run check:links 2>&1 | tail -2
git add src/content/blog/<секция>/<файл>.md
git commit -m "post: <заголовок статьи>"
git push origin master
```

Статья до этого момента остаётся в `draft: true`. Humanizer и ревью уже прогнаны, проверка `quality` имеет статус `pass` или `exception` с согласием автора, баллы записаны во frontmatter, хеши статьи, claims, evidence и снимков совпадают. Локальные снимки источников и их текстовые версии лежат рядом в `_sources/<slug>/sources/` и в Git не попадают. Изменение снимка переводит источник в `needs_review`, изменение статьи или claim ломает хеш и блокирует gate. Сборка без ошибок, ссылки без битых. После пуша GitHub Actions выкатывает сайт примерно за минуту. Ссылку дать в ответе: `https://blinov.monster/blog/<секция>/<файл>/`.

Локально Astro требует Node не ниже 22.23.4. Нужна другая версия, `npm i node@22 --prefix <временная папка>` и PATH на её `node_modules/.bin`.
