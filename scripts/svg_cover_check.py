#!/usr/bin/env python3
"""Pure-stdlib validation rules for blinov.monster editorial SVG covers (CI-safe)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

MIN_SVG_BYTES = 1500
MAX_SVG_BYTES = 45000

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

    # Check xmlns on raw opening tag because ElementTree consumes namespace declarations.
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
        if (
            fx not in {"0", "0px", ""}
            or fy not in {"0", "0px", ""}
            or fw not in {"960", "960px", "100%"}
            or fh not in {"540", "540px", "100%"}
            or ffill != "#f7f4ec"
        ):
            errors.append(
                f"background rect must cover 0,0 960x540 with fill='#F7F4EC' "
                f"(got x={fx} y={fy} w={fw} h={fh} fill={ffill})"
            )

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
