# Stand specification for blinov.monster

`scripts/review-stand.py` serves `dist/` from `127.0.0.1:0` over Python's stdlib HTTP server, runs
system `/usr/bin/google-chrome` via Playwright (`chromium_sandbox=True`, `service_workers="block"`),
blocks every cross-origin request, logs telemetry to `metrics.json` + `stand-summary.md`, and saves
20 fixed viewport PNGs.

## Viewport settings

- Locale: `ru-RU`
- Desktop context: `1440×900`, `color_scheme="light"`, `has_touch=False`, `device_scale_factor=1`
- Mobile context: `390×844`, `color_scheme="light"`, `has_touch=True`, `is_mobile=True`, `device_scale_factor=2`
- Dark check context: `390×844`, `color_scheme="dark"`, `has_touch=True`, `is_mobile=True`, `device_scale_factor=2`

Never change routes, viewport sizes, locale, or default theme mid-series: doing so breaks
round-to-round comparability.

## Fixed 20-frame manifest

### Desktop (`1440×900`, light)

| # | File | Route | State |
| --- | --- | --- | --- |
| 01 | `01-home-desktop.png` | `/` | Top of page |
| 02 | `02-home-footer-desktop.png` | `/` | Scrolled to bottom (`.feed-more` + `footer`) |
| 03 | `03-article-popsci-desktop.png` | `/blog/science/culture/why-humans-started-shaking-hands/` | Top (eyebrow, cover, title, meta, collapsed TOC, lead) |
| 04 | `04-article-reftip-desktop.png` | `/blog/science/culture/why-humans-started-shaking-hands/` | First `.content a.ref[data-tip]` hovered, `#ref-tip` visible |
| 05 | `05-article-mermaid-desktop.png` | `/blog/ai/rag-why-the-bot-is-wrong/` | `.mermaid-wrapper` rendered SVG scrolled into view |
| 06 | `06-series-desktop.png` | `/blog/science/culture/thailand/` | Series cover, intro, parts list |
| 07 | `07-archive-desktop.png` | `/blog/` | Activity histogram, topic tree, chronology start |
| 08 | `08-search-desktop.png` | `/search/` | Focused input, index + lemmas loaded, query `сна` rendered |
| 09 | `09-book-desktop.png` | `/book/` | Top of offline book center |
| 10 | `10-picker-desktop.png` | `/blog/science/mental-health/antidepressants/picker/` | Disclaimer + interactive picker top |
| 11 | `11-about-desktop.png` | `/about-me/` | Top of about page |

### Mobile (`390×844`, touch, 2×)

| # | File | Route | State |
| --- | --- | --- | --- |
| 12 | `12-home-mobile.png` | `/` | Top (light theme) |
| 13 | `13-home-footer-mobile.png` | `/` | Scrolled to bottom (pagination + footer) |
| 14 | `14-home-aa-mobile.png` | `/` | `Aa` popover expanded (`details.reader-settings[open]`) |
| 15 | `15-article-mobile.png` | `/blog/science/culture/why-humans-started-shaking-hands/` | Top |
| 16 | `16-article-reftip-mobile.png` | `/blog/science/culture/why-humans-started-shaking-hands/` | First `.content a.ref[data-tip]` tapped, interactive `#ref-tip` visible |
| 17 | `17-archive-mobile.png` | `/blog/` | Top |
| 18 | `18-search-mobile.png` | `/search/` | Focused input, query `сна` rendered |
| 19 | `19-book-mobile.png` | `/book/` | Top |
| 20 | `20-home-dark-mobile.png` | `/` | Top (`color_scheme="dark"`, «Тёплый вечер») |

## Telemetry (`metrics.json` and `stand-summary.md`)

Recorded on every capture run:

- Git short HEAD SHA, dirty state, `dist/index.html` mtime, `dist/book/book-manifest.json` summary
- Per-route: `domContentLoadedMs`, `loadMs`, `fcpMs`, `htmlBytes`, `transferBytes`, `requestCount`,
  `consoleErrors`, `pageErrors`, `failedLocalRequests`, `brokenImages`, `horizontalOverflowPx`
- Search: `searchIndexBytes`, `searchLemmasBytes`, `indexLoadMs`, `queryFilterMs` (for `сна`),
  `visibleResultsCount`
- Mobile tap-target audit (`390×844`): UI chrome controls vs inline prose/`a.ref` links smaller than
  `44×44px`, with selector/text samples
- Blocked external URLs (expected empty unless an accidental external call or view counter triggers)

## Known stand artifacts

- `workers/views/` is not served on the local static stand, so aggregate site/article view counts are
  absent during review capture.
- Blocked cross-origin requests are intentionally aborted by the stand; console noise generated
  solely by aborting a logged cross-origin URL is recorded under `blockedExternalUrls`, not as a
  local console error.

## Exit conditions

`scripts/review-stand.py` exits non-zero if any local request returns `>=400`, any local
`consoleErrors` or `pageErrors` occur, any image fails to decode, or any required interactive state
(`#ref-tip`, `.mermaid-wrapper svg`, `details.reader-settings[open]`, visible search result) misses.
