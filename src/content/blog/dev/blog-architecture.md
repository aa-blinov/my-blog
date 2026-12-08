---
title: "Три раздела, которых нет на сайте"
summary: "Как устроен этот блог: один маршрут на статьи и папки, разделы без статей, которые не получают страницы, интерактивный блок, который молча не рисуется при зелёной сборке, и настройки, которые применяются до первой отрисовки."
date: 2026-03-08T01:48:00Z
draft: false
quality_score: 8
quality_status: pass
quality_checked_at: "2026-12-08T15:35:00Z"
---

В папке с текстами этого блога восемь разделов. На сайте их пять. «Идеи», «База знаний» и «Менеджмент» лежат в репозитории, у каждого есть вводный текст, и ни у одного нет страницы<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/pages/blog/%5B...path%5D.astro" data-tip="Маршрут статей и разделов, файл [...path].astro в репозитории my-blog" aria-label="Источник 1: Маршрут статей и разделов, файл [...path].astro в репозитории my-blog">[1]</a></span>. Так задумано, и с этого места удобно рассказывать, как блог устроен.

## Файлы и один маршрут

Блог собирает Astro. Статьи это Markdown-файлы в `src/content/blog/`, главная и страница обо мне лежат в `src/content/pages/`, короткие заметки в `src/content/notes/`. У каждой коллекции есть схема: статья без заголовка или даты ломает сборку<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/content.config.ts" data-tip="Коллекции и их схемы, файл content.config.ts в репозитории my-blog" aria-label="Источник 2: Коллекции и их схемы, файл content.config.ts в репозитории my-blog">[2]</a></span>. На выходе получается статический HTML, его раздаёт GitHub Pages. Отдельно от него работает только счётчик просмотров, про него есть [свой текст](/blog/dev/view-counter/), как и про [поиск](/blog/dev/search-word-forms/).

Страницы статей и страницы разделов делает один файл, `src/pages/blog/[...path].astro`. Он перечисляет адреса для сборки: по одному на каждую статью и по одному на каждую папку. Дальше шаблон смотрит, что ему пришло, файл или папка<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/pages/blog/%5B...path%5D.astro" data-tip="Маршрут статей и разделов, файл [...path].astro в репозитории my-blog" aria-label="Источник 1: Маршрут статей и разделов, файл [...path].astro в репозитории my-blog">[1]</a></span>. Новой статье своя страница не нужна, а новый раздел получает её сам.

```mermaid
graph TD
    subgraph "Контент (Markdown)"
        Blog["src/content/blog/"]
        Pages["src/content/pages/"]
        Notes["src/content/notes/"]
    end

    subgraph "Сборка (Astro)"
        CC["Коллекции со схемами Zod"]
        Route["blog/[...path].astro: статьи и разделы"]
        Archive["blog/index.astro: архив"]
        Search["search.astro и search-index.json"]
        Static["Главная, обо мне, заметки"]
        Layout["Layout.astro: head, шапка, подвал"]
    end

    Blog --> CC
    Pages --> CC
    Notes --> CC

    CC --> Route
    CC --> Archive
    CC --> Search
    CC --> Static

    Route --> Layout
    Archive --> Layout
    Search --> Layout
    Static --> Layout

    Layout -->|Сборка| HTML[Статические HTML-файлы]

    subgraph "Развёртывание"
        HTML --> Web[GitHub Pages]
    end
```

## Раздел без статей

Вводный текст раздела живёт в файле `about-<папка>.md`. Из него раздел берёт русское название, а сам файл в списки статей и в поиск не попадает<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/utils/series.ts" data-tip="Что считается вводным файлом и какие папки живые, файл series.ts в репозитории my-blog" aria-label="Источник 3: Что считается вводным файлом и какие папки живые, файл series.ts в репозитории my-blog">[3]</a></span>.

Пока в папке нет ни одной статьи, маршрут пропускает и папку, и её вводный текст<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/pages/blog/%5B...path%5D.astro" data-tip="Маршрут статей и разделов, файл [...path].astro в репозитории my-blog" aria-label="Источник 1: Маршрут статей и разделов, файл [...path].astro в репозитории my-blog">[1]</a></span>. Иначе пустая страница ушла бы в sitemap и в поисковую выдачу, и человек из поиска нашёл бы там один абзац о том, что здесь когда-нибудь будет. Стоит положить в «Идеи» одну статью, и страница раздела появится при следующей сборке без единой правки в коде.

## Ключ, который не нашёлся

У нескольких статей под текстом стоит интерактивный блок: карта, подборщик, опросник. Статья подключает его строкой во frontmatter, например `questionnaire: gad7`. Данные лежат в `src/data/`, и у каждого вида блоков свой реестр<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/data/questionnaires/index.ts" data-tip="Реестр опросников, файл questionnaires/index.ts в репозитории my-blog" aria-label="Источник 4: Реестр опросников, файл questionnaires/index.ts в репозитории my-blog">[4]</a></span>. Схема проверяет только, что значение это строка<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/content.config.ts" data-tip="Коллекции и их схемы, файл content.config.ts в репозитории my-blog" aria-label="Источник 2: Коллекции и их схемы, файл content.config.ts в репозитории my-blog">[2]</a></span>. Маршрут ищет ключ в реестре и рисует блок, если нашёл<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/pages/blog/%5B...path%5D.astro" data-tip="Маршрут статей и разделов, файл [...path].astro в репозитории my-blog" aria-label="Источник 1: Маршрут статей и разделов, файл [...path].astro в репозитории my-blog">[1]</a></span>.

Если не нашёл, ничего не происходит. Опечатка в ключе даёт статью без блока, без предупреждения и с зелёной сборкой. Поэтому порядок один: сначала ключ в реестр, потом в статью. С набором инструментов строже: маршрут сравнивает его ключ с единственным значением `antidepressants`, и второму набору понадобится правка в самом маршруте.

## До первой отрисовки

Настроек чтения две: размер шрифта и цвет акцента. Обе лежат в `localStorage`, их читает и пишет модуль с кнопками<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/scripts/theme.js" data-tip="Размер шрифта и акцент, файл theme.js в репозитории my-blog" aria-label="Источник 5: Размер шрифта и акцент, файл theme.js в репозитории my-blog">[5]</a></span>. Модуль срабатывает, когда страница уже может быть нарисована, поэтому в `<head>` стоит маленький встроенный скрипт. Он читает те же два ключа и ставит атрибуты на `<html>` раньше первой отрисовки<span class="ref-run"><a class="ref" href="https://github.com/aa-blinov/my-blog/blob/master/src/layouts/Layout.astro" data-tip="Общий шаблон страницы и встроенный скрипт в head, файл Layout.astro в репозитории my-blog" aria-label="Источник 6: Общий шаблон страницы и встроенный скрипт в head, файл Layout.astro в репозитории my-blog">[6]</a></span>.

Ключи в двух файлах должны совпадать буква в букву. Разойдутся, и страница нарисуется в среднем размере, а потом перескочит в сохранённый. Тема в настройки не входит: тёмная прописана прямо в разметке, и читать её из хранилища незачем.

Пять разделов на сайте, восемь в папке. Разница между ними в одной статье на каждый.
