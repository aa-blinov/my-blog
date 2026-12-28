#!/usr/bin/env python3
"""Subset the 8 variable fonts used by the site and regenerate src/styles/fonts.css.

Outputs compact committed .woff2 files under src/assets/fonts/ so CI and builds
never require fontTools at build time.
"""

from __future__ import annotations

import glob
import io
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "src" / "assets" / "fonts"
FONTS_CSS = REPO_ROOT / "src" / "styles" / "fonts.css"

TYPOGRAPHY_CHARS = set(
    "«»—–…·×÷±≤≥≈≠°→←↑↓↔−′″§©®™•†‡“”„‘’₽№€£¥฿\u00a0\u2009\u202f\u2011\u0301"
)
LAYOUT_FEATURES = [
    "kern", "liga", "clig", "tnum", "lnum", "pnum", "onum", "locl", "mark", "mkmk", "ccmp",
]


def collect_corpus_chars() -> set[str]:
    chars: set[str] = set()
    for pat in [
        "src/content/**/*.md",
        "src/**/*.astro",
        "src/**/*.ts",
        "src/**/*.js",
        "src/**/*.css",
    ]:
        for raw_path in glob.glob(str(REPO_ROOT / pat), recursive=True):
            chars.update(Path(raw_path).read_text("utf-8", errors="ignore"))
    return chars


def format_unicode_range(codepoints: list[int]) -> str:
    if not codepoints:
        return ""
    cps = sorted(set(codepoints))
    ranges: list[str] = []
    start = end = cps[0]
    for cp in cps[1:]:
        if cp == end + 1:
            end = cp
        else:
            ranges.append(f"U+{start:X}" if start == end else f"U+{start:X}-{end:X}")
            start = end = cp
    ranges.append(f"U+{start:X}" if start == end else f"U+{start:X}-{end:X}")
    return ", ".join(ranges)


def main() -> int:
    chars = collect_corpus_chars()
    cyr_keep = (
        {chr(c) for c in range(0x0400, 0x0460)}
        | TYPOGRAPHY_CHARS
        | {c for c in chars if 0x0400 <= ord(c) <= 0x052F}
    )
    lat_keep = (
        {chr(c) for c in range(0x0020, 0x007F)}
        | TYPOGRAPHY_CHARS
        | {c for c in chars if 0x00A0 <= ord(c) <= 0x024F or 0x2000 <= ord(c) <= 0x22FF}
    )

    specs = [
        ("Onest Variable", "normal", "400 700", "onest-cyrillic-wght-normal.woff2",
         "node_modules/@fontsource-variable/onest/files/onest-cyrillic-wght-normal.woff2",
         cyr_keep, {"wght": (400, 700)}),
        ("Onest Variable", "normal", "400 700", "onest-latin-wght-normal.woff2",
         "node_modules/@fontsource-variable/onest/files/onest-latin-wght-normal.woff2",
         lat_keep, {"wght": (400, 700)}),
        ("Literata Variable", "normal", "400 700", "literata-cyrillic-wght-normal.woff2",
         "node_modules/@fontsource-variable/literata/files/literata-cyrillic-wght-normal.woff2",
         cyr_keep, {"wght": (400, 700)}),
        ("Literata Variable", "normal", "400 700", "literata-latin-wght-normal.woff2",
         "node_modules/@fontsource-variable/literata/files/literata-latin-wght-normal.woff2",
         lat_keep, {"wght": (400, 700)}),
        ("Literata Variable", "italic", "400 700", "literata-cyrillic-wght-italic.woff2",
         "node_modules/@fontsource-variable/literata/files/literata-cyrillic-wght-italic.woff2",
         cyr_keep, {"wght": (400, 700)}),
        ("Literata Variable", "italic", "400 700", "literata-latin-wght-italic.woff2",
         "node_modules/@fontsource-variable/literata/files/literata-latin-wght-italic.woff2",
         lat_keep, {"wght": (400, 700)}),
        ("JetBrains Mono Variable", "normal", "400 600", "jetbrains-mono-cyrillic-wght-normal.woff2",
         "node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-cyrillic-wght-normal.woff2",
         cyr_keep, {"wght": (400, 600)}),
        ("JetBrains Mono Variable", "normal", "400 600", "jetbrains-mono-latin-wght-normal.woff2",
         "node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2",
         lat_keep, {"wght": (400, 600)}),
    ]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    css_blocks = [
        "/* Subsetted cyrillic + latin variable fonts committed under src/assets/fonts/.",
        "   Regenerate with: python3 scripts/subset-fonts.py */",
        "",
    ]

    total_in = 0
    total_out = 0
    core_in = 0
    core_out = 0
    for family, style, weight_range, out_name, src_rel, keep, axes in specs:
        src_path = REPO_ROOT / src_rel
        raw = src_path.read_bytes()
        font = TTFont(io.BytesIO(raw))

        # Run Subsetter BEFORE instantiateVariableFont to avoid fontTools gvar KeyError on Literata.
        opts = Options()
        opts.flavor = "woff2"
        opts.layout_features = LAYOUT_FEATURES
        opts.name_IDs = [0, 1, 2, 4, 6]
        opts.hinting = False
        subsetter = Subsetter(options=opts)
        subsetter.populate(text="".join(keep))
        subsetter.subset(font)

        if "fvar" in font:
            avail = {axis.axisTag for axis in font["fvar"].axes}
            use_axes = {k: v for k, v in axes.items() if k in avail}
            if use_axes:
                instantiateVariableFont(font, use_axes, inplace=True)

        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        out = buf.getvalue()
        (OUT_DIR / out_name).write_bytes(out)

        verify_font = TTFont(io.BytesIO(out))
        cmap = verify_font.getBestCmap() or {}
        urange = format_unicode_range(list(cmap.keys()))

        total_in += len(raw)
        total_out += len(out)
        if style == "normal" and "jetbrains" not in out_name:
            core_in += len(raw)
            core_out += len(out)
        print(f"{out_name:44s} {len(raw)/1024:5.1f} -> {len(out)/1024:5.1f} KB ({(1-len(out)/len(raw))*100:4.1f}%) [{len(cmap)} glyphs]")

        css_blocks.extend([
            "@font-face {",
            f"  font-family: '{family}';",
            f"  font-style: {style};",
            "  font-display: swap;",
            f"  font-weight: {weight_range};",
            f"  src: url(../assets/fonts/{out_name}) format('woff2');",
            f"  unicode-range: {urange};",
            "}",
            "",
        ])

    FONTS_CSS.write_text("\n".join(css_blocks), encoding="utf-8")
    print(f"CORE 4: {core_in/1024:.1f} -> {core_out/1024:.1f} KB  |  ALL 8: {total_in/1024:.1f} -> {total_out/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
