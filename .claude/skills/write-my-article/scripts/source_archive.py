#!/usr/bin/env python3
"""Скачивает источники из brief.json рядом со статьёй и обновляет их хеши."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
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


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def extract_text(target, content_type):
    if content_type == "application/pdf":
        text_target = target.with_suffix(target.suffix + ".txt")
        subprocess.run(["pdftotext", "-layout", str(target), str(text_target)], check=True)
        return text_target
    if content_type == "text/html":
        parser = TextExtractor()
        parser.feed(target.read_text(encoding="utf-8", errors="replace"))
        text = "\n".join(parser.parts) + "\n"
    else:
        text = target.read_text(encoding="utf-8", errors="replace")
    text_target = target.with_suffix(target.suffix + ".txt")
    text_target.write_text(text, encoding="utf-8")
    return text_target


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
        text_snapshot = source.get("text_snapshot")
        text_target = brief_path.parent / text_snapshot if text_snapshot else None
        raw_same = target.exists() and source.get("sha256") == hashlib.sha256(target.read_bytes()).hexdigest()
        text_same = text_target and text_target.exists() and source.get("text_sha256") == hashlib.sha256(text_target.read_bytes()).hexdigest()
        if raw_same and text_same and not refresh:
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
        text_target = extract_text(target, content_type)
        old_text_hash = source.get("text_sha256")
        new_text_hash = hashlib.sha256(text_target.read_bytes()).hexdigest()
        source["text_snapshot"] = str(text_target.relative_to(brief_path.parent))
        source["text_sha256"] = new_text_hash
        if old_text_hash and old_text_hash != new_text_hash:
            source["status"] = "needs_review"
            source["checked_by"] = None
            source["checked_at"] = None
        saved += 1
        print(f"[{source_id}] сохранён: {target.name}, {len(payload)} байт")

    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Обновлено источников: {saved}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--refresh"):
        raise SystemExit("usage: source_archive.py <brief.json> [--refresh]")
    archive(sys.argv[1], refresh=len(sys.argv) == 3)
