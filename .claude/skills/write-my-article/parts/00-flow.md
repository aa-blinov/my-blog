# Шаг 0. Завести поток

У каждой новой статьи есть `drafts/articles/<slug>/flow.json`. Это источник истины о состоянии, историю решений и связь между сырьём, brief, статьёй, reader round и публикацией. Не создавать статью вручную и не перескакивать состояния.

## Команды

Из корня блога:

```bash
# Сырьё можно передать файлом или заполнить input.md позже.
npm run flow -- init <slug> --section <секция> [--source <файл>]

# Очередь или один поток.
npm run flow -- status
npm run flow -- status <slug>
```

`init` создаёт:

- `drafts/articles/<slug>/input.md`;
- `drafts/articles/<slug>/flow.json`;
- `src/content/blog/<секция>/_sources/<slug>/brief.json` из шаблона.

Сырьё в `input.md` должно быть безопасным для публичного репозитория: заметки, тезисы, ссылки и пересказ, без секретов и приватных переписок.

## Переходы

| Откуда | Куда | Что нужно |
|---|---|---|
| `idea` | `research` | Сырьё и brief заведены |
| `research` | `draft` | Заголовок и черновик создаются |
| `draft` | `review` | Humanizer, `blog-review`, ссылки и claims проходят gate без quality |
| `review` | `reader` | `npm run flow -- reader <slug>` создаёт пакеты и manifest |
| `reader` | `ready` | Есть `report.json`, quality имеет `diagnostic` и `approved_by: author` |
| `ready` | `published` | Только `npm run flow -- publish <slug>` |
| любое | `archived` | Причина записывается в историю |

Переход выполняется так:

```bash
npm run flow -- advance <slug> research
npm run flow -- advance <slug> draft --title "Заголовок"
npm run flow -- advance <slug> review
npm run flow -- reader <slug> --model <модель>
npm run flow -- advance <slug> ready
```

`check` проверяет текущее состояние, `validate-all` проверяет все потоки. CI запрещает новую статью без flow или в состоянии до `ready`.

## Публикация

Только по явной просьбе автора:

```bash
npm run flow -- publish <slug>
```

Команда запускает publish gate на черновике, переводит `draft: true` в `draft: false`, повторно запускает gate, затем `npm run check`, `npm run build` и `npm run check:links`. При ошибке сборки статья и brief возвращаются в исходное состояние. Git commit и push команда не делает.

После пуша записать агрегированную обратную связь, когда накопится достаточно просмотров:

```bash
npm run flow -- feedback <slug> --views 100 \
  --depth-25 80 --depth-50 60 --depth-75 40 --depth-100 20 \
  --notes "Что заметил"
```

Полный протокол лежит в `docs/article-flow.md`.
