#!/usr/bin/env python3
"""Раунд читателей: собирает слепые A/B-пакеты по статьям и расшифровывает выбор по ключу.

build: reader_round.py build <каталог> <старая-ревизия> <статья>...   (статья вроде science/mind/deja-vu)
solo: reader_round.py solo <каталог> <статья>...   (скрининг без пары: пакеты с одной версией, оценки читателей пишут в answers-<роль>.json)
       reader_round.py critics <каталог> <статья>...   (то же, но с полным текстом)
       reader_round.py solo-report <каталог>   (сводка: средние по статье, худшие первыми)
decode: reader_round.py decode <каталог> <ответы.json>   ({"роль": ["AA","B-",...]}: дочитаю и перешлю по парам, "-" не переслал)
"""
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

PERSONAS = ["novice", "phone", "skeptic", "dev", "editor", "sharer"]
REPO = Path(os.environ.get("BLOG_REPO", "/home/ubuntu/pet/my-blog"))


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
    else:
        print(__doc__)
