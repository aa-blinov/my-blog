#!/usr/bin/env python3
"""Массовый аудит опубликованных статей и пакеты для скрининга."""
import collections
import json
import re
import sys
from pathlib import Path

from article_lint import lint
from reader_round import plain

REPO = Path("/home/ubuntu/pet/my-blog")
ROOT = REPO / "src/content/blog"


def published():
    rows = []
    for path in sorted(ROOT.rglob("*.md")):
        if path.name.startswith("about-"):
            continue
        raw = path.read_text(encoding="utf-8")
        if not raw.startswith("---"):
            continue
        head = raw.split("---", 2)[1]
        if re.search(r"^draft:\s*true\s*$", head, re.M):
            continue
        title = re.search(r'^title:\s*"(.*)"', head, re.M)
        body = raw.split("---", 2)[2]
        text = re.sub(r"<[^>]+>", " ", body)
        words = len(re.findall(r"\b[\w-]+\b", text))
        paragraphs = [p for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
        max_paragraph = max((len(re.findall(r"\b[\w-]+\b", re.sub(r"<[^>]+>", " ", p))) for p in paragraphs), default=0)
        sentences = [re.sub(r"\s+", " ", s).strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        duplicates = sum(n - 1 for n in collections.Counter(sentences).values() if n > 1)
        rows.append({
            "path": str(path.relative_to(ROOT)),
            "title": title.group(1) if title else path.stem,
            "section": path.relative_to(ROOT).parts[0],
            "words": words,
            "chips": len(re.findall(r'<span class="ref-run">', body)),
            "lint_errors": lint(path),
            "duplicate_sentences": duplicates,
            "max_paragraph_words": max_paragraph,
        })
    return rows


def packets(rows, out, size=20):
    out.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(rows), size):
        batch = rows[start:start + size]
        number = start // size + 1
        parts = [f"# Пакет скрининга {number}\n\n{len(batch)} статей, полный текст. [N] номер источника.\n"]
        for index, row in enumerate(batch, 1):
            raw = (ROOT / row["path"]).read_text(encoding="utf-8")
            title, body = plain(raw, full=True)
            parts.append(f"\n\n==================== СТАТЬЯ {index}: «{title}»\n\n{body}\n")
        folder = out / f"batch-{number:02d}"
        folder.mkdir(exist_ok=True)
        (folder / "packet.md").write_text("".join(parts), encoding="utf-8")
        (folder / ".articles.json").write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"статей: {len(rows)}, пакетов: {(len(rows) + size - 1) // size}")


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: batch_audit.py <out-dir> [batch-size]")
    out = Path(sys.argv[1]).expanduser()
    size = int(sys.argv[2]) if len(sys.argv) == 3 else 20
    rows = published()
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventory.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hard = [row for row in rows if row["lint_errors"] or row["duplicate_sentences"]]
    lines = ["# Массовый аудит статей", "", f"Всего опубликованных: {len(rows)}", f"Жёсткие замечания: {len(hard)}", ""]
    for row in hard:
        lines.append(f"- {row['path']}: {', '.join(row['lint_errors']) or 'дубли предложений'}")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    packets(rows, out, size)
    print(f"жёстких замечаний: {len(hard)}, отчёт: {out / 'report.md'}")


if __name__ == "__main__":
    main()
