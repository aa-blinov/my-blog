#!/usr/bin/env python3
"""Pre-render Mermaid fenced blocks from published blog articles into static light/dark SVGs.

Writes src/data/mermaid-svg.json keyed by sha256(source.strip())[:16].
CI builds read the committed JSON directly without launching Chrome or bundling Mermaid.
"""

from __future__ import annotations

import functools
import hashlib
import http.server
import json
import re
import shutil
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = ROOT / "src" / "content" / "blog"
OUT_PATH = ROOT / "src" / "data" / "mermaid-svg.json"
MERMAID_JS = ROOT / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"
ONEST_CYR = ROOT / "node_modules" / "@fontsource-variable" / "onest" / "files" / "onest-cyrillic-wght-normal.woff2"
ONEST_LAT = ROOT / "node_modules" / "@fontsource-variable" / "onest" / "files" / "onest-latin-wght-normal.woff2"

MERMAID_RE = re.compile(r"```mermaid\r?\n([\s\S]*?)```")

# Matches getMermaidConfig(isDark) palette previously in src/scripts/theme.js.
HTML_HARNESS = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<style>
@font-face {
  font-family: 'Onest Variable';
  font-style: normal;
  font-display: block;
  font-weight: 100 900;
  src: url('/fonts/onest-cyrillic.woff2') format('woff2-variations');
  unicode-range: U+D, U+20, U+A0, U+301, U+401-40C, U+40E-44F, U+451-45C, U+45E-45F, U+490-491, U+4B0-4B1, U+2116;
}
@font-face {
  font-family: 'Onest Variable';
  font-style: normal;
  font-display: block;
  font-weight: 100 900;
  src: url('/fonts/onest-latin.woff2') format('woff2-variations');
  unicode-range: U+D, U+20-7E, U+A0-A3, U+A5, U+A7-AB, U+AE-B4, U+B6-FF, U+131, U+152-153, U+2BB-2BC, U+2C6, U+2DA, U+2DC, U+300-301, U+303-304, U+308-309, U+323, U+329, U+2009, U+2013-2014, U+2018-201A, U+201C-201E, U+2022, U+2026, U+2039-203A, U+2044, U+20AC, U+2122, U+2191, U+2193, U+2212;
}
body {
  margin: 0;
  font-family: 'Onest Variable', Onest, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
</style>
<script src="/mermaid.min.js"></script>
</head>
<body>
<div id="mount"></div>
<script>
window.renderMermaidDiagram = async (id, source, isDark) => {
  await document.fonts.ready;
  const bg = isDark ? '#24221f' : '#f4f1ea';
  const box = isDark ? '#2b2824' : '#ffffff';
  const ink = isDark ? '#dcd7cd' : '#242320';
  const muted = isDark ? '#9b958b' : '#6b6860';
  const accent = isDark ? '#e09f5a' : '#2d6a4f';
  const title = isDark ? '#f3efe7' : '#141413';
  const axis = { LabelColor: ink, TitleColor: ink, TickColor: muted, LineColor: muted };
  const xyChart = { backgroundColor: bg, titleColor: title, plotColorPalette: accent };
  for (const [k, v] of Object.entries(axis)) {
    xyChart['xAxis' + k] = v;
    xyChart['yAxis' + k] = v;
  }
  window.mermaid.initialize({
    startOnLoad: false,
    theme: 'base',
    look: 'classic',
    themeVariables: {
      darkMode: isDark,
      background: bg,
      primaryColor: box,
      primaryTextColor: ink,
      primaryBorderColor: accent,
      secondaryColor: box,
      tertiaryColor: box,
      lineColor: muted,
      textColor: ink,
      titleColor: title,
      edgeLabelBackground: bg,
      clusterBkg: bg,
      clusterBorder: muted,
      actorBkg: box,
      actorBorder: accent,
      actorTextColor: ink,
      actorLineColor: muted,
      signalColor: ink,
      signalTextColor: ink,
      xyChart,
    },
    fontFamily: "'Onest Variable', Onest, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    flowchart: {
      useMaxWidth: true,
      htmlLabels: true,
      layout: 'dagre',
      rankSpacing: 36,
      nodeSpacing: 32,
      padding: 8,
      curve: 'basis',
    },
  });
  const { svg } = await window.mermaid.render(id, source);
  return svg;
};
</script>
</body>
</html>
"""


class HarnessHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/":
            data = HTML_HARNESS.encode("utf-8")
            ctype = "text/html; charset=utf-8"
        elif self.path == "/mermaid.min.js":
            data = MERMAID_JS.read_bytes()
            ctype = "application/javascript; charset=utf-8"
        elif self.path == "/fonts/onest-cyrillic.woff2":
            data = ONEST_CYR.read_bytes()
            ctype = "font/woff2"
        elif self.path == "/fonts/onest-latin.woff2":
            data = ONEST_LAT.read_bytes()
            ctype = "font/woff2"
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def collect_diagrams() -> dict[str, tuple[str, str]]:
    diagrams: dict[str, tuple[str, str]] = {}
    for md_path in sorted(BLOG_DIR.rglob("*.md")):
        if "/_sources/" in md_path.as_posix():
            continue
        text = md_path.read_text(encoding="utf-8")
        for match in MERMAID_RE.finditer(text):
            src = match.group(1).strip()
            digest = hashlib.sha256(src.encode("utf-8")).hexdigest()[:16]
            diagrams.setdefault(digest, (src, md_path.relative_to(ROOT).as_posix()))
    return diagrams


def replace_rough_stadium(match: re.Match[str]) -> str:
    tag = match.group(0)
    d_match = re.search(r'd="([^"]+)"', tag)
    if not d_match or len(d_match.group(1)) < 800:
        return tag
    # Mermaid 12 renders stadium (["..."]) shapes with ~100-segment roughjs jitter paths;
    # swap them for an exact flat rounded <rect> pill matching the blog's crisp geometry.
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", d_match.group(1))]
    if len(nums) < 8 or len(nums) % 2 != 0:
        return tag
    xs = nums[0::2]
    ys = nums[1::2]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    w = max_x - min_x
    h = max_y - min_y
    r = h / 2.0
    attrs = re.sub(r'\s*d="[^"]+"', "", tag)
    attrs = re.sub(r"^<path", "<rect", attrs)
    attrs = re.sub(r"\s*/?>$", "", attrs)
    rect_geom = f' x="{min_x:.2f}" y="{min_y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r:.2f}" ry="{r:.2f}"'
    return f"{attrs}{rect_geom} />"


def compact_svg(svg: str, is_dark: bool) -> str:
    # Trim excess floating-point precision emitted by Mermaid path/matrix generators (16 decimals -> 2).
    svg = re.sub(r"(-?\d+\.\d{2})\d+", r"\1", svg)
    # Replace bloated roughjs stadium paths with exact flat pill rects (leave all other paths untouched).
    svg = re.sub(r"<path\b[^>]*/>", replace_rough_stadium, svg)

    def _replace_pair(match: re.Match[str]) -> str:
        full = match.group(0)
        d_match = re.search(r'd="([^"]+)"', full)
        if not d_match or len(d_match.group(1)) < 800:
            return full
        self_closing = full[:-len("></path>")] + "/>"
        return replace_rough_stadium(re.match(r"[\s\S]*", self_closing))

    svg = re.sub(r"<path\b[^>]*></path>", _replace_pair, svg)
    svg = re.sub(r'\s+data-points="[^"]+"', "", svg)
    # Force opaque canvas-matched edge-label backgrounds so Mermaid's 0.5 alpha does not render darker patches.
    canvas_bg = "#24221f" if is_dark else "#f4f1ea"
    svg = svg.replace("rgba(36, 34, 31, 0.5)", canvas_bg).replace("rgba(244, 241, 234, 0.5)", canvas_bg)
    svg = svg.replace(".edgeLabel rect{opacity:0.5;", ".edgeLabel rect{opacity:1;")
    return svg


def main() -> None:
    if not MERMAID_JS.exists():
        raise FileNotFoundError(f"Missing {MERMAID_JS}")
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("No Chromium/Chrome binary found in PATH")

    diagrams = collect_diagrams()
    if not diagrams:
        raise RuntimeError("No Mermaid blocks found under src/content/blog/")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HarnessHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    result: dict[str, dict[str, str]] = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=chrome,
                headless=True,
                chromium_sandbox=True,
            )
            ctx = browser.new_context(viewport={"width": 1200, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(f"http://127.0.0.1:{port}/", wait_until="load")
            page.evaluate("() => document.fonts.ready")
            for digest in sorted(diagrams):
                src, rel = diagrams[digest]
                light = compact_svg(page.evaluate("([id, s, d]) => window.renderMermaidDiagram(id, s, d)", [f"m-{digest}-l", src, False]), False)
                dark = compact_svg(page.evaluate("([id, s, d]) => window.renderMermaidDiagram(id, s, d)", [f"m-{digest}-d", src, True]), True)
                if "<svg" not in light or "<svg" not in dark:
                    raise RuntimeError(f"Invalid SVG output for {rel} [{digest}]")
                if ">/>" in light or ">/>" in dark:
                    raise RuntimeError(f"Malformed self-closing tag in SVG for {rel} [{digest}]")
                if "<path" not in light or "<path" not in dark:
                    raise RuntimeError(f"Missing edge/shape paths in SVG for {rel} [{digest}]")
                result[digest] = {"light": light, "dark": dark}
                print(f"Rendered {rel} [{digest}]: light={len(light)}B, dark={len(dark)}B")
            ctx.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {len(result)} diagrams to {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
