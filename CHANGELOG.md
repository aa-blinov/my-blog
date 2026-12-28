# Changelog

All notable changes to my-blog. Versions are ordered newest first.

<!--
  The format is Keep a Changelog. Each entry says what changed and why it
  was worth changing.

  The traps do not go here. They go in AGENTS.md, because the changelog is
  read by the people who use the software and the traps are read by whoever
  works on the code next.
-->

## [Unreleased]

### Changed

- Round 10 speed pass: replaced `pico.classless.min.css` (`69.4 KB`) with a minimal `@layer base` reset (`src/styles/reset.css`) while keeping warm `--pico-*` design tokens; committed corpus-subsetted variable fonts (`scripts/subset-fonts.py` → `src/assets/fonts/`, `125.9 → 74.5 KB` core 4); extracted `chart.ts` + `.chart*` CSS into conditional `ArticleCharts.astro` / `src/styles/chart.css` (preventing unused JS/CSS on 611 pages and hiding raw chart `<pre>` to skip JetBrains Mono downloads); lowered initial home feed page to `FEED_PAGE = 6` with eager thumbs on the first 2 rows; sharded `/search/` into 1st-letter static JSON shards (`/search-shards/*.json`, v4 front-coded postings including summary words + v2 letter-local irregular lemmas + inline cross-letter map), dropped HTML catalog `summaries` (`-96 KB`), and hydrated rows 11+ via `IntersectionObserver` (updating `public/robots.txt` and `scripts/review-stand.py` telemetry); optimized all 535 SVG (`4667.8 → 4489.3 KB`) and 62 legacy WebP (`1122.6 → 708.7 KB`) covers via `scripts/optimize-covers.py`; and bumped `public/sw.js` cache to `blog-v7`.
- Round 9 polish: removed duplicate `112` safety paragraph from `picker.md` while keeping the overdose sentence and doctor/112 links inside `Picker.astro`'s urgent callout (bringing `Это не назначение.` and the checklist higher on `1280×720`); replaced Mermaid's `0.5`-alpha `.labelBkg` / `.edgeLabel rect` backgrounds with opaque canvas colors (`#24221f` dark / `#f4f1ea` light) to remove edge-label patches; and added `content-visibility: auto`, cached meta-level matching, and `requestIdleCallback` excerpt hydration on `/search/`.
- Round 8 speed & polish pass: pre-rendered all 5 Mermaid diagrams into flat static light/dark SVGs (`scripts/prerender-mermaid.py` → `src/data/mermaid-svg.json`, replacing roughjs stadium jitter paths with exact `<rect>` pills and eliminating all runtime Mermaid/ELK/Cytoscape/KaTeX bundles); subset fonts to `cyrillic` + `latin` (`src/styles/fonts.css`), switched to `pico.classless.min.css`, and split widget CSS (`mermaid.css`, `antidepressants-map.css`, `mindmap.css`, `picker.css`, `tools.css`, `/book/` scoped styles) out of `global.css`; lazy-loaded `/blog/` chronology past the first 25 rows via `/blog/archive-more.json` while keeping all `#year-*`/`#month-*` anchors static; compacted `/search/` with a v3 lemmatized front-coded inverted index (`search-index.json`), v2 prefix-packed irregular lemma table (`search-lemmas.json`), deduplicated HTML catalog, and deferred `.txt` excerpt hydration; replaced Astro global `prefetch: true` with an article-only `IntersectionObserver` prefetch inside `src/scripts/read-progress.js`; bumped SW cache to `blog-v6`; made touch `.ref-tip--interactive` bottom sheet flush to `bottom: 0`; unified series-end TOC label to «Все N частей»; and enlarged `/book/` source-note links to `>=44px` on mobile.

### Added

- Added sequential top-to-bottom article reading (`src/utils/reading-order.ts`) with a topic-tinted end-of-article «Читать дальше» / next-series-part card (soft pastel surface, border, and bottom-right `Читать дальше →` ink matched to the next article's topic in both themes, cover, summary, reading time, and `data-astro-prefetch="viewport"` via Astro `prefetch: true`), quiet previous/TOC links below, seamless continuation from the final part of a series into the next chronological article, and deduplicated «Ещё в разделе» cards.
- Adapted `aa-blinov/product-review-rounds` as `.claude/skills/blog-review-rounds/` with `scripts/review-stand.py` (`npm run review:stand` and `npm run check:review-skill`) for 20-frame desktop/mobile simulated-reader UX rounds and telemetry.

### Fixed

- Mermaid diagrams inside light articles rendered dark Pico paragraph text (`#242320`) on the dark `#24292e` / `#2f363d` diagram canvas, making nodes and edge labels nearly unreadable → `.mermaid` now sets `--pico-color` and label colors to `var(--app-editor-fg)` (`#e1e4e8`) with reset paragraph margins.
- Full-text search re-stemmed and re-checked lemmas on every word token twice per query (`1154 ms` desktop / `1440 ms` mobile for «сна») → `src/utils/search-matching.ts` now compiles memoized term matchers with precomputed `Set` lemmas and `src/pages/search.astro` scans each article's words in a single pass with pre-normalized metadata.
- Footer link «Скачать книгой» used an outlined white pill that clashed with the quiet footer links and overrode mobile touch height down to `36 px` (violating `DESIGN.md`'s `>=44 px` rule across every route) → `.footer-book-link` now matches the plain footer link style without `!important` and inherits the `44 px` mobile/coarse touch target.
- Home page shipped all 589 article cards inline (`676 KB` HTML) and lacked quick topic links → `/` now renders the first 10 rows and lazily fetches `/feed-more.json` on «Показать ещё» (`~38 KB` HTML), with a calm topic strip (`ИИ`, `Разработка`, `Научпоп`, `Мифы`, `Серии`, `Книга`) below the byline.
- Search page shipped 589 hidden `<li>` / `<img>` elements (`777 KB` HTML), `6,24 MB` raw text index, and `1,96 MB` lemma table → `/search/` now uses a compact in-HTML catalog, a v2 delta-encoded exact-word inverted index, a pruned irregular lemma table (`~1,04 MB`), and fetches top-12 `.txt` bodies for highlighted excerpts.
- Mobile header hid «Архив» inside `Aa`, article eyebrow links measured `36 px` tall, and dark mode showed bright cream `[Б]` and cover squares → «Архив» is always visible in `NavBar.astro`, `Aa` contains reading controls only, article eyebrow hit boxes are `44 px` tall across all 5 mobile routes, and dark mode harmonizes both the `[Б]` tile and all editorial covers.
- Mermaid diagrams rendered as a dark block inside light articles with slight edge-label overlap → diagrams now use the active theme's warm palette (light `#f4f1ea`/`#ffffff`/`#2d6a4f`, dark `#24221f`/`#2b2824`/`#e09f5a`) with opaque canvas-matched label backgrounds, re-render on theme switch, and use wider Dagre spacing (`rankSpacing: 64`, `nodeSpacing: 48`).
- Series and clinical picker pages pushed their actions/checklist below the fold, `/book/` did not explain where clickable sources remain, `/blog/` histogram lacked month labels and hid smaller months under linear scaling, external-link icons could wrap alone, `.home-topics` inherited Pico `space-between`, and mobile feed teasers clipped at 2 lines → added compact covers + above-the-fold CTA on series pages, compact covers on interactive tools, explicit `/blog/` + `/txt` sources note on `/book/`, labeled `sqrt`-scaled histogram with `0 статей` tooltips on `/blog/`, word-joiner external-link icons, `justify-content: flex-start` on `.home-topics`, slightly deeper dark cover tone, and 3-line mobile teaser clamp.
- Round 5 polish: tightened Mermaid Dagre spacing and capped SVG height (`76vh`) so the whole diagram fits in one screen; sized series (`max-width: 440px`) and interactive tool (`max-width: 280px`) covers naturally at `16:9` with zero empty margins; added `content-visibility: auto` on `.archive-month`; smoothed `[N]` text on `/book/`; added subtle breathing room before external `↗` icons; and restored 2-line mobile feed summaries so all 3 cards + dates stay above the fold.
- Round 6 polish: replaced left-aligned compact series/tool covers (which left empty space on the right) with a balanced 2-column desktop split header (`260px` `16:9` cover beside title/CTAs), styled the picker `112` urgent disclaimer as a flat bordered callout, turned touch `.ref-tip--interactive` source cards into a fixed bottom sheet so prose and subheadings remain unobstructed, added a soft dimmed scrim behind the open `Aa` reading popover, warmed dark-theme cover toning, and added article counts to science subsections and series in `/blog/`.

## 0.1.0 — 2026

### Added

- The first release. What it does, in one paragraph, and what a user can
  do with it that they could not do before.
