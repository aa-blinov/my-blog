# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

The site is a static build. Astro 7 renders every route to HTML at build time,
and GitHub Pages serves the result of `dist/`. A top navigation leads to a
centered reading column. The content, interface and feeds are in Russian.
The repository documents are in English.

## Users

The owner's record of the product names two audiences, and both read in
Russian.

- A broad audience of popular science readers. They arrive from a link or
  from a search engine for one article about the body, travel, language models
  or society. They read on a phone and on a laptop, usually one text per
  visit.
- Developer colleagues and team leads. They come for the position of the
  author and for facts that can be checked, and they value links to primary
  sources.

The author writes in the first person and addresses the reader as "ты", the
informal "you". One article keeps one form. The exception is the
antidepressants series, a guide for patients, which says "вы" throughout.
Quotes keep the form of the person quoted.

Nothing else is known. The site carries no behavioural analytics or comments, so the
repository holds no traffic figure, no subscriber count and no reader
feedback. A product record must not invent them.

## Product Purpose

The personal blog of Alexander Blinov, CTO of EORA and lead developer at NSTU (`НГТУ`, `nstu.ru`), in the shape of a digital garden: articles on
development, language models, popular science and personal thoughts. The job
of the site is to let a text be read without visual noise, and to let a reader
find articles through the archive, section pages and search. Success for the
reader: they reach the end of an article and understand that a person wrote
it, not a model. Success for the site: the article is found, read to the end,
and the reader comes back for another.

## Positioning

A personal blog with a compact chronological archive, Onest UI navigation,
dual light («Тёплая бумага») and warm dark («Тёплый вечер») themes, Literata
article text, and editorial covers. Search transliterates Russian queries to
find Latin file names. The "part N of M" line puts a series in chapter order.

The content is a difference in itself. The author writes agents himself, takes
the industry around language models apart from the inside, and backs every
claim with a primary source linked inline in the sentence.

Popular science in the blog follows the model the author loves: Arkady
Likum's encyclopedia "Everything About Everything" (Всё обо всём). A curious
question from life, a plain answer within the first two paragraphs, an
explanation of how the thing works, one everyday image and a detail that
surprises. The difference from the book is the sources: every fact carries a
chip to a good study, and there are many of them. A story form may vary from
article to article, this model does not. The working rules live in the
`write-my-article` skill (`parts/vse-obo-vsem.md`) and in `blinov-voice`.

The third difference is the antidepressants series. It ships a radial map of
the drugs, a picker that sorts them by the constraints of the reader, a
checklist of questions for a doctor, a monitoring timeline and a table of
combinations with a verdict on each. Every statement in those blocks points
at NICE NG222, the clinical guidelines of the Russian Society of Psychiatrists,
a drug label or STAR*D. A blog about medicine is usually an opinion; here the
opinion and the guideline are kept apart.

## Operating Context

- Content: Markdown in `src/content/blog/<section>/…`, `src/content/pages/`
  and `src/content/notes/`. The frontmatter is `title` and `date`, then
  `draft`, `summary`, `section`, `part`, `partGroup`, `seriesKind`, `group`,
  `myth`, `map`, `picker`, `tools`, `questionnaire`, `questionnairePosition`,
  `courseQuiz`, and `quality_*` (`quality_score`, `quality_read`,
  `quality_share`, `quality_status`, `quality_checked_at`) where they apply.
  The sections are `ai`, `dev`, `ideas`, `knowledge`, `life`,
  `mgmt`, `projects` and `science`, the last with subfolders. Most of them
  carry an `about-<section>.md`.
- Stack: Astro 7 with the content layer and the glob loader, a lightweight `@layer base` reset (`src/styles/reset.css` replacing `pico.classless.min.css`), subsetted Onest (`src/assets/fonts/`, `scripts/subset-fonts.py`)
  for interface, topic chips and feed headlines, Literata for article prose and
  headings, JetBrains Mono for code blocks, Shiki for the code, Mermaid diagrams
  pre-rendered at authoring time (`scripts/prerender-mermaid.py` → `src/data/mermaid-svg.json`)
  and swapped synchronously between light and dark SVGs by `src/scripts/theme.js`
  (zero runtime Mermaid JS). Per-widget CSS (`mermaid.css`, `chart.css`, `diagram.css`, `antidepressants-map.css`,
  `mindmap.css`, `picker.css`, `tools.css`) and `ArticleCharts.astro` load only on the routes that use them.
  A data chart is written as a fenced block with no language: the first line is
  the kind (`bars`, `dots`, `columns`, `line`, `strip`), then `key: value` lines,
  then `---` and the rows `label | number`. `src/utils/chart.ts` draws it as plain
  HTML in the accent of the active theme; the kind follows the data, not habit.
  A norm or a landmark is a dashed `ref:` mark on the scale, never a row among the
  measurements. Bars start from zero.
  A static build, deployed to GitHub Pages by GitHub Actions on Node 26.13.0, with
  an `astro check` step before the build.
- Publication: the author writes in an editor, commits and pushes, and the
  article appears after the build. Blog drafts can be opened by direct URL
  in development. The development home feed also previews draft series
  alongside published articles. Drafts are excluded from production builds.
- Content production: every new article has a `drafts/articles/<slug>/flow.json`
  state record. The flow moves through idea, research, draft, review, reader
  diagnostics, ready and published. The author explicitly approves the text;
  automation checks artifacts, revisions, sources, reader reports and the build.
  `scripts/article_flow.py publish` (and `publish-batch` for multiple ready
  articles) finalizes the draft(s) and runs the site checks,
  but never commits or pushes. CI rejects new articles that lack a flow or have
  not reached `ready`, and validates the generated offline books via
  `scripts/test_build_books.py --dist dist`.
- The author writes cycles of related articles, nine of them about how his
  own agent is put together, and journalism about fresh news with the facts
  checked.

## Capabilities and Constraints

Present now, confirmed by the code:

- The header keeps navigation quiet (5 compact controls on mobile: `[Б]` mark,
  «Архив», «Обо мне», search icon, and the `Aa` popover; desktop adds inline
  notes when published). The `Aa` popover holds only reading settings (the
  light/dark theme switcher and five font sizes, plus notes when published).
  «Случайная» lives in the shared footer
  and opens `/random/`, which picks a published article and replaces the
  address so the back button returns to the previous page; clicking it plays a
  two-second animated `[Б]` logo shuffle transition (no sound) before navigating. Without
  JavaScript `/random/` offers the archive, and it is excluded from the sitemap.
  The notes link, like the notes line in the footer and the notes feed in the
  head, appears only once a note is published: an empty feed in the menu reads
  as an abandoned site.
  Every list of articles (a section page, the home page, "more in this
  section" after an article) shows a summary: the `summary` field, or the
  opening of the first paragraph when there is none, with source chips and
  link addresses removed. Cards in `PostList.astro` (sections, series, hubs,
  and related articles) and rows in `/search/` are clickable across their
  entire area (title, summary, metadata, and thumbnail), and `/search/`
  includes a clear (`×`) button.
  The dedicated search page fetches a compact deduplicated catalog from
  `/search-catalog.json` (titles, metadata, dates, cover flags, and the
  cross-letter irregular map — no summaries in HTML, keeping `/search/` HTML
  compact) paired with 1st-letter ASCII static shards (`/search-shards/<key>.json`
  built once per build by `src/utils/search-shards.ts`): each shard bundles v4
  front-coded lemmatized postings (including summary words, 1/2-byte delta
  encoding) and v2 prefix-packed irregular lemmas for that letter, so «сна»
  downloads only shard `r17.json` and finds «сон» without matching «сначала» or
  colliding with «снова». It shows dynamic section filter pills with live
  counts (`Все` plus matching sections), a desktop `/` and `Esc` keyboard hint,
  renders only matching rows, offers a `По совпадению` / `По дате` sort toggle, and hydrates top-10 `.txt` excerpts via
  `requestIdleCallback` plus `IntersectionObserver` for rows 11+. A match counts from the start of a word, never from its middle. Title
  matches come first; among the rest, the article where the query word occurs
  more often ranks higher. It shows excerpts with matched words highlighted,
  transliterates Russian queries and remembers the query in the tab. Shards are
  fetched on demand once a query has searchable words (no fetch on empty focus),
  while title, section and file-name matches render immediately and full-text
  matches join in a second pass when the needed shard(s) arrive. An empty result
  offers a link to the archive.
- The head of every page carries Open Graph and Twitter Card tags with a
  canonical link, so a link pasted into a chat unfolds with the title and the
  description of the page. The description of an article is its `summary`, or
  the opening of its text cut at 160 characters; a section takes its intro, or
  names its three newest articles when it has none. The general line of the
  site is left for the home page and the archive.
  Every article also carries its own preview image, 1200×630: the dot-free
  `[Б]` citation-bracket mark, `blinov.monster`, the section line, and the title
  in JetBrains Mono on warm editorial paper (`#f7f4ec` / `#2b3542` / `#c96a4a`),
  drawn at build time; the other pages share one image of the site.
- Every published article and series carries a convention-based `960×540`
  editorial cover under `public/covers/<slug>.svg` (primary standardized SVG
  prompt) or legacy `.webp` (documented in `docs/visual-identity.md` and
  validated/packed via `scripts/pack-cover.py`).
  The home feed crops covers to rounded `1:1` squares; hero cards and
  article/series headers display them wide (`16:9`).
- The header links to the home page via the dot-free `[Б]` monogram (matching
  `public/favicon.svg` and the PWA icons), «Обо мне», the
  archive and notes (desktop when published), search, and an `Aa` popover that
  holds the light/dark theme switcher («Тёплая бумага» / «Тёплый вечер»,
  stored in `theme-v2`, defaulting to `prefers-color-scheme`), the five font
  sizes (`font-size-v2`), and on mobile the archive and notes links.
  «Случайная» lives in the shared site footer alongside `GitHub`, `Telegram`,
  `LinkedIn`, «Скачать книгой», and `RSS` (`Архив` stays in the header, and
  `Заметки` lives in the header, `Aa`, and home when published) and keeps its
  animated `[Б]` logo shuffle transition on `/random/`, skippable on tap or
  `Escape`/`Enter`/`Space`. Every theme and font choice is applied inline before
  the first paint.
- The home page opens with a concise one-line byline naming the author and role
  («Александр Блинов, CTO в EORA…»), a compact topic strip on desktop
  (`ИИ`, `Разработка`, `Менеджмент` when published, `Научпоп`, `Мифы`, `Серии`
  with live counts, no `Книга`), and a compact 4-card «С чего начать» strip
  (`Научпоп` / `тело, мозг, мир`, `Курс: ИИ в бизнесе`, `Свой ИИ-агент`,
  `Книга блога` / `PDF, EPUB, FB2, MD`; `2×2` on mobile).
  On mobile (`<=640px`), the topic strip collapses into a native `<details>` «Разделы»
  disclosure on the same row as the «Статьи» heading (or right-aligned above the
  hero card when a series is newest), opening a menu with counts and no
  horizontal swipe, followed
  by a featured hero card when the newest article belongs to a multi-part series
  (with its 16:9 editorial cover from `public/covers/`, a `Серия (N частей)`
  pastel pill, a primary «Начать читать» CTA to part 1, and an expandable parts
  list). Below it sits the chronological feed directly, with lazy pagination
  («Показать ещё» fetches `/feed-more.json` on demand and «Все статьи по
  датам →»). Feed rows show a pastel topic chip and full reading
  time (e.g., `3 минуты`, no source count) at the top, a bold sans-serif
  headline, a clean two-line summary (with punctuation cleaned after stripping
  ref chips), the full date with year below the summary, and a rounded square cover thumbnail
  on the right. The archive at `/blog/` opens with an
  activity histogram: one bar per month from the first publication to the
  current one, empty months included, with the count in the shared tooltip and
  a caption of totals; it is a picture of the chronology, not a control. It then renders
  the first 25 chronology rows inline grouped by year and month, keeps every `#year-*`
  and `#month-*` anchor in static HTML, lazily hydrates the rest from
  `/blog/archive-more.json` on button click, hash jump, or scroll, shows the date and topic path
  separated by `-` below each title along with a lazy-loaded compact square
  cover thumbnail on the right (`56px` desktop, `52px` mobile), and links to
  the months, topic pages, subtopics and article series in a hierarchy,
  with a shortcut from the topics to the chronological list. Section, series,
  hub, and related-article lists (`PostList.astro`) also show lazy-loaded
  square cover thumbnails (`72px` desktop, `60px` mobile). Each
  section and subfolder has a page. Articles link to their parent sections
  above the title and show the date and reading time below it. Health
  articles carry no separate disclaimer line: the sources sit in the text as
  chips, and the author's role is on the about page. Lists show the date and reading time; file names
  and folder paths stay out of the interface. The science
  section groups body articles and links to their series under
  `/blog/science/body/`; existing article and series addresses stay available.
  Everyday psychology lives in «Психика», treatment, diagnoses, questionnaires
  and the two clinical series in «Психическое здоровье», grouped on the page into
  «Диагнозы и самопроверка» and «Лечение и помощь». The body hub shows three
  blocks: «Тело человека», «Тело в разных условиях» (flights, the sea, the sauna,
  seasons, heat, static) and the «Тело и среда» series. Myth debunks stay in
  their topics and are also collected on `/blog/science/myths/`, by the
  `myth: true` flag.
- The table of contents in long articles starts closed. Article pages carry a
  2px reading-progress line at the top edge of the viewport, filled by
  scroll depth; pages too short to scroll show no line. At the end of every
  article sits a prominent «Читать дальше →» card (prefetched on viewport entry
  by a lightweight `IntersectionObserver` in `src/scripts/read-progress.js` on
  article pages only, respecting `saveData`)
  advancing linearly top-to-bottom through the blog's reading sequence
  (`src/utils/reading-order.ts`): multi-part series advance part `1 → 2 → … → M`
  and continue into the next chronological article once finished, while
  standalone articles advance newest → oldest without loops (wrapping to the
  newest only at the very oldest post). Below the card sit a quiet link to the
  previous entry and, on standalone articles or series finales, up to three
  non-duplicate «Ещё в разделе» cards. Author details and site links stay
  in the shared footer rather than repeating after every article.
- Code blocks with a copy button, Mermaid diagrams that switch to source only
  via the «Код» button (preventing accidental swaps while scrolling on touch),
  a sitemap. On wide desktop viewports, hovering or focusing a `[N]` source chip
  docks the tooltip into the right margin beside the line so zero prose is
  covered; on narrower hover screens it opens a raised tooltip with an accented
  domain; on touch screens, tapping
  a `[N]` source chip opens a flush fixed bottom sheet over a soft dimmed scrim
  with a `44×44px` `×` close button and a direct link to the source.
- The shared footer links to `/book/` («Скачать книгой»), an offline book
  center that offers pre-built full-blog editions in PDF (editorial cover
  matching the site's visual identity, article covers, clickable nested TOC and
  section mini-TOCs with page numbers, PDF bookmarks, Russian hyphenation and
  non-breaking spaces, clean reading text without distracting inline links or
  source lists, balanced title verso, and a closing author colophon), EPUB 3,
  FB2.zip, and Markdown, ordered reader-first with equal card framing,
  consistent button CTAs, build date, and a plain-language link to `/txt`.
  Below the four main cards, `/book/` lists standalone per-series `EPUB` and
  `PDF` mini-books (`dist/book/series/<slug>.{epub,pdf}`, also linked from
  every series contents page alongside course `Markdown`).
- `/txt` remains a plain-text index for `curl` and terminal readers (not linked
  from the footer so it stays compact). Every published article exposes its plain-text version at
  `/blog/<path>.txt` via `<link rel="alternate" type="text/plain">` in the
  document head (no visible `TXT` link inside the article header's metadata
  line). The index lists all published articles by date and links to their text
  versions, the about page and published notes.
  Text versions
  preserve the written content, code and source links and link back to the
  index and the web page with its interactive features.
- The notes feed at `/notes/`: one file per note
  at `src/content/notes/YYYY-MM-DD-HHMM.md`, frontmatter of `date` and `draft`
  only, an anchor for every note, and up to the latest three on the home page.
- Two feeds: `/rss.xml` for the articles (linked in the footer and `<head>`),
  `/notes.xml` for the notes (with `rel=alternate` in the `<head>` when a note
  is published). Both feeds cap output to the 30 newest entries and include
  `<lastBuildDate>` and `<atom:link rel="self">`. The article feed carries the
  full rendered HTML text of each item, fills missing `<description>` values via
  `articleSummary`, rewrites relative links to absolute ones, and drops the
  intro file of a folder that holds no article (keeping `/rss.xml` around
  ~0.8 MB for reliable aggregator parsing). Such a folder has no page on the
  site either, so an empty section never reaches the sitemap.
- Series: a folder whose files carry `part`, with `about-<folder>.md` giving
  the name and the intro. In the series contents, consecutive parts with
  the same optional `partGroup` sit under that heading. The chapter order
  and links still follow `part`. Under the heading of a part, the line names
  the series and "part N of M" separated by a short hyphen `-` (no tilde
  separator); after
  the text, links to the previous and the next part with their titles. The
  folder page lists the parts in chapter order, and so does the parent page
  when the series is its direct subfolder. A page further up shows the series
  as one card with its name and the number of parts instead of mixing the parts
  into the list of articles. The name from `about-<folder>.md` is the one used
  everywhere: the archive, the section line above an article title, the search
  results. The eight published series are `ai/ai-for-the-unprepared/`,
  `ai/llm-for-business/`, `dev/agent/`, `science/body-and-environment/`,
  `science/culture/thailand/`, `science/human-body/joint-hypermobility/`,
  `science/mental-health/antidepressants/`, and
  `science/mental-health/self-diagnosis/`.
- The course “Language models in business” lives under `ai/llm-for-business/`.
  Its contents groups the lessons and learner materials by level. A series
  with `seriesKind: course` in its intro has one entry in the home feed,
  archive chronology and RSS. Each lesson remains available in search.
  The contents page links to a single Markdown file with the entire course,
  generated from the published content with its own table of contents.
  The second level's quiz reuses its Markdown questions in the browser.
  It gives one point per exact answer, passes at 38 out of 50 and reveals
  the score by lesson and the answer review after submission.
- Four interactive popular-science mechanism diagrams (`src/data/diagrams.ts`,
  `src/components/InteractiveDiagram.astro`, `src/styles/diagram.css`) attach by
  article slug without editing published Markdown and are injected at build time
  inside `.content` right after the section introducing their terms
  (`beforeHeadingId` or end of prose): `tropics-twilight`, `back-flexion-load`,
  `optical-hr-workout`, and `airplane-altitude-corridor`. Listed in a quiet
  `Интерактивные схемы` strip on `/blog/`.
- The interactive blocks of the antidepressants series: a radial map of the
  drugs with a card per substance, a picker that sorts them by the constraints
  ticked by the reader (whose secondary disclaimer details start collapsed on
  desktop and mobile while keeping the urgent `112` line and «Это не
  назначение.» visible), a set of questions for the doctor with a checklist, a
  monitoring timeline and a table of combinations with a verdict on each.
  Every claim carries a source.
- The second article in the joint hypermobility series starts with an adult five-question screen
  based on the Hakim and Grahame questionnaire (5PQ). It asks about present
  and past mobility without asking the reader to perform any movements.
  The explanation below starts from the reader's answers. The answers stay
  in the browser and the score is not a diagnosis.

Deliberately not true, and worth knowing before a change:

- No behavioural analytics, comments, forms, or accounts. The optional view
  counter stores aggregate counts in a standalone service. Each page load
  with JavaScript counts as a view, including repeat loads. The shared footer
  shows the site total and today's count in the Asia/Almaty time zone on every
  counted page. Each article also shows its count
  in the metadata line.
  Counts are hidden if the service is unavailable or unconfigured.
  The service keeps at most 2,000 article keys: a path it has not seen
  after that is not recorded, while the site and daily totals still grow.
- The interface, the articles and the feeds are in Russian. An English version
  is not planned.
- The licence is MIT, like every repository in the collection.
- The content pipeline has Python regression tests for the article state
  machine, publish gate and Reader v2. `npm run check` and `npm run build`
  remain the site verification.
- The repository is published for the operation of the site. It is neither a
  template nor a starter kit.

## Brand Commitments

Pinned by the author

- Onest Variable for navigation, topic chips, feed headlines and controls;
  Literata Variable for article prose and article/hero headings; JetBrains Mono
  Variable for code blocks and inline code only.
- Dual warm themes: light «Тёплая бумага» (`#fcfbfa`, forest-green accent
  `#2d6a4f`) and dark «Тёплый вечер» (`#1a1917`, honey-amber accent `#e09f5a`),
  defaulting to `prefers-color-scheme`, plus reader-controlled text size.
- Pastel dot-free topic pills, dot/asterisk/tilde-free metadata rows, and
  unified flat mid-century editorial covers (`docs/visual-identity.md`).

Name: "Блог Александра Блинова", Alexander Blinov's blog. The
contacts in the footer are GitHub `aa-blinov`, Telegram and LinkedIn. The
voice of the texts: the first person, short paragraphs, no dashes, no office
speak and no stock phrasing. The author cleans the traces of language models
out of the texts on his own.

## Evidence on Hand

- 781 published Markdown articles (including 75 myth debunks) and 8 series in `src/content/blog/`,
  including the nine-part agent series (`dev/agent/`), the ten-part
  «Таиланд и Пхукет» series (`science/culture/thailand/`), the popular science
  long reads (`science/`), the project posts (`projects/`), and the essays
  about language models (`ai/`).
- Editorial cover illustrations under `public/covers/` with the art-direction
  guide in `docs/visual-identity.md` and tooling in `scripts/pack-cover.py`.
- An article about how the blog itself is put together:
  `src/content/blog/dev/blog-architecture.md`.
- The about page with the biography and the stack:
  `src/content/pages/about-me.md`.
- Two skills that write articles and notes in the author's voice:
  `.claude/skills/write-my-article/SKILL.md` and
  `.claude/skills/write-my-note/SKILL.md`.
- The design system with the tokens and the rules: `DESIGN.md`.
- Absent, and not to be invented: no reader testimonials, no traffic figures,
  no subscriber counts, no comparison with other blogs.

## Product Principles

1. The text comes first. Any decoration serves the reading and gets out of
   the way.
2. Navigation starts in the header. The archive supports browsing by date,
   and section links let the reader follow a topic.
3. Nothing extra by default. A capability appears against a confirmed need
   (the feeds, the series, the notes), and not "for the future".
4. Verifiability. The claims in the articles have primary sources, and the
   site has no hidden dependency on an outside service.
5. A person on the other end. The site and the texts should read as written
   by the author and not generated.

## Accessibility & Inclusion

- The code confirms a skip link, a live announcement of the font size for
  screen readers, visible keyboard
  focus and 44-pixel targets in the top navigation.
- The reader controls are the accessibility mechanism: five font sizes,
  a collapsed table of contents on long reads, and a search
  that opens from the keyboard with the `/` key.
- The design system records the measured contrast for both themes: in light
  mode, ink `#242320` (`15.21:1`), muted `#6b6860` (`5.38:1`) and accent
  `#2d6a4f` (`6.18:1`) on `#fcfbfa`; in dark mode, ink `#dcd7cd` (`12.25:1`),
  muted `#9b958b` (`5.91:1`) and accent `#e09f5a` (`7.76:1`) on `#1a1917`.
- Not decided: the author has set no separate standard for accessibility.
  There is no statement about the alt text of the images in the articles, and
  no external audit of the site.
