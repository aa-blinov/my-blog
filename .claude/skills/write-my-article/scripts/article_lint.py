#!/usr/bin/env python3
"""Проверяет оформление чипов источников в статье."""
import re
import sys
from collections import Counter
from pathlib import Path

CHIP_RE = re.compile(
    r'<span class="ref-run"><a class="ref" href="([^"]+)" data-tip="([^"]*)" aria-label="([^"]*)">\[(\d+)\]</a></span>'
)
FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)
LIST_ITEM_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
ANTITHESIS_PATTERNS = (
    (re.compile(r"(?i)\bне\s+[^.,;:!?\n]{1,60},\s+а\s+"), "возможная антитеза «не X, а Y»"),
    (re.compile(r"(?i),\s+а\s+не\s+"), "возможная антитеза «X, а не Y»"),
    (re.compile(r"(?i)\bвместо\s+"), "возможная антитеза «вместо X»"),
    (re.compile(r"(?i)(?:^|[.!?]\s+)Не\s+[^.!?]{1,60}\.\s+"), "возможная антитеза «Не A. B.»"),
)
SPELLED_DECIMAL_RE = re.compile(r"\bцелых\b.*\b(?:десятых|сотых|тысячных)\b", re.I)
RAW_STAT_RE = re.compile(r"(?:\bp\s*[<=>]\s*0[.,]\d+|\b(?:[δd]|F\(\d+,\s*\d+\))\s*=\s*[-−]?\d)")
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
PAREN_GROUP_RE = re.compile(r"\([^()\n]{2,}\)")
TWO_DEC_RE = re.compile(r"(?<!\d)\d+[.,]\d{2,}(?!\d)")
YEAR_START_RE = re.compile(
    r"^(?:В\s+(?:19|20)\d{2}\s+году\b|(?:В|По)\s+(?:исследовании|работе|опыте|опросе|статье)\s+(?:19|20)\d{2}\b)"
)


def _split_frontmatter(raw):
    match = FRONT_RE.match(raw)
    if not match:
        return "", raw
    return match.group(1), raw[match.end() :]


def _strip_markup(text):
    clean = re.sub(r"```.*?```", "", text, flags=re.S)
    clean = re.sub(r'<span class="ref-run">.*?</a></span>', "", clean, flags=re.S)
    clean = re.sub(r"\(https?://[^)]+\)", "", clean)
    clean = re.sub(r"https?://\S+", "", clean)
    return clean


def body_word_count(path):
    """Считает слова в теле статьи без frontmatter, кода и HTML-тегов."""
    _, body = _split_frontmatter(Path(path).read_text(encoding="utf-8"))
    no_code = re.sub(r"```.*?```", " ", body, flags=re.S)
    no_tags = re.sub(r"<[^>]+>", " ", no_code)
    return len(re.findall(r"[А-Яа-яЁёA-Za-z0-9-]+", no_tags))


def voice_lint(path):
    """Проверяет голос, мобильную читабельность и частые дефекты оформления.

    Возвращает (errors, warnings). Не вызывается из publish_gate.gate(), чтобы не
    ломать валидацию исторических статей.
    """
    raw = Path(path).read_text(encoding="utf-8")
    head, body = _split_frontmatter(raw)
    title_m = re.search(r"(?m)^title:\s*(.+)$", head)
    summary_m = re.search(r"(?m)^summary:\s*(.+)$", head)
    parts = [body]
    if title_m:
        parts.append(title_m.group(1))
    if summary_m:
        parts.append(summary_m.group(1))
    clean = _strip_markup("\n".join(parts))

    errors = []
    warnings = []

    if "\u2014" in clean:
        errors.append("найдено длинное тире '—' (U+2014)")
    if " \u2013 " in clean:
        errors.append("найдено короткое тире с пробелами ' – '")
    if "!" in clean:
        errors.append("найден восклицательный знак '!'")
    if re.search(r"(?m)^#\s+", re.sub(r"```.*?```", "", body, flags=re.S)):
        errors.append("найден заголовок H1 '# ' в теле статьи")

    body_clean = _strip_markup(body)
    cyrillic_words = len(re.findall(r"[А-Яа-яЁё]+", body_clean))
    if cyrillic_words >= 40 and not re.search(r"[ёЁ]", body_clean):
        errors.append("в теле статьи отсутствует буква 'ё'/'Ё'")

    for pattern, label in ANTITHESIS_PATTERNS:
        for match in pattern.finditer(clean):
            snippet = re.sub(r"\s+", " ", match.group(0)).strip()
            warnings.append(f"{label}: {snippet[:80]}")

    for year, count in sorted(Counter(YEAR_RE.findall(body_clean)).items()):
        if count >= 4:
            warnings.append(
                f"год {year} повторяется {count} раз в теле статьи: назови год один раз при первом знакомстве с работой"
            )

    two_dec = TWO_DEC_RE.findall(body_clean)
    if len(two_dec) >= 4:
        warnings.append(
            f"в теле статьи {len(two_dec)} чисел с сотыми долями ({', '.join(two_dec[:5])}): "
            "округли табличные средние и проценты до целых или десятых и укажи исходное число в source_value"
        )

    year_starts = 0
    body_no_code = re.sub(r"```.*?```", "", body, flags=re.S)
    for idx, para in enumerate(re.split(r"\n\s*\n", body_no_code.strip()), 1):
        p = para.strip()
        if not p or p.startswith("#"):
            continue
        lines = [line.strip() for line in p.splitlines() if line.strip()]
        if not lines:
            continue
        # Таблицы и списки не считаем мобильной «стеной текста».
        if all(line.startswith("|") for line in lines):
            continue
        if all(LIST_ITEM_RE.match(line) for line in lines):
            continue
        plain_p = re.sub(r'<span class="ref-run">.*?</a></span>', "[N]", p, flags=re.S)
        plain_p = re.sub(r"\s+", " ", plain_p).strip()
        if YEAR_START_RE.match(plain_p):
            year_starts += 1
        if len(plain_p) > 480:
            warnings.append(f"абзац #{idx} длинноват для телефона ({len(plain_p)} зн. > 480): {plain_p[:60]}...")
        if SPELLED_DECIMAL_RE.search(plain_p):
            warnings.append(f"абзац #{idx} дробь прописью: {plain_p[:80]}...")
        stat_m = RAW_STAT_RE.search(plain_p)
        if stat_m:
            warnings.append(f"абзац #{idx} сырая стат. запись ({stat_m.group(0)}): {plain_p[:60]}...")
        parens = PAREN_GROUP_RE.findall(plain_p)
        if len(parens) >= 3:
            warnings.append(
                f"абзац #{idx} перегружен пояснениями в скобках ({len(parens)}): упрости формулировку или разбей на два абзаца"
            )

    if year_starts >= 3:
        warnings.append(
            f"{year_starts} абзацев начинаются шаблонно с года («В 20XX году…»): перестрой зачины через сюжет, вопрос или контраст"
        )

    return errors, warnings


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
    if len(sys.argv) == 3 and sys.argv[2] == "--voice":
        errors = lint(sys.argv[1])
        voice_errors, warnings = voice_lint(sys.argv[1])
        errors.extend(voice_errors)
        print(f"слов в теле: {body_word_count(sys.argv[1])}")
        if warnings:
            print("\n".join(f"ПРЕДУПРЕЖДЕНИЕ: {warning}" for warning in warnings))
        if errors:
            print("\n".join(f"ОШИБКА: {error}" for error in errors))
            raise SystemExit(1)
        print("Чипы, голос и мобильная читабельность в порядке")
    elif len(sys.argv) == 2:
        errors = lint(sys.argv[1])
        if errors:
            print("\n".join(f"ОШИБКА: {error}" for error in errors))
            raise SystemExit(1)
        print("Чипы: порядок, URL, data-tip и aria-label в порядке")
    else:
        raise SystemExit("usage: article_lint.py <article.md> [--voice]")
