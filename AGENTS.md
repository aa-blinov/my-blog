# AGENTS.md — agent context for `my-blog`

The static site behind blinov.monster: the personal blog of Alexander Blinov,
written in Russian, built with Astro 7 and published to GitHub Pages. Articles,
the home page and the short notes are Markdown files in three content
collections. The navigation lives in the header: the archive page groups the
files by topic and by date, and a dedicated search page filters them.

This file is what you need to work on the project without reading all of it.

## Writing articles

When the user asks for a new article, an article from a transcript, an article
on a topic, or a rewrite of an existing article, automatically use
`.claude/skills/write-my-article/SKILL.md` and the full article flow in
`docs/article-flow.md`. The user does not need to mention the skill or the flow.
Start with `npm run flow -- init`, move through the required states (including a
validated SVG cover per `.claude/skills/write-my-article/parts/09-cover.md`
before `ready`), and stop at `ready` unless the user explicitly asks to commit,
push or publish. Do not create or publish a new article by hand.

## Run / build / test

```bash
npm install      # install
npm run dev      # dev server on http://localhost:4321
npm run check    # astro check: types and templates
npm run build    # the static site into dist/ plus generated books in dist/book/
npm run build:site      # Astro static site only (skips book generation)
npm run build:books     # generate offline books into dist/book/ (cached in .cache/books/)
python3 scripts/test_build_books.py --dist dist  # validate generated PDF/EPUB/FB2.zip/MD/JSON
npm run check:links     # internal links and #anchors of dist/, fails on any miss
npm run check:external  # external links, writes link-report.md, fails on 404/410/dead domain
npm run test:flow       # article state machine, publish gate and Reader v2 tests
npm run check:flow      # validate every drafts/articles/<slug>/flow.json
npm run flow -- status  # article production queue
npm run flow -- publish-batch <slug1> <slug2> ...  # finalize multiple ready articles with one build
npm run review:stand -- --out reports/review-rounds/round-01  # capture 20-frame visual/telemetry review stand from dist/
npm run check:review-skill  # validate .claude/skills/blog-review-rounds/
python3 -m venv .venv && .venv/bin/pip install -r scripts/humanizer-requirements.txt  # once: deps of the humanizer-ru scanner; run its scan.py with .venv/bin/python
npm run preview  # serve dist/
```

`npm run test:flow` covers the article state machine, publish gate and Reader v2.
`npm run check` type-checks the templates and `npm run build` is the check that
matters, because the content is part of the build: a broken frontmatter or a
missing article shows up there and nowhere else. CI and deploy run the flow
tests, `validate-all --no-snapshots`, `check-new`, `npm ci`, `npm run check`,
`npm run build`, `npm run check:links`, and `python3 scripts/test_build_books.py --dist dist`
on Node 26.13.0, so a broken link between articles, a broken book artifact, or a
new article without a completed flow stops the deploy. The `links` workflow checks the external links every Monday and keeps
one issue, «Мёртвые ссылки в статьях», open while any source answers 404, 410
or has lost its domain; a 403 or a timeout is reported but does not count,
because journals and news sites answer scripts that way.

## Where things live

| Path | What it holds |
| --- | --- |
| `src/content/blog/` | 781 published articles across 8 series and folders, plus `about-<folder>.md` intros. |
| `src/content/pages/` | The home page (`main.md`) and the about page (`about-me.md`). |
| `src/content/notes/` | The short notes, one file per note, named after the UTC minute. |
| `src/content.config.ts` | The three collections, their glob loaders and their Zod schemas. |
| `src/pages/blog/[...path].astro` | One route for every article and every folder. Both come out of the same template. |
| `src/pages/blog/index.astro` | The archive: a topic tree (sections, series, science subfolders) above a year-and-month chronology. |
| `src/pages/search.astro`, `src/pages/search-catalog.json.ts`, `src/pages/search-shards/[shard].json.ts`, `src/utils/search-shards.ts` | The search page, its static catalog JSON, and the 1st-letter sharded v4 lemmatized index downloaded on demand per query. |
| `src/pages/random.astro` | The random-article page: picks a published article and replaces the address; out of the sitemap. |
| `src/scripts/read-progress.js` | The reading-progress line and article-only `IntersectionObserver` next-article prefetch on article pages; does nothing when the element is absent. |
| `src/components/MindMap.astro`, `Picker.astro`, `Tools.astro`, `Questionnaire.astro`, `InteractiveDiagram.astro` | The interactive blocks and their browser-side controllers. |
| `src/data/` | The data behind those blocks, one file per block (including slug-keyed `diagrams.ts`), with a registry per kind. |
| `src/scripts/theme.js` | The light/dark theme switcher (`theme-v2`), the font size (`font-size-v2`), copy buttons, and synchronous pre-rendered Mermaid SVG swapping from `#mermaid-prerendered`. |
| `src/layouts/Layout.astro` | The shared head: preloaded fonts, inline pre-paint script for dual themes (`data-theme="light"|"dark"`), font size, and `#meta-theme-color`, Open Graph and Twitter Card tags, canonical link. |
| `src/scripts/ref-tip.js` | The shared styled tooltip: the source behind a reference chip and the archive histogram counts. |
| `src/utils/search-matching.ts` | Search word matching: Russian suffix stripping, stop words, shard key helpers, front-coding, and incremental irregular lemma merging. |
| `src/utils/series.ts` | What counts as a series, what counts as an intro file, which folders have an article to show. |
| `src/utils/date.ts` | Dates, sorting, the reading time, the note anchor. |
| `src/config.ts` | The site metadata, the Russian names of the folders, the mapping of the three body folders onto the body hub. |
| `src/pages/og/[...path].png.ts`, `src/utils/og-image.ts` | The link preview image of every article and the shared one, `/og/default.png`, drawn as SVG and rendered to PNG at build time. |
| `src/utils/json-ld.ts`, `src/pages/llms.txt.ts`, `public/robots.txt` | The SEO and agent layer: schema.org JSON-LD (BlogPosting with the article's sources as `citation`, BreadcrumbList, WebSite and Person), the `llms.txt` map that links every article's `.txt` version, and the crawl rules. |
| `public/covers/`, `src/utils/covers.ts` | Convention-based `960×540` editorial covers (`.svg` primary, legacy `.webp` fallback) discovered automatically by slug without editing article Markdown or `flow.json` hashes. |
| `docs/visual-identity.md`, `scripts/pack-cover.py` | Standardized editorial SVG prompt template, SVG structural/Chrome validator, legacy WebP packer, audit tool, and Chrome contact-sheet builder. |
| `src/pages/book/index.astro` | The `/book/` offline book page: full-blog downloads (`PDF`, `EPUB`, `FB2.zip`, `Markdown`) plus per-series `EPUB`/`PDF` mini-books. |
| `scripts/build-books.py`, `scripts/test_build_books.py`, `scripts/book-requirements.txt` | Build-time book generator (full blog WeasyPrint/PyMuPDF PDF, EPUB 3, FB2.zip, Markdown, plus per-series `series/<slug>.{epub,pdf}` mini-books and manifest JSON) and artifact validator; cached in `.cache/books/`. |
| `public/sw.js`, `public/manifest.webmanifest`, `public/icons/` | The PWA: install as an app and read opened pages offline (bypasses `/book/*.{pdf,epub,fb2,zip,md,json}`). `scripts/make-icons.mjs` redraws the PNG icons from the logo. |
| `scripts/` | The internal and external link checkers, read-depth report, `prerender-mermaid.py`, and article-flow state machine. |
| `drafts/articles/` | One directory per article flow: raw input, `flow.json`, Reader v2 artifacts and feedback. |
| `docs/article-flow.md` | The full article production protocol and CI contract. |
| `astro.config.mts` | The static output, the sitemap, the redirects. |
| `src/styles/global.css`, `src/styles/reset.css`, `src/styles/fonts.css`, `src/styles/*.css` | The visual system over a minimal `@layer base` reset (`reset.css`) with committed subsetted `cyrillic`+`latin` variable fonts (`src/assets/fonts/`, `scripts/subset-fonts.py`) and per-widget stylesheets loaded only on routes that use them (`mermaid.css`, `chart.css`, `diagram.css`, `antidepressants-map.css`, `mindmap.css`, `picker.css`, `tools.css`). `DESIGN.md` holds the rules behind it. |
| `.claude/skills/` | Skills for writing articles (`write-my-article`), notes (`write-my-note`), and running simulated-reader UX review loops (`blog-review-rounds`). Read the relevant skill before using it. |

## Traps

- **A new article must have a completed flow.** `scripts/article_flow.py` owns
  the states in `drafts/articles/<slug>/flow.json`. Do not create or publish a
  new article by hand: start with `npm run flow -- init`, move through the states,
  and publish with `npm run flow -- publish`. CI rejects added articles without
  a flow or before `ready`.
- **The catch-all route serves folders as well as files.** `getStaticPaths`
  returns a route per article and a route per folder, and the component
  branches on the `kind` prop. A new article needs no page file. A new folder
  gets a page for free once it holds an article, and that page is where the
  intro text and the list of articles go. A folder with only its
  `about-<name>.md` gets no page at all, and neither does the intro file: an
  empty section would land in the sitemap and in search results.
- **A file called `about-<name>.md` carries the intro of its folder rather
  than being an article.** `isAbout()` in `src/utils/series.ts` matches on the
  name prefix. Such a file stays out of the archive, out of the article lists
  and out of the search results. It stays in the RSS feed — unless its folder
  holds no article: the feed drops the intro of an empty folder. A folder
  takes its Russian title from this file, with the `: Об этой секции` suffix
  cut off.
- **A series is a folder where at least one article carries `part`.** Nothing
  marks the folder itself. `getSeries()` returns null when no article in it
  has `part`, and the folder behaves as an ordinary section. The "part N of M"
  line counts the articles with `part` in that folder, drafts excluded.
- **The body hub is a page without a folder.** `science/body` does not exist
  in the content. `getStaticPaths` adds it by hand, and the route branches on
  `isBodyHub`: it lists the direct articles of `science/human-body/`, the
  articles of `science/environment/` («Тело в разных условиях») and the
  parts of the `science/body-and-environment/` series on one page. The folder
  page of `science` replaces the three body subgroups with a link to the hub,
  and `sectionPagePath()` in `src/config.ts` maps all three body folders onto
  `science/body` in breadcrumbs and search results.
- **`group` sorts an ordinary section into headed groups.** An article with
  `group: "…"` in its frontmatter is listed under that heading on its folder
  page; the group with the newest article comes first and ungrouped articles
  go last. The address does not change. In a series `partGroup` does the same
  job and `group` is ignored.
- **The myths page is a hub without a folder too.** A myth article stays in
  its topic folder and carries `myth: true` in its frontmatter;
  `getStaticPaths` adds `science/myths` when at least one such article is
  published, the route lists them by date on `isMythsHub`, the folder page of
  `science` shows a link card to it, and the archive adds it to the science
  topics. An article without the flag never shows up there, whatever its title.
- **A `map`, `picker` or `questionnaire` key that misses the registry renders
  nothing.** The route tests `maps[entry.data.map]`,
  `pickers[entry.data.picker]` and `questionnaires[entry.data.questionnaire]`,
  and a key with no entry in the registry under `src/data/` produces no block,
  no warning and a green build. A new key goes in the registry first.
- **The `tools` block is hard-coded to one key.** The route tests
  `entry.data.tools === 'antidepressants'`. A second tools set needs a change
  in the route as well as a data file.
- **The search page filters on demand with 1st-letter shards.**
  `src/pages/search.astro` fetches the compact catalog from `/search-catalog.json`
  (`src/pages/search-catalog.json.ts`, no summaries in HTML, cross-letter irregular map).
  Full-text postings and irregular lemmas live in static 1st-letter ASCII shards (`/search-shards/<key>.json`,
  built once per build by `src/utils/search-shards.ts`), fetched only for the
  query's letters (including cross-letter suppletive lemmas like `людей` → `человек`).
  Top-10 `.txt` excerpts hydrate via `requestIdleCallback`; rows 11+ hydrate via
  `IntersectionObserver`. The page is useless without JavaScript, so the field,
  the status line and the results carry `needs-js`, and the `noscript` block links
  to the archive.
- **Search matches words, not only raw substrings.** A query matches a title,
  a section, a summary or the full text as a substring that starts a word,
  and by words: `src/utils/search-matching.ts` strips common Russian
  suffixes and drops stop words, so «сахаром» finds «сахар». Suffix stripping
  cannot see fleeting vowels, so the build also writes per-shard irregular lemma
  tables (`v2` inside `/search-shards/*.json`) plus a tiny cross-letter
  map inside `/search-catalog.json` built with `az` (OpenCorpora), which is how «сна» and
  «сне» find «сон» and «людей» finds «человек». Only irregular forms that occur
  in the articles are stored. Guesses that cut an unknown prefix
  (`PrefixUnknown`) are dropped, or the surname Уилсон would read as «сон». The
  page works with suffix stripping if shards fail to load. A substring in the middle of a
  word does not count, or «сон» would find «Олсон», and a query of three
  letters matches only a whole word, or «сна» would find «сначала». Within a
  rank, the article with more matching words comes first. A Cyrillic query
  also becomes Latin for the file names, matched against the start of each
  part of the name.
- **The search query lives in session storage.** The key is `sidebar-search`,
  a name left over from the old sidebar. The query survives a reload in the
  same tab and is gone in the next one.
- **The theme and font size are applied before the first paint.** An inline
  script in the head of `Layout.astro` reads `theme-v2` (falling back to
  `prefers-color-scheme`) and `font-size-v2`, sets `data-theme`, `data-font`,
  and `#meta-theme-color`, and `src/scripts/theme.js` reads the same keys a
  moment later. When the two disagree the page flashes. The column width is
  fixed at `45em` for every page so the header and the text share one edge;
  stale `theme`, `flavor`, and `reading-width` keys are ignored. The inline
  script also sets the `js` class: JS-only header controls and the search page
  stay hidden without it.
- **Covers are discovered by path convention and required for `ready`/`published`.**
  `src/utils/covers.ts` maps articles to `public/covers/<slug>.{svg,webp}`
  (checking `.svg` first) and series to `public/covers/<series-folder>.{svg,webp}`
  without editing `.md` files (preserving `flow.json` / `brief.json` hashes).
  `scripts/article_flow.py` validates cover presence and pure-stdlib SVG rules
  (`scripts/svg_cover_check.py`) on `ready`, `published`, and `check-new`.
  `public/sw.js` caches `/covers/*` cache-first, so replacing an existing
  published cover URL requires bumping `CACHE` in `public/sw.js`.
- **Pico overrides variables inside `<button>`, `<a>`, and `[role="group"]`.**
  Always use `var(--app-ink)` or `var(--app-contrast)` instead of
  `--pico-color` inside `<button>`, `var(--app-bg)` instead of
  `--pico-background-color` inside filled `<a>` links, and reset `margin: 0`
  on custom `[role="group"]` flex rows.
- **The section names come from two places.** `SECTION_TITLES` in
  `src/config.ts` is the fallback list; a folder with an `about-<name>.md`
  takes its title from that file. A folder missing from both shows the raw
  slug, which is how a forgotten translation surfaces. A series name reaches
  the section line and the search results only through `getSeriesTitles()`
  in `src/utils/series.ts`: a caller of `getArticleSections()` that skips it
  falls back to the list.
- **The redirects live in `astro.config.mts` (77 total).** The nine old
  `dev/agent-*` addresses, the old map of the antidepressants series, the old
  place of the article that moved from `ideas` to `life`, the old
  `whisper-local-windows` address of the Lazy to Text article, the old
  `stress-you-stop-noticing` article, merged into the one on chronic stress,
  the purring article, moved from `science/mind` to `science/animals`, the
  QWERTY and @ articles, moved from `dev` to `science/tech`, the cats article
  (`science/mind` to `science/animals`), the duty-free article (`science/travel`
  to `science/mind`), every page listed in `MOVED_TO_MENTAL_HEALTH` (45 paths):
  the clinical articles and the two series that left `science/mind` for
  `science/mental-health`, every page in `MOVED_TO_ENVIRONMENT` (7 paths),
  which left `science/human-body` for `science/environment`, and 7 post-audit
  hidden-article redirects pointing back to their parent sections.
  A changed path needs a redirect there, because that is where the bookmarks
  of other people point.
- **A note carries its identity in the file name.** The file name, the `date`
  in the frontmatter and the anchor on the page have to be the same minute in
  UTC, `2026-09-25-1430` in all three. The anchor comes from `noteAnchor()`.
- **A note has no title.** The schema of the `notes` collection holds `date`
  and `draft` and nothing else. The feed turns the first words of the text
  into a title.
- **The reading time is an estimate.** `readingMinutes()` in
  `src/utils/date.ts` strips code blocks, links and HTML, counts the words
  and divides by 180, a rate for Russian.

- **The service worker caches what the visitor has opened.** `public/sw.js`
  takes HTML from the network first and falls back to the cache, so an edited
  article arrives at once; files under `/_astro/` carry a hash and are
  cache-first. Cross-origin requests, the view counter among them, never go
  through it. A change to the worker logic that must reach old visitors
  needs a new `CACHE` name. The registration sits in `Layout.astro` and
  needs a secure context, so it works on https and on localhost.

- **Service pages are `noindex`.** `Layout.astro` takes a `noindex` prop; search,
  the random page and the 404 pass it, and the sitemap filter in
  `astro.config.mts` leaves the first two out. A new service page needs both.
  Intro files (`about-*`) get no BlogPosting markup and no `.txt` alternate,
  because the text route has no page for them; `check:links` fails on the
  alternate otherwise.
- **The sources in the markup come from the chips.** `citations()` in
  `json-ld.ts` reads `a.ref` from the rendered article, so an article that
  mixes chips with inline links exposes only the chips. `llms.txt` is advisory
  and no major crawler is confirmed to read it; it costs one route and
  stays, but `robots.txt` and the sitemap carry the real weight.

## Style / safety rails

- **The interface is in Russian.** A new label, a new error message, a new
  meta string is written in Russian. The documents in this repository are the
  exception and stay in English.
- **No behavioural analytics, comments, forms, or accounts.** The static
  site can call the standalone view counter under `workers/views/`. It
  records aggregate counts, page views and four scroll-depth buckets per article, without storing visitor identifiers. This is the
  only server-side service used by the site.
- **Every claim in an article carries a source.** The blocks under
  `src/data/` hold a URL for every statement they make, and the numbered chip
  in the text is the link to it. A claim without a source does not go in.
- **A source in an article is a `[N]` chip.** A `span.ref-run` around `a.ref`
  with `data-tip` and `aria-label`, numbered through the article in the order
  of first appearance, set against the claim with no space before it. An
  article does not mix chips with inline source links, and links to other
  texts of the blog stay ordinary links. Every source is opened and compared
  with the claim before publishing: the numbers, the sample, the wording, and
  whether the source shows a link or a cause. A second pass is made by someone
  other than the author of the text, and the humanizer runs after it, because
  a reworded sentence can touch a number.
- **The tools and the picker prescribe nothing.** They carry a disclaimer and
  an urgent line, and the checklist is a list of questions for a doctor. Keep
  that text, and keep the questions as questions.
- **The articles avoid the "not X but Y" construction.** The skills in
  `.claude/skills/` ban it, along with dashes and stock phrases, because the
  author reads them as tics once they repeat.
- **Comments explain why.** The comments in this codebase are about the
  reason and silent about the mechanics. Keep them that way.
- **The licence is MIT.** The code, the text, the design and the assets are
  covered by it. A dependency added here is one the author has to keep
  current.

## Where the product truth lives

`PRODUCT.md` holds it. Read it before changing the behaviour of the site, and
write the change there when the behaviour changes.
