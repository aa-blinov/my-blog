# Visual Identity: Editorial Covers

This guide is the single source of truth for generating, packing, and auditing
editorial cover illustrations for **blinov.monster**. Every published article
and multi-part series uses a cover discovered automatically by path convention
in `src/utils/covers.ts`, so article Markdown files and `flow.json` /
`brief.json` revision hashes are never modified when a cover is added or
refreshed.

## Aesthetic Direction

Flat mid-century modern editorial print/vector illustration in the spirit of
*Arzamas*, *The New Yorker*, and *Aeon*.

- Calm, intelligent, cultured, tactile — printed-paper clarity.
- Crisp fine outlines and flat matte color fills.
- **Avoid**: cartoon exaggeration, glossy 3D renders, photorealism, neon or
  oversaturated hues, drop shadows, ambient glows, heavy gradients, dark
  backgrounds, visual clutter, and stock-photo clichés.

## Exact Palette

| Role | Hex | Usage |
| --- | --- | --- |
| Warm cream paper background | `#F7F4EC` | Solid edge-to-edge canvas touching all four corners |
| Warm navy ink | `#2B3542` | Thin clean outlines, structural details, primary dark accents |
| Soft turquoise | `#88B8BE` | Water, sky, signal, analytical elements |
| Warm terracotta | `#C96A4A` | Focal accents, contrast, warmth, architecture |
| Ochre | `#E2B86B` | Light, metal, paper, highlights, warmth |
| Sage green | `#78A27A` | Organic forms, calm balance, plants, calm data |

Pick **3–4 accent hues** from the table plus `#2B3542` ink for each cover so
every image shares one family while keeping variety across the feed.

## Format, Composition & Safe Zone

- **Output file**: `960×540` (`16:9`) WebP (`quality=84`, `method=6`).
- **Central safe zone**: place **one** iconic, concrete conceptual metaphor
  dead-center inside the central `1:1` square (`540×540` safe zone) with
  generous empty `#F7F4EC` cream paper margin on all four edges.
- **Why**: the same asset is displayed wide (`16:9`) in hero cards and article
  headers, and cropped to a rounded `1:1` square thumbnail (`.feed-thumb`) on
  the homepage feed. Keeping the subject centered prevents clipping in either
  framing.
- **Strict negative rules**:
  - ZERO text, ZERO letters, ZERO numbers, ZERO symbols resembling words
  - ZERO watermarks or signatures
  - ZERO borders, frames, rounded card outlines, or corner vignettes
  - ZERO corner color blobs or full-bleed colored backgrounds
  - ZERO dark-mode-only backgrounds — dark theme automatically applies
    `filter: brightness(0.92) contrast(1.02)` in CSS

## Reusable Prompt Template

Replace `{SUBJECT_METAPHOR}` with 2–3 concrete English sentences describing the
single centered metaphor and specifying 3–4 hues from the palette above:

```text
Generate a single editorial illustration image (16:9 landscape aspect ratio).

Style bible (strictly follow):
- Flat mid-century editorial print/vector illustration in the spirit of Arzamas / The New Yorker / Aeon.
- Muted warm coastal palette: soft turquoise (#88B8BE), warm terracotta (#C96A4A), ochre (#E2B86B), sage green (#78A27A), warm navy (#2B3542), solid warm cream paper background (#F7F4EC).
- Clean, calm, intelligent, cultured aesthetic — NO cartoon exaggeration, NO glossy 3D, NO photorealism, NO neon colors, NO dark shadows, NO gradients.
- STRICT: ZERO text, ZERO letters, ZERO numbers, ZERO watermarks, ZERO borders, ZERO frames, ZERO corner blobs or decorative vignettes anywhere in the image.
- Keep the solid #F7F4EC cream paper background uniform all the way to all four edges and corners.
- Keep the single focal subject well-centered with generous empty breathing room around all edges so both a 16:9 wide crop and a 1:1 center square crop look balanced.

Subject:
{SUBJECT_METAPHOR}
```

### Turning Abstract Titles into Metaphors

- Favor **physical everyday objects, architecture, diagrams-without-labels,
  natural cross-sections, optical/geometric instruments, or quiet vignettes**.
- Avoid clichés: glowing brains, generic floating gears, lightbulbs over heads,
  humanoid sci-fi robots, neon matrix streams, or literal screenshots with UI
  text.
- Keep neighboring articles in the same section visually distinct (vary
  silhouette, orientation, and dominant accent color).

## File Paths & Discovery

`src/utils/covers.ts` checks `public/covers/` at build time:

- **Article**: `public/covers/<section>/.../<slug>.webp`
  (mirrors `src/content/blog/<section>/.../<slug>.md` without `.md`)
- **Series**: `public/covers/<series-folder>.webp`
  (mirrors `src/content/blog/<series-folder>/`)

Example:
- `src/content/blog/dev/why-leap-seconds-break-servers.md` ->
  `public/covers/dev/why-leap-seconds-break-servers.webp`
- `src/content/blog/science/culture/thailand/` ->
  `public/covers/science/culture/thailand.webp`

## Tooling & Workflow

Use `scripts/pack-cover.py` to pack, audit, and visually review covers:

```bash
# Pack one generated image into 960x540 WebP and check corner background uniformity
python3 scripts/pack-cover.py <src_image> <slug>

# Audit all published articles and series (excludes drafts and about-* intros)
python3 scripts/pack-cover.py --audit
python3 scripts/pack-cover.py --audit --strict

# Render a labeled contact sheet for fast visual QA
python3 scripts/pack-cover.py --contact-sheet /tmp/covers-sheet.png --cols 6 <slug1> <slug2> ...
```

### Service Worker Cache Rule

`public/sw.js` serves `/covers/*` **cache-first**. Adding a brand-new cover
URL works immediately, while **replacing an existing published cover file at
the same path** requires bumping `CACHE` in `public/sw.js` (e.g. `blog-v2` ->
`blog-v3`) so returning offline-cached visitors receive the updated image.
