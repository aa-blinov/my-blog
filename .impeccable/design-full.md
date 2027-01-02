---
name: blinov.monster
description: A warm, illustrated popular-science and engineering blog with dual light/dark themes, Onest UI, Literata reading prose, JetBrains Mono for code, and flat mid-century editorial covers.
colors:
  paper-bg: "#fcfbfa"
  paper-surface: "#f4f1ea"
  paper-raised: "#ffffff"
  paper-rule: "#e7e3da"
  paper-ink: "#242320"
  paper-contrast: "#141413"
  paper-muted: "#6b6860"
  paper-accent: "#2d6a4f"
  dusk-bg: "#1a1917"
  dusk-surface: "#24221f"
  dusk-raised: "#2b2824"
  dusk-rule: "#33302b"
  dusk-ink: "#dcd7cd"
  dusk-contrast: "#f3efe7"
  dusk-muted: "#9b958b"
  dusk-accent: "#e09f5a"
  editor-block: "#24292e"
  editor-text: "#e1e4e8"
  cover-paper: "#f7f4ec"
  cover-ink: "#2b3542"
  cover-turquoise: "#88b8be"
  cover-terracotta: "#c96a4a"
  cover-ochre: "#e2b86b"
  cover-sage: "#78a27a"
typography:
  display:
    fontFamily: "Literata Variable, Literata, Georgia, serif"
    fontSize: "2em"
    fontWeight: 600
    lineHeight: 1.18
  headline:
    fontFamily: "Onest Variable, Onest, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.2
  title:
    fontFamily: "Onest Variable, Onest, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "1.08rem"
    fontWeight: 600
    lineHeight: 1.28
  body:
    fontFamily: "Literata Variable, Literata, Georgia, serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Onest Variable, Onest, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 500
    lineHeight: 1.3
  caption:
    fontFamily: "Onest Variable, Onest, -apple-system, BlinkMacSystemFont, sans-serif"
    fontSize: "0.7rem"
    fontWeight: 500
    lineHeight: 1.4
  code:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Consolas, monospace"
    fontSize: "0.875em"
rounded:
  xs: "3px"
  sm: "4px"
  md: "10px"
  lg: "14px"
  pill: "999px"
spacing:
  xs: "0.15rem"
  sm: "0.25rem"
  md: "0.5rem"
  base: "1rem"
  lg: "1.5rem"
  xl: "2rem"
  page: "2rem"
components:
  nav-control:
    backgroundColor: "transparent"
    textColor: "var(--app-ink)"
    size: "44px"
    rounded: "{rounded.sm}"
  topic-chip:
    rounded: "{rounded.pill}"
    typography: "{typography.label}"
  feed-thumb:
    size: "88px (72px mobile)"
    rounded: "{rounded.md}"
  hero-card:
    rounded: "{rounded.lg}"
    border: "1px solid var(--pico-muted-border-color)"
  code-block:
    backgroundColor: "{colors.editor-block}"
    textColor: "{colors.editor-text}"
    rounded: "{rounded.sm}"
---

# Design system: blinov.monster

## Overview

The site is a personal reading room with a quiet single-row top navigation,
dual light («Тёплая бумага») and warm dark («Тёплый вечер») themes, and
editorial flat mid-century cover illustrations for articles and series.
Onest carries UI, navigation, chips, feed headlines, buttons and metadata;
Literata carries reading prose and article/hero headings; JetBrains Mono is
reserved strictly for code blocks and inline code.

## Dual Themes & Tokens

All tokens live in `src/styles/global.css` under the `--app-` prefix (mapped
into Pico CSS variables outside buttons/links):

- **Light («Тёплая бумага», fallback when system prefers light)**:
  - Canvas `--app-bg`: `#fcfbfa`
  - Surface `--pico-code-background-color`: `#f4f1ea`
  - Raised surface `--app-surface-raised`: `#ffffff`
  - Hairline rule `--pico-muted-border-color`: `#e7e3da`
  - Ink `--app-ink`: `#242320` (`15.21:1` on canvas)
  - Strong contrast `--app-contrast`: `#141413` (`17.84:1` on canvas)
  - Muted `--pico-muted-color`: `#6b6860` (`5.38:1` on canvas)
  - Accent `--app-primary`: `#2d6a4f` forest green (`6.18:1` on canvas)
- **Dark («Тёплый вечер», fallback when system prefers dark)**:
  - Canvas `--app-bg`: `#1a1917`
  - Surface `--pico-code-background-color`: `#24221f`
  - Raised surface `--app-surface-raised`: `#2b2824`
  - Hairline rule `--pico-muted-border-color`: `#33302b`
  - Ink `--app-ink`: `#dcd7cd` (`12.25:1` on canvas)
  - Strong contrast `--app-contrast`: `#f3efe7` (`15.32:1` on canvas)
  - Muted `--pico-muted-color`: `#9b958b` (`5.91:1` on canvas)
  - Accent `--app-primary`: `#e09f5a` honey amber (`7.76:1` on canvas)
- **Editor block**: code blocks and Mermaid diagrams remain dark (`#24292e` /
  `#e1e4e8`) in both themes to preserve Shiki syntax contrast. Mermaid controls
  («Код», «Диаграмма», copy) sit in a dedicated `.mermaid-bar` header above
  `.mermaid-scroll` so they never overlap diagram nodes.
- **Form controls & interactive widgets**: Pico CSS `--pico-form-element-*`,
  `--pico-switch-background-color`, and `--pico-range-*` tokens are explicitly
  mapped to the warm light and dark palettes. Inputs, selects, textareas, option
  cards, and buttons across `Tools`, `Picker`, `CourseQuiz`, and
  `Questionnaire` use Onest and `10px` radius, with inset focus outlines
  (`outline-offset: -2px`) so `article { overflow-x: clip }` never clips them.
- **Internal prose links**: ordinary internal links inside `.content` use
  accented underlined text (`--pico-primary`, `--pico-primary-underline`) rather
  than bordered pills, keeping punctuation and multi-line wraps clean.
- **Persistence**: `localStorage['theme-v2']` stores `"light"` or `"dark"`.
  When unset, the site follows `prefers-color-scheme`. An inline script in
  `src/layouts/Layout.astro` applies `data-theme`, `data-font`, and
  `#meta-theme-color` before the first paint.

### Topic Chip Palette (No Dots)

Topic labels use soft pastel tinted pills (`.topic-chip--*`) without colored
dots:
- `.topic-chip--science` (Научпоп)
- `.topic-chip--myths` (Мифы)
- `.topic-chip--ai` (ИИ)
- `.topic-chip--dev` (Разработка)
- `.topic-chip--projects` (Проекты)
- `.topic-chip--neutral` (fallback / Личное)

## Typography & Reader Scale

- **Three Typeface Rule**:
  1. `Onest Variable` — navigation, chips, feed titles, metadata, controls.
  2. `Literata Variable` (normal & italic) — continuous reading prose, hero
     title, article `h1`/`h2`/`h3`.
  3. `JetBrains Mono Variable` — code blocks and inline code only.
- **Root size & zoom**: `85%` on `<=640px`, `90%` on tablets/laptops, `100%`
  from `1440px`, multiplied by `--app-zoom`.
- **Reader scale (`data-font` in `localStorage['font-size-v2']`)**:
  `xs: 1`, `sm: 1.1`, `md: 1.2` (default), `lg: 1.3`, `xl: 1.45`.
- **Form inputs**: floored at `16px` (`max(16px, ...)`) so iOS does not zoom
  on focus.

## Layout, Depth & Cascade Rules

- Single centered reading column: `max-width: var(--app-reading-measure)`
  (`45em` including side gutters). Header, content, and footer share one edge.
- **No shadows, blurs, or decorative gradients**: separation uses `1px` rules
  (`--pico-muted-border-color`) and calm surface shifts
  (`--pico-code-background-color` / `--app-surface-raised`).
- **The Layer Rule**: Pico CSS is imported into `@layer pico`; unlayered rules
  in `src/styles/global.css` override it without `!important`.
- **The Pico Boundary Rule**:
  - Use `<nav>` only for real navigation; keep TOC in `<details>` and article
    footers in `<aside>`.
  - Inside `<button>`, Pico overrides `--pico-color` to `--pico-primary-inverse`
    (page background color), so buttons must explicitly read `var(--app-ink)`
    or `var(--app-contrast)`.
  - Inside `<a>`, Pico resets `--pico-background-color` to `transparent`, so
    filled links/CTAs must use `var(--app-bg)` instead of
    `--pico-background-color`.
  - Reset `margin: 0` on custom `[role="group"]` rows because Pico adds
    `margin-bottom: var(--pico-spacing)` to them.
- **Dot-free metadata**: no `·`, `*`, or `~` separators anywhere in UI
  metadata; article, series, and section metadata rows separate items with
  short hyphens (`-`).

## Editorial Cover Identity

Full specification, exact palette hexes, prompt template, and tooling live in
[`docs/visual-identity.md`](../docs/visual-identity.md) and
`scripts/pack-cover.py`.

- **Style**: flat mid-century editorial print/vector illustration on solid
  warm cream paper (`#F7F4EC`), thin warm-navy outlines (`#2B3542`), 3–4 muted
  accents (`#88B8BE`, `#C96A4A`, `#E2B86B`, `#78A27A` with one lighter/darker
  flat shade step per hue), zero text/letters/numbers/watermarks/frames/corner
  blobs/gradients.
- **Format & framing**: standardized editorial SVG (`public/covers/<slug>.svg`,
  `viewBox="0 0 960 540"`, validated structurally and visually via
  `scripts/pack-cover.py`) as the primary format, plus legacy `960×540` `.webp`
  assets. Focal metaphor stays inside the central square safe zone
  (`x: 240..720`, `y: 55..485`).
- **Rendering**: hero cards and article/series headers display `16:9` inside
  `border-radius: 12px` with a `1px` border; homepage feed rows crop to a
  rounded `1:1` thumbnail (`88px` desktop, `72px` mobile); archive chronology
  rows (`/blog/`) show lazy-loaded compact squares (`56px` desktop, `52px`
  mobile); section, series, hub, and related-article lists (`PostList.astro`)
  show lazy-loaded squares (`72px` desktop, `60px` mobile). Dark theme adapts
  cover containers via `--cover-dark-bg`, `--cover-dark-border`,
  `--cover-dark-filter` (`brightness(0.76) contrast(1.03) saturate(0.94)`) for
  legacy `.webp`, and `--cover-dark-svg-filter`
  (`invert(0.89) hue-rotate(180deg) saturate(1.15) contrast(0.98)`) for flat
  `#F7F4EC` `.svg` covers.
- **Discovery**: `src/utils/covers.ts` checks `.svg` first and falls back to
  `.webp` under `public/covers/<slug>.{svg,webp}` without touching article
  Markdown or `flow.json` hashes. Replacing an existing published cover URL
  requires bumping `CACHE` in `public/sw.js`.

## Components

### Top Navigation (`src/components/NavBar.astro`)
- Single clean row aligned to `--app-reading-measure`.
- Brand mark: dot-free `[Б]` citation-bracket monogram (`32px` desktop / `30px`
  mobile, theme-aware via `--brand-tile-bg`, `--brand-tile-border`,
  `--brand-tile-ink`: `#F7F4EC`/`#D6CEBC`/`#2B3542` light,
  `#2B2824`/`#454039`/`#EDE7DC` dark, `fill-rule="evenodd"`) shared across
  `public/favicon.svg`, `public/icons/*`, the home link in `NavBar.astro`, and
  `src/utils/og-image.ts`. The author name and role live in `.home-byline` at
  the top of `src/pages/index.astro`.
- Desktop: `[Б]` monogram left; `Архив`, `Заметки` (when published),
  `Обо мне`, search icon (`/`), and `Aa` popover right.
- Mobile (`<=640px`): 5 compact controls (`[Б]` monogram, `Архив`, plain muted
  `Обо мне`, search icon, `Aa` popover), every tap target `>=44×44px`.
- Inside `Aa`: reading controls only — `Светлая` / `Тёмная` theme buttons
  (`[data-set-theme]`) and `− Шрифт +` font-size buttons (centered label), plus
  mobile-only `Заметки` when published. Crisp border + background halo with
  zero `box-shadow`.

### Featured Series Hero (`src/pages/index.astro`)
- Shown when the newest article belongs to a non-course series with 2+ parts.
- Wide `16:9` cover above `.hero-body`, pastel `Серия (N частей)` pill, reading
  time, Literata title, concise summary, and `.hero-actions` with
  `justify-content: space-between` (`Начать читать →` flush left, `Все части >`
  flush right, expanding into a numbered list inside `<details>`).

### Home Feed (`src/components/ChronologyList.astro`)
- Opens below `.home-byline` with a calm `.home-topics` strip (`ИИ`,
  `Разработка`, `Научпоп`, `Мифы`, `Серии`, `Книга` with live counts,
  `28px` rounded pills inside `44px` mobile hit boxes), then the featured hero
  card (when applicable) and the chronological feed.
- Initial HTML renders the first `10` rows; «Показать ещё» lazily fetches
  `/feed-more.json` on demand.
- Feed rows show the pastel topic chip and full reading time (`3 минуты`, no
  source count) at the top, bold Onest title, clean two-line Literata summary,
  date below the summary, and optional rounded square cover thumbnail on the
  right.
- In archive mode (`/blog/`), rows show the Onest title, `-`-separated date
  and category path below it, hairline dividers, and a lazy-loaded rounded
  square cover thumbnail (`56px` desktop, `52px` mobile) on the right.
- Bottom controls on the home feed: `Показать ещё` button and `Все статьи по
  датам →` link.

### Section & Related Lists (`src/components/PostList.astro`)
- Used on section pages, series contents, hubs, and «Ещё в разделе».
- Each row keeps `-`-separated metadata, title, and summary on the left, with
  a lazy-loaded rounded square cover thumbnail (`72px` desktop, `60px` mobile)
  on the right (including nested series cards in parent sections), and uses a
  stretched link so the entire row is clickable.

### Search (`src/pages/search.astro`)
- Warm rounded `12px` search input (`min-height: 48px`) using
  `--pico-code-background-color` / `--app-surface-raised`, an inline Heroicons
  magnifying glass, a `44×44px` clear (`×`) button (`#search-clear`), a calm
  desktop-only keyboard hint (`/` поиск, `Esc` очистить in Onest — no
  monospace font), and dynamic section filter pills (`Все` + matching sections
  sorted by count descending inside `44×44px` hit boxes). The duplicate native
  cancel button is hidden.
- Fetches the deduplicated compact catalog from `/search-catalog.json`
  (`src/pages/search-catalog.json.ts`) on page load so `/search/` HTML stays
  compact (`~20 KB`), and uses `--cover-dark-svg-filter` for SVG result
  thumbnails in dark mode.
- Result rows match the home/archive editorial system: pastel topic chip +
  remaining section trail, Onest semibold headline, clean Literata excerpt
  (with `[N]` citation chips stripped in `articleText()`), primary-tinted
  `<mark>` highlights, date, and lazy-loaded square cover thumbnails (`64px`
  desktop, `56px` mobile).
- Every search result row uses a stretched link so tapping anywhere on the card
  opens the article.

### Article Page (`src/pages/blog/[...path].astro`)
- Eyebrow combines one top-level pastel `.topic-chip` (or `Мифы`) with
  remaining slash-separated breadcrumb trail (`articleSections.slice(1)`).
  Folder, series, and course pages also show a pastel `.topic-chip` eyebrow.
- Literata `h1`, optional summary, series nav (`-`-separated, stacked vertically
  without a leading hyphen on `<=640px`), `read-line`
  (date, reading time, and aggregate view count separated by `-`; no source
  count and no visible `TXT` link — `<link rel="alternate" type="text/plain">`
  stays in `<head>` and `/txt` in the footer), wide
  `16:9` cover when present, collapsed TOC (`6+` `h2` headings), prose with
  `[N]` source chips, interactive blocks where configured, reading-progress
  line (`2px`), and related articles.

### Compact Footer (`src/components/Footer.astro`)
- Two balanced `-`-separated groups (`GitHub - Telegram - LinkedIn` and
  `Скачать книгой - Случайная - RSS`) in one centered row on desktop and two
  rows on mobile, all plain uniform links (no lone icon) with `>=44×44px` touch
  targets on mobile and coarse pointers, followed only by the optional
  aggregate `SiteViews` counter.
- `Случайная` plays a two-second animated `[Б]` logo shuffle transition
  (`src/components/RandomLogo.astro`) before navigating to `/random/`, skippable
  by tapping anywhere or pressing `Escape`, `Enter`, or `Space`.

### Offline Book Page (`src/pages/book/index.astro`)
- `.book-page` opens with an `h1`, lead paragraph, and `.book-stats` line
  separating total articles, series, and reading time with short hyphens (`-`).
- `.book-cards` lays out four `.book-card` download links (`PDF`, `EPUB 3`,
  `FB2.zip`, and `Markdown`). Each card badge (`[data-book-meta]`) is hydrated
  in the browser with live file sizes and PDF page counts from
  `/book/book-manifest.json`.
- Below the four main cards, `.book-series-section` (`Отдельные серии`) lists
  every published series and course with standalone `EPUB` and `PDF` download
  buttons (sizes and PDF page counts hydrated from `manifest.series`). Series
  pages mirror those links inside `.series-book-bar` (folding course `Markdown`
  in alongside `EPUB` and `PDF`).

### Interactive Popular-Science Diagrams (`src/components/InteractiveDiagram.astro`, `src/styles/diagram.css`)
- Flat, zero-shadow inline SVGs attached via `src/data/diagrams.ts` (keyed by
  article slug so published Markdown hashes remain untouched).
- Theme tokens drive all fills and strokes in both light and dark modes; range
  sliders and pill buttons use `>=44px` hit areas, `tabular-nums` readouts, and
  `--app-duration-*` tokens (disabled under `prefers-reduced-motion`).

### Touch Interactions (`src/scripts/ref-tip.js`, `src/scripts/theme.js`)
- On wide desktop viewports (`availRight >= 240px`), hovering or focusing a `[N]`
  source chip docks `.ref-tip--margin` into the right margin beside the line
  so prose stays uncovered; on narrow hover screens it falls back to centered
  above/below placement.
- On touch devices, tapping a `[N]` source chip opens an interactive flush
  bottom-sheet `.ref-tip--interactive` over a soft dimmed scrim with a
  `44×44px` `×` close button and a direct `Открыть <host> →` link; adjacent
  `[1][2]` chips widen `::before` hit padding (`inset: -12px -6px`) with
  `0.45em` separation to avoid overlapping tap zones.
- Mermaid diagrams switch to source code only via the «Код» button inside a
  borderless top-right `.mermaid-bar` so touch scrolling does not trigger
  accidental toggles.
- Article eyebrows, breadcrumbs, series links, TOC items, archive tags/jumps,
  hero parts, and interactive `Picker`/`Tools` controls (including range
  sliders) use `>=40–44px` touch targets on mobile and coarse pointers.

### Icons (`src/utils/icons.ts`, `src/components/Icon.astro`)
- Heroicons outline set (MIT), 24-unit grid, `1.5` stroke, `currentColor`,
  sized at `1em` via `.icon`.

## Do's and Don'ts

- **Do** use Onest for UI/lists, Literata for prose/article headings, and
  JetBrains Mono only for code.
- **Do** maintain both light («Тёплая бумага») and dark («Тёплый вечер»)
  themes in every component and verify `>=44px` tap targets on mobile.
- **Do** use `--app-ink` / `--app-contrast` inside `<button>` and `--app-bg`
  inside `<a>` to avoid Pico CSS variable overrides.
- **Do** follow `docs/visual-identity.md` and `scripts/pack-cover.py` for
  every article and series cover.
- **Don't** add `·`, `*`, or `~` separators in UI metadata or colored dots
  inside topic chips.
- **Don't** add shadows, glows, blurs, gradients, or new `!important` rules.
- **Don't** put text, borders, dark backgrounds, or corner shapes inside cover
  artwork.
