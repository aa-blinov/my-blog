---
name: blinov.monster
description: A quiet personal blog with a chronological archive, Literata prose, a monospaced interface and one green accent.
colors:
  monster-green: "#95d600"
  monster-green-bright: "#a8e00a"
  flavor-original: "#95d600"
  flavor-black: "#0b0c0c"
  flavor-ultra-white: "#f0f1f3"
  flavor-khaos: "#ff8a00"
  flavor-mango: "#19bcd9"
  flavor-vr46: "#ffe012"
  flavor-ultra-black: "#ce69d6"
  on-accent: "#ffffff"
  on-accent-night: "#13171f"
  paper: "#ffffff"
  night: "#13171f"
  night-code: "#1a1e28"
  night-rule: "#202632"
  night-ink: "#c2c7d0"
  night-heading: "#f0f1f3"
  night-contrast: "#dfe3eb"
  night-muted: "#7b8495"
  editor-block: "#24292e"
  editor-text: "#e1e4e8"
typography:
  display:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Cascadia Code, Consolas, monospace"
    fontSize: "2em"
    fontWeight: 700
    lineHeight: 1.125
  headline:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Cascadia Code, Consolas, monospace"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.2
  title:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Cascadia Code, Consolas, monospace"
    fontSize: "1.15rem"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "Literata Variable, Literata, Georgia, serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Cascadia Code, Consolas, monospace"
    fontSize: "0.8rem"
    fontWeight: 400
    lineHeight: 1.2
  caption:
    fontFamily: "JetBrains Mono Variable, JetBrains Mono, Cascadia Code, Consolas, monospace"
    fontSize: "0.7rem"
    fontWeight: 400
    lineHeight: 1.7
rounded:
  none: "0px"
  hairline: "3px"
  sm: "4px"
spacing:
  xs: "0.15rem"
  sm: "0.25rem"
  md: "0.5rem"
  base: "1rem"
  lg: "1.5rem"
  xl: "2rem"
  page: "2rem"
components:
  nav-button:
    backgroundColor: "transparent"
    textColor: "{colors.night-ink}"
    size: "44px"
    rounded: "{rounded.sm}"
  nav-button-hover:
    backgroundColor: "transparent"
    textColor: "{colors.monster-green}"
  search-input:
    backgroundColor: "{colors.night-code}"
    textColor: "{colors.night-contrast}"
    border: "{colors.night-muted}"
    rounded: "{rounded.sm}"
  search-input-focus:
    border: "{colors.monster-green}"
  code-block:
    backgroundColor: "{colors.editor-block}"
    textColor: "{colors.editor-text}"
    rounded: "{rounded.sm}"
  link-chip:
    backgroundColor: "{colors.night-code}"
    textColor: "{colors.monster-green}"
    border: "{colors.night-rule}"
    rounded: "{rounded.sm}"
  post-title-link:
    backgroundColor: "transparent"
    textColor: "{colors.night-contrast}"
    typography: "{typography.title}"
---

# Design system: blinov.monster

<!-- impeccable:design-map -->
Name: blinov.monster
Colors: primary: monster-green #95d600; surface: editor-block #24292e; neutral: paper #ffffff; on-primary: on-accent #ffffff; on-surface: editor-text #e1e4e8; neutral: night #13171f (+15 more in the sidecar)
Fonts: JetBrains Mono Variable (display, headline, title, label, caption); Literata Variable (body)
Spacing: xs 0.15rem, sm 0.25rem, md 0.5rem, base 1rem, lg 1.5rem, xl 2rem, page 2rem
Radius: none 0px, hairline 3px, sm 4px
Rules:
- The Single Highlight Rule. One accent at a time, and the accent is
- The Ink Rule. Retired with the light theme.
- The Dark Editor Rule. A block of code is dark.
- The Pico Boundary Rule. Pico lives in its own cascade layer and paints by
- The Two Typeface Rule. Literata is for continuous prose.
- The Reader Scale Rule. One root value scales the article and the interface.
- The Layer Rule. Pico is imported into the cascade layer `pico`, so any
Don't:
- Don't use shadows, glows, blurs or gradients on any surface, in any
- Don't run two accents at once: the interface carries one accent, the
- Don't set lime `#95d600` on white, or white on lime.
- Don't draw cards: an article in a list is a title and a meta line, with
- Don't replace the text marks `▸`, `→` and `~` with graphics, and
- Don't add a third type family.
- Don't make the reader scroll a block of code sideways.
Do:
- Do colour the H2 and H3 inside an article with the accent of the chosen can; the H1 stays light.
- Do set article prose in Literata, with JetBrains Mono for headings,
- Do use Monster Green on states and on links: the active page, the
- Do separate two zones with a 1px rule in Night Rule, and mark an
- Do keep the code blocks and the diagrams in the dark window.
- Do show the article title first in chronological lists, with dates in
- Do give the reader the size of the text and remember the choice; the
- Do give a tap target at least 44px on a phone.
- Do set the text of a field to at least 16px: below that, iOS zooms the
- Do give anything a reader clicks or types into a border of at least 3:1
- Do keep the structural blocks out of a `<nav>`: the table of contents
- Do set the colour of a text link on the parent and give the link
- Do carry the reader past the end of the text: the neighbouring part of
- (+1 more)
Map: src/styles/global.css
Map: src/config.ts
Map: src/scripts/read-progress.js
Map: src/utils/icons.ts
Full: .impeccable/design-full.md (read a section when you need its detail)
