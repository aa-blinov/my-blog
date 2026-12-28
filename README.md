# blinov.monster

The personal site and blog of Alexander Blinov: long articles on software
engineering, language models, popular science, culture, and life, with a feed
of short notes between them. It is a static Astro 7 build published to GitHub
Pages, with every article stored as a Markdown file inside a folder.

[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Deploy](https://github.com/aa-blinov/my-blog/actions/workflows/deploy.yml/badge.svg)](https://github.com/aa-blinov/my-blog/actions/workflows/deploy.yml)

The site lives at [https://blinov.monster](https://blinov.monster). The
articles and interface are in Russian, and the documents in this repository are
in English.

---

## Quick start

```bash
npm install
npm run dev
```

The dev server comes up on http://localhost:4321. Node 26.13.0 or newer is
required (`engines.node` in `package.json`) and matches the CI and deploy
workflows.

To run the same site verification that CI runs:

```bash
npm run test:flow
npm run check:flow
npm run check
npm run build
npm run check:links
python3 scripts/test_build_books.py --dist dist
```

`npm run build` builds the static site into `dist/` and generates the offline
books into `dist/book/` (cached in `.cache/books/`). Use `npm run build:site`
for Astro only, `npm run build:books` for books only, and `npm run preview` to
serve `dist/`.

## What it does

- **589 published articles and 8 series** across `ai`, `dev`, `life`,
  `projects`, and `science` (with `70` myth debunks gathered onto
  `/blog/science/myths/` and body articles grouped on the virtual hub
  `/blog/science/body/`).
- **Quiet single-row navigation.** A dot-free `[Б]` monogram links home;
  desktop shows `Архив`, `Заметки` (when published), `Обо мне`, search (`/`),
  and the `Aa` popover. Mobile keeps 4 controls in the header and moves
  archive/notes links inside `Aa`.
- **Dual warm themes and reader controls.** Light («Тёплая бумага») and dark
  («Тёплый вечер») themes default to `prefers-color-scheme`, paired with five
  font sizes, both applied inline before first paint.
- **Unified editorial covers.** `597` convention-based `960×540` covers
  (`535` SVG primary, `62` legacy WebP) live in `public/covers/` and are
  validated by `scripts/pack-cover.py` (`docs/visual-identity.md`).
- **Full-text Russian search.** `/search/` matches titles, sections, file names
  (with Cyrillic-to-Latin transliteration), and full text using suffix stripping
  and an OpenCorpora lemma table built via `az` (`search-lemmas.json`).
- **Chronological archive.** `/blog/` displays a monthly activity histogram,
  topic tree, series links, and year/month chronology with cover thumbnails.
- **Series and courses.** A folder whose files carry `part` becomes a series
  with chapter ordering and previous/next links. `seriesKind: course` collapses
  `ai/llm-for-business/` into one entry in feeds and adds browser quizzes.
- **Interactive blocks inside articles.** The antidepressants series ships a
  radial map, constraint picker, doctor-question checklist, monitoring
  timeline, and combinations table; the joint hypermobility series starts with
  a 5PQ screen. Every statement links to a primary source.
- **Offline books (`/book/`).** Pre-built full-blog editions in `PDF` (with
  editorial cover, clickable nested TOC, section mini-TOCs, bookmarks, and
  colophon), `Markdown`, `EPUB 3`, and `FB2.zip`.
- **Plain-text, agent, and feed layers.** `/txt` and `/blog/<path>.txt` expose
  plain-text versions, `/llms.txt` lists them, `/rss.xml` and `/notes.xml`
  provide feeds, `/og/*.png` generates per-article preview cards, and
  `public/sw.js` adds offline PWA reading.
- **Reading aids.** Reading-progress bar, collapsible TOC on long reads, copy
  buttons on code blocks, Mermaid diagrams with a «Код» toggle, interactive
  `[N]` source-chip tooltips, inline data charts (`src/utils/chart.ts`), and
  `/random/` with a skippable `[Б]` logo transition.

## How it works

```
src/content/**.md -> collections -> catch-all & static routes -> dist/
                                 -> build-books.py -> dist/book/
                                 -> GitHub Pages
```

Three content collections are defined in
[src/content.config.ts](src/content.config.ts) with the glob loader and Zod
schemas: `blog` for articles and `about-<folder>.md` intros, `pages` for the
home page (`main.md`) and about page (`about-me.md`), and `notes` for short
notes named after the UTC minute.

[src/pages/blog/[...path].astro](src/pages/blog/[...path].astro) generates a
route per article, a route per non-empty folder, and the two virtual hubs
(`science/body` and `science/myths`), branching on `kind`. Intro files
(`about-*`) give each folder its Russian title and intro text while staying out
of article lists, archive counts, search, and `.txt` routes.

Editorial covers are discovered by slug in
[src/utils/covers.ts](src/utils/covers.ts) (`.svg` first, `.webp` fallback)
without editing article Markdown or `flow.json` hashes.

Browser scripts stay small:
[src/scripts/theme.js](src/scripts/theme.js) handles themes, font sizes, copy
buttons, and lazy Mermaid rendering;
[src/scripts/ref-tip.js](src/scripts/ref-tip.js) drives source-chip and archive
histogram tooltips;
[src/scripts/read-progress.js](src/scripts/read-progress.js) fills the reading
progress bar; and [src/scripts/views.ts](src/scripts/views.ts) calls the
optional standalone aggregate view counter under `workers/views/` (no visitor
identifiers).

## Configuration

Site metadata lives in [src/config.ts](src/config.ts):

| Key | What it does |
| --- | --- |
| `SITE` | Site title, description, author, contact links (`github`, `telegram`, `linkedin`), and canonical `url`. |
| `SECTION_TITLES` | Fallback Russian names for folders; folders with `about-<name>.md` take their title from that file. |
| `sectionPagePath()` | Maps the three body folders onto the `/blog/science/body/` hub. |
| `topicTone()` | Maps section slugs to pastel `.topic-chip--*` tones. |

[astro.config.mts](astro.config.mts) sets static output, sitemap filtering
(excluding `/random/` and `/search/`), Vite chunk limit for lazy Mermaid
chunks, and **77 redirects** preserving old paths across section moves and
post-audit removals.

Article frontmatter (`blog` collection in `src/content.config.ts`):

| Field | What it does |
| --- | --- |
| `title`, `date` | Required headline and UTC publication date. |
| `draft` | Optional (`false` by default); hides unfinished posts from production builds. |
| `summary` | Optional short blurb used in lists, meta descriptions, and OG cards. |
| `section` | Optional override for the folder path. |
| `part`, `partGroup` | Chapter number (marks folder as a series) and optional group heading. |
| `seriesKind` | `'course'` on a course intro collapses lessons to one feed entry. |
| `group` | Optional group heading on ordinary section pages. |
| `myth` | `true` includes the article on `/blog/science/myths/`. |
| `map`, `picker`, `tools` | Keys for interactive blocks in `src/data/` and `src/components/`. |
| `questionnaire`, `questionnairePosition` | Screening questionnaire key and placement (`start` / `end`). |
| `courseQuiz` | Quiz key for `ai/llm-for-business/` levels. |
| `quality_score`, `quality_read`, `quality_share`, `quality_status`, `quality_checked_at` | Reader v2 diagnostics synced with `brief.json`. |

Browser storage keys: `theme-v2` (`light` / `dark`) and `font-size-v2`
(`xs`..`xl`) in `localStorage`; `sidebar-search` in `sessionStorage` (keeps
the search query for the current tab).

## Development & article pipeline

```bash
npm run dev             # dev server on http://localhost:4321
npm run check           # astro check: types and templates
npm run build           # build static site + offline books into dist/
npm run build:site      # Astro static site only
npm run build:books     # offline book generator only (scripts/build-books.py)
npm run check:links     # verify internal links and #anchors in dist/
npm run check:external  # check external source URLs and write link-report.md
npm run test:flow       # article state machine, publish gate and Reader v2 tests
npm run check:flow      # validate every drafts/articles/<slug>/flow.json
npm run flow -- status  # inspect the article production queue
python3 scripts/pack-cover.py --audit --strict  # audit editorial covers
python3 scripts/test_build_books.py --dist dist # validate PDF/EPUB/FB2.zip/MD/JSON
npm run preview         # serve dist/
```

New articles go through the state machine in
[docs/article-flow.md](docs/article-flow.md) and the skill
[.claude/skills/write-my-article/SKILL.md](.claude/skills/write-my-article/SKILL.md),
starting with `npm run flow -- init`, passing review, Reader v2, and SVG cover
validation, and finalizing with `npm run flow -- publish` or `publish-batch`.

| Path | What it holds |
| --- | --- |
| `src/content/blog/` | 589 published Markdown articles (70 myths) in 8 series and sections, plus 16 `about-*.md` intros. |
| `src/content/pages/` | Home (`main.md`) and about (`about-me.md`) pages. |
| `src/content/notes/` | Short notes named after their UTC minute. |
| `src/content.config.ts` | Collection glob loaders and Zod schemas. |
| `src/pages/blog/[...path].astro` | Catch-all route for articles, folders, and virtual hubs. |
| `src/pages/blog/index.astro` | Archive with activity histogram, topic tree, and chronology. |
| `src/pages/search.astro`, `search-*.json.ts` | Client-side search, full-text index, and lemma table. |
| `src/pages/book/index.astro` | `/book/` offline book download page. |
| `src/pages/random.astro`, `txt.ts`, `llms.txt.ts` | Random redirect, plain-text index, and `llms.txt` map. |
| `src/pages/og/[...path].png.ts` | Build-time `1200×630` Open Graph preview cards. |
| `src/components/` | `NavBar`, `Footer`, `ChronologyList`, `PostList`, `RandomLogo`, `MindMap`, `Picker`, `Tools`, `Questionnaire`, `CourseQuiz`, etc. |
| `src/data/` | Structured data and registries for maps, pickers, tools, questionnaires, and quizzes. |
| `src/scripts/` | Theme, font size, Mermaid, copy buttons, tooltips, reading progress, view counter. |
| `src/utils/` | Series, covers, summaries, dates, charts, search matching, JSON-LD, OG images. |
| `src/styles/global.css` | Visual system over Pico CSS (`@layer pico`). |
| `public/covers/`, `public/sw.js`, `public/icons/` | Editorial SVG/WebP covers, PWA service worker, and icons. |
| `scripts/` | Article flow, link checkers, SVG cover validator/packer, book builder and tests, icon generator. |
| `workers/views/` | Optional standalone aggregate view and scroll-depth counter. |
| `drafts/articles/` | Per-article flow history, raw inputs, and Reader v2 artifacts. |
| `docs/` | [architecture.md](docs/architecture.md), [article-flow.md](docs/article-flow.md), [visual-identity.md](docs/visual-identity.md), [README.md](docs/README.md). |
| `DESIGN.md`, `PRODUCT.md`, `AGENTS.md` | Design tokens/rules, product truth, and agent context. |

## License

MIT, © Alexander Blinov. Use it, fork it, build something on it; do not
claim you made it. See [LICENSE](LICENSE).
