---
name: write-my-article
description: "Написать статью для блога aa-blinov в его авторском голосе: из транскрипции (надиктовка, запись звонка, поток мыслей) или из темы и вопроса. Ведёт по шагам, подбирает форму рассказа под материал и следит, чтобы статьи не повторяли друг друга по началу, структуре и концу. Использовать, когда просят «новую статью», «напиши статью», «сделай статью для блога», «сделай статью из транскрипции», «напиши в моём стиле», «оформи надиктовку в пост», «статья для блога», «write my article», «напиши научпоп про…»."
---

# Статья в моём стиле (v3, разделённый конвейер)

Статья это одна мысль, рассказанная формой, которую выбирает материал. Одинаковая форма у соседних статей считается браком так же, как выдуманный факт.

Ориентир научпопа: энциклопедия Ликума «Всё обо всём» (`parts/vse-obo-vsem.md`). Голос в `blinov-voice`, источники в `blog-sources`, вычитка в `blog-humanize`, независимая проверка в `blog-review`. Репозиторий блога: `$BLOG_REPO`, по умолчанию `/home/ubuntu/pet/my-blog`.

## Порядок v3

| Шаг | Роль / действие | Файл / команда |
|---|---|---|
| 0 | Завести поток (`input.md`, `flow.json`, `brief.json`) | `parts/00-flow.md`, `npm run flow -- init <slug> --section <секция>` |
| 1–4а | **Researcher**: сначала собрать OA-кандидатов почти бесплатно через `discover` (`paper-search-mcp` CLI) или MCP `paper-search-mcp` (`search_papers`, `search_pubmed`, `search_arxiv` и т. д.), выбрать 3–6 лучших открытых источников (лишнее в `dropped_sources`), скачать снимки (`source_archive.py`), заполнить `evidence-pack.json` (`reader_stake`, `second_turn`, `why_link`, дословные `Q1..Qk` с обязательными `limits`), провалидировать | `parts/01-extract.md`, `parts/02-type.md`, `parts/04-interest.md`, `parts/08-what-wins.md`, `npm run flow -- discover <slug> --query "<en query>"`, `npm run flow -- evidence <slug>` |
| 5 | **Writer (чистый контекст)**: получает только `evidence-pack.md`, `fingerprint.py --include-drafts` и короткие правила (`05-checks.md`, `08-what-wins.md`, выбранная форма). Собирает 2 плана, пишет с тегами `[Q#]` | `parts/03-diversify.md`, `parts/forms/`, `parts/openings-endings.md` |
| 6 | Автокомпиляция: `[Q#]` → HTML-чипы `[N]`, `claims`, `beats`, `numbers` (с авто-подстановкой `source_value`), перенос неиспользуемых источников в `dropped_sources`, `rehash` | `npm run flow -- compile-brief <slug>` |
| 7 | Проверка чипов, голоса, мобильной читабельности и humanizer-ru; запись статуса `humanizer` при отсутствии ошибок | `parts/05-checks.md`, `npm run flow -- voice-check <slug> --record` |
| 8 | **Параллельно**: (а) `review-pack` + независимый **Reviewer** (сверяет `±500`-знаковые окна, ставит `verified`/`supported`, если правил прозу — повторяет `voice-check --record`, затем `approve-review`); (б) обложка SVG `960×540` | `npm run flow -- review-pack <slug>`, `npm run flow -- approve-review <slug> --reviewer <имя>`, `parts/09-cover.md` |
| 9 | **Lean Reader v2** (4 агента: `novice`/`dev`/`sharer` Pass A, `critic` Pass B до 5 дефектов). `checklist_flags` считает только явные `no`. При настоящем `high` или `share < 5.5` / `read < 6.5` — одна ограниченная правка (≤+10% слов), независимое повторное ревью и слепой `compare --old-file` (оставляем R2 только при `consistent_new > consistent_old`) | `parts/reader-round-v2.md`, `npm run flow -- reader <slug>`, `npm run flow -- compare <slug> --old-file <r1>` |
| 9а | Запись диагностики (без авто-`approved_by`) и отдельное явное одобрение автора, переход в `ready` | `npm run flow -- apply-quality <slug>`, `npm run flow -- approve <slug>`, `npm run flow -- advance <slug> ready` |
| 10 | `publish` или `publish-batch` (только по явной просьбе автора); Git commit/push отдельно | `parts/06-publish.md` |

## Инварианты целостности

- Любая правка прозы (не считая `quality_*` и `draft`) меняет `content_revision`. При `rehash` проверки `review`, `humanizer` и `quality` сбрасываются в `pending`.
- `apply-quality` оставляет `approved_by: null`, пока не вызван явный `approve` (или `--approve`).
- `approve-review` требует `verified` у всех источников и `supported` у всех `claims`.
- Обложка `public/covers/<секция>/<slug>.svg` проверяется через `scripts/pack-cover.py --verify-svg` и просматривается глазами; Markdown и хеши не меняет.

## В ответе

1. Путь к файлу, тип, секция, `brief.json` и `flow.json`.
2. Форма, начало и конец (и чем отличаются от соседей по отпечаткам).
3. Кратко `reader_stake`, `second_turn`, `why_link` и что ушло в `dropped_sources`.
4. Результат `voice-check`/humanizer, независимого ревью, Reader v2 (`lean`/`full`), `compare` (если был) и publish gate.
5. Путь к обложке SVG, метафора и итог `pack-cover.py --verify-svg`.
