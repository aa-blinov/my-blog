#!/usr/bin/env python3
"""Скачивает источники из brief.json рядом со статьёй и обновляет их хеши."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

EXTENSIONS = {
    "application/pdf": ".pdf",
    "text/html": ".html",
    "text/plain": ".txt",
}


def extension(content_type, url):
    if content_type == "application/pdf" or urlparse(url).path.lower().endswith(".pdf"):
        return ".pdf"
    return EXTENSIONS.get(content_type, ".txt")


def archive(brief_path, refresh=False):
    brief_path = Path(brief_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    sources = data.get("sources", [])
    if not sources:
        raise ValueError("в brief.json нет источников")

    sources_dir = brief_path.parent / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)
    saved = 0
    for source in sources:
        source_id = source["id"]
        url = source["url"]
        snapshot = source.get("snapshot")
        target = brief_path.parent / snapshot if snapshot else sources_dir / f"source-{source_id:02d}.html"
        if target.exists() and not refresh and source.get("sha256") == hashlib.sha256(target.read_bytes()).hexdigest():
            print(f"[{source_id}] уже сохранён: {target.name}")
            continue

        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; blog-source-archive/1.0)"})
        with urlopen(request, timeout=60) as response:
            status = response.status
            content_type = response.headers.get_content_type()
            payload = response.read()
        if status >= 400:
            raise RuntimeError(f"[{source_id}] HTTP {status}: {url}")

        if not snapshot:
            target = sources_dir / f"source-{source_id:02d}{extension(content_type, url)}"
        old_hash = source.get("sha256")
        new_hash = hashlib.sha256(payload).hexdigest()
        target.write_bytes(payload)
        source["snapshot"] = str(target.relative_to(brief_path.parent))
        source["sha256"] = new_hash
        if old_hash and old_hash != new_hash:
            source["status"] = "needs_review"
            source["checked_by"] = None
            source["checked_at"] = None
        source["downloaded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        source["http_status"] = status
        source["content_type"] = content_type
        saved += 1
        print(f"[{source_id}] сохранён: {target.name}, {len(payload)} байт")

    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Обновлено источников: {saved}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--refresh"):
        raise SystemExit("usage: source_archive.py <brief.json> [--refresh]")
    archive(sys.argv[1], refresh=len(sys.argv) == 3)
