#!/usr/bin/env python3
"""Регрессионные тесты конвейера статьи."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import article_flow

SKILL = Path(__file__).resolve().parents[1] / ".claude" / "skills" / "write-my-article"
sys.path.insert(0, str(SKILL / "scripts"))
from publish_gate import claim_payload, digest, finalize  # noqa: E402

CHIP = '<span class="ref-run"><a class="ref" href="https://example.com" data-tip="Источник" aria-label="Источник 1: Источник">[1]</a></span>'
FRONT = '---\ntitle: "Тест"\ndate: 2026-12-08T00:00:00Z\ndraft: true\nquality_read: 8\nquality_share: 7.5\nquality_status: diagnostic\nquality_checked_at: "2026-12-08T00:00:00Z"\n---\n\n'
VALID_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540" width="960" height="540">
  <rect x="0" y="0" width="960" height="540" fill="#F7F4EC"/>
  <ellipse cx="480" cy="402" rx="140" ry="20" fill="#EAE3D2"/>
  <path d="M360 360 C360 220 420 150 480 150 C540 150 600 220 600 360 Z" fill="#88B8BE" stroke="#2B3542" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M385 352 C385 245 430 185 480 185 C530 185 575 245 575 352 Z" fill="#B7D4D8" stroke="#2B3542" stroke-width="1.6"/>
  <path d="M415 344 C415 268 446 218 480 218 C514 218 545 268 545 344 Z" fill="#78A27A" stroke="#2B3542" stroke-width="1.6"/>
  <path d="M445 336 C445 288 462 250 480 250 C498 250 515 288 515 336 Z" fill="#E2B86B" stroke="#2B3542" stroke-width="1.6"/>
  <path d="M466 328 C466 300 473 280 480 280 C487 280 494 300 494 328 Z" fill="#C96A4A" stroke="#2B3542" stroke-width="1.6"/>
  <path d="M340 360 L620 360 L608 386 L352 386 Z" fill="#C96A4A" stroke="#2B3542" stroke-width="2.5" stroke-linejoin="round"/>
  <circle cx="380" cy="180" r="14" fill="#EED29A" stroke="#2B3542" stroke-width="1.6"/>
  <circle cx="580" cy="180" r="12" fill="#A7C4A8" stroke="#2B3542" stroke-width="1.6"/>
  <circle cx="350" cy="240" r="8" fill="#DF9A82" stroke="#2B3542" stroke-width="1.5"/>
  <circle cx="610" cy="240" r="9" fill="#B7D4D8" stroke="#2B3542" stroke-width="1.5"/>
  <circle cx="480" cy="122" r="10" fill="#E2B86B" stroke="#2B3542" stroke-width="1.8"/>
  <line x1="480" y1="132" x2="480" y2="150" stroke="#2B3542" stroke-width="2"/>
  <line x1="360" y1="368" x2="600" y2="368" stroke="#2B3542" stroke-width="1.4"/>
  <line x1="370" y1="376" x2="590" y2="376" stroke="#2B3542" stroke-width="1.4"/>
  <rect x="440" y="386" width="80" height="14" rx="4" fill="#5A8E96" stroke="#2B3542" stroke-width="1.8"/>
  <rect x="420" y="400" width="120" height="10" rx="5" fill="#9E4B31" stroke="#2B3542" stroke-width="1.6"/>
  <circle cx="420" cy="140" r="5" fill="#537C55"/>
  <circle cx="540" cy="140" r="5" fill="#C39543"/>
  <circle cx="480" cy="96" r="4" fill="#2B3542"/>
</svg>
"""


def write_valid_cover(root, slug="test-article"):
    cover = root / "public" / "covers" / "science" / "test" / f"{slug}.svg"
    cover.parent.mkdir(parents=True, exist_ok=True)
    cover.write_text(VALID_SVG, encoding="utf-8")
    return cover


def make_ready(root, slug="test-article", with_cover=True):
    with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
        flow = article_flow.init_flow(root, slug, "science/test")
        article_flow.advance(root, slug, "research")
        article_flow.advance(root, slug, "draft", title="Тест")
        flow = article_flow.load_flow(root, slug)
        article = article_flow.article_path(root, flow)
        brief = article_flow.brief_path(root, flow)
        article.write_text(FRONT + f"Факт 600 опытов{CHIP}.\n", encoding="utf-8")
        sources = brief.parent / "sources"
        sources.mkdir(parents=True)
        snapshot = sources / "source-01.html"
        text_snapshot = sources / "source-01.html.txt"
        snapshot.write_text("<html><body>600 experiments</body></html>", encoding="utf-8")
        text_snapshot.write_text("600 experiments\n", encoding="utf-8")
        data = article_flow.read_json(brief)
        data["revision"] = hashlib.sha256(article.read_bytes()).hexdigest()
        data["beats"] = [
            {"id": "B1", "purpose": "Зацеп", "claim_ids": ["C1"]},
            {"id": "B2", "purpose": "Механизм", "claim_ids": ["C1"]},
            {"id": "B3", "purpose": "Финал", "claim_ids": ["C1"]},
        ]
        data["sources"] = [{
            "id": 1,
            "title": "Источник",
            "url": "https://example.com",
            "snapshot": "sources/source-01.html",
            "sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
            "text_snapshot": "sources/source-01.html.txt",
            "text_sha256": hashlib.sha256(text_snapshot.read_bytes()).hexdigest(),
            "status": "verified",
        }]
        data["claims"] = [{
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
                "snapshot": "sources/source-01.html",
                "sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
            }],
            "numbers": [{"value": "600", "unit": "experiments", "context": "600 experiments"}],
            "status": "supported",
            "reviewer": "Проверяющий",
            "reviewed_at": "2026-12-08T00:00:00Z",
            "hashes": {},
        }]
        data["checks"] = {
            "quality": {"status": "diagnostic", "read": 8, "share": 7.5, "calibrated": False, "approved_by": "author", "checked_at": "2026-12-08T00:00:00Z"},
            "humanizer": {"status": "pass", "score": 95},
            "review": {"status": "pass", "reviewer": "Редактор", "checked_at": "2026-12-08T00:00:00Z"},
            "links": {"status": "pass"},
            "build": {"status": "pending"},
            "internal_links": {"status": "pending"},
        }
        for claim in data["claims"]:
            claim["hashes"] = {
                "article": data["revision"],
                "claim": digest(claim_payload(claim)),
                "evidence": digest(claim["evidence"]),
                "sources": {"1": data["sources"][0]["sha256"]},
            }
        for check in data["checks"].values():
            check["revision"] = data["revision"]
        article_flow.write_json(brief, data)
        article_flow.advance(root, slug, "review")
        reader = article_flow.reader_dir(root, flow)
        reader.mkdir(parents=True)
        article_flow.write_json(reader / ".manifest.json", {"protocol": "reader-v2", "calibrated": False})
        article_flow.write_json(reader / "report.json", {"protocol": "reader-v2", "calibrated": False, "articles": []})
        article_flow.advance(root, slug, "reader")
        if with_cover:
            write_valid_cover(root, slug)
            article_flow.advance(root, slug, "ready")
        return article_flow.load_flow(root, slug)


def test_init_and_guards():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            article_flow.validate_section("science/human-body")
            try:
                article_flow.validate_section("science/Human-Body")
            except ValueError:
                pass
            else:
                raise AssertionError("section guard failed")
            flow = article_flow.init_flow(root, "test-article", "science/test")
            assert flow["state"] == "idea"
            assert article_flow.input_path(root, flow).exists()
            assert article_flow.brief_path(root, flow).exists()
            try:
                article_flow.advance(root, "test-article", "ready")
            except ValueError as exc:
                assert "нельзя перейти" in str(exc)
            else:
                raise AssertionError("skip guard failed")
            article_flow.main(["advance", "test-article", "research"])
            article_flow.main(["advance", "test-article", "draft", "--title", "Тест"])
            assert article_flow.draft_state(article_flow.article_path(root, flow)) == "true"
            assert article_flow.check_state(root, flow) == []
            assert article_flow.validate_all(root) == []


def test_publish_rollback_and_success():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            flow = make_ready(root)
            article = article_flow.article_path(root, flow)
            brief = article_flow.brief_path(root, flow)
            sources = brief.parent / "sources"
            hidden_sources = brief.parent / "sources.hidden"
            sources.rename(hidden_sources)
            try:
                assert article_flow.validate_all(root)
                assert article_flow.validate_all(root, require_snapshots=False) == []
            finally:
                hidden_sources.rename(sources)
            original_article = article.read_bytes()
            original_brief = brief.read_bytes()

            def failing_run(command, **kwargs):
                if command[0] == sys.executable and "publish_gate.py" in command[1]:
                    errors = finalize(command[2], command[3])
                    if errors:
                        raise subprocess.CalledProcessError(1, command, "\n".join(errors))
                    return subprocess.CompletedProcess(command, 0)
                if command[:2] == ("npm", "run") and command[2] == "build":
                    raise subprocess.CalledProcessError(1, command)
                return subprocess.CompletedProcess(command, 0)

            with patch.object(article_flow.subprocess, "run", side_effect=failing_run):
                try:
                    article_flow.publish(root, "test-article")
                except subprocess.CalledProcessError:
                    pass
                else:
                    raise AssertionError("build failure did not abort publish")
            assert article.read_bytes() == original_article
            assert brief.read_bytes() == original_brief
            assert article_flow.load_flow(root, "test-article")["state"] == "ready"

            def successful_run(command, **kwargs):
                if command[0] == sys.executable and "publish_gate.py" in command[1]:
                    errors = finalize(command[2], command[3])
                    if errors:
                        raise subprocess.CalledProcessError(1, command, "\n".join(errors))
                return subprocess.CompletedProcess(command, 0)

            with patch.object(article_flow.subprocess, "run", side_effect=successful_run):
                article_flow.main(["publish", "test-article"])
            assert article_flow.draft_state(article) == "false"
            assert article_flow.load_flow(root, "test-article")["state"] == "published"
            assert article_flow.check_state(root, article_flow.load_flow(root, "test-article")) == []


def test_feedback_and_new_article_guard():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            flow = make_ready(root)
            article = article_flow.article_path(root, flow)
            brief = article_flow.brief_path(root, flow)

            def finalize_only(command, **kwargs):
                if command[0] == sys.executable and "publish_gate.py" in command[1]:
                    assert finalize(command[2], command[3]) == []
                return subprocess.CompletedProcess(command, 0)

            with patch.object(article_flow.subprocess, "run", side_effect=finalize_only):
                article_flow.publish(root, "test-article")
            data = article_flow.feedback(root, "test-article", 100, 80, 60, 40, 20, "пилот")
            assert data["depth"]["100"] == 20
            try:
                article_flow.feedback(root, "test-article", 100, 20, 60, 40, 10)
            except ValueError as exc:
                assert "убывать" in str(exc)
            else:
                raise AssertionError("depth guard failed")

            result = subprocess.CompletedProcess([], 0, stdout="src/content/blog/science/test/new.md\n", stderr="")
            with patch.object(article_flow.subprocess, "run", return_value=result):
                errors = article_flow.check_new(root, "abc123")
            assert any("без flow" in error for error in errors)


def test_cover_required_for_ready_and_publish():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            make_ready(root, "covered-test", with_cover=False)
            try:
                article_flow.advance(root, "covered-test", "ready")
            except ValueError as exc:
                assert "нет обложки статьи" in str(exc), str(exc)
            else:
                raise AssertionError("missing cover allowed ready")

            cover = root / "public" / "covers" / "science" / "test" / "covered-test.svg"
            cover.parent.mkdir(parents=True, exist_ok=True)
            cover.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540" width="960" height="540">'
                '<rect width="960" height="540" fill="#ff00ff"/><text x="10" y="20">hi</text></svg>',
                encoding="utf-8",
            )
            try:
                article_flow.advance(root, "covered-test", "ready")
            except ValueError as exc:
                assert "невалидная SVG-обложка" in str(exc), str(exc)
            else:
                raise AssertionError("invalid cover allowed ready")

            write_valid_cover(root, "covered-test")
            article_flow.advance(root, "covered-test", "ready")

            cover.unlink()
            try:
                article_flow.publish(root, "covered-test")
            except ValueError as exc:
                assert "нет обложки статьи" in str(exc), str(exc)
            else:
                raise AssertionError("missing cover allowed publish")

            result = subprocess.CompletedProcess([], 0, stdout="src/content/blog/science/test/covered-test.md\n", stderr="")
            with patch.object(article_flow.subprocess, "run", return_value=result):
                errors = article_flow.check_new(root, "abc123")
            assert any("нет обложки статьи" in error for error in errors), errors


def test_publish_batch_rollback_and_success():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            f1 = make_ready(root, "batch-one")
            f2 = make_ready(root, "batch-two")
            f3 = make_ready(root, "batch-not-ready", with_cover=False)
            a1, b1 = article_flow.article_path(root, f1), article_flow.brief_path(root, f1)
            a2, b2 = article_flow.article_path(root, f2), article_flow.brief_path(root, f2)
            orig_a1, orig_b1 = a1.read_bytes(), b1.read_bytes()
            orig_a2, orig_b2 = a2.read_bytes(), b2.read_bytes()

            try:
                article_flow.publish_batch(root, ["batch-one", "batch-not-ready"])
            except ValueError as exc:
                assert "batch-not-ready" in str(exc), str(exc)
            else:
                raise AssertionError("non-ready slug allowed publish_batch")
            assert a1.read_bytes() == orig_a1 and b1.read_bytes() == orig_b1

            def failing_build(command, **kwargs):
                if command[0] == sys.executable and "publish_gate.py" in command[1]:
                    errors = finalize(command[2], command[3])
                    if errors:
                        raise subprocess.CalledProcessError(1, command, "\n".join(errors))
                    return subprocess.CompletedProcess(command, 0)
                if command[:2] == ("npm", "run") and command[2] == "build":
                    raise subprocess.CalledProcessError(1, command)
                return subprocess.CompletedProcess(command, 0)

            with patch.object(article_flow.subprocess, "run", side_effect=failing_build):
                try:
                    article_flow.publish_batch(root, ["batch-one", "batch-two"])
                except subprocess.CalledProcessError:
                    pass
                else:
                    raise AssertionError("build failure did not abort publish_batch")
            assert a1.read_bytes() == orig_a1 and b1.read_bytes() == orig_b1
            assert a2.read_bytes() == orig_a2 and b2.read_bytes() == orig_b2
            assert article_flow.load_flow(root, "batch-one")["state"] == "ready"
            assert article_flow.load_flow(root, "batch-two")["state"] == "ready"

            build_calls = []

            def successful_batch(command, **kwargs):
                if command[0] == sys.executable and "publish_gate.py" in command[1]:
                    errors = finalize(command[2], command[3])
                    if errors:
                        raise subprocess.CalledProcessError(1, command, "\n".join(errors))
                if command[:2] == ("npm", "run") and command[2] == "build":
                    build_calls.append(command)
                return subprocess.CompletedProcess(command, 0)

            with patch.object(article_flow.subprocess, "run", side_effect=successful_batch):
                article_flow.main(["publish-batch", "batch-one", "batch-two"])
            assert len(build_calls) == 1, build_calls
            assert article_flow.draft_state(a1) == "false" and article_flow.draft_state(a2) == "false"
            assert article_flow.load_flow(root, "batch-one")["state"] == "published"
            assert article_flow.load_flow(root, "batch-two")["state"] == "published"
            assert article_flow.check_state(root, article_flow.load_flow(root, "batch-one")) == []
            assert article_flow.check_state(root, article_flow.load_flow(root, "batch-two")) == []


def test_rehash_apply_quality_voice_and_targeted_reader():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            flow = make_ready(root, "cli-test")
            article = article_flow.article_path(root, flow)
            brief = article_flow.brief_path(root, flow)
            rdir = article_flow.reader_dir(root, flow)

            res = article_flow.voice_check_flow(root, "cli-test", run_humanizer=False)
            assert res["errors"] == [], res["errors"]

            original = article.read_text(encoding="utf-8")
            article.write_text(original + "\nТире — нельзя!\n", encoding="utf-8")
            bad_res = article_flow.voice_check_flow(root, "cli-test", run_humanizer=False)
            assert bad_res["errors"], "expected voice errors"
            article.write_text(original, encoding="utf-8")

            rev = article_flow.rehash_flow(root, "cli-test")
            assert rev == hashlib.sha256(article.read_bytes()).hexdigest()

            article_flow.write_json(rdir / "report.json", {
                "protocol": "reader-v2",
                "calibrated": False,
                "articles": [{
                    "article": "science/test/cli-test",
                    "read_mean": 7.4,
                    "share_mean": 6.2,
                    "warnings": [],
                }],
            })
            applied = article_flow.apply_quality_flow(root, "cli-test")
            assert applied["read"] == 7.4 and applied["share"] == 6.2
            assert applied["approved_by"] is None
            assert any("approved_by" in e for e in article_flow.check_state(root, article_flow.load_flow(root, "cli-test")))
            article_flow.approve_flow(root, "cli-test", approved_by="author")
            assert article_flow.check_state(root, article_flow.load_flow(root, "cli-test")) == []

            article_flow.advance(root, "cli-test", "reader")
            try:
                article_flow.run_reader(root, "cli-test", personas=["phone"], mode="full")
            except ValueError as exc:
                assert "первый прогон" in str(exc), str(exc)
            else:
                raise AssertionError("targeted reader allowed without prior full round")

            (rdir / "answers-novice-a.json").write_text("{}", encoding="utf-8")
            article_flow.run_reader(root, "cli-test", model="test-model", personas=["phone", "skeptic"], mode="full")
            manifest = article_flow.read_json(rdir / ".manifest.json")
            assert manifest["rechecked_personas"] == ["phone", "skeptic"]
            assert manifest["model"] == "test-model"
            assert (rdir / "packet-phone-01-a.md").exists()
            assert (rdir / "packet-skeptic-01-b.md").exists()
            assert not (rdir / "packet-editor-01-a.md").exists()


def test_v3_decoupled_flow_cli_chain():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            flow = article_flow.init_flow(root, "v3-chain", "science/test")
            article_flow.advance(root, "v3-chain", "research")
            work = article_flow.flow_path(root, "v3-chain").parent
            brief = article_flow.brief_path(root, flow)
            sources_dir = brief.parent / "sources"
            sources_dir.mkdir(parents=True)
            snippets = [
                "Survey of 2,320 adults showed 63.66% stumbled briefly after an escalator stopped working. " * 4,
                "Laboratory force-plate measurements showed posture adjustment lasts around 3.7 seconds. " * 4,
                "Researchers observed motor anticipation overrides visual confirmation on the first step. " * 4,
            ]
            brief_data = article_flow.read_json(brief)
            brief_data["sources"] = []
            for idx, txt in enumerate(snippets, 1):
                hf = sources_dir / f"s{idx}.html"
                tf = sources_dir / f"s{idx}.html.txt"
                hf.write_text(f"<html><body>{txt}</body></html>", encoding="utf-8")
                tf.write_text(txt, encoding="utf-8")
                brief_data["sources"].append({
                    "id": idx,
                    "title": f"Src {idx}",
                    "url": f"https://example.org/{idx}",
                    "snapshot": f"sources/s{idx}.html",
                    "sha256": hashlib.sha256(hf.read_bytes()).hexdigest(),
                    "text_snapshot": f"sources/s{idx}.html.txt",
                    "text_sha256": hashlib.sha256(tf.read_bytes()).hexdigest(),
                    "status": "unverified",
                })
            article_flow.write_json(brief, brief_data)

            article_flow.write_json(work / "evidence-pack.json", {
                "reader_stake": "Понять, почему ноги спотыкаются на стоящем эскалаторе.",
                "second_turn": "Глаза видят остановку, но моторная программа не отменяется.",
                "why_link": "64% людей чувствуют лёгкий толчок на первой ступени.",
                "quotes": [
                    {"id": "Q1", "source_id": 1, "quote": "2,320 adults showed 63.66% stumbled briefly after an escalator stopped working.", "locator": "Results", "limits": "опрос"},
                    {"id": "Q2", "source_id": 2, "quote": "posture adjustment lasts around 3.7 seconds.", "locator": "Results", "limits": "лаборатория"},
                    {"id": "Q3", "source_id": 3, "quote": "motor anticipation overrides visual confirmation on the first step.", "locator": "Discussion", "limits": "малая выборка"},
                ],
            })
            ev = article_flow.evidence_flow(root, "v3-chain")
            assert ev["quotes"] == 3 and (work / "evidence-pack.md").exists()

            article_flow.advance(root, "v3-chain", "draft", title="Эскалатор")
            article = article_flow.article_path(root, flow)
            article.write_text(
                '---\ntitle: "Эскалатор"\ndate: 2026-12-29T00:00:00Z\ndraft: true\n---\n\n'
                "## Первая ступень\n\n"
                "Из 2 300 опрошенных 64% слегка споткнулись на остановившемся эскалаторе [Q1].\n\n"
                "## Баланс\n\n"
                "Поправка позы занимает примерно 3,7 секунды [Q2].\n\n"
                "## Вывод\n\n"
                "Моторное ожидание перебивает зрительную картинку на первом шаге [Q3].\n",
                encoding="utf-8",
            )
            comp = article_flow.compile_brief_flow(root, "v3-chain")
            assert comp["chips"] == 3 and comp["claims"] == 3
            vc = article_flow.voice_check_flow(root, "v3-chain", run_humanizer=False, record=True)
            assert vc["errors"] == [] and vc["recorded_brief"] is not None

            rp = article_flow.review_pack_flow(root, "v3-chain", window=120)
            assert rp["missing_quotes"] == 0 and (work / "review-pack.md").exists()

            bdata = article_flow.read_json(brief)
            for s in bdata["sources"]:
                s["status"] = "verified"
            for c in bdata["claims"]:
                c["status"] = "supported"
            article_flow.write_json(brief, bdata)
            article_flow.approve_review_flow(root, "v3-chain", reviewer="independent-reviewer")
            article_flow.advance(root, "v3-chain", "review")

            article_flow.run_reader(root, "v3-chain", model="test-lean")
            rdir = article_flow.reader_dir(root, flow)
            assert (rdir / "packet-critic-01-b.md").exists()
            assert not (rdir / "packet-phone-01-a.md").exists()

            backup = work / "r1-backup.md"
            backup.write_bytes(article.read_bytes())
            cdir = article_flow.run_compare(root, "v3-chain", old_file=backup, mode="lean", model="test-lean")
            assert (cdir / ".compare-manifest.json").exists()

            article_flow.write_json(rdir / "report.json", {
                "protocol": "reader-v2",
                "mode": "lean",
                "calibrated": False,
                "articles": [{
                    "article": "science/test/v3-chain",
                    "read_mean": 7.5,
                    "share_mean": 6.8,
                    "warnings": [],
                }],
            })
            aq = article_flow.apply_quality_flow(root, "v3-chain")
            assert aq["approved_by"] is None
            article_flow.approve_flow(root, "v3-chain", approved_by="author")
            write_valid_cover(root, "v3-chain")
            article_flow.advance(root, "v3-chain", "ready")
            assert article_flow.check_state(root, article_flow.load_flow(root, "v3-chain")) == []


def test_discover_flow():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with patch.object(article_flow, "ROOT", root), patch.object(article_flow, "SKILL", SKILL):
            article_flow.init_flow(root, "disc-test", "science/mind")
            article_flow.advance(root, "disc-test", "research")
            long_abs = "A " * 260 + "end."
            sample_payload = {
                "query": "broken escalator phenomenon",
                "sources_used": ["europepmc", "pubmed", "openalex"],
                "source_results": {"europepmc": 2, "pubmed": 1},
                "errors": {"openalex": "HTTP 429"},
                "total": 3,
                "papers": [
                    {
                        "paper_id": "PMID:1",
                        "title": "Broken escalator study",
                        "authors": "Reynolds RF, Bronstein AM",
                        "abstract": long_abs,
                        "doi": "10.1000/ABC",
                        "published_date": "2003-01-01T00:00:00",
                        "pdf_url": "",
                        "url": "https://doi.org/10.1000/abc",
                        "source": "pubmed",
                        "citations": 10,
                        "extra": "{'citation_count': 12, 'is_open_access': False}",
                    },
                    {
                        "paper_id": "PMC12345",
                        "title": "Broken escalator study",
                        "authors": "Reynolds RF, Bronstein AM",
                        "abstract": long_abs,
                        "doi": "https://doi.org/10.1000/abc",
                        "published_date": "2003-05-01T00:00:00",
                        "pdf_url": "https://europepmc.org/articles/PMC12345?pdf=render",
                        "url": "https://europepmc.org/article/PMC/PMC12345",
                        "source": "europepmc",
                        "citations": 0,
                        "extra": "{'citation_count': 42, 'is_open_access': True, 'pmcid': 'PMC12345'}",
                    },
                    {
                        "paper_id": "PMID:2",
                        "title": "Paywalled follow-up",
                        "authors": "Doe J",
                        "abstract": "Short abstract.",
                        "doi": "10.1000/xyz",
                        "published_date": "2022-01-01T00:00:00",
                        "pdf_url": "",
                        "url": "https://doi.org/10.1000/xyz",
                        "source": "crossref",
                        "citations": 5,
                        "extra": "{}",
                    },
                ],
            }
            fake_proc = subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=json.dumps(sample_payload),
                stderr="OpenAlex search failed with status 429\n",
            )
            with (
                patch.object(article_flow, "_find_paper_search_bin", return_value="/fake/paper-search"),
                patch.object(article_flow.subprocess, "run", return_value=fake_proc) as mock_run,
            ):
                info = article_flow.discover_flow(root, "disc-test", "broken escalator phenomenon")

            called_cmd = mock_run.call_args.args[0]
            assert called_cmd[0] == "/fake/paper-search"
            assert "--source-timeout" in called_cmd and "--sort" in called_cmd
            assert info["count"] == 2 and info["with_pdf"] == 1
            cand_json = article_flow.read_json(Path(info["json"]))
            assert cand_json["count"] == 2
            assert cand_json["papers"][0]["pdf_url"].startswith("https://europepmc.org/")
            assert cand_json["papers"][1]["title"] == "Paywalled follow-up"
            md = Path(info["md"]).read_text(encoding="utf-8")
            assert "[PDF, OA, PMC12345]" in md
            assert "цит.: 42" in md
            assert "openalex: HTTP 429" in md
            assert "…" in md and "end." not in md


if __name__ == "__main__":
    test_init_and_guards()
    test_publish_rollback_and_success()
    test_feedback_and_new_article_guard()
    test_cover_required_for_ready_and_publish()
    test_publish_batch_rollback_and_success()
    test_rehash_apply_quality_voice_and_targeted_reader()
    test_discover_flow()
    test_v3_decoupled_flow_cli_chain()
    print("article flow: ok")
