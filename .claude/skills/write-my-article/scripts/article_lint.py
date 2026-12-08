#!/usr/bin/env python3
"""Проверяет оформление чипов источников в статье."""
import re
import sys
from pathlib import Path

CHIP_RE = re.compile(
    r'<span class="ref-run"><a class="ref" href="([^"]+)" data-tip="([^"]*)" aria-label="([^"]*)">\[(\d+)\]</a></span>'
)


def lint(path):
    text = Path(path).read_text(encoding="utf-8")
    errors = []
    chips = list(CHIP_RE.finditer(text))
    if not chips:
        return ["в статье нет чипов источников"]

    first_seen = []
    seen = {}
    for match in chips:
        url, tip, aria, number = match.groups()
        number = int(number)
        if number not in first_seen:
            first_seen.append(number)
        if number in seen and seen[number] != (url, tip):
            errors.append(f"чип [{number}]: один номер указывает на разные источники")
        seen[number] = (url, tip)
        if not url.startswith(("https://", "http://")):
            errors.append(f"чип [{number}]: некорректный URL {url!r}")
        if not tip.strip():
            errors.append(f"чип [{number}]: пустой data-tip")
        expected = f"Источник {number}: {tip}"
        if aria != expected:
            errors.append(f"чип [{number}]: aria-label должен быть {expected!r}")
        if match.start() and text[match.start() - 1].isspace():
            errors.append(f"чип [{number}]: перед чипом есть пробел")

    if first_seen != list(range(1, len(first_seen) + 1)):
        errors.append(f"первые появления чипов идут не по порядку: {first_seen}")
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: article_lint.py <article.md>")
    errors = lint(sys.argv[1])
    if errors:
        print("\n".join(f"ОШИБКА: {error}" for error in errors))
        raise SystemExit(1)
    print("Чипы: порядок, URL, data-tip и aria-label в порядке")
