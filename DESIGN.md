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
- Light («Тёплая бумага»): `#fcfbfa` canvas, `#f4f1ea` surface, `#e7e3da` rule, `#242320` ink, `#141413` contrast, `#6b6860` muted, `#2d6a4f` forest-green accent.
- Dark («Тёплый вечер»): `#1a1917` canvas, `#24221f` surface, `#33302b` rule, `#dcd7cd` ink, `#f3efe7` contrast, `#9b958b` muted, `#e09f5a` honey-amber accent.
- Editorial code blocks remain dark (`#24292e` / `#e1e4e8`) in both themes for Shiki syntax contrast.

Fonts:
- **Onest Variable**: navigation, topic chips, feed headlines, metadata, buttons, interactive controls.
- **Literata Variable**: article reading prose, hero title, article `h1`/`h2`/`h3`.
- **JetBrains Mono Variable**: code blocks and inline code only.

Rules:
- Dual light and warm-dark themes via `data-theme="light"|"dark"` on `<html>`, persisted in `localStorage['theme-v2']`, respecting `prefers-color-scheme` when unset and applied before first paint.
- Topic labels use soft pastel tinted pills (`.topic-chip--science`, `--myths`, `--ai`, `--dev`, `--projects`, `--neutral`) with **no colored dots** and counts in parentheses (`Мифы (32)`, `Научпоп (180)`).
- **No dot/asterisk/tilde separators (`·`, `*`, `~`) in metadata**: separate metadata items cleanly with flex spacing, slashes, or commas.
- Editorial covers live in `public/covers/<slug>.webp` (`16:9`, muted coastal mid-century print style, zero text inside images) and are discovered automatically by `src/utils/covers.ts` without modifying article Markdown hashes.
- Reader scale (`data-font="xs..xl"` via `--app-zoom`), `>=44px` touch targets on mobile, `max(16px, ...)` form inputs, zero shadows/gradients, Pico isolated in cascade layer `pico`, no new `!important`.

Map: `src/styles/global.css`, `src/layouts/Layout.astro`, `src/components/NavBar.astro`, `src/utils/covers.ts`, `src/utils/article-summary.ts`
Full: `.impeccable/design-full.md`
