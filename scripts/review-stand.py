#!/usr/bin/env python3
"""Capture a fixed 20-frame visual + telemetry review stand from built dist/."""

from __future__ import annotations

import argparse
import functools
import gzip
import http.server
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from playwright.sync_api import Page, Response, sync_playwright

CHROME_PATH = "/usr/bin/google-chrome"
POPSCI_ARTICLE = "/blog/science/culture/why-humans-started-shaking-hands/"
MERMAID_ARTICLE = "/blog/ai/rag-why-the-bot-is-wrong/"
SERIES_PAGE = "/blog/science/culture/thailand/"
PICKER_PAGE = "/blog/science/mental-health/antidepressants/picker/"
SEARCH_QUERY = "сна"

mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("font/woff2", ".woff2")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def start_server(dist_dir: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(dist_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def git_info(repo_root: Path) -> dict[str, Any]:
    try:
        sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_root, text=True
        ).strip()
        dirty_lines = subprocess.check_output(
            ["git", "status", "--short"], cwd=repo_root, text=True
        ).splitlines()
        tracked_dirty = [line for line in dirty_lines if not line.startswith("?? ")]
        return {
            "headSha": sha,
            "trackedDirtyCount": len(tracked_dirty),
            "trackedDirtyFiles": tracked_dirty[:20],
        }
    except Exception as exc:  # pragma: no cover - defensive fallback
        return {"headSha": "unknown", "error": str(exc)}


def collect_page_metrics(
    page: Page,
    route: str,
    base_origin: str,
    failed_local: list[dict[str, Any]],
    console_errors: list[str],
    page_errors: list[str],
    blocked_external: set[str],
    response_bytes: dict[str, int],
    html_bytes_box: dict[str, int],
) -> dict[str, Any]:
    perf = page.evaluate(
        """() => {
            const nav = performance.getEntriesByType('navigation')[0];
            const fcp = performance.getEntriesByName('first-contentful-paint')[0];
            const imgs = [...document.querySelectorAll('img')];
            const broken = imgs
                .filter((img) => {
                    const style = getComputedStyle(img);
                    const rect = img.getBoundingClientRect();
                    const visible = style.display !== 'none' && style.visibility !== 'hidden' && (rect.width > 0 || rect.height > 0);
                    return visible && img.complete && img.naturalWidth === 0;
                })
                .map((img) => img.getAttribute('src') || '<no-src>');
            const overflowPx = Math.max(0, Math.round(document.documentElement.scrollWidth - window.innerWidth));
            return {
                domContentLoadedMs: nav ? Math.round(nav.domContentLoadedEventEnd) : null,
                loadMs: nav ? Math.round(nav.loadEventEnd) : null,
                fcpMs: fcp ? Math.round(fcp.startTime) : null,
                visibleImgCount: imgs.length,
                brokenImages: broken,
                horizontalOverflowPx: overflowPx,
                scrollHeight: document.documentElement.scrollHeight,
            };
        }"""
    )
    return {
        "route": route,
        "domContentLoadedMs": perf["domContentLoadedMs"],
        "loadMs": perf["loadMs"],
        "fcpMs": perf["fcpMs"],
        "htmlBytes": html_bytes_box.get("value", 0),
        "transferBytes": sum(response_bytes.values()),
        "requestCount": len(response_bytes),
        "visibleImgCount": perf["visibleImgCount"],
        "brokenImages": perf["brokenImages"],
        "horizontalOverflowPx": perf["horizontalOverflowPx"],
        "scrollHeight": perf["scrollHeight"],
        "consoleErrors": list(console_errors),
        "pageErrors": list(page_errors),
        "failedLocalRequests": list(failed_local),
        "blockedExternalCount": len(blocked_external),
    }


def wait_settled(page: Page, timeout_ms: int) -> None:
    page.wait_for_load_state("networkidle", timeout=timeout_ms)
    page.evaluate("() => document.fonts.ready")
    page.evaluate(
        """() => Promise.all(
            [...document.querySelectorAll('img')]
                .filter((img) => {
                    const rect = img.getBoundingClientRect();
                    return rect.bottom >= 0 && rect.top <= window.innerHeight + 300;
                })
                .map((img) => img.complete ? Promise.resolve() : new Promise((resolve) => {
                    img.addEventListener('load', resolve, { once: true });
                    img.addEventListener('error', resolve, { once: true });
                    setTimeout(resolve, 4000);
                }))
        )"""
    )
    page.wait_for_timeout(120)


def run_mobile_tap_audit(page: Page, route: str) -> dict[str, Any]:
    return page.evaluate(
        """(route) => {
            const controls = [...document.querySelectorAll('a, button, summary, input, select, textarea')];
            const uiSmall = [];
            const inlineSmall = [];
            const skip = new Set(['skip-link', 'sr-only']);
            for (const el of controls) {
                if (el.disabled || el.type === 'hidden') continue;
                const style = getComputedStyle(el);
                if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) continue;
                const rect = el.getBoundingClientRect();
                if (rect.width <= 0 || rect.height <= 0) continue;
                if ([...skip].some((cls) => el.classList.contains(cls))) continue;
                const isRef = el.classList.contains('ref');
                const inContentProse = !!el.closest('.content p, .content li, .home-byline, .home-hero .hero-title, .home-hero .hero-lead, .post-summary, .search-excerpt');
                const isStretchedCardLink = el.matches('.post-item-title a, .search-title, .chronology-item-title a');
                if (isStretchedCardLink) continue; // stretched ::after covers the whole card
                const w = Math.round(rect.width);
                const h = Math.round(rect.height);
                if (w < 44 || h < 44) {
                    const label = (el.getAttribute('aria-label') || el.textContent || el.getAttribute('placeholder') || el.tagName)
                        .trim().replace(/\\s+/g, ' ').slice(0, 42);
                    const item = {
                        tag: el.tagName.toLowerCase(),
                        cls: (typeof el.className === 'string' ? el.className.trim().split(/\\s+/).slice(0, 2).join('.') : ''),
                        w,
                        h,
                        label,
                    };
                    if (isRef || (el.tagName === 'A' && inContentProse)) {
                        inlineSmall.push(item);
                    } else {
                        uiSmall.push(item);
                    }
                }
            }
            return {
                route,
                uiSmallCount: uiSmall.length,
                inlineSmallCount: inlineSmall.length,
                uiSmallSamples: uiSmall.slice(0, 12),
                inlineSmallSamples: inlineSmall.slice(0, 8),
            };
        }""",
        route,
    )


def format_kb(num: int | None) -> str:
    if num is None:
        return "н/д"
    if num >= 1024 * 1024:
        return f"{num / (1024 * 1024):.2f} МБ".replace(".", ",")
    return f"{num / 1024:.1f} КБ".replace(".", ",")


def capture_stand(dist_dir: Path, out_dir: Path, timeout_ms: int) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    server, port = start_server(dist_dir)
    base_origin = f"http://127.0.0.1:{port}"
    repo_root = Path(__file__).resolve().parent.parent

    frames: list[dict[str, Any]] = []
    route_metrics: list[dict[str, Any]] = []
    tap_audits: list[dict[str, Any]] = []
    blocked_external: set[str] = set()
    search_telemetry: dict[str, Any] = {}
    errors: list[str] = []

    def attach_guards(page: Page):
        state: dict[str, Any] = {
            "failed_local": [],
            "console_errors": [],
            "page_errors": [],
            "response_bytes": {},
            "html_bytes": {"value": 0},
        }

        def handle_route(route_obj):
            url = route_obj.request.url
            parsed = urlparse(url)
            if url.startswith("data:") or url.startswith("blob:") or parsed.netloc in {
                f"127.0.0.1:{port}",
                f"localhost:{port}",
            }:
                route_obj.continue_()
            else:
                blocked_external.add(url)
                route_obj.abort()

        def on_response(resp: Response):
            url = resp.url
            parsed = urlparse(url)
            if parsed.netloc != f"127.0.0.1:{port}":
                return
            if resp.status >= 400:
                state["failed_local"].append({"url": parsed.path, "status": resp.status})
            try:
                body = resp.body()
                length = len(body)
            except Exception:
                length = int(resp.headers.get("content-length") or 0)
            state["response_bytes"][url] = length
            if "text/html" in (resp.headers.get("content-type") or "") and resp.request.resource_type == "document":
                state["html_bytes"]["value"] = length

        def on_console(msg):
            if msg.type != "error":
                return
            text = msg.text
            loc_url = (msg.location or {}).get("url") or ""
            if loc_url and loc_url in blocked_external:
                return
            if "ERR_FAILED" in text and any(url in text for url in blocked_external):
                return
            if "Failed to load resource: net::ERR_FAILED" in text and blocked_external:
                # Ignore console noise caused strictly by intentionally aborted external URLs.
                return
            state["console_errors"].append(text)

        def on_pageerror(err):
            state["page_errors"].append(str(err))

        page.route("**/*", handle_route)
        page.on("response", on_response)
        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        return state

    def reset_state(state: dict[str, Any]) -> None:
        state["failed_local"].clear()
        state["console_errors"].clear()
        state["page_errors"].clear()
        state["response_bytes"].clear()
        state["html_bytes"]["value"] = 0

    def goto_and_measure(page: Page, state: dict[str, Any], label: str, route: str) -> None:
        reset_state(state)
        page.goto(f"{base_origin}{route}", wait_until="domcontentloaded", timeout=timeout_ms)
        wait_settled(page, timeout_ms)
        metrics = collect_page_metrics(
            page,
            label,
            base_origin,
            state["failed_local"],
            state["console_errors"],
            state["page_errors"],
            blocked_external,
            state["response_bytes"],
            state["html_bytes"],
        )
        route_metrics.append(metrics)
        if metrics["failedLocalRequests"]:
            errors.append(f"{label}: failed local requests {metrics['failedLocalRequests']}")
        if metrics["consoleErrors"]:
            errors.append(f"{label}: console errors {metrics['consoleErrors']}")
        if metrics["pageErrors"]:
            errors.append(f"{label}: page errors {metrics['pageErrors']}")
        if metrics["brokenImages"]:
            errors.append(f"{label}: broken images {metrics['brokenImages']}")

    def shoot(page: Page, filename: str, viewport_name: str, route: str, note: str) -> None:
        path = out_dir / filename
        page.screenshot(path=str(path), full_page=False)
        frames.append({"file": filename, "viewport": viewport_name, "route": route, "note": note})

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True,
                chromium_sandbox=True,
            )

            # Desktop context (1440x900, light, no touch)
            dctx = browser.new_context(
                viewport={"width": 1440, "height": 900},
                locale="ru-RU",
                color_scheme="light",
                has_touch=False,
                device_scale_factor=1,
                service_workers="block",
            )
            dpage = dctx.new_page()
            dstate = attach_guards(dpage)

            goto_and_measure(dpage, dstate, "desktop:/", "/")
            shoot(dpage, "01-home-desktop.png", "desktop", "/", "top")

            dpage.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
            dpage.wait_for_timeout(200)
            shoot(dpage, "02-home-footer-desktop.png", "desktop", "/", "footer")

            goto_and_measure(dpage, dstate, f"desktop:{POPSCI_ARTICLE}", POPSCI_ARTICLE)
            shoot(dpage, "03-article-popsci-desktop.png", "desktop", POPSCI_ARTICLE, "top")

            dref = dpage.locator(".content a.ref[data-tip]").first
            dref.scroll_into_view_if_needed()
            dpage.wait_for_timeout(120)
            dref.hover()
            dpage.locator("#ref-tip:not([hidden])").wait_for(state="visible", timeout=5000)
            dpage.wait_for_timeout(100)
            shoot(dpage, "04-article-reftip-desktop.png", "desktop", POPSCI_ARTICLE, "reftip-hover")

            goto_and_measure(dpage, dstate, f"desktop:{MERMAID_ARTICLE}", MERMAID_ARTICLE)
            mermaid_svg = dpage.locator(".mermaid-wrapper svg").first
            mermaid_svg.wait_for(state="visible", timeout=10000)
            dpage.locator(".mermaid-wrapper").first.scroll_into_view_if_needed()
            dpage.wait_for_timeout(150)
            shoot(dpage, "05-article-mermaid-desktop.png", "desktop", MERMAID_ARTICLE, "mermaid-svg")

            goto_and_measure(dpage, dstate, f"desktop:{SERIES_PAGE}", SERIES_PAGE)
            shoot(dpage, "06-series-desktop.png", "desktop", SERIES_PAGE, "top")

            goto_and_measure(dpage, dstate, "desktop:/blog/", "/blog/")
            shoot(dpage, "07-archive-desktop.png", "desktop", "/blog/", "top")

            goto_and_measure(dpage, dstate, "desktop:/search/", "/search/")
            dpage.locator("#site-search-input").click()
            t_query = time.perf_counter()
            dpage.locator("#site-search-input").fill(SEARCH_QUERY)
            dpage.locator("#search-results li:not([hidden])").first.wait_for(state="visible", timeout=5000)
            # Wait until sharded full-text pass finishes before recording queryFilterMs,
            # keeping the 120 ms screenshot settle wait strictly outside the timing.
            dpage.wait_for_function(
                "() => !document.getElementById('search-status-text')?.textContent?.includes('Ищу ещё')",
                timeout=timeout_ms,
            )
            query_filter_ms = round((time.perf_counter() - t_query) * 1000)
            d_shards = dpage.evaluate(
                """() => performance.getEntriesByType('resource')
                    .filter((e) => e.name.includes('/search-shards/'))
                    .map((e) => ({ name: e.name.split('/').pop(), duration: Math.round(e.duration) }))"""
            )
            dpage.wait_for_timeout(120)
            visible_results = dpage.locator("#search-results li:not([hidden])").count()
            shards_dir = dist_dir / "search-shards"
            all_shard_files = sorted(shards_dir.glob("*.json")) if shards_dir.exists() else []
            total_shards_bytes = sum(p.stat().st_size for p in all_shard_files)
            fetched_raw = 0
            fetched_gz = 0
            fetched_names = []
            for entry in d_shards:
                name = entry["name"]
                fetched_names.append(name)
                sp = shards_dir / name
                if sp.exists():
                    b = sp.read_bytes()
                    fetched_raw += len(b)
                    fetched_gz += len(gzip.compress(b, compresslevel=6))
            search_telemetry["desktop"] = {
                "query": SEARCH_QUERY,
                "mode": "sharded" if all_shard_files else "monolith",
                "shardsCount": len(all_shard_files),
                "totalShardsBytes": total_shards_bytes,
                "fetchedShards": fetched_names,
                "fetchedShardsBytes": fetched_raw,
                "fetchedShardsGzipBytes": fetched_gz,
                "shardsLoadMs": max((e["duration"] for e in d_shards), default=0),
                "queryFilterMs": query_filter_ms,
                "visibleResultsCount": visible_results,
            }
            shoot(dpage, "08-search-desktop.png", "desktop", "/search/", f"query={SEARCH_QUERY}")

            goto_and_measure(dpage, dstate, "desktop:/book/", "/book/")
            shoot(dpage, "09-book-desktop.png", "desktop", "/book/", "top")

            goto_and_measure(dpage, dstate, f"desktop:{PICKER_PAGE}", PICKER_PAGE)
            shoot(dpage, "10-picker-desktop.png", "desktop", PICKER_PAGE, "top")

            goto_and_measure(dpage, dstate, "desktop:/about-me/", "/about-me/")
            shoot(dpage, "11-about-desktop.png", "desktop", "/about-me/", "top")

            dctx.close()

            # Mobile context (390x844, light, touch, 2x)
            mctx = browser.new_context(
                viewport={"width": 390, "height": 844},
                locale="ru-RU",
                color_scheme="light",
                has_touch=True,
                is_mobile=True,
                device_scale_factor=2,
                service_workers="block",
            )
            mpage = mctx.new_page()
            mstate = attach_guards(mpage)

            goto_and_measure(mpage, mstate, "mobile:/", "/")
            shoot(mpage, "12-home-mobile.png", "mobile", "/", "top")
            tap_audits.append(run_mobile_tap_audit(mpage, "/"))

            mpage.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
            mpage.wait_for_timeout(200)
            shoot(mpage, "13-home-footer-mobile.png", "mobile", "/", "footer")

            mpage.evaluate("() => window.scrollTo(0, 0)")
            mpage.wait_for_timeout(120)
            mpage.locator("details.reader-settings > summary.nav-aa").tap()
            mpage.locator("details.reader-settings[open]").wait_for(state="visible", timeout=5000)
            mpage.wait_for_timeout(100)
            shoot(mpage, "14-home-aa-mobile.png", "mobile", "/", "aa-popover")

            goto_and_measure(mpage, mstate, f"mobile:{POPSCI_ARTICLE}", POPSCI_ARTICLE)
            shoot(mpage, "15-article-mobile.png", "mobile", POPSCI_ARTICLE, "top")
            tap_audits.append(run_mobile_tap_audit(mpage, POPSCI_ARTICLE))

            mref = mpage.locator(".content a.ref[data-tip]").first
            mref.scroll_into_view_if_needed()
            mpage.wait_for_timeout(120)
            mref.tap()
            mpage.locator("#ref-tip.ref-tip--interactive:not([hidden])").wait_for(
                state="visible", timeout=5000
            )
            mpage.wait_for_timeout(100)
            shoot(mpage, "16-article-reftip-mobile.png", "mobile", POPSCI_ARTICLE, "reftip-tap")

            goto_and_measure(mpage, mstate, "mobile:/blog/", "/blog/")
            shoot(mpage, "17-archive-mobile.png", "mobile", "/blog/", "top")
            tap_audits.append(run_mobile_tap_audit(mpage, "/blog/"))

            goto_and_measure(mpage, mstate, "mobile:/search/", "/search/")
            mpage.locator("#site-search-input").tap()
            mt_query = time.perf_counter()
            mpage.locator("#site-search-input").fill(SEARCH_QUERY)
            mpage.locator("#search-results li:not([hidden])").first.wait_for(state="visible", timeout=5000)
            mpage.wait_for_function(
                "() => !document.getElementById('search-status-text')?.textContent?.includes('Ищу ещё')",
                timeout=timeout_ms,
            )
            mquery_filter_ms = round((time.perf_counter() - mt_query) * 1000)
            m_shards = mpage.evaluate(
                """() => performance.getEntriesByType('resource')
                    .filter((e) => e.name.includes('/search-shards/'))
                    .map((e) => ({ name: e.name.split('/').pop(), duration: Math.round(e.duration) }))"""
            )
            mpage.wait_for_timeout(120)
            shards_dir = dist_dir / "search-shards"
            m_raw = 0
            m_gz = 0
            m_names = []
            for entry in m_shards:
                name = entry["name"]
                m_names.append(name)
                sp = shards_dir / name
                if sp.exists():
                    b = sp.read_bytes()
                    m_raw += len(b)
                    m_gz += len(gzip.compress(b, compresslevel=6))
            search_telemetry["mobile"] = {
                "query": SEARCH_QUERY,
                "mode": search_telemetry["desktop"]["mode"],
                "shardsCount": search_telemetry["desktop"]["shardsCount"],
                "totalShardsBytes": search_telemetry["desktop"]["totalShardsBytes"],
                "fetchedShards": m_names,
                "fetchedShardsBytes": m_raw,
                "fetchedShardsGzipBytes": m_gz,
                "shardsLoadMs": max((e["duration"] for e in m_shards), default=0),
                "queryFilterMs": mquery_filter_ms,
                "visibleResultsCount": mpage.locator("#search-results li:not([hidden])").count(),
            }
            shoot(mpage, "18-search-mobile.png", "mobile", "/search/", f"query={SEARCH_QUERY}")
            tap_audits.append(run_mobile_tap_audit(mpage, "/search/"))

            goto_and_measure(mpage, mstate, "mobile:/book/", "/book/")
            shoot(mpage, "19-book-mobile.png", "mobile", "/book/", "top")
            tap_audits.append(run_mobile_tap_audit(mpage, "/book/"))

            mctx.close()

            # Dark theme mobile check (390x844, dark, touch, 2x)
            dkctx = browser.new_context(
                viewport={"width": 390, "height": 844},
                locale="ru-RU",
                color_scheme="dark",
                has_touch=True,
                is_mobile=True,
                device_scale_factor=2,
                service_workers="block",
            )
            dkpage = dkctx.new_page()
            dkstate = attach_guards(dkpage)
            goto_and_measure(dkpage, dkstate, "mobile-dark:/", "/")
            shoot(dkpage, "20-home-dark-mobile.png", "mobile-dark", "/", "top-dark")
            dkctx.close()

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    index_html = dist_dir / "index.html"
    manifest_path = dist_dir / "book" / "book-manifest.json"
    manifest_summary = None
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_summary = {
            k: manifest.get(k)
            for k in ["articlesCount", "seriesCount", "mythsCount", "totalMinutes", "pdfPages"]
            if k in manifest
        }

    data = {
        "capturedAt": datetime.now(timezone.utc).isoformat(),
        "distDir": str(dist_dir),
        "distIndexMtime": (
            datetime.fromtimestamp(index_html.stat().st_mtime, tz=timezone.utc).isoformat()
            if index_html.exists()
            else None
        ),
        "git": git_info(repo_root),
        "bookManifest": manifest_summary,
        "framesCount": len(frames),
        "frames": frames,
        "routes": route_metrics,
        "search": search_telemetry,
        "mobileTapAudit": tap_audits,
        "blockedExternalUrls": sorted(blocked_external),
        "errors": errors,
    }

    (out_dir / "metrics.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Сводка локального стенда review-stand",
        "",
        f"- Время съёмки: `{data['capturedAt']}`",
        f"- Git HEAD: `{data['git'].get('headSha')}` (изменённых отслеживаемых файлов: `{data['git'].get('trackedDirtyCount', 0)}`)",
        f"- `dist/index.html` mtime: `{data['distIndexMtime']}`",
        f"- Кадров снято: `{len(frames)}`",
        f"- Внешний счётчик просмотров `workers/views/`: отсутствует на локальном статическом стенде (артефакт стенда).",
        f"- Заблокировано внешних URL: `{len(blocked_external)}`",
    ]
    if blocked_external:
        for u in sorted(blocked_external):
            lines.append(f"  - `{u}`")
    if manifest_summary:
        lines.append(
            f"- Манифест книги: `{manifest_summary.get('articlesCount')}` статей, `{manifest_summary.get('seriesCount')}` серий, `{manifest_summary.get('mythsCount')}` мифов, `{manifest_summary.get('pdfPages')}` стр. PDF"
        )
    lines.extend(
        [
            "",
            "## Тайминги, вес и вёрстка по маршрутам",
            "",
            "| Маршрут | DCL | Load | FCP | HTML | Весь трафик | Запросов | Переполнение X | Битых img |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for r in route_metrics:
        lines.append(
            f"| `{r['route']}` | {r['domContentLoadedMs']} мс | {r['loadMs']} мс | {r['fcpMs']} мс | "
            f"{format_kb(r['htmlBytes'])} | {format_kb(r['transferBytes'])} | {r['requestCount']} | "
            f"{r['horizontalOverflowPx']} px | {len(r['brokenImages'])} |"
        )

    lines.extend(["", "## Поиск (`/search/`, запрос `сна`)", ""])
    for ctx_name, st in search_telemetry.items():
        if st.get("mode") == "sharded":
            fetched_list = ", ".join(st.get("fetchedShards") or []) or "нет"
            lines.append(
                f"- **{ctx_name}**: шардов загружено `{len(st.get('fetchedShards') or [])}` ({fetched_list}) = "
                f"`{format_kb(st.get('fetchedShardsBytes'))}` (gzip `{format_kb(st.get('fetchedShardsGzipBytes'))}`), "
                f"всего шардов `{st.get('shardsCount')}` (`{format_kb(st.get('totalShardsBytes'))}`), "
                f"fetch шардов `{st.get('shardsLoadMs')} мс`, "
                f"время ответа `{st['queryFilterMs']} мс`, видимых результатов `{st['visibleResultsCount']}`"
            )
        else:
            lines.append(
                f"- **{ctx_name}**: индекс `{format_kb(st.get('searchIndexBytes'))}` (gzip `{format_kb(st.get('searchIndexGzipBytes'))}`), "
                f"леммы `{format_kb(st.get('searchLemmasBytes'))}` (gzip `{format_kb(st.get('searchLemmasGzipBytes'))}`), "
                f"fetch индекса `{st.get('indexLoadMs')} мс`, fetch лемм `{st.get('lemmasLoadMs')} мс`, "
                f"фильтрация `{st['queryFilterMs']} мс`, видимых результатов `{st['visibleResultsCount']}`"
            )

    lines.extend(["", "## Аудит тап-таргетов на `390×844` (< 44×44 px)", ""])
    for ta in tap_audits:
        lines.append(
            f"- `{ta['route']}`: UI-элементов `<44 px` = **{ta['uiSmallCount']}**, "
            f"инлайновых ссылок / чипов `[N]` `<44 px` = **{ta['inlineSmallCount']}**"
        )
        for sample in ta["uiSmallSamples"][:8]:
            lines.append(
                f"  - UI: `<{sample['tag']} class=\"{sample['cls']}\">` {sample['w']}×{sample['h']} px — «{sample['label']}»"
            )

    if errors:
        lines.extend(["", "## Ошибки стенда", ""])
        for err in errors:
            lines.append(f"- {err}")

    (out_dir / "stand-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture blinov.monster 20-frame review stand")
    parser.add_argument("--dist", default="dist", help="Path to built Astro dist/ directory")
    parser.add_argument("--out", required=True, help="Output directory for PNG frames and telemetry")
    parser.add_argument("--timeout-ms", type=int, default=15000, help="Per-navigation timeout in ms")
    args = parser.parse_args()

    dist_dir = Path(args.dist).resolve()
    out_dir = Path(args.out).resolve()
    if not (dist_dir / "index.html").exists():
        print(f"ERROR: {dist_dir / 'index.html'} not found. Run npm run build first.", file=sys.stderr)
        return 2
    if not Path(CHROME_PATH).exists():
        print(f"ERROR: Chrome binary not found at {CHROME_PATH}.", file=sys.stderr)
        return 2

    data = capture_stand(dist_dir, out_dir, args.timeout_ms)
    print(f"Stand captured: {data['framesCount']} frames -> {out_dir}")
    print(f"Blocked external URLs: {len(data['blockedExternalUrls'])}")
    if data["errors"]:
        print("ERRORS:", file=sys.stderr)
        for err in data["errors"]:
            print(f"  - {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
