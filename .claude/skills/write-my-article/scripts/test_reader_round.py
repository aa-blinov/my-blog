#!/usr/bin/env python3
"""Регрессионные тесты reader round v2 и слепого pairwise."""
import hashlib
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import reader_round


ARTICLE = """---
title: "Тестовая статья"
draft: true
---

Первое предложение.

Второе предложение.

СЕРЕДИНА, которую видит только полный текст.

Четвёртое предложение.

Пятое предложение.

Шестое предложение.

Седьмое предложение.

Финал статьи.
"""


def write_article(root):
    path = root / "src" / "content" / "blog" / "science" / "test" / "article.md"
    path.parent.mkdir(parents=True)
    path.write_text(ARTICLE, encoding="utf-8")
    return path


def write_answers(out, article):
    for persona in reader_round.PERSONAS:
        a = {
            "article": article,
            "read": 8,
            "share": 7,
            "would_finish": "yes",
            "would_share": "no" if persona == "dev" else "yes",
            "reason": "Причина",
            "evidence_span": "СЕРЕДИНА",
        }
        b = {
            "article": article,
            "checklist": {
                key: {"answer": "yes", "span": "СЕРЕДИНА"}
                for key, _ in reader_round.CHECKLIST
            },
            "issues": [],
            "best_phrase": "Финал статьи.",
            "repeat_device": "",
            "confidence": "high",
        }
        if persona == "skeptic":
            b["issues"] = [{"severity": "high", "span": "Второе предложение.", "issue": "Нет опоры"}]
        if persona == "editor":
            b["repeat_device"] = "вопрос в заголовке"
        (out / f"answers-{persona}-a.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        (out / f"answers-{persona}-b.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")


def test_critics_v2():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        article_path = write_article(root)
        out = root / "round"
        with patch.object(reader_round, "REPO", root):
            reader_round.critics_v2(out, ["science/test/article"])
            manifest = json.loads((out / ".manifest.json").read_text(encoding="utf-8"))
            assert manifest["protocol"] == "reader-v2"
            assert manifest["calibrated"] is False
            assert manifest["articles"][0]["sha256"] == hashlib.sha256(article_path.read_bytes()).hexdigest()
            assert len(list(out.glob("packet-*-a.md"))) == len(reader_round.PERSONAS)
            assert len(list(out.glob("packet-*-b.md"))) == len(reader_round.PERSONAS)
            for packet in out.glob("packet-*-*.md"):
                text = packet.read_text(encoding="utf-8")
                assert "СЕРЕДИНА" in text
                assert "7.5" not in text
            write_answers(out, "science/test/article")
            report = reader_round.critics_v2_report(out)
        item = report["articles"][0]
        assert report["calibrated"] is False
        assert item["read_mean"] == 8
        assert item["share_mean"] == 7
        assert item["would_finish"] == {"yes": 6, "no": 0, "unsure": 0}
        assert item["would_share"] == {"yes": 5, "no": 1, "unsure": 0}
        assert len(item["issues"]) == 1
        assert len(item["repeat_devices"]) == 1
        assert item["checklist_flags"] == []
        assert (out / "report.md").exists()


def test_critics_v2_checklist_flags():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_article(root)
        out = root / "round"
        with patch.object(reader_round, "REPO", root):
            reader_round.critics_v2(out, ["science/test/article"])
            write_answers(out, "science/test/article")
            # 2 "no" + 1 "unsure" must NOT trigger a flag ("unsure" is ignored).
            for persona, ans in (("phone", "no"), ("editor", "no"), ("sharer", "unsure")):
                p = out / f"answers-{persona}-b.json"
                row = json.loads(p.read_text(encoding="utf-8"))
                row["checklist"]["ending_lands"]["answer"] = ans
                p.write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
            report_no_flag = reader_round.critics_v2_report(out)
            assert report_no_flag["articles"][0]["checklist_flags"] == []

            # Adding a 3rd explicit "no" triggers the flag in full mode.
            p = out / "answers-dev-b.json"
            row = json.loads(p.read_text(encoding="utf-8"))
            row["checklist"]["ending_lands"]["answer"] = "no"
            p.write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
            report = reader_round.critics_v2_report(out)
        flags = report["articles"][0]["checklist_flags"]
        assert flags == [{"key": "ending_lands", "yes": 2, "no": 3, "unsure": 1}], flags
        assert "Консенсус-флаги чеклиста (≥3 no)" in (out / "report.md").read_text(encoding="utf-8")
        assert "ending_lands" in (out / "report.md").read_text(encoding="utf-8")


def test_critics_v2_multiple_articles():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_article(root)
        second = root / "src" / "content" / "blog" / "science" / "test" / "second.md"
        second.write_text(ARTICLE.replace("Тестовая статья", "Вторая статья"), encoding="utf-8")
        out = root / "round"
        with patch.object(reader_round, "REPO", root):
            reader_round.critics_v2(out, ["science/test/article", "science/test/second"])
        assert len(list(out.glob("packet-*-a.md"))) == len(reader_round.PERSONAS) * 2
        assert len(list(out.glob("packet-*-b.md"))) == len(reader_round.PERSONAS) * 2
        assert any("Вторая статья" in path.read_text(encoding="utf-8") for path in out.glob("packet-*-a.md"))


def test_compare_orders():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_article(root)
        out = root / "compare"
        old_raw = ARTICLE.replace("Финал статьи.", "Старый финал.")
        with patch.object(reader_round, "REPO", root), patch.object(
            reader_round.subprocess, "check_output", return_value=old_raw
        ):
            reader_round.compare(out, "oldrev", ["science/test/article"])
            key = json.loads((out / ".compare-key.json").read_text(encoding="utf-8"))
            assert len(list(out.glob("packet-*-ab.md"))) == len(reader_round.PERSONAS)
            assert len(list(out.glob("packet-*-ba.md"))) == len(reader_round.PERSONAS)
            for packet in out.glob("packet-*-*.md"):
                assert "СЕРЕДИНА" in packet.read_text(encoding="utf-8")
            for persona in reader_round.PERSONAS:
                for order in ("ab", "ba"):
                    new_label = next(
                        item["new"] for item in key[persona][order]
                        if item["article"] == "science/test/article"
                    )
                    old_label = "Б" if new_label == "A" else "A"
                    choice = new_label
                    if persona == "editor" and order == "ba":
                        choice = old_label
                    answer = {
                        "article": "science/test/article",
                        "choice": choice,
                        "improved_span": "Финал статьи.",
                        "reason": "Причина",
                    }
                    (out / f"answers-{persona}-{order}.json").write_text(
                        json.dumps(answer, ensure_ascii=False), encoding="utf-8"
                    )
            report = reader_round.compare_report(out)
        counts = report["articles"][0]["counts"]
        assert counts["consistent_new"] == 5
        assert counts["flip"] == 1
        assert counts["consistent_old"] == 0
        assert (out / "report.md").exists()


def test_critics_v2_targeted_personas():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_article(root)
        out = root / "round"
        with patch.object(reader_round, "REPO", root):
            reader_round.critics_v2(out, ["science/test/article"])
            write_answers(out, "science/test/article")
            skeptic_b = (out / "packet-skeptic-01-b.md").read_text(encoding="utf-8")
            assert "Граница литературы" in skeptic_b

            for old_packet in out.glob("packet-*.md"):
                old_packet.unlink()
            try:
                reader_round.critics_v2(out, ["science/test/article"], personas=["unknown"])
            except ValueError as exc:
                assert "неизвестные линзы" in str(exc)
            else:
                raise AssertionError("unknown persona accepted")

            reader_round.critics_v2(out, ["science/test/article"], personas=["skeptic", "phone"])
            manifest = json.loads((out / ".manifest.json").read_text(encoding="utf-8"))
            assert manifest["rechecked_personas"] == ["phone", "skeptic"]
            assert sorted(p.name for p in out.glob("packet-*.md")) == [
                "packet-phone-01-a.md",
                "packet-phone-01-b.md",
                "packet-skeptic-01-a.md",
                "packet-skeptic-01-b.md",
            ]
            assert not (out / "answers-phone-a.json").exists()
            assert not (out / "answers-phone-b.json").exists()
            assert not (out / "answers-skeptic-a.json").exists()
            assert not (out / "answers-skeptic-b.json").exists()
            assert (out / "answers-novice-a.json").exists()
            assert (out / "answers-editor-b.json").exists()

            for persona in ("phone", "skeptic"):
                (out / f"answers-{persona}-a.json").write_text(json.dumps({
                    "article": "science/test/article", "read": 7, "share": 6,
                    "would_finish": "yes", "would_share": "yes",
                    "reason": "Ок", "evidence_span": "СЕРЕДИНА",
                }, ensure_ascii=False), encoding="utf-8")
                (out / f"answers-{persona}-b.json").write_text(json.dumps({
                    "article": "science/test/article",
                    "checklist": {key: {"answer": "yes", "span": "СЕРЕДИНА"} for key, _ in reader_round.CHECKLIST},
                    "issues": [], "best_phrase": "Финал статьи.",
                    "repeat_device": "", "confidence": "high",
                }, ensure_ascii=False), encoding="utf-8")
            report = reader_round.critics_v2_report(out)
            assert report["rechecked_personas"] == ["phone", "skeptic"]
            assert report["mixed_revisions"] is True
            assert report["articles"][0]["warnings"] == []
            assert "Точечная перепроверка линз: phone, skeptic" in (out / "report.md").read_text(encoding="utf-8")


def test_critics_v2_lean_and_compare_old_file():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        write_article(root)
        out = root / "lean-round"
        with patch.object(reader_round, "REPO", root):
            reader_round.critics_v2(out, ["science/test/article"], mode="lean")
            manifest = json.loads((out / ".manifest.json").read_text(encoding="utf-8"))
            assert manifest["mode"] == "lean"
            assert manifest["pass_a_personas"] == ["novice", "dev", "sharer"]
            assert manifest["pass_b_personas"] == ["critic"]
            assert sorted(p.name for p in out.glob("packet-*.md")) == [
                "packet-critic-01-b.md",
                "packet-dev-01-a.md",
                "packet-novice-01-a.md",
                "packet-sharer-01-a.md",
            ]
            assert "would_share" not in (out / "packet-novice-01-a.md").read_text(encoding="utf-8")
            critic_b = (out / "packet-critic-01-b.md").read_text(encoding="utf-8")
            assert "Граница литературы" in critic_b and "не больше 5" in critic_b

            for persona, read, share in (("novice", 7, 6), ("dev", 8, 7), ("sharer", 7, 6)):
                (out / f"answers-{persona}-a.json").write_text(json.dumps({
                    "article": "science/test/article", "read": read, "share": share,
                    "would_finish": "yes", "reason": "Ок", "evidence_span": "СЕРЕДИНА",
                }, ensure_ascii=False), encoding="utf-8")
            checklist = {key: {"answer": "yes", "span": "СЕРЕДИНА"} for key, _ in reader_round.CHECKLIST}
            checklist["terms_clear"]["answer"] = "unsure"
            checklist["ending_lands"]["answer"] = "no"
            (out / "answers-critic-b.json").write_text(json.dumps({
                "article": "science/test/article", "checklist": checklist,
                "issues": [], "best_phrase": "Финал статьи.", "repeat_device": "", "confidence": "high",
            }, ensure_ascii=False), encoding="utf-8")
            report = reader_round.critics_v2_report(out)
            item = report["articles"][0]
            assert report["mode"] == "lean"
            assert item["warnings"] == []
            assert item["would_share"] is None
            assert [f["key"] for f in item["checklist_flags"]] == ["ending_lands"]
            assert "share intent=n/a (lean)" in (out / "report.md").read_text(encoding="utf-8")

            # Blind compare directly against an uncommitted backup file in lean mode.
            backup = root / "r1-backup.md"
            backup.write_text(ARTICLE.replace("Финал статьи.", "Старый финал."), encoding="utf-8")
            cmp_out = root / "cmp-lean"
            reader_round.compare(cmp_out, None, ["science/test/article"], old_file=backup, mode="lean")
            cmp_manifest = json.loads((cmp_out / ".compare-manifest.json").read_text(encoding="utf-8"))
            assert cmp_manifest["mode"] == "lean"
            assert cmp_manifest["old_revision"] is None
            assert cmp_manifest["personas"] == ["novice", "dev", "sharer"]
            assert len(list(cmp_out.glob("packet-*.md"))) == 6
            key = json.loads((cmp_out / ".compare-key.json").read_text(encoding="utf-8"))
            for persona in ("novice", "dev", "sharer"):
                for order in ("ab", "ba"):
                    new_label = next(it["new"] for it in key[persona][order] if it["article"] == "science/test/article")
                    # Intentionally write Russian title to ensure compare_report matches single-article/title answers.
                    art_label = "Тестовая статья" if persona == "novice" else "science/test/article"
                    (cmp_out / f"answers-{persona}-{order}.json").write_text(json.dumps({
                        "article": art_label, "choice": new_label,
                        "improved_span": "Финал статьи.", "reason": "Лучше",
                    }, ensure_ascii=False), encoding="utf-8")
            cmp_report = reader_round.compare_report(cmp_out)
            assert cmp_report["articles"][0]["counts"] == {
                "consistent_new": 3, "consistent_old": 0, "flip": 0, "tie_or_mixed": 0, "missing": 0
            }
            assert "[science/test/article]" in (cmp_out / "packet-novice-ab.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    test_critics_v2()
    test_critics_v2_checklist_flags()
    test_critics_v2_multiple_articles()
    test_critics_v2_targeted_personas()
    test_critics_v2_lean_and_compare_old_file()
    test_compare_orders()
    print("reader round v2: ok")
