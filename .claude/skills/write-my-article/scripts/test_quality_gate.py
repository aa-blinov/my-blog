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
from publish_gate import REQUIRED_CHECKS, claim_payload, digest, finalize, gate
from source_archive import archive

CHIP = '<span class="ref-run"><a class="ref" href="https://example.com" data-tip="Источник" aria-label="Источник 1: Источник">[1]</a></span>'
FRONT = '---\ntitle: "Тест"\ndraft: true\nquality_read: 8\nquality_share: 7.5\nquality_status: diagnostic\nquality_checked_at: "2026-12-08T00:00:00Z"\n---\n\n'


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def fill_hashes(article, brief, data):
    data["revision"] = hashlib.sha256(article.read_bytes()).hexdigest()
    for claim in data["claims"]:
        claim["hashes"] = {
            "article": data["revision"],
            "claim": digest(claim_payload(claim)),
            "evidence": digest(claim.get("evidence", [])),
            "sources": {str(source["id"]): source["sha256"] for source in data["sources"]},
        }
    for check in data["checks"].values():
        check["revision"] = data["revision"]
    brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        article = root / "article.md"
        article.write_text(FRONT + f"Факт 600 опытов{CHIP}.\n", encoding="utf-8")
        brief = root / "brief.json"
        data = {
            "article": str(article),
            "revision": None,
            "beats": [
                {"id": "B1", "purpose": "Зацеп", "claim_ids": ["C1"]},
                {"id": "B2", "purpose": "Механизм", "claim_ids": ["C1"]},
                {"id": "B3", "purpose": "Финал", "claim_ids": ["C1"]},
            ],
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
                "text": "Факт 600 опытов",
                "article_span": "Факт 600 опытов[1].",
                "kind": "number",
                "risk": "medium",
                "source_ids": [1],
                "evidence": [{
                    "source_id": 1,
                    "quote": "600 experiments",
                    "locator": "Results",
                    "snapshot": None,
                    "sha256": None,
                }],
                "numbers": [{"value": "600", "unit": "experiments", "context": "600 experiments"}],
                "status": "supported",
                "reviewer": "Проверяющий",
                "reviewed_at": "2026-12-08T00:00:00Z",
                "hashes": {},
            }],
            "checks": {
                "quality": {"status": "diagnostic", "read": 8, "share": 7.5, "calibrated": False, "approved_by": "author", "checked_at": "2026-12-08T00:00:00Z"},
                "humanizer": {"status": "pass"},
                "review": {"status": "pass", "reviewer": "Редактор", "checked_at": "2026-12-08T00:00:00Z"},
                "links": {"status": "pass"},
                "build": {"status": "pass"},
                "internal_links": {"status": "pass"},
            },
        }
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert lint(article) == []

        article.write_text(FRONT + f"Факт 600 опытов {CHIP}.\n", encoding="utf-8")
        assert any("перед чипом" in error for error in lint(article))
        article.write_text(FRONT + f"Факт 600 опытов{CHIP}.\n", encoding="utf-8")

        web = root / "web"
        web.mkdir()
        (web / "source.html").write_text("<html><body>600 experiments</body></html>", encoding="utf-8")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(web)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            data["sources"][0]["url"] = f"http://127.0.0.1:{server.server_port}/source.html"
            brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            archive(brief)
        finally:
            server.shutdown()
            thread.join()

        data = json.loads(brief.read_text(encoding="utf-8"))
        source = data["sources"][0]
        data["claims"][0]["evidence"][0]["snapshot"] = source["snapshot"]
        data["claims"][0]["evidence"][0]["sha256"] = source["sha256"]
        fill_hashes(article, brief, data)
        assert gate(article, brief) == []

        source = data["sources"][0]
        snapshot = brief.parent / source["snapshot"]
        text_snapshot = brief.parent / source["text_snapshot"]
        hidden_snapshot = snapshot.with_suffix(snapshot.suffix + ".hidden")
        hidden_text = text_snapshot.with_suffix(text_snapshot.suffix + ".hidden")
        snapshot.rename(hidden_snapshot)
        text_snapshot.rename(hidden_text)
        try:
            assert any("снимок не найден" in error for error in gate(article, brief))
            assert gate(article, brief, require_snapshots=False) == []
        finally:
            hidden_snapshot.rename(snapshot)
            hidden_text.rename(text_snapshot)

        valid_brief = brief.read_bytes()
        valid_article = article.read_bytes()

        data = json.loads(valid_brief)
        data["checks"]["quality"]["approved_by"] = None
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("diagnostic" in error and "approved_by" in error for error in gate(article, brief))
        brief.write_bytes(valid_brief)

        data = json.loads(valid_brief)
        data["checks"]["quality"]["status"] = "pass"
        data["checks"]["quality"].pop("calibrated", None)
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("calibrated" in error for error in gate(article, brief))
        brief.write_bytes(valid_brief)

        data = json.loads(valid_brief)
        data["checks"]["quality"]["status"] = "pass"
        data["checks"]["quality"]["calibrated"] = True
        article.write_text(FRONT.replace("quality_status: diagnostic", "quality_status: pass") + f"Факт 600 опытов{CHIP}.\n", encoding="utf-8")
        fill_hashes(article, brief, data)
        assert gate(article, brief) == []
        article.write_bytes(valid_article)
        brief.write_bytes(valid_brief)

        data = json.loads(valid_brief)
        del data["checks"]["review"]
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("review" in error for error in gate(article, brief))
        brief.write_bytes(valid_brief)

        data = json.loads(valid_brief)
        data["checks"]["review"]["revision"] = "stale"
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("review" in error and "ревиз" in error for error in gate(article, brief))
        brief.write_bytes(valid_brief)

        data = json.loads(valid_brief)
        del data["checks"]["build"]
        del data["checks"]["internal_links"]
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert gate(article, brief) == []
        brief.write_bytes(valid_brief)

        assert finalize(article, brief) == []
        finalized = article.read_text(encoding="utf-8")
        assert "draft: false" in finalized
        assert "Факт 600 опытов" in finalized
        data = json.loads(brief.read_text(encoding="utf-8"))
        assert data["revision"] == hashlib.sha256(article.read_bytes()).hexdigest()
        assert data["claims"][0]["hashes"]["article"] == data["revision"]
        assert all(data["checks"][name]["revision"] == data["revision"] for name in REQUIRED_CHECKS)
        assert data["checks"]["build"]["revision"] != data["revision"]
        assert data["checks"]["internal_links"]["revision"] != data["revision"]
        assert gate(article, brief) == []
        assert any("черновик" in error for error in finalize(article, brief))

        data = json.loads(brief.read_text(encoding="utf-8"))
        data["claims"][0]["numbers"] = []
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("числа article_span" in error for error in gate(article, brief))
        data["claims"][0]["numbers"] = [{"value": "600", "unit": "experiments", "context": "600 experiments"}]
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        data = json.loads(brief.read_text(encoding="utf-8"))
        data["claims"][0]["status"] = "contradicted"
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        assert any("статус" in error for error in gate(article, brief))
        data["claims"][0]["status"] = "supported"
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        (web / "source.html").write_text("<html><body>601 experiments</body></html>", encoding="utf-8")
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
