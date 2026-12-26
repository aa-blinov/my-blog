---
name: blinov.monster
description: A warm, illustrated popular-science and engineering blog with dual light/dark themes, Onest UI, Literata reading prose, and JetBrains Mono for code.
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
---

# Design system: blinov.monster

<!-- impeccable:design-map -->
Colors:
- Light («Тёплая бумага»): `#fcfbfa` canvas, `#f4f1ea` surface, `#ffffff` raised, `#e7e3da` rule, `#242320` ink (`15.21:1`), `#141413` contrast (`17.84:1`), `#6b6860` muted (`5.38:1`), `#2d6a4f` forest-green accent (`6.18:1`).
- Dark («Тёплый вечер»): `#1a1917` canvas, `#24221f` surface, `#2b2824` raised, `#33302b` rule, `#dcd7cd` ink (`12.25:1`), `#f3efe7` contrast (`15.32:1`), `#9b958b` muted (`5.91:1`), `#e09f5a` honey-amber accent (`7.76:1`).
- Editorial code blocks remain dark (`#24292e` / `#e1e4e8`) in both themes for Shiki syntax contrast.

Fonts:
- **Onest Variable**: navigation, topic chips, feed headlines, metadata, buttons, interactive controls.
- **Literata Variable**: article reading prose, hero title, article `h1`/`h2`/`h3`.
- **JetBrains Mono Variable**: code blocks and inline code only.

Layout & chrome rules:
- Dual light and warm-dark themes via `data-theme="light"|"dark"` on `<html>`, persisted in `localStorage['theme-v2']`, respecting `prefers-color-scheme` when unset and applied inline before first paint.
- Mobile header stays at 4 airy controls (`Александр Блинов` left; plain muted `Обо мне`, search icon, and `Aa` popover right). `Aa` holds the `Светлая` / `Тёмная` switcher, `− Шрифт +` font-size buttons, and (on mobile) `Архив статей` / `Заметки` links. Desktop shows `Архив` and `Заметки` inline.
- Featured series hero card (`home-hero`) spreads `Начать читать →` and `Все части >` edge-to-edge (`justify-content: space-between`), expanding into a numbered list inside `<details>`.
- Compact footer keeps social links, `Архив`, `Случайная`, `RSS`, and `TXT` in one wrapping row above the copyright and aggregate view count, with `>=44×44px` tap targets on mobile and touch devices.
- Topic labels use soft pastel tinted pills (`.topic-chip--science`, `--myths`, `--ai`, `--dev`, `--projects`, `--neutral`) with **no colored dots** inside hero cards, feed rows, and article eyebrows.
- **No dot/asterisk/tilde separators (`·`, `*`, `~`) in metadata**: article, series, archive, and section metadata lines separate items with short hyphens (`-`); the home feed shows the topic chip and reading time at the top, and the date below each summary (no source count, no visible `TXT` link in article headers).
- Editorial covers live in `public/covers/<slug>.svg` (primary standardized editorial SVG prompt, zero text, exact approved palette on `#F7F4EC`) with legacy `960×540` `.webp` support, discovered automatically by `src/utils/covers.ts` (`.svg` first) without modifying article Markdown hashes. Home feed rows crop covers to `88px` (`72px` mobile) rounded squares; archive chronology rows (`/blog/`) use lazy-loaded `56px` (`52px` mobile) squares; section, series, hub, and related-article lists (`PostList.astro`) use lazy-loaded `72px` (`60px` mobile) squares. Full prompt template, validator, and Chrome render checks: `docs/visual-identity.md` and `scripts/pack-cover.py`.
- Forms, controls, links, and diagrams: Pico CSS form element and range tokens match the warm light/dark surfaces (no cold blue-slate inputs); buttons and option cards across `Tools`, `Picker`, `CourseQuiz`, and `Questionnaire` use Onest and `10px` radius; internal prose links use clean accented underlines rather than bordered pills; Mermaid «Код» / «Диаграмма» / copy controls live in a dedicated `.mermaid-bar` above `.mermaid-scroll`; folder, series, and course pages show a pastel `.topic-chip` eyebrow; `.series-line` stacks cleanly without a leading hyphen on `<=640px`.
- Touch ergonomics: cards in `PostList.astro` and `/search/` rows use stretched links so the entire row is clickable; `/search/` has a `44×44px` clear button; citation chips (`[1][2]`) avoid overlapping touch zones and open a clickable `.ref-tip` tooltip; Mermaid diagrams switch to source only via the «Код» button; `RandomPour` can be skipped with a tap or `Escape`/`Enter`/`Space`.
- Pico CSS stays isolated in cascade layer `pico` (no new `!important`). Inside `<button>`, use `var(--app-ink)` / `var(--app-contrast)` instead of `--pico-color`; inside `<a>`, use `var(--app-bg)` instead of `--pico-background-color`.
- Reader scale (`data-font="xs..xl"` via `--app-zoom`), `>=44px` touch targets on mobile, `max(16px, ...)` form inputs, zero shadows/gradients.

Map: `src/styles/global.css`, `src/layouts/Layout.astro`, `src/components/NavBar.astro`, `src/components/SiteFooter.astro`, `src/utils/covers.ts`, `src/utils/article-summary.ts`, `docs/visual-identity.md`, `scripts/pack-cover.py`
Full: `.impeccable/design-full.md`
