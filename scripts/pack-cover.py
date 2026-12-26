#!/usr/bin/env python3
"""Pack, audit, and build contact sheets for blinov.monster editorial covers."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = REPO_ROOT / "src" / "content" / "blog"
COVERS_DIR = REPO_ROOT / "public" / "covers"

TARGET_SIZE = (960, 540)
MIN_BYTES = 3000
WEBP_QUALITY = 84
WEBP_METHOD = 6


def corner_stats(img: Image.Image) -> tuple[bool, list[tuple[int, int, int]], int]:
    """Sample 12x12 patches inset 6px from each corner and check warm-paper uniformity."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    inset = 6
    patch = 12
    coords = [
        (inset, inset),
        (max(inset, w - inset - patch), inset),
        (inset, max(inset, h - inset - patch)),
        (max(inset, w - inset - patch), max(inset, h - inset - patch)),
    ]
    avgs: list[tuple[int, int, int]] = []
    for x0, y0 in coords:
        crop = rgb.crop((x0, y0, min(w, x0 + patch), min(h, y0 + patch)))
        pixels = list(crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata())
        n = len(pixels)
        avg = (
            round(sum(p[0] for p in pixels) / n),
            round(sum(p[1] for p in pixels) / n),
            round(sum(p[2] for p in pixels) / n),
        )
        avgs.append(avg)

    warm_ok = all(r >= 215 and g >= 210 and b >= 195 for r, g, b in avgs)
    spread = max(
        max(c[ch] for c in avgs) - min(c[ch] for c in avgs)
        for ch in range(3)
    )
    return (warm_ok and spread <= 30), avgs, spread


def pack_one(src: Path, slug: str) -> int:
    clean_slug = slug.strip().strip("/")
    if clean_slug.endswith(".webp"):
        clean_slug = clean_slug[:-5]
    if not clean_slug or ".." in clean_slug.split("/"):
        print(f"ERROR invalid slug: {slug}", file=sys.stderr)
        return 2
    if not src.is_file():
        print(f"ERROR missing source image: {src}", file=sys.stderr)
        return 2

    out_path = COVERS_DIR / f"{clean_slug}.webp"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(src) as raw:
        rgb = raw.convert("RGB")
        fitted = ImageOps.fit(
            rgb,
            TARGET_SIZE,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        fitted.save(
            out_path,
            format="WEBP",
            quality=WEBP_QUALITY,
            method=WEBP_METHOD,
        )

    size_bytes = out_path.stat().st_size
    with Image.open(out_path) as packed:
        ok, corners, spread = corner_stats(packed)
    status = "OK" if ok and size_bytes >= MIN_BYTES else "WARN_BG"
    if size_bytes < MIN_BYTES:
        status = "WARN_SIZE"
    print(f"{status} {clean_slug} bytes={size_bytes} spread={spread} corners={corners} path={out_path}")
    return 0


def discover_published() -> tuple[list[str], list[str]]:
    """Return sorted published article slugs and series folder slugs (drafts excluded)."""
    articles: list[str] = []
    series: set[str] = set()
    for path in sorted(BLOG_DIR.rglob("*.md")):
        rel = path.relative_to(BLOG_DIR).as_posix()
        if "/_sources/" in rel or path.name.startswith("about-"):
            continue
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---", text, re.S)
        frontmatter = match.group(1) if match else ""
        if re.search(r"^draft:\s*true\b", frontmatter, re.M):
            continue
        articles.append(rel[:-3])
        if re.search(r"^part:\s*\d+", frontmatter, re.M):
            series.add(path.parent.relative_to(BLOG_DIR).as_posix())
    return articles, sorted(series)


def audit(strict: bool, strict_bg: bool) -> int:
    articles, series = discover_published()
    targets = [("series", s) for s in series] + [("article", a) for a in articles]

    missing: list[str] = []
    bad_dim: list[str] = []
    small: list[str] = []
    warn_bg: list[str] = []
    have_articles = 0
    have_series = 0

    for kind, slug in targets:
        cover = COVERS_DIR / f"{slug}.webp"
        if not cover.is_file():
            missing.append(slug)
            continue
        if kind == "series":
            have_series += 1
        else:
            have_articles += 1
        size_bytes = cover.stat().st_size
        if size_bytes < MIN_BYTES:
            small.append(f"{slug} ({size_bytes}B)")
        try:
            with Image.open(cover) as im:
                if im.size != TARGET_SIZE or im.format != "WEBP":
                    bad_dim.append(f"{slug} ({im.format} {im.size[0]}x{im.size[1]})")
                ok, corners, spread = corner_stats(im)
                if not ok:
                    warn_bg.append(f"{slug} (spread={spread}, corners={corners})")
        except Exception as exc:
            bad_dim.append(f"{slug} (unreadable: {exc})")

    print(f"articles: {have_articles}/{len(articles)}")
    print(f"series:   {have_series}/{len(series)}")
    print(f"total:    {have_articles + have_series}/{len(targets)}")
    print(f"missing:  {len(missing)}")
    print(f"bad_dim:  {len(bad_dim)}")
    print(f"small:    {len(small)}")
    print(f"warn_bg:  {len(warn_bg)}")

    if missing:
        print("MISSING:", ", ".join(missing[:20]) + (" ..." if len(missing) > 20 else ""))
    if bad_dim:
        print("BAD_DIM:", ", ".join(bad_dim))
    if small:
        print("SMALL:", ", ".join(small))
    if warn_bg:
        print("WARN_BG:", "\n  " + "\n  ".join(warn_bg))

    if strict and (missing or bad_dim or small):
        return 1
    if strict_bg and warn_bg:
        return 1
    return 0


def load_slugs(args: argparse.Namespace) -> list[str]:
    slugs = list(args.slugs)
    if args.from_file:
        path = Path(args.from_file)
        raw = path.read_text(encoding="utf-8").strip()
        if path.suffix == ".json":
            data = json.loads(raw)
            if isinstance(data, list):
                slugs.extend(item["slug"] if isinstance(item, dict) else str(item) for item in data)
        else:
            slugs.extend(line.strip() for line in raw.splitlines() if line.strip() and not line.strip().startswith("#"))
    return slugs


def build_contact_sheet(out_path: Path, slugs: list[str], cols: int) -> int:
    if not slugs:
        print("ERROR no slugs supplied for contact sheet", file=sys.stderr)
        return 2
    tile_w, tile_h = 320, 180
    label_h = 28
    pad = 12
    cols = max(1, cols)
    rows = math.ceil(len(slugs) / cols)
    canvas_w = pad + cols * (tile_w + pad)
    canvas_h = pad + rows * (tile_h + label_h + pad)

    sheet = Image.new("RGB", (canvas_w, canvas_h), (235, 232, 224))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for idx, slug in enumerate(slugs):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = pad + r * (tile_h + label_h + pad)
        cover = COVERS_DIR / f"{slug}.webp"
        if cover.is_file():
            with Image.open(cover) as im:
                thumb = ImageOps.fit(im.convert("RGB"), (tile_w, tile_h), method=Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
        else:
            draw.rectangle((x, y, x + tile_w, y + tile_h), fill=(210, 180, 175))
            draw.text((x + 8, y + 8), "MISSING", fill=(120, 20, 20), font=font)
        label = slug if len(slug) <= 46 else "…" + slug[-45:]
        draw.text((x + 2, y + tile_h + 6), label, fill=(43, 53, 66), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    print(f"CONTACT_SHEET {out_path} ({len(slugs)} items, {canvas_w}x{canvas_h})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack, audit, and preview blinov.monster covers.")
    parser.add_argument("--audit", action="store_true", help="Audit published articles and series covers.")
    parser.add_argument("--strict", action="store_true", help="Fail audit if any cover is missing, small, or wrong size.")
    parser.add_argument("--strict-bg", action="store_true", help="Fail audit if any cover has corner background warnings.")
    parser.add_argument("--contact-sheet", metavar="OUT_PNG", help="Render a labeled PNG contact sheet.")
    parser.add_argument("--cols", type=int, default=6, help="Columns for contact sheet.")
    parser.add_argument("--from-file", metavar="PATH", help="Read slugs from a JSON array or newline text file.")
    parser.add_argument("positional", nargs="*", help="In pack mode: <src_image> <slug>. In contact-sheet mode: slugs.")
    args = parser.parse_args()

    if args.audit:
        return audit(args.strict, args.strict_bg)

    if args.contact_sheet:
        args.slugs = args.positional
        return build_contact_sheet(Path(args.contact_sheet), load_slugs(args), args.cols)

    if len(args.positional) != 2:
        parser.error("Provide <src_image> <slug>, or use --audit / --contact-sheet.")
    return pack_one(Path(args.positional[0]), args.positional[1])


if __name__ == "__main__":
    raise SystemExit(main())
