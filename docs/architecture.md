# Architecture

How `my-blog` is put together.

## The shape

The site is a static Astro 7 build with build-time offline book generation.
Content lives as Markdown files in three collections, one catch-all route renders
articles, folders, and virtual hubs, and GitHub Pages serves `dist/`. The only
server-side service is an optional standalone aggregate view counter under
`workers/views/`.

```
src/content/**.md
  -> three Zod-validated collections (blog, pages, notes)
  -> Astro static routes (catch-all blog, archive, search, book, feeds, txt, og)
  -> dist/
  -> scripts/build-books.py -> dist/book/ (PDF, Markdown, EPUB 3, FB2.zip, manifest)
  -> GitHub Pages
```

| Module | What it is responsible for |
| --- | --- |
| `src/content/blog/` | 589 published articles (70 myth debunks) across 5 active top-level sections and 8 series, plus 16 `about-<folder>.md` intros. |
| `src/content/pages/` | The home page (`main.md`) and the about page (`about-me.md`). |
| `src/content/notes/` | Short notes named after the UTC minute (`YYYY-MM-DD-HHMM.md`). |
| `src/content.config.ts` | The three collections, their glob loaders, and their Zod schemas. |
| `src/pages/blog/[...path].astro` | Catch-all route for every article, every non-empty folder, and the two virtual hubs (`science/body`, `science/myths`). |
| `src/pages/blog/index.astro` | The archive: monthly activity histogram, topic/series tree, and year/month chronology. |
| `src/pages/index.astro` | The home page: author byline, optional featured-series hero card, paginated chronological feed, and up to 3 latest notes. |
| `src/pages/search.astro`, `search-index.json.ts`, `search-lemmas.json.ts` | Client-side search page, full-text JSON index fetched on focus, and OpenCorpora lemma table built with `az`. |
| `src/pages/random.astro` | Random-article redirect page (`noindex`, excluded from sitemap). |
| `src/pages/book/index.astro` | The `/book/` offline book download page hydrated from `/book/book-manifest.json`. |
| `src/pages/txt.ts`, `src/pages/blog/[...path].md.ts`, `src/pages/[...path].txt.ts`, `src/pages/llms.txt.ts` | Plain-text index, per-article `.txt` / course `.md` exports, and `llms.txt` map. |
| `src/pages/og/[...path].png.ts`, `src/utils/og-image.ts` | Build-time `1200×630` SVG-to-PNG Open Graph preview cards. |
| `src/pages/notes/index.astro`, `src/pages/rss.xml.ts`, `src/pages/notes.xml.ts` | Notes feed and the two RSS feeds (articles with full HTML, notes). |
| `src/pages/404.astro` | Not-found page (`noindex`) with a link to search and archive. |
| `src/layouts/Layout.astro` | Shared shell, `<head>`, Open Graph / JSON-LD tags, pre-paint theme and font-size script, and PWA service-worker registration. |
| `src/components/` | `NavBar`, `Footer`, `ChronologyList`, `PostList`, `SeriesNav`, `Toc`, `ArticleFooter`, `SiteViews`, `RandomLogo`, `MindMap`, `Picker`, `Tools`, `Questionnaire`, `CourseQuiz`, `Icon`, `Arrow`. |
| `src/data/` | Registries and data files for `maps/`, `pickers/`, `tools/`, `questionnaires/`, and course quizzes. |
| `src/utils/` | Rules for series, covers, summaries, dates, reading time, charts, search matching, breadcrumbs, JSON-LD, and OG cards. |
| `src/scripts/` | Browser modules: `theme.js` (dual themes, font size, copy buttons, lazy Mermaid), `ref-tip.js` (chip/histogram tooltips), `read-progress.js`, `views.ts`. |
| `src/styles/global.css` | Visual system over Pico CSS (`@layer pico`). `DESIGN.md` and `.impeccable/design-full.md` hold the rules. |
| `public/covers/` | Convention-based `960×540` editorial covers (`535` `.svg` primary, `62` legacy `.webp`). |
| `public/sw.js`, `public/manifest.webmanifest`, `public/icons/` | PWA assets and offline caching strategy. |
| `scripts/` | Article-flow state machine, SVG cover check/packer, link checkers, book builder and validator, icon generator. |
| `workers/views/` | Optional standalone aggregate view and scroll-depth counter (no visitor identifiers). |
| `drafts/articles/` | Per-article production flows, raw inputs, Reader v2 manifests/answers/reports, and feedback. |
| `src/config.ts`, `astro.config.mts` | Site metadata, section titles/mappings, static output, sitemap filter, and 77 redirects. |

## Data flows

### From Markdown to pages

```
Markdown in src/content/blog/
  -> glob loader + Zod schema (src/content.config.ts)
  -> getStaticPaths in src/pages/blog/[...path].astro
     - one route per published article (drafts included in dev)
     - one route per non-empty folder (empty about-only folders omitted)
     - virtual hubs: science/body and science/myths
  -> branches on `kind` (article vs folder/hub)
  -> renders Markdown, headings, series nav, interactive blocks, covers, JSON-LD
  -> Layout.astro -> dist/
```

A schema failure stops the build and names the offending file.

### Lemmatized search

`/search/` ships every published article as a hidden `<li>` containing its
title, section, summary, and slug. Focusing `#site-search-input` lazily fetches
`/search-index.json` (stripped full text) and `/search-lemmas.json` (every word
form occurring in the articles mapped to its dictionary form via `az`, dropping
`PrefixUnknown` guesses). First-pass matches render immediately from the DOM,
and a second pass re-ranks once the texts arrive.
[src/utils/search-matching.ts](../src/utils/search-matching.ts) falls back to
Russian suffix stripping if the lemma table is absent, matches word starts
(whole words for 3-letter queries), and transliterates Cyrillic queries to match
Latin file names.

### Interactive blocks

Frontmatter keys (`map`, `picker`, `tools`, `questionnaire`, `courseQuiz`) are
looked up in registries under `src/data/` and rendered by the matching component
(`MindMap`, `Picker`, `Tools`, `Questionnaire`, `CourseQuiz`). A missing key in
`maps`, `pickers`, or `questionnaires` renders nothing without warning; `tools`
is currently wired to `'antidepressants'`.

### Convention-based editorial covers

[src/utils/covers.ts](../src/utils/covers.ts) checks `public/covers/` at build
time (`.svg` first, `.webp` fallback) by article slug or series folder name.
Because covers are discovered by path rather than frontmatter, adding or
updating art never invalidates `flow.json` or `brief.json` revision hashes.
`scripts/pack-cover.py` validates SVG structure, palette, safe zone, and
headless Chrome renders; `scripts/svg_cover_check.py` enforces pure-stdlib
checks inside `article_flow.py`.

### Offline book generation

`npm run build` runs `astro build` followed by
`python3 scripts/build-books.py --dist dist`. The builder generates parallel
WeasyPrint PDF chunks merged via PyMuPDF (editorial cover, article covers,
nested clickable TOC, section mini-TOCs, bookmarks, Russian hyphenation, clean
reading text without inline links, title verso, colophon), plus `EPUB 3`,
`FB2.zip`, `Markdown`, and `book-manifest.json`, cached in `.cache/books/`.
`scripts/test_build_books.py --dist dist` validates every output format and TOC
`GOTO` link.

### Article production flow

`scripts/article_flow.py` owns `drafts/articles/<slug>/flow.json` and guards
transitions from `idea` through `research`, `draft`, `review`, `reader`,
`ready`, and `published` (see [article-flow.md](article-flow.md)). CI runs
`validate-all --no-snapshots` and `check-new` against the base commit so added
articles without a completed flow or valid cover fail before deploy.

## Key decisions

- **One catch-all route for articles, folders, and virtual hubs.** A new
  article needs no route file; a new folder gets a page once it holds at least
  one published article. `science/body` unites `science/human-body/`,
  `science/environment/`, and `science/body-and-environment/`, while
  `science/myths` collects articles with `myth: true`.
- **Single centered reading column (`45em`).** Navigation moved from an old
  three-column sidebar into a single-row header (`NavBar.astro`) with a compact
  `Aa` popover (theme, 5 font sizes, mobile archive/notes links) and a quiet
  footer (`Footer.astro`).
- **Pre-paint theme and font scale.** An inline script in `Layout.astro` reads
  `localStorage['theme-v2']` (falling back to `prefers-color-scheme`) and
  `localStorage['font-size-v2']`, sets `data-theme`, `data-font`,
  `#meta-theme-color`, and the `js` class before first paint; `theme.js` reads
  the same keys afterward. Search stores its tab query in
  `sessionStorage['sidebar-search']`.
- **77 redirects in `astro.config.mts`.** Preserves bookmarks across the
  `dev/agent-*` moves, `MOVED_TO_MENTAL_HEALTH` (45 paths),
  `MOVED_TO_ENVIRONMENT` (7 paths), cross-section relocations, and 7 post-audit
  removals.
- **PWA caching rules in `public/sw.js`.** HTML is network-first with cache
  fallback; hashed `/_astro/*` assets and `/covers/*` are cache-first;
  cross-origin requests and `/book/*.{pdf,epub,fb2,zip,md,json}` bypass the
  worker. Replacing a published cover at the same URL requires bumping `CACHE`.
- **Intro files and service pages.** `about-<name>.md` supplies folder title
  and intro, stays out of lists/search/BlogPosting/`.txt` exports, and stays out
  of RSS when its folder is empty. `/search/`, `/random/`, and `404` pass
  `noindex`; the sitemap omits `/random/` and `/search/`.

## Boundaries

- **`src/content.config.ts`** owns the content schemas.
- **`src/utils/series.ts`** owns series detection, `about-*` filtering, and
  live-folder rules.
- **`src/utils/covers.ts`** owns cover discovery.
- **`src/components/`** owns rendering and receives data via props rather than
  mutating pipeline state.
- **`src/data/`** owns interactive block content and registries.
- **`src/scripts/`** owns browser-side behaviour (theme, font size, Mermaid,
  tooltips, progress bar, view counter).
- **`src/config.ts`** owns site metadata, fallback section titles, hub path
  mapping, and topic tones.
- **One optional external service.** There are no accounts, comments, forms, or
  behavioural analytics. Only `workers/views/` runs server-side, storing
  aggregate counts and four scroll-depth buckets per article without visitor
  identifiers.
