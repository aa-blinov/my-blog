#!/usr/bin/env python3
"""Самопроверка линтера, архива источников и publish gate."""
import hashlib
import json
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from article_lint import lint
from publish_gate import gate
from source_archive import archive

CHIP = '<span class="ref-run"><a class="ref" href="https://example.com" data-tip="Источник" aria-label="Источник 1: Источник">[1]</a></span>'


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        article = root / "article.md"
        article.write_text(f"Факт{CHIP}.\n", encoding="utf-8")
        brief = root / "brief.json"
        data = {
            "article": str(article),
            "revision": hashlib.sha256(article.read_bytes()).hexdigest(),
            "sources": [{
                "id": 1,
                "title": "Источник",
                "url": "https://example.com",
                "snapshot": None,
                "sha256": None,
                "status": "verified",
            }],
            "claims": [{
                "id": "C1",
                "text": "Факт",
                "source_ids": [1],
                "status": "supported",
                "reviewer": "Проверяющий",
            }],
            "checks": {name: {"status": "pass"} for name in ("humanizer", "links", "build", "internal_links")},
        }
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert lint(article) == []

        article.write_text(f"Факт {CHIP}.\n", encoding="utf-8")
        assert any("перед чипом" in error for error in lint(article))
        article.write_text(f"Факт{CHIP}.\n", encoding="utf-8")
        data["revision"] = hashlib.sha256(article.read_bytes()).hexdigest()
        data["claims"][0]["status"] = "contradicted"
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("статус" in error for error in gate(article, brief))

        web = root / "web"
        web.mkdir()
        (web / "source.html").write_text("<html><body>source</body></html>", encoding="utf-8")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(web)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data["sources"][0]["url"] = f"http://127.0.0.1:{server.server_port}/source.html"
            data["claims"][0]["status"] = "supported"
            brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            archive(brief)
        finally:
            server.shutdown()
            thread.join()

        saved = json.loads(brief.read_text(encoding="utf-8"))["sources"][0]
        snapshot = brief.parent / saved["snapshot"]
        assert snapshot.exists()
        assert saved["sha256"] == hashlib.sha256(snapshot.read_bytes()).hexdigest()
        assert gate(article, brief) == []

        (web / "source.html").write_text("<html><body>changed</body></html>", encoding="utf-8")
        server.shutdown()
        thread.join()
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(web)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data = json.loads(brief.read_text(encoding="utf-8"))
            data["sources"][0]["url"] = f"http://127.0.0.1:{server.server_port}/source.html"
            brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            archive(brief, refresh=True)
        finally:
            server.shutdown()
            thread.join()
        saved = json.loads(brief.read_text(encoding="utf-8"))["sources"][0]
        assert saved["status"] == "needs_review"
        assert any("статус" in error for error in gate(article, brief))

    print("quality gate: ok")


if __name__ == "__main__":
    main()
