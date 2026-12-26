# Visual Identity: Editorial Covers

This guide is the single source of truth for generating, validating, packing,
and auditing editorial cover illustrations for **blinov.monster**. Every
published article and multi-part series uses a cover discovered automatically
by path convention in `src/utils/covers.ts` (`.svg` first, falling back to
legacy `.webp`), so article Markdown files and `flow.json` / `brief.json`
revision hashes are never modified when a cover is added or refreshed.

## Aesthetic Direction

Flat mid-century modern editorial print/vector illustration in the spirit of
*Arzamas*, *The New Yorker*, and *Aeon*.

- Calm, intelligent, cultured, tactile — screenprint clarity.
- Crisp warm-navy ink outlines with flat matte color fills (one lighter/darker
  flat shade step per hue is allowed for print depth; zero gradients).
- **Avoid**: cartoon exaggeration, glossy 3D renders, photorealism, neon or
  oversaturated hues, drop shadows, ambient glows, heavy gradients, dark
  backgrounds, visual clutter, and stock-photo clichés.

## Exact Palette

Every SVG cover uses **only** colors from this approved palette (case-insensitive):

| Family | Base | Light | Dark | Role |
| --- | --- | --- | --- | --- |
| Paper canvas | `#F7F4EC` | `#F0ECE0` | `#EAE3D2`, `#D6CEBC` | Edge-to-edge background and subtle paper/surface tones |
| Ink | `#2B3542` | — | — | Clean outlines, structural details, primary dark accents |
| Turquoise | `#88B8BE` | `#B7D4D8` | `#5A8E96` | Water, sky, signal, analytical elements |
| Terracotta | `#C96A4A` | `#DF9A82` | `#9E4B31` | Focal accents, warmth, architecture |
| Ochre | `#E2B86B` | `#EED29A` | `#C39543` | Light, brass, paper, highlights |
| Sage | `#78A27A` | `#A7C4A8` | `#537C55` | Organic forms, calm balance, plants |

Pick **3–4 accent hues** (plus `#2B3542` ink) per cover on the solid `#F7F4EC`
canvas so every image shares one visual family while keeping variety across
the feed.

## Primary Workflow: Standardized Editorial SVG

New covers are authored as clean, self-contained **editorial SVG** files
(`public/covers/<slug>.svg`). Compared to raster generation, SVGs require zero
image-generation quota, stay tiny (~2–10 KB), stay razor-sharp at every DPI,
and allow strict programmatic guarantees (zero text, exact palette, clean
margins).

### Hard SVG Specification

- Root element:
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540" width="960" height="540">`
- First drawable child: full-bleed background rectangle:
  `<rect x="0" y="0" width="960" height="540" fill="#F7F4EC"/>`
- **Stroke style**: `stroke="#2B3542"`, `stroke-width="2.5"` on main outer
  contours and `1.4`–`1.8` on interior lines, `stroke-linecap="round"`,
  `stroke-linejoin="round"`.
- **Safe zone**: keep **all** ink and fills comfortably inside
  `x: 240..720`, `y: 55..485` (the central `1:1` square crop area with wide
  empty `#F7F4EC` margin on all four edges) so both `16:9` hero/article display
  and `1:1` homepage `.feed-thumb` crops look balanced without slicing.
- **Craft floor**: at least `18` geometric primitives (excluding the
  background `<rect>`), at least `4` `<path>` elements (expressive curves, not
  just boxes/circles), at least `3` distinct approved accent colors, file size
  `1.5 KB..45 KB`.
- **Hard bans** (rejected by `scripts/pack-cover.py`):
  - ZERO `<text>`, `<tspan>`, `<textPath>` — zero letters, words, or digits
  - ZERO `<script>`, `<foreignObject>`, `<image>`, `on*` event attributes, or
    external URLs
  - ZERO `<filter>`, `<linearGradient>`, `<radialGradient>`, shadows, or blurs
  - ZERO frames, borders, rounded card outlines, corner shapes, or dark
    backgrounds
- **Dark mode**: CSS applies `filter: brightness(0.92) contrast(1.02)`
  automatically; never draw dark-mode-only covers.

### Copy-Paste SVG Prompt Template

Replace `{SUBJECT_METAPHOR}` with 2–3 concrete English sentences describing the
single centered metaphor:

```text
Draw ONE flat mid-century modern editorial print SVG illustration for blinov.monster (in the calm, intelligent spirit of Arzamas, The New Yorker, and Aeon).

Output ONLY raw valid SVG markup — no prose, no markdown fences:
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540" width="960" height="540">
  <rect x="0" y="0" width="960" height="540" fill="#F7F4EC"/>
  ...
</svg>

Strict rules:
- Use ONLY these exact hex colors:
  Canvas: #F7F4EC (edge-to-edge solid background)
  Paper shading: #F0ECE0, #EAE3D2, #D6CEBC
  Ink outlines: #2B3542
  Turquoise: #88B8BE (light #B7D4D8, dark #5A8E96)
  Terracotta: #C96A4A (light #DF9A82, dark #9E4B31)
  Ochre: #E2B86B (light #EED29A, dark #C39543)
  Sage: #78A27A (light #A7C4A8, dark #537C55)
- Use flat matte fills (layered light/dark screenprint planes are encouraged).
- Use stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round" with stroke-width="2.5" on outer shapes and "1.4"-"1.8" on interior details.
- Place the single focal metaphor inside the central square safe zone: x in [240, 720], y in [55, 485]. Leave generous empty #F7F4EC cream margin around all four edges (no frame, no border, no corner blobs, no full-bleed colored panels).
- Craftsmanship: use at least 25-60 thoughtful primitives with smooth Bezier <path> curves, overlapping planes, small geometric accents (echo arcs, dotted orbits, subtle shadow ellipses in #EAE3D2/#D6CEBC directly beneath the object) so it reads like a real magazine spot illustration, NOT basic clipart.
- Hard bans: NO <text>, <tspan>, <textPath>, letters, numbers, digits, <filter>, <linearGradient>, <radialGradient>, <image>, <script>, <foreignObject>, on* attributes, or external URLs.

Subject:
{SUBJECT_METAPHOR}
```

### Turning Abstract Titles into Metaphors

- Favor **physical everyday objects, architecture, label-free cross-sections,
  optical/geometric instruments, botanical forms, or quiet vignettes**.
- Avoid clichés: glowing brains, floating gears, lightbulbs over heads,
  humanoid sci-fi robots, neon matrix streams, or UI screenshots with text.
- Keep neighboring articles in the same section visually distinct (vary
  silhouette, orientation, and dominant accent color).

## File Paths & Discovery

`src/utils/covers.ts` checks `public/covers/` at build time (`.svg` first,
then `.webp`):

- **Article**: `public/covers/<section>/.../<slug>.svg` (or legacy `.webp`)
- **Series**: `public/covers/<series-folder>.svg` (or legacy `.webp`)

The 62 earliest covers generated during the initial redesign remain as
`960×540` `.webp` files in the exact same palette; all new covers use `.svg`.

## Tooling & Workflow

Use `scripts/pack-cover.py` to validate, pack, audit, and preview covers:

```bash
# Validate and save an editorial SVG cover (from stdin or file)
python3 scripts/pack-cover.py --svg-stdin <slug> < cover.svg
python3 scripts/pack-cover.py cover.svg <slug>

# Render SVG cover(s) in headless Chrome and verify corners, margins, and density
python3 scripts/pack-cover.py --verify-svg <slug1> <slug2>

# Pack a legacy raster cover into 960x540 WebP
python3 scripts/pack-cover.py <src_image> <slug>

# Audit all published articles and series (excludes drafts and about-* intros)
python3 scripts/pack-cover.py --audit --strict --render-check

# Render a mixed .svg/.webp contact sheet via Chrome for visual QA
python3 scripts/pack-cover.py --contact-sheet /tmp/covers-sheet.png --cols 6 <slug1> <slug2> ...
```

### Service Worker Cache Rule

`public/sw.js` serves `/covers/*` **cache-first**. Adding a brand-new cover
URL works immediately, while **replacing an existing published cover file at
the same path** requires bumping `CACHE` in `public/sw.js` (e.g. `blog-v3` ->
`blog-v4`) so returning offline-cached visitors receive the updated image.
