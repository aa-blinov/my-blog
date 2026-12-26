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

## Overview

The site is a personal reading room with a quiet single-row top navigation,
dual light («Тёплая бумага») and warm dark («Тёплый вечер») themes, and
editorial flat mid-century cover illustrations for featured series and articles.
Onest carries UI, navigation, chips, feed headlines and metadata; Literata
carries reading prose and article headings; JetBrains Mono is reserved for code.

## Dual Themes

- **Light («Тёплая бумага», default when system is light)**: `#fcfbfa` canvas,
  `#f4f1ea` surface, `#ffffff` raised, `#e7e3da` rule, `#242320` ink, `#141413`
  contrast, `#6b6860` muted, `#2d6a4f` forest-green accent.
- **Dark («Тёплый вечер», default when system is dark)**: `#1a1917` canvas,
  `#24221f` surface, `#2b2824` raised, `#33302b` rule, `#dcd7cd` ink, `#f3efe7`
  contrast, `#9b958b` muted, `#e09f5a` honey-amber accent.
- Theme selection is stored under `theme-v2` in `localStorage` and applied
  inline before first paint in `Layout.astro`.

## Topic Chips, Dot-Free Metadata & Covers

- Topic indicators are soft pastel tinted pills (`.topic-chip--*`) without
  colored dots; counts appear in parentheses (`Все (289)`, `Мифы (32)`).
- Metadata rows omit middle dots (`·`), asterisks (`*`) and tildes (`~`), using
  spacing, commas, or slashes instead.
- Convention-based cover illustrations live in `public/covers/<slug>.webp`
  (`16:9` aspect ratio, zero text inside artwork), served by `src/utils/covers.ts`.
  Homepage feed rows crop covers to rounded `1:1` squares on the right; hero
  cards and article headers show them wide (`16:9`). In dark mode, covers get a
  gentle `brightness(0.92) contrast(1.02)` tone adjustment.

## Legacy Reference (pre-redesign notes below)

The site is a personal reading room with a compact top navigation. JetBrains
Mono shapes the navigation and hierarchy; Literata carries the prose in the
centered reading column. The archive is a chronological list with a date at
the right of each title.

Monster Green marks the current page, focus and hovered links. A hairline
separates the header from the page. The header keeps navigation visible and
groups font size and the accent can in one disclosure. The site is dark
only: the night palette is the palette.

## Colors

The tokens live in `src/styles/global.css` under the `app-` prefix, so they
cannot collide with the Pico CSS the site is built on.

### Primary

- **Monster Green** (`#95d600`): the accent of the system, and the green of
  the text too. On Night (`#13171f`) it measures 10.17:1. It marks the
  active file, the focus of the search field, a link under the pointer and
  the button that says the text was copied.
- **Monster Green Bright** (`#a8e00a`): the hover of the accent.
- **Monster Green Deep** (`#7ab800`) and the inks (`#4d7a00`, `#3f6600`):
  gone with the light theme and out of the palette. On white the lime
  measured 2.1:1, which is why the light theme needed the inks.

### The flavour palette

The can lineup of the series, held as tokens for data categories: any place
where one green cannot tell N things apart. A flavour never paints the
navigation, a link or a state — the chrome stays single-green.

- **Original** (`#95d600`): the green claw, the accent of the system.
  10.17:1 on Night.
- **Black** (`#0b0c0c`): the can the series ships in. On Night it is the
  background family itself, decorative only. 1.09:1.
- **Ultra White** (`#f0f1f3`): the silver-white zero-sugar can; the same value
  as Night Heading. 15.88:1.
- **Khaos** (`#ff8a00`): the all-orange juice can. The hue is measured off
  the can, the value is normalized for Night. 7.60:1.
- **Mango Loco** (`#19bcd9`): the turquoise of the Day of the Dead can,
  measured off the artwork and kept as measured. 7.89:1.
- **VR46** (`#ffe012`): The Doctor's yellow. Monster publishes no hex for the
  can, so the value follows the published descriptions. 13.61:1.
- **Ultra Black** (`#ce69d6`): the cherry of the black cherry can, a step
  brighter than the print so it clears AA on Night. 5.65:1.

The measured hues come from the annotated Commons photograph
`Monster Energy drinks 08.jpg` at 1920px: the green control and the orange
of Khaos read off the cans, the turquoise straight off the artwork. Photo
lighting dims and warms a can, so a measured hue is a hue, not a value: the
print-green of the control read `#62aa2f` before being anchored back to the
published `#95d600`, and every provenance is written next to its colour.

The reader pours a can in the header disclosure: the chosen flavour moves
the accent — links, marks, states — while the layout, the neutrals and the
type stay. The default is the Original green. Black is not offered: at
1.09:1 on Night the black can is the page itself. The swatches are plain
colour dots with no borders — the dark popup carries even the light cans —
and only the poured can wears a thin ring.

The same tokens carry the topic squares: `SECTION_FLAVOR` in `src/config.ts`
maps a section to a flavour, and the archive tree and the feed filter paint
a small square from it. This is the data-category use of the palette — one
green cannot tell five topics apart — and the square is fixed to the topic,
never to the poured can. A section without an entry gets no square.

### Neutral, the night theme

- **Night** (`#13171f`): the page.
- **Night Code** (`#1a1e28`): the fill of a code chip.
- **Night Rule** (`#202632`): the 1px line.
- **Night Ink** (`#c2c7d0`): the body text.
- **Night Heading** (`#f0f1f3`): the headings.
- **Night Contrast** (`#dfe3eb`): the strongest ink.
- **Night Muted** (`#7b8495`): the dates and the meta lines.

### The editor block

Code and diagrams live in a dark window: the block is `#24292e` and its
text is `#e1e4e8`. It keeps its own editor shade, a step off the page, so it
reads as a window of an editor inside the document rather than a part of
the document.

### Named rules

**The Single Highlight Rule.** One accent at a time, and the accent is
Monster Green unless the reader pours another can. It appears as a
reaction to a state, active, hovered, focused, copied, or as the mark on
a link. The flavour palette is not a licence for a second simultaneous
colour: the reader's can moves the one accent, and nothing else paints.

**The Ink Rule.** Retired with the light theme. The lime is now the text
green as well: 10.17:1 on Night. The inks of the light theme existed to
check green text against 4.5:1 on white, and there is no white left to
check against.

**The Dark Editor Rule.** A block of code is dark.

**The Pico Boundary Rule.** Pico lives in its own cascade layer and paints by
tag, so there are two borders it may not cross. A `<nav>` receives the styles
of a horizontal menu, so only real navigation goes in one, with its list
reset, while the structural blocks, the table of contents and the footer of
an article are `details` and `aside`. Inside an `<a>` Pico replaces
`--pico-color` with the primary, so a link that has to carry the colour of
the text takes it from its parent with `color: inherit`.

## Typography

JetBrains Mono Variable, with the fallbacks `'JetBrains Mono', 'Cascadia
Code', Consolas, monospace`, carries headings, navigation, metadata, controls,
code and interactive blocks. It is shipped through
`@fontsource-variable/jetbrains-mono` with Latin and Cyrillic subsets.

Literata Variable carries continuous article prose, including paragraphs,
lists, quotations and tables. It is shipped through
`@fontsource-variable/literata`; the Russian Cyrillic subset is preloaded and
the matching Latin subset loads when needed. The body uses Literata's normal
and italic styles, while headings and structural labels stay monospaced.
There are two families, each with a fixed role.

Page type is set in the tokens of the "Tokens and icons" section. Inside a component a
size may be written in `em` so that it follows the text around it: a disclosure
summary, a table-of-contents line, the caption of a card. These `em` values are
deliberate. They are the only literal font sizes in the stylesheet, and each one
sits in a component that sets its own text size.

### Hierarchy

- **Display, 2em, 700, 1.15** (`1.5em` on `<=991px`, `1.35em` on `<=640px`):
  the title of an article.
- **Headline, 1.5rem, 700, 1.2** (`1.35rem` on `<=991px`, `1.25rem` on
  `<=640px`): the headings of the sections on the home page, on `/blog/` and
  on a folder page. Inside an article the scale is the article's own: h2
  1.35em (`1.25em` / `1.18em`), h3 1.15em (`1.1em` / `1.06em`), h4 1em.
- **Title, 1.15rem, 700, 1.3** (`1.1rem` on `<=991px`, `1.05rem` on `<=640px`):
  the title of an article in a list.
- **Body, 1rem, 400, 1.6** (`1.58` line-height on `<=640px`): article prose in
  Literata.
- **Control, 0.8rem, 400**: the narrow-screen navigation, copy button,
  dates in the archive, series line and reading time. The search field uses
  the body size (floored at 16px so iOS does not zoom on focus).

### The reader scale

The size of the article text belongs to the reader. The root carries a
`data-font` attribute with one of five steps, and the article scales from it:
0.8rem, 0.9rem, 1rem, 1.15rem and 1.3rem. The choice is stored in the browser
under `font-size-v2`, and the inline script in the head of the layout applies
it before the first paint. The root scale applies to the interface and article.

The root font size is 85% of the browser default up to 640px wide, 90% on
tablets and laptops, and 100% from 1440px wide. The zoom factor multiplies it.

### Named rules

**The Two Typeface Rule.** Literata is for continuous prose. JetBrains Mono
is for headings, interface, code and structured data. Do not add a third
family.

**The Reader Scale Rule.** One root value scales the article and the interface.

**The Layer Rule.** Pico is imported into the cascade layer `pico`, so any
rule of ours beats it without `!important`. The stylesheet uses no
`!important`: a hand that reaches for it wants a more exact selector or a
rule that sits higher in the cascade.

## Layout

A single centered reading column has a normal maximum width of `45em`
including side padding. The visible line length follows Literata's glyph
width and the reader's selected text size.
Using `em` avoids shifts while the font loads. The width is not a setting:
one measure keeps the header and the text on one edge at every screen size,
and 45em of Literata is the reading line that works from a phone to a wide
monitor. Three widths used to be offered; the wide one pulled the text away
from the header and stretched the line past easy reading.

The navigation aligns to the normal column and wraps on narrow screens. It
scrolls with the page. The table of contents starts closed at every width.

## Elevation & Depth

There is none. `box-shadow`, `text-shadow`, `filter: drop-shadow`,
`backdrop-filter` and every gradient are switched off, including on hover
and in the mobile overlay. Where two things have to be told apart, a line is
drawn; where one thing has to be marked, a background is laid under it or
the colour of the text changes.

The keyboard focus is one outline: 2px of the primary with an offset of 2px,
and no shadow. Two box-shadows are left in the stylesheet, both outlines
rather than depth: the ring of the poured can in the header, and the node of
the map that a search has hit.

## Shapes

The radius scale has three steps and nothing else:

| Token | px | Role |
| --- | --- | --- |
| `none` | 0px | A line rather than a box: the rule of the table of contents, the divider under a heading. |
| `hairline` | 3px | The search field, the sort button, a row of the tree. |
| `sm` | 4px | The code block, the copy button, a link chip, the thumb of the scrollbar. |

Pico rounds its own elements at 0.25rem, which is 4.8px and off the scale,
so `--pico-border-radius` is set to 4px.

A circle is not a shape in this system. The scrollbar is 10px wide and its
thumb is 4px round, which is a rectangle with soft ends.

## Components

### Top navigation

The home, archive, search, random, notes and about links use the same type size and
weight. They form a left-aligned group that wraps with compact gaps when space
runs out. The current page uses square brackets in the accent, Monster Green
by default. The reading settings open from the icon at the upper right:
font size and a lineup of cans for the accent. Each can
carries its English name — `Monster Khaos`, `Monster Mango Loco` — in the
shared tooltip on hover and on keyboard focus.

The random link leads to `/random/`, a page that picks a published article
and replaces the address with it, so the back button returns where the reader
came from. Without JavaScript the page offers the archive instead. It stays
out of the sitemap.

### The reading progress

Article pages carry a 2px line pinned to the top edge of the viewport, filled
with the accent from the left in proportion to the scroll depth. It has no
track: an unfilled line is invisible, and a page too short to scroll shows no
line at all. `src/scripts/read-progress.js` moves it on `requestAnimationFrame`
and only when the element exists, so every other page pays nothing for it.

### The activity histogram

The archive opens with a bar per month from the first publication to the
current one, including the empty months as gaps: height is the article count
of the month against the peak month, the fill is Night Muted,
`--pico-muted-color`, and a month under the pointer turns accent. The caption
under the bars gives the
total and the range in words. The bars carry the month and the count in the
shared tooltip, and the whole figure is one labelled image for a screen
reader. It is a picture of the chronology below, not a control: it does not
link, filter or sort.

### Search

The page uses a full-width field with a visible label. Results show the
title, section and a short excerpt, with matched words marked in the selection
colour. Search matches query words across common Russian inflections. The `/`
key takes the reader to the field. Search announces the number of matches or
offers a link to the archive when there are none.

### The code block

- **Shape:** a 4px corner, the dark editor fill, the text in the editor
  colour.
- **Copy button:** in the top right corner, a 4px corner, and it turns green
  with the word "copied" once the text is on the clipboard.
- **Long lines** wrap rather than scroll, so the reader never has to move
  the block sideways.

### The link chip

A link to another article inside the text: a chip on the code fill, with a
1px rule, in Monster Green. Under the pointer it fills with green and the
text turns white.

### The meta line

Section lists put the date, a tilde and the reading time above the title.
Numbered series lists show the part number and the reading time. File names
and folder paths stay out of the interface. The archive and the recent articles on the home
page put the title first, with a muted day and month aligned to its right.
In the archive, a muted topic path sits below each title, with slashes between levels.
The home feed also shows a short summary and the reading time. Year and month headings separate groups
in the archive.

### The home feed

The home page opens with a short introduction, followed by the chronological
feed under its main heading, «Статьи». A row
is the archive row with details: the title, the day and month at the right,
the topic path, the summary and the reading time. The first row of the feed
is the lead: its title is emphasized above regular rows (`1.4em` desktop,
`1.28em` tablet, `1.15em` phone) while staying subordinate to the «Статьи»
heading above it, so the freshest article reads as the anchor of the feed
without crowding narrow screens. After a topic filter the lead follows the
filter: the newest article of the chosen topic takes the lead size. The rows
carry no rules; their spacing gives the rhythm, as in the archive. Under a
hover-capable pointer or in keyboard focus a row lays a Night Code fill under
itself; the fill lives only in the state, a resting row has no frame and no
fill.

The topic filter above the feed borrows the header idiom: each topic in
square brackets with its count, the current one with its brackets in the
accent and its name in the ink, the others muted. A topic with an entry in
`SECTION_FLAVOR` carries its own colour square before the bracket: the
flavour palette as data, because one green cannot tell five topics apart.
The square is fixed to the topic and never moves with the poured can. No
pills, no fills. The row never wraps: at the measure all six topics sit on
one line with the gaps trimmed, and narrower than that it scrolls sideways
inside itself, the next topic half-cut to invite the gesture. On a phone the
row bleeds to both screen edges.

Parts of one series published within a week collapse into one row: the
shared chevron, a title that starts with «Серия из 9 частей» (with the count
for that row), and the newest part's date. Opened, it lists the parts by number
on a 1px rule with a link to the whole series. «Показать ещё» is an outlined button at the control
border; the next row takes the focus so a keyboard reader continues where the
list grew.

The latest notes appear below the feed once there are published notes.

### The site footer

The footer groups its links in one wrapping row. The site-wide view count below
the links keeps the total and today's count on one line where
space allows. Keyboard focus on footer links is shown with a thicker underline.
Article counts use the existing date and reading-time line below the title.

### Section labels and topic grouping

The five active top-level labels are `ИИ`, `Разработка`, `Научпоп`, `Личное`
and `Проекты`. Each of them carries a topic square from `SECTION_FLAVOR`
before its name, in the archive tree and in the feed filter alike; the square
is data, so it never reacts to hover, focus or the poured can. The AI
section describes model capabilities, use and impact;
the development section describes implementation, architecture and tools.
Within popular science, the `Тело` hub groups the human-body articles and the
series `Тело и среда` under `/blog/science/body/`. Its two lists stay distinct,
and the existing article and series routes stay available. In the archive,
subtopics and series appear as text links connected by subtle lines beneath
their parent topics; a link beside the heading takes the reader to the
chronological list.

### The article header

Linked section names sit above the title. The date and reading time sit
below it, followed by a 1px rule. Asterisks take a muted tint of the current
accent, separate the metadata fields in the article header and related article
list, and wrap with the following field. The TXT link sits in the same row.

### The series line

Under the heading of a series: the name of the series, a tilde and "part N
of M". After the text, the neighbouring parts, with a label of 0.75rem in
the muted ink over the name of the article in the strong ink, and a column
at least 44px tall.

### The table of contents

A `details` with the summary "Содержание, N разделов" and a green `▸`
that turns 90 degrees when it opens. It appears closed by default in an
article with six or more second-level headings, from the left edge of the
text with no rule and no margins of its own, and the numbers are in the muted
ink. The summary is at least 44px tall on a phone.

Up to three neighbouring articles appear after the text.

### The note entry

A short note in the feed: the time as an anchor, the text, and a rule under
it. Arriving at an anchor tints the note for three seconds and lets the
tint go.

## Tokens and icons

Every value that a component reuses is a token in `:root` of
`src/styles/global.css`. The scales are:

| Group | Tokens | Values |
| --- | --- | --- |
| Spacing | `--app-spacing-xs` to `--app-spacing-3xl` | 0.15rem, 0.25rem, 0.5rem, 1rem, 1.5rem, 2rem, 3rem, 4rem |
| Type | `--app-font-control`, `--app-font-caption`, `--app-font-xs` to `--app-font-xl` | 0.8rem, 0.7rem, then 0.8rem, 0.9rem, 1rem, 1.15rem, 1.3rem |
| Radius | `--app-radius-xs`, `--app-radius-sm` | 3px, 4px |
| Touch | `--app-touch-target` | 44px, the smallest height of any control on a touch screen |
| Form | `--pico-form-element-spacing-vertical`, `--pico-form-element-spacing-horizontal` | 0.5rem, 0.75rem: a Pico field or button lands at 44–50px from phone to desktop |
| Control border | `--pico-form-element-border-color`, `--mm-control-line` | the muted grey mixed 85% into the background: 3.8:1 on Night, so a field or a button stays findable (WCAG 1.4.11 asks 3:1). Containers keep the thin rule |
| Icon | `--app-icon-size` | 1em, so an icon follows the text it sits beside |

Where a component needs one value that the scales do not cover, it is named
in the stylesheet and the token is added here, not left as a literal.

The interface draws its icons from one set: outline, a 24-unit grid, a
1.5 stroke and `currentColor`. The paths are in `src/utils/icons.ts`, the
`Icon` component puts them on the page, and the `.icon` class sets the size.
The set is the Heroicons outline set, which is MIT licensed.

Text characters are not used as interface icons. The disclosure chevron of
a summary, the table of contents or a filter uses the shared chevron.
The close control of a card uses the cross from the same set.

Three text characters remain on purpose: the arrows and the crosses in the
text of an article, which are words, and the markers of the legend of the
picker (`+`, `!`, `~`, `×`), which are the legend itself.

## Do's and Don'ts

- **Do** set article prose in Literata, with JetBrains Mono for headings,
  buttons, dates, navigation, code and diagrams.
- **Do** use Monster Green on states and on links: the active page, the
  focus, the hover, the copy.
- **Do** separate two zones with a 1px rule in Night Rule, and mark an
  element with a fill in Night Code.
- **Do** keep the code blocks and the diagrams in the dark window.
- **Do** show the article title first in chronological lists, with dates in
  muted text and clear year and month headings; the home feed adds the topic
  path, summaries and reading time, and folds a burst of one series into one
  row.
- **Do** give the reader the size of the text and remember the choice; the
  column keeps one measure.
- **Do** give a tap target at least 44px on a phone.
- **Do** set the text of a field to at least 16px: below that, iOS zooms the
  page when the field takes focus.
- **Do** give anything a reader clicks or types into a border of at least 3:1
  against the background, and let "reduce motion" switch every transition off.
- **Do** keep the structural blocks out of a `<nav>`: the table of contents
  in a `details`, the footer of an article in an `aside`.
- **Do** set the colour of a text link on the parent and give the link
  `color: inherit`.
- **Do** carry the reader past the end of the text: the neighbouring part of
  the series, three neighbouring articles from the same folder, the line of
  the author.
- **Do** use a chevron where a section expands, such as the table of contents.
- **Don't** use shadows, glows, blurs or gradients on any surface, in any
  state.
- **Don't** run two accents at once: the interface carries one accent, the
  default green or the reader's chosen can, and flavours never decorate
  alongside it. Don't fill a large area with the accent.
- **Don't** set lime `#95d600` on white, or white on lime.
- **Don't** draw cards: an article in a list is a title and a meta line, with
  no frame and no fill.
- **Don't** replace the text marks `▸`, `→` and `~` with graphics, and
  don't put emoji in the interface.
- **Don't** add a third type family.
- **Don't** make the reader scroll a block of code sideways.
