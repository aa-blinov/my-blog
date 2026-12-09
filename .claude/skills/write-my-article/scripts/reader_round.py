#!/usr/bin/env python3
"""Читательский раунд: диагностика текста и слепое сравнение редакций.

Активный протокол:
  critics-v2 <каталог> <статья>...          полный текст, Pass A и Pass B раздельно
  critics-v2-report <каталог>              сводка диагностики без порога публикации
  compare <каталог> <старая-ревизия> <статья>...  слепое A/B и B/A на полном тексте
  compare-report <каталог>                 согласованность выбора по обоим порядкам

Старые команды оставлены для истории:
  build / solo / critics / solo-report / decode
"""
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PERSONAS = ["novice", "phone", "skeptic", "dev", "editor", "sharer"]
REPO = Path(os.environ.get("BLOG_REPO", "/home/ubuntu/pet/my-blog"))
PROTOCOL_VERSION = "reader-v2"
ROLE_LENSES = {
    "novice": "Любопытный новичок: непонятные слова, ясность ответа, пересказ за ужином.",
    "phone": "Читатель с телефона: первые пять строк, плотные абзацы, вероятность дочитать.",
    "skeptic": "Скептик: доказательства, оговорки, выводы без опоры.",
    "dev": "Практик: вода, механизм, полезность, красивости вместо содержания.",
    "editor": "Редактор: повторяющиеся приёмы, штампы, однотипные заходы и финалы.",
    "sharer": "Пересылающий: фраза для чата, повод поделиться, запоминающийся факт.",
}
CHECKLIST = [
    ("question_clear", "После вступления можно назвать вопрос, на который отвечает текст"),
    ("terms_clear", "Новые термины объяснены без потери смысла"),
    ("thread_held", "В середине не теряется нить рассказа"),
    ("middle_concrete", "Середина содержит конкретные люди, действия или измерения"),
    ("claims_supported", "Ключевые выводы не вызывают сомнений в опоре"),
    ("promise_paid", "Заголовок и вступление не обещают больше, чем даёт текст"),
    ("ending_lands", "Финал отвечает на вопрос заголовка и приносит новый смысл"),
    ("share_phrase", "Есть фраза или факт, которым хочется поделиться"),
]


def plain(raw, full=False):
    head, body = raw.split("---", 2)[1:]
    title = re.search(r'title: "(.*)"', head).group(1)
    def chip(match):
        number = re.search(r'\[(\d+)\]</a>', match.group(0)).group(1)
        return f"[{number}]"

    body = re.sub(r'<span class="ref-run">.*?</a></span>', chip, body, flags=re.S)
    ps = [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
    if not full and len(ps) > 6:  # меняются начало и конец, середину не показываем, чтобы читатель не тонул в одинаковых
        ps = ps[:3] + [f"(…ещё {len(ps) - 5} абзацев середины не показано…)"] + ps[-2:]
    return title, "\n\n".join(ps)


def build(out, rev, arts):
    out.mkdir(parents=True, exist_ok=True)
    pairs = []
    for a in arts:
        old = subprocess.check_output(["git", "-C", str(REPO), "show", f"{rev}:src/content/blog/{a}.md"], text=True)
        t, o = plain(old)
        _, n = plain((REPO / "src/content/blog" / f"{a}.md").read_text(encoding="utf-8"))
        pairs.append((a, t, o, n))
    key = {}
    for p in PERSONAS:
        rnd = random.Random(f"{p}{rev}")
        parts = [f"# Пакет читателя: {p}\n\n{len(pairs)} пар: две версии одной статьи, A и Б, порядок случайный. Показаны начало и конец, середина не показана. [N] номер источника.\n"]
        key[p] = []
        for i, (a, t, o, n) in enumerate(pairs, 1):
            new_is_a = rnd.random() < 0.5
            A, B = (n, o) if new_is_a else (o, n)
            key[p].append({"pair": i, "article": a, "new": "A" if new_is_a else "B"})
            parts.append(f"\n\n==================== ПАРА {i}: «{t}»\n\n----- ВЕРСИЯ A -----\n\n{A}\n\n----- ВЕРСИЯ Б -----\n\n{B}\n")
        (out / f"packet-{p}.md").write_text("".join(parts), encoding="utf-8")
    (out / ".key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"пакетов: {len(PERSONAS)}, пар: {len(pairs)}, ключ: {out}/.key.json")


def solo(out, arts, full=False):
    out.mkdir(parents=True, exist_ok=True)
    texts = [(a, *plain((REPO / "src/content/blog" / f"{a}.md").read_text(encoding="utf-8"), full=full)) for a in arts]
    for p in PERSONAS:
        shown = "полный текст" if full else "начало и конец, середина скрыта"
        parts = [f"# Пакет читателя: {p}\n\n{len(texts)} статей, у каждой {shown}. [N] номер источника.\n"]
        for i, (a, t, b) in enumerate(texts, 1):
            parts.append(f"\n\n==================== СТАТЬЯ {i}: «{t}»\n\n{b}\n")
        (out / f"packet-{p}.md").write_text("".join(parts), encoding="utf-8")
    (out / ".articles.json").write_text(json.dumps(arts, ensure_ascii=False), encoding="utf-8")
    print(f"пакетов: {len(PERSONAS)}, статей: {len(arts)}, текста: {'полный' if full else 'начало и конец'}")


def solo_report(out):
    arts = json.loads((out / ".articles.json").read_text(encoding="utf-8"))
    rows = {}
    for f in sorted(out.glob("answers-*.json")):
        for k, (d, fw, why, *extra) in json.loads(f.read_text(encoding="utf-8")).items():
            rows.setdefault(int(k), []).append((d, fw, why + (" | " + extra[0] if extra else ""), f.stem[8:]))
    res = []
    for k, v in rows.items():
        n = len(v)
        res.append((sum(x[0] for x in v) / n, sum(x[1] for x in v) / n, arts[k - 1], n, [f"{x[3]}: {x[2]}" for x in v]))
    for d, fw, a, n, why in sorted(res, key=lambda r: r[0] + r[1]):
        print(f"{d:4.1f} {fw:4.1f}  {a}  ({n} читателей)")
        for w in why:
            print("      ", w)


def decode(out, answers_file):
    key = json.loads((out / ".key.json").read_text(encoding="utf-8"))
    answers = json.loads(Path(answers_file).read_text(encoding="utf-8"))
    per, read, fwd = {}, [0, 0], [0, 0]
    for persona, rows in answers.items():
        for i, (r, f) in enumerate(rows):
            new = key[persona][i]["new"]
            art = key[persona][i]["article"]
            r, f = ("B" if x == "Б" else x for x in (r, f))
            c = per.setdefault(art, [0, 0, 0, 0])
            read[1] += 1; c[1] += 1; read[0] += r == new; c[0] += r == new
            if f != "-":
                fwd[1] += 1; c[3] += 1; fwd[0] += f == new; c[2] += f == new
    for art, c in per.items():
        print(f"{art:45s} дочитаю новую {c[0]}/{c[1]}  перешлю новую {c[2]}/{c[3]}")
    print(f"всего: дочитаю новую {read[0]}/{read[1]}, перешлю новую {fwd[0]}/{fwd[1]}")


def _write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _article_record(article):
    path = REPO / "src" / "content" / "blog" / f"{article}.md"
    raw = path.read_text(encoding="utf-8")
    title, body = plain(raw, full=True)
    return {
        "article": article,
        "title": title,
        "body": body,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "text_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
    }


def _mean(values):
    return round(sum(values) / len(values), 2) if values else None


def _protocol_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def critics_v2(out, arts):
    out.mkdir(parents=True, exist_ok=True)
    records = [_article_record(article) for article in arts]
    manifest = {
        "protocol": PROTOCOL_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "calibrated": False,
        "panel": "одна модель, шесть линз; не выборка читателей",
        "model": os.environ.get("READER_MODEL", "unspecified"),
        "protocol_sha256": _protocol_hash(),
        "articles": [{k: v for k, v in record.items() if k != "body"} for record in records],
        "personas": PERSONAS,
        "passes": ["a", "b"],
    }
    _write_json(out / ".manifest.json", manifest)

    for persona in PERSONAS:
        for index, record in enumerate(records, 1):
            article = record["article"]
            title = record["title"]
            body = record["body"]
            pass_a = f"""# Reader v2 — Pass A — {persona}

Ты одна линза одной модели, а не человек и не независимый читатель. Не оценивай автора, происхождение текста, целевой порог и чужие оценки. Прочитай полный текст и верни только JSON.

Линза: {ROLE_LENSES[persona]}

Шкалы `read` и `share` остаются диагностическими 0–10 для преемственности. Опоры: 0 — закрыл бы сразу; 3 — вряд ли дочитаю; 5 — дочитаю из вежливости; 7 — дочитаю с интересом; 10 — захочется пересказать. `would_finish` и `would_share` — бинарные намерения, `unsure` разрешён.

Формат:
{{"article":"{article}","read":0,"share":0,"would_finish":"yes|no|unsure","would_share":"yes|no|unsure","reason":"короткая причина с цитатой","evidence_span":"точный фрагмент текста"}}

==================== СТАТЬЯ: «{title}» ====================

{body}
"""
            pass_b = f"""# Reader v2 — Pass B — {persona}

Ты одна линза одной модели. Прочитай полный текст, не видя оценок Pass A. Не оценивай автора, происхождение текста и целевой порог. Верни только JSON.

Линза: {ROLE_LENSES[persona]}

Чеклист: каждый пункт `yes / no / unsure`, рядом обязателен точный `span`. `issues` содержит только конкретные дефекты с цитатой и severity `high / medium / low`. `repeat_device` — узнаваемый приём соседних статей, если он есть.

Формат:
{{"article":"{article}","checklist":{{"question_clear":{{"answer":"yes|no|unsure","span":"..."}},"terms_clear":{{"answer":"yes|no|unsure","span":"..."}},"thread_held":{{"answer":"yes|no|unsure","span":"..."}},"middle_concrete":{{"answer":"yes|no|unsure","span":"..."}},"claims_supported":{{"answer":"yes|no|unsure","span":"..."}},"promise_paid":{{"answer":"yes|no|unsure","span":"..."}},"ending_lands":{{"answer":"yes|no|unsure","span":"..."}},"share_phrase":{{"answer":"yes|no|unsure","span":"..."}}}},"issues":[{{"severity":"high|medium|low","span":"...","issue":"..."}}],"best_phrase":"...","repeat_device":"...","confidence":"high|medium|low"}}

==================== СТАТЬЯ: «{title}» ====================

{body}
"""
            (out / f"packet-{persona}-{index:02d}-a.md").write_text(pass_a, encoding="utf-8")
            (out / f"packet-{persona}-{index:02d}-b.md").write_text(pass_b, encoding="utf-8")

    _write_json(out / "answer-template-a.json", {
        "article": arts[0], "read": 0, "share": 0, "would_finish": "unsure",
        "would_share": "unsure", "reason": "", "evidence_span": "",
    })
    _write_json(out / "answer-template-b.json", {
        "article": arts[0],
        "checklist": {key: {"answer": "unsure", "span": ""} for key, _ in CHECKLIST},
        "issues": [], "best_phrase": "", "repeat_device": "", "confidence": "low",
    })
    print(f"reader-v2: {len(records)} статей, {len(PERSONAS)} линз, Pass A/Pass B раздельно; manifest: {out}/.manifest.json")


def critics_v2_report(out):
    manifest = json.loads((out / ".manifest.json").read_text(encoding="utf-8"))
    articles = [item["article"] for item in manifest["articles"]]
    answers_a = {}
    answers_b = {}
    for suffix, target in (("a", answers_a), ("b", answers_b)):
        for path in sorted(out.glob(f"answers-*-{suffix}.json")):
            persona = path.stem[len("answers-"):-len(f"-{suffix}")]
            rows = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(rows, dict):
                rows = [rows]
            for row in rows:
                target.setdefault(row["article"], []).append((persona, row))

    results = []
    for article in articles:
        a_rows = answers_a.get(article, [])
        b_rows = answers_b.get(article, [])
        read_values = [row["read"] for _, row in a_rows if isinstance(row.get("read"), (int, float))]
        share_values = [row["share"] for _, row in a_rows if isinstance(row.get("share"), (int, float))]
        checklist = {key: {"yes": 0, "no": 0, "unsure": 0} for key, _ in CHECKLIST}
        issues = []
        repeats = []
        for persona, row in b_rows:
            for key, _ in CHECKLIST:
                answer = row.get("checklist", {}).get(key, {}).get("answer", "unsure")
                if answer not in checklist[key]:
                    answer = "unsure"
                checklist[key][answer] += 1
            issues.extend({"persona": persona, **issue} for issue in row.get("issues", []))
            if row.get("repeat_device"):
                repeats.append({"persona": persona, "device": row["repeat_device"]})
        warnings = []
        if len(a_rows) != len(PERSONAS):
            warnings.append(f"Pass A: {len(a_rows)} из {len(PERSONAS)} линз")
        if len(b_rows) != len(PERSONAS):
            warnings.append(f"Pass B: {len(b_rows)} из {len(PERSONAS)} линз")
        results.append({
            "article": article,
            "read_mean": _mean(read_values),
            "share_mean": _mean(share_values),
            "would_finish": {value: sum(row.get("would_finish") == value for _, row in a_rows) for value in ("yes", "no", "unsure")},
            "would_share": {value: sum(row.get("would_share") == value for _, row in a_rows) for value in ("yes", "no", "unsure")},
            "checklist": checklist,
            "issues": issues,
            "repeat_devices": repeats,
            "warnings": warnings,
        })

    report = {
        "protocol": manifest["protocol"],
        "calibrated": False,
        "note": "Диагностика одной модели, не прогноз дочитывания или пересылки аудиторией.",
        "articles": results,
    }
    _write_json(out / "report.json", report)
    lines = ["# Reader v2: диагностика", "", report["note"], ""]
    for item in results:
        lines.append(f"## {item['article']}")
        lines.append(f"read={item['read_mean']}, share={item['share_mean']}; finish={item['would_finish']}; share intent={item['would_share']}")
        if item["warnings"]:
            lines.append("Неполный пакет: " + "; ".join(item["warnings"]))
        for issue in item["issues"]:
            lines.append(f"- {issue['persona']} [{issue['severity']}]: {issue['issue']} — {issue['span']}")
        for repeat in item["repeat_devices"]:
            lines.append(f"- повтор приёма ({repeat['persona']}): {repeat['device']}")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    for item in results:
        print(f"{item['article']}: read={item['read_mean']}, share={item['share_mean']}, issues={len(item['issues'])}")
    print(report["note"])
    return report


def compare(out, rev, arts):
    out.mkdir(parents=True, exist_ok=True)
    pairs = []
    for article in arts:
        old_raw = subprocess.check_output(
            ["git", "-C", str(REPO), "show", f"{rev}:src/content/blog/{article}.md"],
            text=True,
        )
        new_path = REPO / "src" / "content" / "blog" / f"{article}.md"
        new_raw = new_path.read_text(encoding="utf-8")
        title, old_body = plain(old_raw, full=True)
        _, new_body = plain(new_raw, full=True)
        pairs.append({
            "article": article,
            "title": title,
            "old": old_body,
            "new": new_body,
            "old_sha256": hashlib.sha256(old_raw.encode("utf-8")).hexdigest(),
            "new_sha256": hashlib.sha256(new_path.read_bytes()).hexdigest(),
        })

    key = {persona: {} for persona in PERSONAS}
    for persona in PERSONAS:
        for order in ("ab", "ba"):
            new_label = "A" if order == "ab" else "Б"
            parts = [f"# Reader v2 — compare — {persona} — {order.upper()}\n\nТы одна линза одной модели. Сравни две полные версии одного текста вслепую. Не знаешь, какая версия старая, и не видишь чужие оценки. Верни только JSON списком.\n\nЛинза: {ROLE_LENSES[persona]}\n\nФормат каждого элемента: {{\"article\":\"...\",\"choice\":\"A|Б|tie\",\"improved_span\":\"точный фрагмент выигравшей версии или пустая строка при tie\",\"reason\":\"короткая причина\"}}\n"]
            key[persona][order] = []
            for pair in pairs:
                first, second = (pair["new"], pair["old"]) if order == "ab" else (pair["old"], pair["new"])
                key[persona][order].append({"article": pair["article"], "new": new_label})
                parts.append(f"\n\n==================== СТАТЬЯ: «{pair['title']}» ====================\n\n----- ВЕРСИЯ A -----\n\n{first}\n\n----- ВЕРСИЯ Б -----\n\n{second}\n")
            (out / f"packet-{persona}-{order}.md").write_text("".join(parts), encoding="utf-8")

    manifest = {
        "protocol": PROTOCOL_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "calibrated": False,
        "old_revision": rev,
        "model": os.environ.get("READER_MODEL", "unspecified"),
        "protocol_sha256": _protocol_hash(),
        "panel": "одна модель, шесть линз; не выборка читателей",
        "articles": [
            {k: v for k, v in pair.items() if k not in ("old", "new")}
            for pair in pairs
        ],
        "personas": PERSONAS,
        "orders": ["ab", "ba"],
    }
    _write_json(out / ".compare-manifest.json", manifest)
    _write_json(out / ".compare-key.json", key)
    _write_json(out / "answer-template.json", [{
        "article": arts[0], "choice": "tie", "improved_span": "", "reason": "",
    }])
    print(f"reader-v2 compare: {len(pairs)} статей, {len(PERSONAS)} линз, A/B и B/A; ключ: {out}/.compare-key.json")


def _choice_to_side(choice, new_label):
    if choice == new_label:
        return "new"
    if choice in ("A", "Б", "B"):
        return "old"
    return "tie"


def compare_report(out):
    key = json.loads((out / ".compare-key.json").read_text(encoding="utf-8"))
    manifest = json.loads((out / ".compare-manifest.json").read_text(encoding="utf-8"))
    articles = [item["article"] for item in manifest["articles"]]
    answers = {}
    for persona in PERSONAS:
        for order in ("ab", "ba"):
            path = out / f"answers-{persona}-{order}.json"
            if not path.exists():
                continue
            rows = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(rows, dict):
                rows = [rows]
            for row in rows:
                answers[(persona, order, row["article"])] = row

    results = []
    for article in articles:
        counts = {"consistent_new": 0, "consistent_old": 0, "flip": 0, "tie_or_mixed": 0, "missing": 0}
        details = []
        for persona in PERSONAS:
            row_ab = answers.get((persona, "ab", article))
            row_ba = answers.get((persona, "ba", article))
            if not row_ab or not row_ba:
                counts["missing"] += 1
                continue
            new_ab = next(item["new"] for item in key[persona]["ab"] if item["article"] == article)
            new_ba = next(item["new"] for item in key[persona]["ba"] if item["article"] == article)
            side_ab = _choice_to_side(row_ab.get("choice", "tie"), new_ab)
            side_ba = _choice_to_side(row_ba.get("choice", "tie"), new_ba)
            if side_ab == side_ba == "new":
                outcome = "consistent_new"
            elif side_ab == side_ba == "old":
                outcome = "consistent_old"
            elif {side_ab, side_ba} == {"new", "old"}:
                outcome = "flip"
            else:
                outcome = "tie_or_mixed"
            counts[outcome] += 1
            details.append({
                "persona": persona,
                "outcome": outcome,
                "ab": row_ab.get("choice"),
                "ba": row_ba.get("choice"),
                "reason_ab": row_ab.get("reason", ""),
                "reason_ba": row_ba.get("reason", ""),
                "improved_span_ab": row_ab.get("improved_span", ""),
                "improved_span_ba": row_ba.get("improved_span", ""),
            })
        results.append({"article": article, "counts": counts, "details": details})

    report = {
        "protocol": manifest["protocol"],
        "calibrated": False,
        "note": "Pairwise сравнивает редакции, но не доказывает абсолютное качество. Решение остаётся за автором.",
        "articles": results,
    }
    _write_json(out / "report.json", report)
    lines = ["# Reader v2: сравнение редакций", "", report["note"], ""]
    for item in results:
        lines.append(f"## {item['article']}")
        lines.append(", ".join(f"{key}={value}" for key, value in item["counts"].items()))
        for detail in item["details"]:
            lines.append(f"- {detail['persona']}: {detail['outcome']} ({detail['ab']}/{detail['ba']}) — {detail['reason_ab']} | {detail['reason_ba']}")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    for item in results:
        print(f"{item['article']}: {item['counts']}")
    print(report["note"])
    return report


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:] or ["-h"]
    if cmd == "build" and len(rest) >= 3:
        build(Path(rest[0]).expanduser(), rest[1], rest[2:])
    elif cmd == "solo" and len(rest) >= 2:
        solo(Path(rest[0]).expanduser(), rest[1:])
    elif cmd == "critics" and len(rest) >= 2:
        solo(Path(rest[0]).expanduser(), rest[1:], full=True)
    elif cmd == "solo-report" and len(rest) == 1:
        solo_report(Path(rest[0]).expanduser())
    elif cmd == "decode" and len(rest) == 2:
        decode(Path(rest[0]).expanduser(), rest[1])
    elif cmd == "critics-v2" and len(rest) >= 2:
        critics_v2(Path(rest[0]).expanduser(), rest[1:])
    elif cmd == "critics-v2-report" and len(rest) == 1:
        critics_v2_report(Path(rest[0]).expanduser())
    elif cmd == "compare" and len(rest) >= 3:
        compare(Path(rest[0]).expanduser(), rest[1], rest[2:])
    elif cmd == "compare-report" and len(rest) == 1:
        compare_report(Path(rest[0]).expanduser())
    else:
        print(__doc__)
