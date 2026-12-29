#!/usr/bin/env python3
"""Отпечатки последних статей: чем открываются, как держат вторую фразу, чем кончаются, сколько заголовков.

Нужен, чтобы новая статья не повторяла форму соседних. Эвристики грубые, это сигнал, приговор по нему не выносят.
Запуск: fingerprint.py [папка-секции-относительно-src/content/blog] [-n 8] [--include-drafts]
"""
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(os.environ.get("BLOG_REPO", "/home/ubuntu/pet/my-blog")) / "src" / "content" / "blog"
YEAR = r"(?:1[5-9]\d\d|20\d\d)"


def body_of(text):
    parts = text.split("---", 2)
    return parts[2] if len(parts) == 3 else text


def front(text, key):
    m = re.search(rf"^{key}:\s*(.+)$", text, re.M)
    return m.group(1).strip().strip("\"'") if m else ""


def clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def opening(first, second=""):
    if re.search(rf"^[^.]{{0,40}}\b(?:в )?{YEAR}\b", first) or re.search(rf"\bв {YEAR} году\b", first + " " + second[:120]):
        return "дата-опыт"
    if re.match(r"^(Считается|Принято|Говорят|Многие|Все знают|Известно|Есть мнение|Бытует)", first):
        return "миф-вердикт"
    if first.endswith("?"):
        return "вопрос"
    if re.match(r"^Я\b", first):
        return "я"
    if re.match(r"^(Ты|Вы|Посидишь|Выйдешь|Вышел|Зайдёшь)", first):
        return "ты-сцена"
    if re.search(r"\d", first[:80]):
        return "цифра"
    return "тезис"


def pivot(paras):
    hit = any(re.match(r"^(Так )?[Пп]очему|^Откуда", p) for p in paras[1:3])
    return "поворот-«так почему»" if hit else "-"


def ending(last):
    words = len(last.split())
    if words <= 14:
        return "короткий-удар"
    if re.search(r"\?$", last):
        return "вопрос"
    return "длинный"


def main():
    args = sys.argv[1:]
    include_drafts = False
    if "--include-drafts" in args:
        include_drafts = True
        args.remove("--include-drafts")
    n = 8
    if "-n" in args:
        i = args.index("-n")
        n = int(args[i + 1])
        del args[i : i + 2]
    base = ROOT / args[0] if args else ROOT
    rows = []
    for f in base.rglob("*.md"):
        if f.name.startswith("about-"):
            continue
        t = f.read_text(encoding="utf-8")
        is_draft = front(t, "draft") == "true"
        if is_draft and not include_drafts:
            continue
        paras = [clean(p) for p in re.split(r"\n\s*\n", body_of(t)) if clean(p) and not p.lstrip().startswith(("#", "```", "|", "<"))]
        if len(paras) < 3:
            continue
        sents = lambda p: re.split(r"(?<=[.!?])\s+", p)
        rows.append(
            dict(
                date=front(t, "date")[:10],
                name=f.relative_to(ROOT).as_posix().removesuffix(".md") + (" [draft]" if is_draft else ""),
                open=opening(sents(paras[0])[0], " ".join(sents(paras[0])[1:2])),
                pivot=pivot(paras),
                end=ending(sents(paras[-1])[-1]),
                heads=len(re.findall(r"^#{2,3} ", t, re.M)),
                words=len(clean(body_of(t)).split()),
            )
        )
    rows.sort(key=lambda r: r["date"], reverse=True)
    rows = rows[:n]
    for r in rows:
        print(f"{r['date']}  {r['open']:<10} {r['pivot']:<20} {r['end']:<14} заголовков {r['heads']}  слов {r['words']:<5} {r['name']}")
    print()
    for key, label in (("open", "начало"), ("pivot", "вторая фраза"), ("end", "конец")):
        top, cnt = Counter(r[key] for r in rows).most_common(1)[0]
        flag = "  <- повтор, брать другое" if cnt >= max(3, len(rows) // 2) and top != "-" else ""
        print(f"{label}: чаще всего «{top}», {cnt} из {len(rows)}{flag}")


if __name__ == "__main__":
    main()
