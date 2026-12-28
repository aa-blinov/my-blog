#!/usr/bin/env python3
"""Optimize editorial SVG and legacy WebP covers in-place safely.

- SVG: strips comments, redundant whitespace, and >2-decimal float noise, then
  validates every edited file with scripts/svg_cover_check.py (keeps original on error).
- WebP: recompresses at existing dimensions (960x540) with Pillow quality=62, method=6
  only when strictly smaller. Keeps .webp format for book compatibility.
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
COVERS_DIR = REPO_ROOT / "public" / "covers"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from svg_cover_check import validate_svg_text  # noqa: E402


def compact_svg(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r">\s+<", "><", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"\s+/>", "/>", text)
    text = re.sub(
        r"(?<=[\s,=\"'(-])(\d+\.\d{3})\d+",
        lambda m: f"{float(m.group(0)):.2f}".rstrip("0").rstrip("."),
        text,
    )
    return text.strip() + "\n"


def main() -> int:
    svg_files = sorted(COVERS_DIR.rglob("*.svg"))
    svg_in = svg_out = svg_changed = svg_reverted = 0
    for path in svg_files:
        raw_bytes = path.read_bytes()
        orig_text = raw_bytes.decode("utf-8")
        new_text = compact_svg(orig_text)
        new_bytes = new_text.encode("utf-8")
        svg_in += len(raw_bytes)
        if len(new_bytes) < len(raw_bytes):
            errors, _ = validate_svg_text(new_text)
            if errors:
                svg_reverted += 1
                svg_out += len(raw_bytes)
            else:
                path.write_bytes(new_bytes)
                svg_changed += 1
                svg_out += len(new_bytes)
        else:
            svg_out += len(raw_bytes)

    webp_files = sorted(COVERS_DIR.rglob("*.webp"))
    webp_in = webp_out = webp_changed = 0
    for path in webp_files:
        raw_bytes = path.read_bytes()
        webp_in += len(raw_bytes)
        with Image.open(io.BytesIO(raw_bytes)) as img:
            buf = io.BytesIO()
            img.save(buf, format="WEBP", quality=62, method=6)
        new_bytes = buf.getvalue()
        if len(new_bytes) < len(raw_bytes):
            path.write_bytes(new_bytes)
            webp_changed += 1
            webp_out += len(new_bytes)
        else:
            webp_out += len(raw_bytes)

    print(
        f"SVG: {len(svg_files)} checked, {svg_changed} optimized, {svg_reverted} kept (validation), "
        f"{svg_in/1024:.1f} -> {svg_out/1024:.1f} KB ({(1 - svg_out/max(svg_in,1))*100:.1f}%)"
    )
    print(
        f"WebP: {len(webp_files)} checked, {webp_changed} optimized, "
        f"{webp_in/1024:.1f} -> {webp_out/1024:.1f} KB ({(1 - webp_out/max(webp_in,1))*100:.1f}%)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
