# Шаг 0. Завести поток (v3)

У каждой новой статьи есть `drafts/articles/<slug>/flow.json`. Это источник истины о состоянии, истории решений и связях между сырьём, `evidence-pack`, `brief.json`, статьёй, `review-pack`, reader round и публикацией. Не создавать статью вручную и не перескакивать состояния.

## Команды

```bash
npm run flow -- init <slug> --section <секция> [--source <файл>]
npm run flow -- status [slug]
```

`init` создаёт `drafts/articles/<slug>/input.md`, `drafts/articles/<slug>/flow.json` и `src/content/blog/<секция>/_sources/<slug>/brief.json`.

## Переходы и v3-пайплайн

| Откуда | Куда | Что нужно |
|---|---|---|
| `idea` | `research` | Сырьё и brief заведены; Researcher качает снимки и валидирует `evidence-pack.json` |
| `research` | `draft` | Чистый Writer пишет черновик с тегами `[Q#]`; `compile-brief` собирает чипы, `claims`, `beats`, `numbers` |
| `draft` | `review` | `voice-check --record`, независимый Reviewer проверяет `review-pack.md`, вызывает `approve-review` |
| `review` | `reader` | `npm run flow -- reader <slug>` (lean 4 агента по умолчанию) |
| `reader` | `ready` | `report.json`, валидная обложка, `apply-quality`, явный `approve` |
| `ready` | `published` | Только `npm run flow -- publish <slug>` |
| любое | `archived` | Причина записывается в историю |

Типовая цепочка:

```bash
npm run flow -- advance <slug> research
# Researcher: zero-token подбор OA-кандидатов -> source_archive.py -> evidence-pack.json
npm run flow -- discover <slug> --query "<запрос на английском>"
npm run flow -- evidence <slug>
npm run flow -- advance <slug> draft --title "Заголовок"
# Writer (чистый контекст по evidence-pack.md): текст с [Q1][Q2]
npm run flow -- compile-brief <slug>
npm run flow -- voice-check <slug> --record
# Параллельно: обложка SVG + review-pack
npm run flow -- review-pack <slug>
# Независимый Reviewer: сверяет ±500 зн. окна, ставит verified/supported
npm run flow -- approve-review <slug> --reviewer blog-reviewer
npm run flow -- advance <slug> review
npm run flow -- reader <slug> --model <модель>
# При необходимости одной ограниченной правки:
npm run flow -- compare <slug> --old-file drafts/articles/<slug>/r1-backup.md --mode lean
npm run flow -- apply-quality <slug>
npm run flow -- approve <slug>
npm run flow -- advance <slug> ready
```

`rehash` сбрасывает `review`, `humanizer` и `quality` в `pending`, если изменился `content_revision` (любая правка вне `quality_*` и `draft`). Для публикации нескольких готовых статей за одну сборку есть `npm run flow -- publish-batch <slug1> <slug2> ...`.

Полный протокол: `docs/article-flow.md`.
