# Шаг 10. Публикация

Только по явной просьбе («запушь», «публикуй»). Тогда из корня блога:

```bash
npm run check 2>&1 | grep -E "errors"
npm run build 2>&1 | grep -E "page\(s\)|error"
npm run check:links 2>&1 | tail -2
git add src/content/blog/<секция>/<файл>.md
git commit -m "post: <заголовок статьи>"
git push origin master
```

Humanizer и ревью уже прогнаны. Сборка без ошибок, ссылки без битых. После пуша GitHub Actions выкатывает сайт примерно за минуту. Ссылку дать в ответе: `https://blinov.monster/blog/<секция>/<файл>/`.

Локально Astro требует Node не ниже 22.23.4. Нужна другая версия, `npm i node@22 --prefix <временная папка>` и PATH на её `node_modules/.bin`.
