#!/usr/bin/env python3
"""Блокирует публикацию, если статья не прошла карту утверждений и проверки."""
import hashlib
import html
import json
import re
import sys
from pathlib import Path

from article_lint import CHIP_RE, lint

REQUIRED_CHECKS = ("quality", "humanizer", "review", "links")
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)
DRAFT_RE = re.compile(r"(?m)^draft:[ \t]*(true|false)[ \t]*$")


def normalize(text):
    return re.sub(r"\s+", " ", html.unescape(text).replace("\u00ad", "")).strip()


def plain_article(text):
    def chip(match):
        number = re.search(r"\[(\d+)\]</a>", match.group(0)).group(1)
        return f"[{number}]"

    return re.sub(r'<span class="ref-run">.*?</a></span>', chip, text, flags=re.S)


def digest(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def claim_payload(claim):
    keys = ("id", "text", "article_span", "kind", "risk", "source_ids", "evidence", "numbers")
    return {key: claim.get(key) for key in keys}


def gate(article_path, brief_path, require_quality=True, require_snapshots=True):
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    errors = lint(article_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    raw_article = article_path.read_text(encoding="utf-8")
    article = normalize(plain_article(raw_article))
    revision = hashlib.sha256(article_path.read_bytes()).hexdigest()
    if data.get("revision") != revision:
        errors.append("revision в brief.json не совпадает с хешем статьи")

    checks = data.get("checks", {})
    for name in REQUIRED_CHECKS:
        if name == "quality" and not require_quality:
            continue
        check = checks.get(name, {})
        status = check.get("status")
        if name == "quality":
            if status not in ("pass", "exception", "diagnostic"):
                errors.append(f"проверка {name} не прошла")
        elif status != "pass":
            errors.append(f"проверка {name} не прошла")
        if check.get("revision") != revision:
            errors.append(f"проверка {name} относится к другой ревизии статьи")

    review = checks.get("review", {})
    if review.get("status") == "pass" and (not review.get("reviewer") or not review.get("checked_at")):
        errors.append("проверка review не указывает проверяющего или дату")

    if require_quality:
        head = raw_article.split("---", 2)[1]

        def field(key):
            match = re.search(rf'^{key}:\s*(.+?)\s*$', head, re.M)
            return match.group(1).strip('"') if match else None

        quality = checks.get("quality", {})
        front_status = field("quality_status")
        front_read = field("quality_read")
        front_share = field("quality_share")
        front_checked = field("quality_checked_at")
        if front_status != quality.get("status"):
            errors.append("quality_status во frontmatter не совпадает с brief.json")
        if front_read is None or float(front_read) != float(quality.get("read", -1)):
            errors.append("quality_read во frontmatter не совпадает с brief.json")
        if front_share is None or float(front_share) != float(quality.get("share", -1)):
            errors.append("quality_share во frontmatter не совпадает с brief.json")
        if front_checked != quality.get("checked_at"):
            errors.append("quality_checked_at во frontmatter не совпадает с brief.json")
        if not quality.get("checked_at"):
            errors.append("quality не указывает дату проверки")
        if quality.get("status") == "pass":
            if quality.get("calibrated") is not True:
                errors.append("quality pass требует calibrated: true")
            if float(quality.get("read", 0)) < 7.5 or float(quality.get("share", 0)) < 7:
                errors.append("quality pass требует дочитаю >= 7.5 и перешлю >= 7")
        if quality.get("status") == "exception" and quality.get("approved_by") != "author":
            errors.append("quality exception требует approved_by: author")
        if quality.get("status") == "diagnostic":
            if quality.get("calibrated") is not False:
                errors.append("quality diagnostic требует calibrated: false")
            if quality.get("approved_by") != "author":
                errors.append("quality diagnostic требует approved_by: author")

    beats = data.get("beats", [])
    if not 3 <= len(beats) <= 6:
        errors.append("beat plan должен содержать от 3 до 6 узлов")
    claim_ids = {claim.get("id") for claim in data.get("claims", [])}
    for beat in beats:
        if not beat.get("purpose"):
            errors.append(f"beat {beat.get('id', '?')}: нет purpose")
        if not beat.get("claim_ids"):
            errors.append(f"beat {beat.get('id', '?')}: нет claim_ids")
        for claim_id in beat.get("claim_ids", []):
            if claim_id not in claim_ids:
                errors.append(f"beat {beat.get('id', '?')}: неизвестный claim {claim_id}")

    sources = {source["id"]: source for source in data.get("sources", [])}
    source_texts = {}
    for source_id, source in sources.items():
        if source.get("status") != "verified":
            errors.append(f"источник [{source_id}]: статус {source.get('status')!r}, нужен verified")
        snapshot = source.get("snapshot")
        if not snapshot:
            errors.append(f"источник [{source_id}]: нет локального снимка")
            continue
        if not source.get("sha256"):
            errors.append(f"источник [{source_id}]: нет хеша снимка")
        if require_snapshots:
            snapshot_path = brief_path.parent / snapshot
            if not snapshot_path.exists():
                errors.append(f"источник [{source_id}]: снимок не найден: {snapshot}")
            elif source.get("sha256") != hashlib.sha256(snapshot_path.read_bytes()).hexdigest():
                errors.append(f"источник [{source_id}]: хеш снимка не совпадает")
        text_snapshot = source.get("text_snapshot")
        if not text_snapshot:
            errors.append(f"источник [{source_id}]: нет текстового снимка")
            continue
        if not source.get("text_sha256"):
            errors.append(f"источник [{source_id}]: нет хеша текстового снимка")
        if require_snapshots:
            text_path = brief_path.parent / text_snapshot
            if not text_path.exists():
                errors.append(f"источник [{source_id}]: текстовый снимок не найден: {text_snapshot}")
                continue
            if source.get("text_sha256") != hashlib.sha256(text_path.read_bytes()).hexdigest():
                errors.append(f"источник [{source_id}]: хеш текстового снимка не совпадает")
                continue
            source_texts[source_id] = normalize(text_path.read_text(encoding="utf-8", errors="replace"))

    used_sources = set()
    used_chips = set()
    claims = data.get("claims", [])
    if not claims:
        errors.append("в brief.json нет утверждений")
    for claim in claims:
        claim_id = claim.get("id", "?")
        if claim.get("status") != "supported":
            errors.append(f"{claim_id}: статус {claim.get('status')!r}, нужен supported")
        if not claim.get("reviewer") or not claim.get("reviewed_at"):
            errors.append(f"{claim_id}: не указан проверяющий или дата ревью")
        span = normalize(claim.get("article_span", ""))
        if not span:
            errors.append(f"{claim_id}: нет article_span")
        elif article.count(span) != 1:
            errors.append(f"{claim_id}: article_span должен встречаться в статье ровно один раз")
        for chip in re.findall(r"\[(\d+)\]", span):
            used_chips.add(int(chip))

        source_ids = claim.get("source_ids", [])
        if not source_ids:
            errors.append(f"{claim_id}: нет источников")
        evidence = claim.get("evidence", [])
        if not evidence:
            errors.append(f"{claim_id}: нет evidence spans")
        evidence_quotes = []
        for item in evidence:
            source_id = item.get("source_id")
            used_sources.add(source_id)
            if source_id not in source_ids:
                errors.append(f"{claim_id}: evidence ведёт на источник [{source_id}], которого нет в source_ids")
            source = sources.get(source_id)
            if not source:
                errors.append(f"{claim_id}: источник [{source_id}] отсутствует")
                continue
            if item.get("snapshot") != source.get("snapshot") or item.get("sha256") != source.get("sha256"):
                errors.append(f"{claim_id}: evidence не привязан к текущему снимку источника [{source_id}]")
            quote = normalize(item.get("quote", ""))
            if not quote:
                errors.append(f"{claim_id}: пустая evidence quote")
            elif source_id in source_texts and quote not in source_texts[source_id]:
                errors.append(f"{claim_id}: evidence quote не найдена в источнике [{source_id}]")
            else:
                evidence_quotes.append(quote)

        numbers = claim.get("numbers", [])
        span_numbers = {match.group(0).replace(",", ".") for match in NUMBER_RE.finditer(re.sub(r"\[\d+\]", "", span))}
        declared_numbers = {str(number.get("value", "")).replace(",", ".") for number in numbers}
        if span_numbers != declared_numbers:
            errors.append(f"{claim_id}: числа article_span {sorted(span_numbers)} не совпадают с numbers {sorted(declared_numbers)}")
        for number in numbers:
            value = str(number.get("value", ""))
            if value and value not in span:
                errors.append(f"{claim_id}: число {value} отсутствует в article_span")
            if value and not any(value in quote for quote in evidence_quotes):
                errors.append(f"{claim_id}: число {value} не найдено в evidence quotes")

        hashes = claim.get("hashes", {})
        if hashes.get("article") != revision:
            errors.append(f"{claim_id}: хеш статьи устарел")
        if hashes.get("claim") != digest(claim_payload(claim)):
            errors.append(f"{claim_id}: хеш claim устарел")
        if hashes.get("evidence") != digest(evidence):
            errors.append(f"{claim_id}: хеш evidence устарел")
        for source_id in source_ids:
            source = sources.get(source_id)
            if source and hashes.get("sources", {}).get(str(source_id)) != source.get("sha256"):
                errors.append(f"{claim_id}: хеш источника [{source_id}] устарел")

    article_chips = {int(re.search(r"\[(\d+)\]</a>", match.group(0)).group(1)) for match in CHIP_RE.finditer(raw_article)}
    for chip in sorted(article_chips - used_chips):
        errors.append(f"чип [{chip}] не привязан ни к одному claim")
    for source_id in sources:
        if source_id not in used_sources:
            errors.append(f"источник [{source_id}] не привязан ни к одному claim")

    return errors


def finalize(article_path, brief_path):
    """Снимает черновик только после gate и пересчитывает хеши служебного поля."""
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    errors = gate(article_path, brief_path)
    if errors:
        return errors

    raw = article_path.read_text(encoding="utf-8")
    front = FRONT_RE.match(raw)
    drafts = DRAFT_RE.findall(front.group(1)) if front else []
    if len(drafts) != 1 or drafts[0] != "true":
        return ["перед публикацией статья должна быть черновиком: draft: true"]

    original_brief = brief_path.read_bytes()
    data = json.loads(original_brief)
    head = DRAFT_RE.sub("draft: false", front.group(1), count=1)
    updated = raw[: front.start(1)] + head + raw[front.end(1) :]
    revision = hashlib.sha256(updated.encode("utf-8")).hexdigest()
    data["revision"] = revision
    for claim in data.get("claims", []):
        claim.setdefault("hashes", {})["article"] = revision
    for name in REQUIRED_CHECKS:
        check = data.get("checks", {}).get(name)
        if check is not None:
            check["revision"] = revision

    article_path.write_text(updated, encoding="utf-8")
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    errors = gate(article_path, brief_path)
    if errors:
        article_path.write_text(raw, encoding="utf-8")
        brief_path.write_bytes(original_brief)
        errors.insert(0, "финализация отменена, черновик и brief.json восстановлены")
    return errors


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[3] == "--finalize":
        errors = finalize(sys.argv[1], sys.argv[2])
        success = "Статья подготовлена к публикации: draft: false, хеши обновлены, publish gate пройден"
    elif len(sys.argv) == 3:
        errors = gate(sys.argv[1], sys.argv[2])
        success = "Publish gate: статья, claims, evidence и проверки согласованы"
    else:
        raise SystemExit("usage: publish_gate.py <article.md> <brief.json> [--finalize]")
    if errors:
        print("\n".join(f"ОШИБКА: {error}" for error in errors))
        raise SystemExit(1)
    print(success)
