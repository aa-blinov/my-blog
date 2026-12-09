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
        assert (out / "report.md").exists()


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


if __name__ == "__main__":
    test_critics_v2()
    test_critics_v2_multiple_articles()
    test_compare_orders()
    print("reader round v2: ok")
