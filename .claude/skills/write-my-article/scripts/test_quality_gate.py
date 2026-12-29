#!/usr/bin/env python3
"""Самопроверка линтера, архива источников и publish gate."""
import hashlib
import json
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from article_lint import body_word_count, lint, voice_lint
from brief_sync import (
    _clean_prose_for_humanizer,
    apply_quality,
    approve_quality,
    approve_review,
    rehash,
    voice_check,
)
from evidence_pack import build_review_pack, compile_brief, verify_pack
from publish_gate import (
    REQUIRED_CHECKS,
    check_claim_numbers,
    claim_payload,
    content_revision,
    digest,
    finalize,
    gate,
)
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


def test_locale_numbers():
    assert check_claim_numbers("C1", "Частота 3,7 ГГц[1].", [{"value": "3,7"}], ["runs at 3.7 GHz"]) == []
    assert check_claim_numbers("C1", "Частота 3,7 ГГц[1].", [{"value": "3.7"}], ["runs at 3.7 GHz"]) == []
    assert check_claim_numbers("C1", "Собрали 10 000 анкет[1].", [{"value": "10 000"}], ["collected 10,000 surveys"]) == []
    assert check_claim_numbers("C1", "Собрали 10\u00a0000 анкет[1].", [{"value": "10000"}], ["collected 10,000 surveys"]) == []
    assert check_claim_numbers("C1", "Выручка 1 250 000,5 руб[1].", [{"value": "1 250 000,5"}], ["revenue was 1,250,000.5 USD"]) == []
    assert check_claim_numbers("C1", "Все 1 799 картинок[1].", [{"value": "1"}, {"value": "799"}], ["all 1,799 images"]) == []
    assert check_claim_numbers("C1", "Частота 3,8 ГГц[1].", [{"value": "3,8"}], ["runs at 3.7 GHz"]) != []
    assert check_claim_numbers("C1", "Собрали 10 000 анкет[1].", [{"value": "10 000"}], ["collected 1,000 surveys"]) != []
    assert check_claim_numbers("C1", "Порог трения 0,22[1].", [{"value": "0,22"}], ["mu >= .22"]) == []
    assert check_claim_numbers("C1", "Порог трения 0.22[1].", [{"value": "0.22"}], ["mu >= .22"]) == []
    assert check_claim_numbers("C1", "Порог трения 22[1].", [{"value": "22"}], ["mu >= .22"], allow_legacy=False) != []
    # Controlled mathematical rounding via source_value
    assert check_claim_numbers("C1", "Назвали 64%[1].", [{"value": "64", "source_value": "63.66"}], ["63.66% said"]) == []
    assert check_claim_numbers("C1", "Назвали 63,7%[1].", [{"value": "63,7", "source_value": "63.66"}], ["63.66% said"]) == []
    assert check_claim_numbers("C1", "Точность около 90%[1].", [{"value": "90", "source_value": "89.97"}], ["89.97% accurate"]) == []
    assert check_claim_numbers("C1", "Опросили 2 300 человек[1].", [{"value": "2 300", "source_value": "2,320"}], ["surveyed 2,320 people"]) == []
    assert check_claim_numbers("C1", "Угадали 16 из 32[1].", [{"value": "16", "source_value": "16.33"}, {"value": "32"}], ["16.33 out of 32"]) == []
    assert check_claim_numbers("C1", "Угадали 17 из 32[1].", [{"value": "17", "source_value": "16.59"}, {"value": "32"}], ["16.59 out of 32"]) == []
    assert check_claim_numbers("C1", "Назвали 65%[1].", [{"value": "65", "source_value": "63.66"}], ["63.66% said"]) != []
    assert check_claim_numbers("C1", "Назвали 60%[1].", [{"value": "60", "source_value": "63.66"}], ["63.66% said"]) != []
    assert check_claim_numbers("C1", "Эффект 0[1].", [{"value": "0", "source_value": "0.04"}], ["effect 0.04"]) != []
    assert check_claim_numbers("C1", "Назвали 64,00%[1].", [{"value": "64,00", "source_value": "64"}], ["64% said"]) != []
    assert check_claim_numbers("C1", "Назвали 64%[1].", [{"value": "64", "source_value": "63.66"}], ["62.10% said"]) != []
    assert check_claim_numbers("C1", "Собрали 10 000 анкет[1].", [], ["collected 10,000 surveys"]) != []


def test_voice_lint_and_brief_sync():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        article = root / "src" / "content" / "blog" / "science" / "test" / "clean.md"
        brief = root / "src" / "content" / "blog" / "science" / "test" / "_sources" / "clean" / "brief.json"
        article.parent.mkdir(parents=True)
        brief.parent.mkdir(parents=True)
        sources = brief.parent / "sources"
        sources.mkdir()
        snap = sources / "source-01.html"
        txt = sources / "source-01.html.txt"
        snap.write_text("<html><body>runs at 3.7 GHz with 10,000 checks</body></html>", encoding="utf-8")
        txt.write_text("runs at 3.7 GHz with 10,000 checks\n", encoding="utf-8")

        clean_body = (
            "Частота 3,7 ГГц на проверке из 10 000 замеров показала ровный отклик"
            f"{CHIP}. Всё работает спокойно и понятно.\n"
        )
        article.write_text(FRONT + clean_body, encoding="utf-8")
        v_errors, v_warnings = voice_lint(article)
        assert v_errors == [], v_errors
        assert v_warnings == [], v_warnings
        assert body_word_count(article) > 10

        noisy = root / "noisy.md"
        long_sentence = ("длинный абзац для проверки экрана телефона " * 14).strip()
        no_yo = ("обычный русский текст без нужной буквы повторяется снова " * 8).strip()
        noisy.write_text(
            '---\ntitle: "Шум!"\nsummary: "Тест — тут"\n---\n\n'
            f"# Лишний заголовок\n\n{no_yo}\n\n{long_sentence}\n\n"
            "Три целых семь десятых секунды, p < 0.05, F(1, 30) = 5.7, не сон, а явь.\n\n"
            "В 2017 году, работа 2017 года, пресс-релиз 2017 года, авторы 2017 года "
            "(первое пояснение), (второе пояснение), (третье пояснение).\n\n"
            "В 2012 году первый опыт дал 63,66% и 58,65%.\n\n"
            "В 2014 году второй опыт дал 80,77% и 35,85%.\n\n"
            "В 2016 году третий опыт дал 73,58%.\n",
            encoding="utf-8",
        )
        n_errors, n_warnings = voice_lint(noisy)
        assert any("длинное тире" in e for e in n_errors), n_errors
        assert any("восклицательный" in e for e in n_errors), n_errors
        assert any("H1" in e for e in n_errors), n_errors
        assert any("ё" in e for e in n_errors), n_errors
        assert any("480" in w for w in n_warnings), n_warnings
        assert any("дробь прописью" in w for w in n_warnings), n_warnings
        assert any("стат. запись" in w for w in n_warnings), n_warnings
        assert any("антитеза" in w for w in n_warnings), n_warnings
        assert any("год 2017 повторяется 4" in w for w in n_warnings), n_warnings
        assert any("скобках (3)" in w for w in n_warnings), n_warnings
        assert any("сотыми долями" in w for w in n_warnings), n_warnings
        assert any("начинаются шаблонно с года" in w for w in n_warnings), n_warnings

        cleaned = _clean_prose_for_humanizer(
            f"Факт{CHIP} и [подробности](/blog/science/test/) с [внешней](https://example.com) ссылкой."
        )
        assert "<span" not in cleaned and "https://" not in cleaned and "/blog/" not in cleaned
        assert "Факт и подробности с внешней ссылкой." == cleaned

        data = {
            "article": "src/content/blog/science/test/clean.md",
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
                "snapshot": "sources/source-01.html",
                "sha256": hashlib.sha256(snap.read_bytes()).hexdigest(),
                "text_snapshot": "sources/source-01.html.txt",
                "text_sha256": hashlib.sha256(txt.read_bytes()).hexdigest(),
                "status": "verified",
            }],
            "claims": [{
                "id": "C1",
                "text": "Частота и число проверок",
                "article_span": "Частота 3,7 ГГц на проверке из 10 000 замеров показала ровный отклик[1].",
                "kind": "number",
                "risk": "medium",
                "source_ids": [1],
                "evidence": [{"source_id": 1, "quote": "runs at 3.7 GHz with 10,000 checks", "locator": "p.1"}],
                "numbers": [
                    {"value": "3,7", "unit": "GHz", "context": "3.7 GHz"},
                    {"value": "10 000", "unit": "checks", "context": "10,000 checks"},
                ],
                "status": "supported",
                "reviewer": "Проверяющий",
                "reviewed_at": "2026-12-08T00:00:00Z",
                "hashes": {},
            }],
            "checks": {
                "quality": {"status": "pending", "revision": None},
                "humanizer": {"status": "pass", "score": 96, "revision": None},
                "review": {"status": "pass", "reviewer": "Редактор", "checked_at": "2026-12-08T00:00:00Z", "revision": None},
                "links": {"status": "pass", "revision": None},
            },
        }
        brief.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        report = root / "report.json"
        report.write_text(json.dumps({
            "protocol": "reader-v2",
            "calibrated": False,
            "articles": [{
                "article": "science/test/clean",
                "read_mean": 7.2,
                "share_mean": 6.4,
                "warnings": [],
            }],
        }, ensure_ascii=False), encoding="utf-8")
        rehash(article, brief)
        res_unapproved = apply_quality(article, brief, report, blog_root=root / "src" / "content" / "blog")
        assert res_unapproved["approved_by"] is None
        assert any("approved_by" in err for err in gate(article, brief))
        approve_quality(article, brief, approved_by="author")
        assert gate(article, brief) == []

        # Changing only volatile draft/quality_* preserves review/humanizer/quality.
        raw_cur = article.read_text(encoding="utf-8")
        article.write_text(raw_cur.replace("draft: true", "draft: false"), encoding="utf-8")
        rehash(article, brief)
        saved_after_draft = json.loads(brief.read_text(encoding="utf-8"))
        assert saved_after_draft["checks"]["review"]["status"] == "pass"
        assert saved_after_draft["checks"]["humanizer"]["status"] == "pass"
        assert saved_after_draft["checks"]["quality"]["status"] == "diagnostic"

        # Editing body prose invalidates review, humanizer and quality on rehash.
        article.write_text(raw_cur.replace("draft: false", "draft: true") + "\nДобавлен новый абзац.\n", encoding="utf-8")
        rehash(article, brief)
        saved_after_edit = json.loads(brief.read_text(encoding="utf-8"))
        assert saved_after_edit["checks"]["review"]["status"] == "pending"
        assert saved_after_edit["checks"]["humanizer"]["status"] == "pending"
        assert saved_after_edit["checks"]["quality"]["status"] == "pending"


def test_evidence_pack_and_approve_review():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        article = root / "article.md"
        brief_dir = root / "_sources" / "ep"
        sources_dir = brief_dir / "sources"
        sources_dir.mkdir(parents=True)
        brief = brief_dir / "brief.json"
        pack_path = root / "evidence-pack.json"
        pack_md = root / "evidence-pack.md"
        review_md = root / "review-pack.md"

        src_entries = []
        quote_texts = [
            "Experiments with 2,320 participants showed 63.66% noticed the step change immediately after stopping. " * 4,
            "Additional laboratory recordings confirmed balance recovery occurred within 3.7 seconds across all age groups. " * 4,
            "Follow-up interviews noted that visual expectations overruled leg muscle feedback during normal walking speed. " * 4,
            "Unrelated background survey of 500 commuters about subway ticket prices showed mild annoyance with queues. " * 4,
        ]
        for idx, body_txt in enumerate(quote_texts, 1):
            html_file = sources_dir / f"source-{idx:02d}.html"
            txt_file = sources_dir / f"source-{idx:02d}.html.txt"
            html_file.write_text(f"<html><body>{body_txt}</body></html>", encoding="utf-8")
            txt_file.write_text(body_txt, encoding="utf-8")
            src_entries.append({
                "id": idx,
                "title": f"Source {idx}",
                "url": f"https://example.org/s{idx}",
                "snapshot": f"sources/source-{idx:02d}.html",
                "sha256": hashlib.sha256(html_file.read_bytes()).hexdigest(),
                "text_snapshot": f"sources/source-{idx:02d}.html.txt",
                "text_sha256": hashlib.sha256(txt_file.read_bytes()).hexdigest(),
                "status": "unverified",
            })

        brief.write_text(json.dumps({
            "article": str(article),
            "revision": None,
            "content_revision": None,
            "beats": [],
            "sources": src_entries,
            "claims": [],
            "checks": {
                "quality": {"status": "pending", "revision": None},
                "humanizer": {"status": "pending", "revision": None},
                "review": {"status": "pending", "revision": None},
                "links": {"status": "pending", "revision": None},
            },
        }, ensure_ascii=False), encoding="utf-8")

        pack = {
            "reader_stake": "Читатель поймёт, почему тело спотыкается на неподвижной ступени.",
            "second_turn": "Дело не в ленивых мышцах, а в моторной памяти.",
            "why_link": "64% людей спотыкаются, даже когда глаза всё видят.",
            "question": "Почему ноги спотыкаются?",
            "answer": "Мозг ждёт привычного движения ступени.",
            "quotes": [
                {
                    "id": "Q1",
                    "source_id": 1,
                    "quote": "2,320 participants showed 63.66% noticed the step change immediately after stopping.",
                    "locator": "Results",
                    "limits": "наблюдательное исследование",
                },
                {
                    "id": "Q2",
                    "source_id": 2,
                    "quote": "balance recovery occurred within 3.7 seconds across all age groups.",
                    "locator": "Table 2",
                    "limits": "малая лабораторная выборка",
                },
                {
                    "id": "Q3",
                    "source_id": 3,
                    "quote": "visual expectations overruled leg muscle feedback during normal walking speed.",
                    "locator": "Discussion",
                    "limits": "нет прямого РКИ",
                },
            ],
        }
        pack_path.write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")

        # Missing limits fails verify_pack.
        bad_pack = json.loads(json.dumps(pack))
        bad_pack["quotes"][0]["limits"] = ""
        bad_path = root / "bad-pack.json"
        bad_path.write_text(json.dumps(bad_pack, ensure_ascii=False), encoding="utf-8")
        bad_errors, _ = verify_pack(bad_path, brief)
        assert any("limits" in e for e in bad_errors), bad_errors

        errors, info = verify_pack(pack_path, brief, out_md_path=pack_md)
        assert errors == [], errors
        assert info["quotes"] == 3 and pack_md.exists()

        # Unmatched prose number fails compile_brief.
        article.write_text(
            '---\ntitle: "Тест"\ndraft: true\n---\n\n'
            "В опыте участвовали 9 999 человек [Q1].\n",
            encoding="utf-8",
        )
        try:
            compile_brief(article, pack_path, brief)
        except ValueError as exc:
            assert "9 999" in str(exc), str(exc)
        else:
            raise AssertionError("unmatched number allowed compile_brief")

        article.write_text(
            '---\ntitle: "Тест"\ndraft: true\n---\n\n'
            "## Начало\n\n"
            "Среди 2 300 человек около 64% сразу заметили остановку ступени [Q1][Q1].\n\n"
            "## Механизм\n\n"
            "Затем тело возвращает равновесие примерно за 3,7 секунды [Q2].\n\n"
            "## Почему так\n\n"
            "Зрительное ожидание перебивает сигналы от мышц ног при обычной ходьбе и всё равно сбивает шаг [Q3].\n\n"
            "По данным опроса 42 человека из нашего двора тоже жаловались на эту ступеньку.\n",
            encoding="utf-8",
        )
        compiled = compile_brief(article, pack_path, brief)
        assert compiled["chips"] == 3
        assert compiled["sources_kept"] == 3
        assert compiled["sources_dropped"] == 1
        assert compiled["claims"] == 3
        assert compiled["beats"] == 3
        assert lint(article) == []
        saved_brief = json.loads(brief.read_text(encoding="utf-8"))
        assert len(saved_brief["dropped_sources"]) == 1
        assert saved_brief["reader_stake"] == pack["reader_stake"]
        c1_nums = {n["value"]: n.get("source_value") for n in saved_brief["claims"][0]["numbers"]}
        assert c1_nums["2 300"] == "2,320" and c1_nums["64"] == "63.66", c1_nums

        rpack = build_review_pack(article, brief, review_md, pack_path=pack_path, window=120)
        assert rpack["missing_quotes"] == 0
        assert rpack["unchipped_flagged"] == 1
        rpack_text = review_md.read_text(encoding="utf-8")
        assert "64 <- source_value=63.66" in rpack_text
        assert "42 человека" in rpack_text

        # approve_review rejects unverified sources and unsupported claims.
        try:
            approve_review(article, brief, reviewer="independent-reviewer")
        except ValueError as exc:
            assert "verified" in str(exc), str(exc)
        else:
            raise AssertionError("unverified sources allowed approve_review")

        for s in saved_brief["sources"]:
            s["status"] = "verified"
        brief.write_text(json.dumps(saved_brief, ensure_ascii=False), encoding="utf-8")
        try:
            approve_review(article, brief, reviewer="independent-reviewer")
        except ValueError as exc:
            assert "supported" in str(exc), str(exc)
        else:
            raise AssertionError("unsupported claims allowed approve_review")

        for c in saved_brief["claims"]:
            c["status"] = "supported"
        brief.write_text(json.dumps(saved_brief, ensure_ascii=False), encoding="utf-8")
        vc_ep = voice_check(article, run_humanizer=False, record_brief=brief)
        assert vc_ep["errors"] == [], vc_ep["errors"]
        rev_res = approve_review(article, brief, reviewer="independent-reviewer")
        assert rev_res["claims"] == 3 and rev_res["sources"] == 3
        g_errs = gate(article, brief, require_quality=False)
        assert g_errs == [], g_errs
        print("evidence pack & integrity: ok")


if __name__ == "__main__":
    main()
    test_locale_numbers()
    test_voice_lint_and_brief_sync()
    test_evidence_pack_and_approve_review()
