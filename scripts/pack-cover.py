#!/usr/bin/env python3
"""Pack, validate, audit, and build contact sheets for blinov.monster covers (.svg and .webp)."""

from __future__ import annotations

import argparse
import html
import io
import json
import math
import mimetypes
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = REPO_ROOT / "src" / "content" / "blog"
COVERS_DIR = REPO_ROOT / "public" / "covers"
CHROME_PATH = "/usr/bin/google-chrome"

TARGET_SIZE = (960, 540)
MIN_WEBP_BYTES = 3000
MIN_SVG_BYTES = 1500
MAX_SVG_BYTES = 45000
WEBP_QUALITY = 84
WEBP_METHOD = 6

SVG_NS = "http://www.w3.org/2000/svg"
APPROVED_HEX = {
    # Canvas
    "#f7f4ec",
    # Ink
    "#2b3542",
    # Turquoise family
    "#88b8be",
    "#b7d4d8",
    "#5a8e96",
    # Terracotta family
    "#c96a4a",
    "#df9a82",
    "#9e4b31",
    # Ochre family
    "#e2b86b",
    "#eed29a",
    "#c39543",
    # Sage family
    "#78a27a",
    "#a7c4a8",
    "#537c55",
    # Warm sand / paper shadow
    "#eae3d2",
    "#d6cebc",
    "#f0ece0",
}
ACCENT_HEX = APPROVED_HEX - {"#f7f4ec", "#eae3d2", "#d6cebc", "#f0ece0"}
BANNED_TAGS = {
    "text",
    "tspan",
    "textpath",
    "script",
    "foreignobject",
    "image",
    "filter",
    "lineargradient",
    "radialgradient",
}
PRIMITIVE_TAGS = {"path", "circle", "ellipse", "rect", "polygon", "polyline", "line"}
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
URL_RE = re.compile(r"https?://", re.I)


def local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()


def normalize_hex(value: str) -> str:
    low = value.lower()
    if len(low) == 4:
        return "#" + "".join(ch * 2 for ch in low[1:])
    return low


def strip_svg_fences(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"^```(?:svg|xml|html)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    m = re.search(r"<svg\b[\s\S]*</svg>", text, re.I)
    return m.group(0).strip() if m else text


def validate_svg_text(raw: str) -> tuple[list[str], dict]:
    """Validate editorial SVG markup against palette, safety, and craft rules."""
    errors: list[str] = []
    data = raw.encode("utf-8")
    size = len(data)
    if size < MIN_SVG_BYTES or size > MAX_SVG_BYTES:
        errors.append(f"size={size} out of range ({MIN_SVG_BYTES}..{MAX_SVG_BYTES})")

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        return [f"invalid XML: {exc}"], {"bytes": size}

    if local_tag(root.tag) != "svg":
        errors.append(f"root tag is <{local_tag(root.tag)}>, expected <svg>")
        return errors, {"bytes": size}

    if root.attrib.get("viewBox", "").strip() != "0 0 960 540":
        errors.append(f"viewBox={root.attrib.get('viewBox')!r}, expected '0 0 960 540'")
    if root.attrib.get("width", "").strip() not in {"960", "960px"}:
        errors.append(f"width={root.attrib.get('width')!r}, expected '960'")
    if root.attrib.get("height", "").strip() not in {"540", "540px"}:
        errors.append(f"height={root.attrib.get('height')!r}, expected '540'")

    # Check xmlns using raw start tag because ElementTree consumes xmlns attributes.
    start_tag_m = re.match(r"<svg\b[^>]*>", raw, re.I | re.S)
    start_tag = start_tag_m.group(0) if start_tag_m else ""
    if 'xmlns="http://www.w3.org/2000/svg"' not in start_tag and "xmlns='http://www.w3.org/2000/svg'" not in start_tag:
        errors.append("missing xmlns='http://www.w3.org/2000/svg' on <svg>")

    # First drawable child must be a full-bleed #F7F4EC rect.
    first_drawable = None
    for child in root:
        t = local_tag(child.tag)
        if t in {"defs", "title", "desc", "metadata"}:
            continue
        first_drawable = child
        break

    if first_drawable is None or local_tag(first_drawable.tag) != "rect":
        errors.append("first drawable element must be a full-bleed #F7F4EC <rect>")
    else:
        fx = first_drawable.attrib.get("x", "0").strip()
        fy = first_drawable.attrib.get("y", "0").strip()
        fw = first_drawable.attrib.get("width", "").strip()
        fh = first_drawable.attrib.get("height", "").strip()
        ffill = normalize_hex(first_drawable.attrib.get("fill", "").strip())
        if fx not in {"0", "0px", ""} or fy not in {"0", "0px", ""} or fw not in {"960", "960px", "100%"} or fh not in {"540", "540px", "100%"} or ffill != "#f7f4ec":
            errors.append(f"background rect must cover 0,0 960x540 with fill='#F7F4EC' (got x={fx} y={fy} w={fw} h={fh} fill={ffill})")

    primitives = 0
    paths = 0
    colors: set[str] = set()
    off_palette: set[str] = set()
    banned_found: set[str] = set()
    event_attrs: list[str] = []
    ext_urls: list[str] = []

    for elem in root.iter():
        t = local_tag(elem.tag)
        if t in BANNED_TAGS:
            banned_found.add(t)
        if t in PRIMITIVE_TAGS and elem is not first_drawable:
            primitives += 1
            if t == "path":
                paths += 1
        for k, v in elem.attrib.items():
            attr = local_tag(k)
            if attr.startswith("on"):
                event_attrs.append(attr)
            if URL_RE.search(v) and attr not in {"xmlns"}:
                if not v.startswith(("http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink")):
                    ext_urls.append(f"{attr}={v[:48]}")
            for hx in HEX_RE.findall(v):
                nh = normalize_hex(hx)
                if len(nh) == 7:
                    colors.add(nh)
                    if nh not in APPROVED_HEX:
                        off_palette.add(nh)

    if banned_found:
        errors.append(f"banned elements: {', '.join(sorted(banned_found))}")
    if event_attrs:
        errors.append(f"event handler attrs: {', '.join(sorted(set(event_attrs)))}")
    if ext_urls:
        errors.append(f"external URLs: {', '.join(ext_urls[:4])}")
    if primitives < 18:
        errors.append(f"too few primitives: {primitives} (min 18 excluding background rect)")
    if paths < 4:
        errors.append(f"too few <path> elements: {paths} (min 4)")

    accent_used = sorted(colors & ACCENT_HEX)
    if len(accent_used) < 3:
        errors.append(f"too few approved accent hues: {len(accent_used)} (min 3; got {accent_used})")
    if off_palette:
        errors.append(f"off-palette hex color(s): {', '.join(sorted(off_palette))}")

    meta = {
        "bytes": size,
        "primitives": primitives,
        "paths": paths,
        "accents": len(accent_used),
    }
    return errors, meta


def corner_stats(img: Image.Image, strict_cream: bool = False) -> tuple[bool, list[tuple[int, int, int]], int]:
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

    if strict_cream:
        warm_ok = all(r >= 235 and g >= 232 and b >= 224 for r, g, b in avgs)
        max_spread = 12
    else:
        warm_ok = all(r >= 215 and g >= 210 and b >= 195 for r, g, b in avgs)
        max_spread = 30
    spread = max(
        max(c[ch] for c in avgs) - min(c[ch] for c in avgs)
        for ch in range(3)
    )
    return (warm_ok and spread <= max_spread), avgs, spread


def pixel_diff_fraction(pixels: list[tuple[int, int, int]], ref: tuple[int, int, int] = (247, 244, 236), tol: int = 12) -> float:
    if not pixels:
        return 0.0
    non_bg = sum(
        1 for r, g, b in pixels
        if abs(r - ref[0]) > tol or abs(g - ref[1]) > tol or abs(b - ref[2]) > tol
    )
    return non_bg / len(pixels)


def crop_pixels(rgb: Image.Image, box: tuple[int, int, int, int]) -> list[tuple[int, int, int]]:
    crop = rgb.crop(box)
    return list(crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata())


def clean_slug_name(slug: str) -> str:
    clean = slug.strip().strip("/")
    for ext in (".svg", ".webp"):
        if clean.endswith(ext):
            clean = clean[: -len(ext)]
    if not clean or ".." in clean.split("/"):
        raise ValueError(f"invalid slug: {slug}")
    return clean


def pack_webp(src: Path, slug: str) -> int:
    clean_slug = clean_slug_name(slug)
    if not src.is_file():
        print(f"ERROR missing source image: {src}", file=sys.stderr)
        return 2

    out_path = COVERS_DIR / f"{clean_slug}.webp"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as raw:
        fitted = ImageOps.fit(raw.convert("RGB"), TARGET_SIZE, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        fitted.save(out_path, format="WEBP", quality=WEBP_QUALITY, method=WEBP_METHOD)

    size_bytes = out_path.stat().st_size
    with Image.open(out_path) as packed:
        ok, corners, spread = corner_stats(packed)
    status = "OK" if ok and size_bytes >= MIN_WEBP_BYTES else ("WARN_SIZE" if size_bytes < MIN_WEBP_BYTES else "WARN_BG")
    print(f"{status} {clean_slug} bytes={size_bytes} spread={spread} corners={corners} path={out_path}")
    return 0


def pack_svg_text(raw: str, slug: str) -> int:
    clean_slug = clean_slug_name(slug)
    svg_text = strip_svg_fences(raw)
    errors, meta = validate_svg_text(svg_text)
    if errors:
        print(f"INVALID_SVG {clean_slug} {meta} :: {'; '.join(errors)}", file=sys.stderr)
        return 1

    out_path = COVERS_DIR / f"{clean_slug}.svg"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg_text.rstrip() + "\n", encoding="utf-8")
    print(f"OK {clean_slug} bytes={meta['bytes']} primitives={meta['primitives']} paths={meta['paths']} accents={meta['accents']} path={out_path}")
    return 0


def make_cover_route():
    def serve(route):
        url = urlparse(route.request.url)
        if url.hostname != "covers.local":
            route.abort()
            return
        rel = url.path.lstrip("/")
        target = (COVERS_DIR / rel).resolve()
        if not str(target).startswith(str(COVERS_DIR.resolve())) or not target.is_file():
            route.fulfill(status=404, body="not found")
            return
        if target.suffix.lower() == ".svg":
            ctype = "image/svg+xml"
        elif target.suffix.lower() == ".webp":
            ctype = "image/webp"
        else:
            ctype, _ = mimetypes.guess_type(str(target))
        route.fulfill(status=200, content_type=ctype or "application/octet-stream", body=target.read_bytes())

    return serve


def verify_svgs_rendered(slugs: list[str]) -> int:
    """Render each SVG in headless Chrome at 960x540 and verify corners, margins, and center density."""
    if not slugs:
        return 0
    from playwright.sync_api import sync_playwright

    failures: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True, chromium_sandbox=True)
        ctx = browser.new_context(viewport={"width": 960, "height": 540}, device_scale_factor=1)
        ctx.route("**/*", make_cover_route())
        page = ctx.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        for slug in slugs:
            clean = clean_slug_name(slug)
            svg_path = COVERS_DIR / f"{clean}.svg"
            if not svg_path.is_file():
                failures.append(f"{clean}: missing file")
                continue
            page.set_content(
                f'<!doctype html><html><body style="margin:0;padding:0;background:#f7f4ec;overflow:hidden;">'
                f'<img id="c" src="https://covers.local/{html.escape(clean)}.svg" width="960" height="540" style="display:block;width:960px;height:540px">'
                f'</body></html>',
                wait_until="networkidle",
            )
            dims = page.evaluate("""async () => {
              const img = document.getElementById('c');
              if (!img.complete) await new Promise(r => { img.onload = r; img.onerror = r; });
              return { complete: img.complete, nw: img.naturalWidth, nh: img.naturalHeight };
            }""")
            if not dims["complete"] or dims["nw"] != 960 or dims["nh"] != 540:
                failures.append(f"{clean}: failed to load ({dims})")
                continue

            png_bytes = page.screenshot(type="png", full_page=False)
            with Image.open(io.BytesIO(png_bytes)) as im:
                rgb = im.convert("RGB")
                ok, corners, spread = corner_stats(rgb, strict_cream=True)
                reasons: list[str] = []
                if not ok:
                    reasons.append(f"corners={corners} spread={spread}")
                margin_frac = max(
                    pixel_diff_fraction(crop_pixels(rgb, (0, 0, 960, 24))),
                    pixel_diff_fraction(crop_pixels(rgb, (0, 516, 960, 540))),
                    pixel_diff_fraction(crop_pixels(rgb, (0, 0, 80, 540))),
                    pixel_diff_fraction(crop_pixels(rgb, (880, 0, 960, 540))),
                )
                if margin_frac >= 0.02:
                    reasons.append(f"margin_non_bg={margin_frac:.3f}")
                center_frac = pixel_diff_fraction(crop_pixels(rgb, (210, 0, 750, 540)))
                if not (0.10 <= center_frac <= 0.72):
                    reasons.append(f"center_density={center_frac:.3f}")
                if reasons:
                    failures.append(f"{clean}: {', '.join(reasons)}")
                    print(f"FAIL_RENDER {clean} :: {', '.join(reasons)}")
                else:
                    print(f"OK_RENDER {clean} center={center_frac:.3f} margin={margin_frac:.4f} spread={spread}")

        browser.close()

    if page_errors:
        print("PAGE_ERRORS:", page_errors, file=sys.stderr)
        return 1
    if failures:
        print(f"VERIFY_FAILED: {len(failures)}/{len(slugs)}", file=sys.stderr)
        return 1
    print(f"VERIFY_OK: {len(slugs)}/{len(slugs)}")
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


def audit(strict: bool, strict_bg: bool, render_check: bool) -> int:
    articles, series = discover_published()
    targets = [("series", s) for s in series] + [("article", a) for a in articles]

    missing: list[str] = []
    dups: list[str] = []
    bad: list[str] = []
    warn_bg: list[str] = []
    svg_slugs: list[str] = []
    svg_count = 0
    webp_count = 0
    have_articles = 0
    have_series = 0

    for kind, slug in targets:
        svg_path = COVERS_DIR / f"{slug}.svg"
        webp_path = COVERS_DIR / f"{slug}.webp"
        has_svg = svg_path.is_file()
        has_webp = webp_path.is_file()
        if not has_svg and not has_webp:
            missing.append(slug)
            continue
        if has_svg and has_webp:
            dups.append(slug)

        if kind == "series":
            have_series += 1
        else:
            have_articles += 1

        if has_svg:
            svg_count += 1
            svg_slugs.append(slug)
            errs, _ = validate_svg_text(svg_path.read_text(encoding="utf-8"))
            if errs:
                bad.append(f"{slug}.svg ({'; '.join(errs)})")
        else:
            webp_count += 1
            size_bytes = webp_path.stat().st_size
            if size_bytes < MIN_WEBP_BYTES:
                bad.append(f"{slug}.webp ({size_bytes}B)")
            try:
                with Image.open(webp_path) as im:
                    if im.size != TARGET_SIZE or im.format != "WEBP":
                        bad.append(f"{slug}.webp ({im.format} {im.size[0]}x{im.size[1]})")
                    ok, corners, spread = corner_stats(im)
                    if not ok:
                        warn_bg.append(f"{slug}.webp (spread={spread}, corners={corners})")
            except Exception as exc:
                bad.append(f"{slug}.webp (unreadable: {exc})")

    print(f"svg:      {svg_count}")
    print(f"webp:     {webp_count}")
    print(f"articles: {have_articles}/{len(articles)}")
    print(f"series:   {have_series}/{len(series)}")
    print(f"total:    {have_articles + have_series}/{len(targets)}")
    print(f"missing:  {len(missing)}")
    print(f"dup:      {len(dups)}")
    print(f"bad:      {len(bad)}")
    print(f"warn_bg:  {len(warn_bg)}")

    if missing:
        print("MISSING:", ", ".join(missing[:20]) + (" ..." if len(missing) > 20 else ""))
    if dups:
        print("DUP:", ", ".join(dups))
    if bad:
        print("BAD:\n  " + "\n  ".join(bad[:30]) + ("\n  ..." if len(bad) > 30 else ""))
    if warn_bg:
        print("WARN_BG:\n  " + "\n  ".join(warn_bg))

    render_rc = 0
    if render_check and svg_slugs:
        render_rc = verify_svgs_rendered(svg_slugs)

    if strict and (missing or dups or bad):
        return 1
    if strict_bg and warn_bg:
        return 1
    return render_rc


def load_slugs(args: argparse.Namespace) -> list[str]:
    slugs = list(args.positional)
    if args.from_file:
        path = Path(args.from_file)
        raw = path.read_text(encoding="utf-8").strip()
        if path.suffix == ".json":
            data = json.loads(raw)
            if isinstance(data, list):
                slugs.extend(item["slug"] if isinstance(item, dict) else str(item) for item in data)
        else:
            slugs.extend(line.strip() for line in raw.splitlines() if line.strip() and not line.strip().startswith("#"))
    return [clean_slug_name(s) for s in slugs]


def build_contact_sheet(out_path: Path, slugs: list[str], cols: int) -> int:
    """Render a crisp mixed .svg/.webp contact sheet via headless Chrome."""
    if not slugs:
        print("ERROR no slugs supplied for contact sheet", file=sys.stderr)
        return 2
    from playwright.sync_api import sync_playwright

    cols = max(1, cols)
    tile_w, tile_h = 320, 180
    pad = 12
    label_h = 26
    rows = math.ceil(len(slugs) / cols)
    canvas_w = pad + cols * (tile_w + pad)
    canvas_h = pad + rows * (tile_h + label_h + pad)

    cards: list[str] = []
    for slug in slugs:
        ext = "svg" if (COVERS_DIR / f"{slug}.svg").is_file() else ("webp" if (COVERS_DIR / f"{slug}.webp").is_file() else None)
        short = slug if len(slug) <= 44 else "…" + slug[-43:]
        tag = f"[{ext}] " if ext else ""
        if ext:
            media = f'<img src="https://covers.local/{html.escape(slug)}.{ext}" width="{tile_w}" height="{tile_h}" alt="" />'
        else:
            media = '<div class="missing">MISSING</div>'
        cards.append(f'<figure class="tile">{media}<figcaption>{html.escape(tag + short)}</figcaption></figure>')

    doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body {{ margin: 0; padding: 0; background: #ebe8e0; font-family: ui-sans-serif, system-ui, sans-serif; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat({cols}, {tile_w}px);
    gap: {pad}px;
    padding: {pad}px;
    width: {canvas_w}px;
    box-sizing: border-box;
  }}
  .tile {{ margin: 0; padding: 0; }}
  .tile img {{ display: block; width: {tile_w}px; height: {tile_h}px; object-fit: cover; border-radius: 4px; background: #f7f4ec; }}
  .missing {{ width: {tile_w}px; height: {tile_h}px; border-radius: 4px; background: #d2b4af; color: #781414; font: 700 13px sans-serif; display: grid; place-items: center; }}
  figcaption {{ height: {label_h}px; line-height: {label_h}px; font-size: 11px; color: #2b3542; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
</style>
</head>
<body><div class="grid">{''.join(cards)}</div></body>
</html>"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True, chromium_sandbox=True)
        ctx = browser.new_context(viewport={"width": canvas_w, "height": min(canvas_h, 4096)}, device_scale_factor=1)
        ctx.route("**/*", make_cover_route())
        page = ctx.new_page()
        page.set_content(doc, wait_until="networkidle")
        page.evaluate("""async () => {
          const imgs = [...document.querySelectorAll('img')];
          await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(r => { img.onload = r; img.onerror = r; })));
        }""")
        page.screenshot(path=str(out_path), full_page=True)
        browser.close()

    print(f"CONTACT_SHEET {out_path} ({len(slugs)} items, {canvas_w}x{canvas_h})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack, validate, audit, and preview blinov.monster covers (.svg/.webp).")
    parser.add_argument("--audit", action="store_true", help="Audit published articles and series covers.")
    parser.add_argument("--strict", action="store_true", help="Fail audit if any cover is missing, duplicate, or invalid.")
    parser.add_argument("--strict-bg", action="store_true", help="Fail audit if any raster cover has corner background warnings.")
    parser.add_argument("--render-check", action="store_true", help="Render every SVG in headless Chrome during --audit.")
    parser.add_argument("--verify-svg", action="store_true", help="Render specified SVG slugs in headless Chrome and check pixels.")
    parser.add_argument("--svg-stdin", metavar="SLUG", help="Validate raw SVG from stdin and save to public/covers/<SLUG>.svg.")
    parser.add_argument("--contact-sheet", metavar="OUT_PNG", help="Render a labeled PNG contact sheet via Chrome.")
    parser.add_argument("--cols", type=int, default=6, help="Columns for contact sheet.")
    parser.add_argument("--from-file", metavar="PATH", help="Read slugs from a JSON array or newline text file.")
    parser.add_argument("positional", nargs="*", help="Pack: <src_image_or_svg> <slug>. Sheet/verify: slugs.")
    args = parser.parse_args()

    if args.svg_stdin:
        return pack_svg_text(sys.stdin.read(), args.svg_stdin)
    if args.audit:
        return audit(args.strict, args.strict_bg, args.render_check)
    if args.verify_svg:
        return verify_svgs_rendered(load_slugs(args))
    if args.contact_sheet:
        return build_contact_sheet(Path(args.contact_sheet), load_slugs(args), args.cols)

    if len(args.positional) != 2:
        parser.error("Provide <src> <slug>, or use --svg-stdin / --verify-svg / --audit / --contact-sheet.")
    src = Path(args.positional[0])
    if src.suffix.lower() == ".svg":
        if not src.is_file():
            print(f"ERROR missing source SVG: {src}", file=sys.stderr)
            return 2
        return pack_svg_text(src.read_text(encoding="utf-8"), args.positional[1])
    return pack_webp(src, args.positional[1])


if __name__ == "__main__":
    raise SystemExit(main())
