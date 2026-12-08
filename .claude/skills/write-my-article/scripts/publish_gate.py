#!/usr/bin/env python3
"""Блокирует публикацию, если статья не прошла карту утверждений и проверки."""
import hashlib
import json
import sys
from pathlib import Path

from article_lint import lint

REQUIRED_CHECKS = ("humanizer", "links", "build", "internal_links")


def gate(article_path, brief_path):
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    errors = lint(article_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))

    revision = hashlib.sha256(article_path.read_bytes()).hexdigest()
    if data.get("revision") != revision:
        errors.append("revision в brief.json не совпадает с хешем статьи")

    checks = data.get("checks", {})
    for name in REQUIRED_CHECKS:
        if checks.get(name, {}).get("status") != "pass":
            errors.append(f"проверка {name} не прошла")

    sources = {source["id"]: source for source in data.get("sources", [])}
    used_sources = set()
    claims = data.get("claims", [])
    if not claims:
        errors.append("в brief.json нет утверждений")
    for claim in claims:
        claim_id = claim.get("id", "?")
        if claim.get("status") != "supported":
            errors.append(f"{claim_id}: статус {claim.get('status')!r}, нужен supported")
        if not claim.get("reviewer"):
            errors.append(f"{claim_id}: не указан проверяющий")
        source_ids = claim.get("source_ids", [])
        if not source_ids:
            errors.append(f"{claim_id}: нет источников")
        for source_id in source_ids:
            used_sources.add(source_id)
            source = sources.get(source_id)
            if not source:
                errors.append(f"{claim_id}: источник [{source_id}] отсутствует")
                continue
            if source.get("status") != "verified":
                errors.append(f"источник [{source_id}]: статус {source.get('status')!r}, нужен verified")
            snapshot = source.get("snapshot")
            if not snapshot:
                errors.append(f"источник [{source_id}]: нет локального снимка")
                continue
            snapshot_path = brief_path.parent / snapshot
            if not snapshot_path.exists():
                errors.append(f"источник [{source_id}]: снимок не найден: {snapshot}")
            elif source.get("sha256") != hashlib.sha256(snapshot_path.read_bytes()).hexdigest():
                errors.append(f"источник [{source_id}]: хеш снимка не совпадает")

    for source_id in sources:
        if source_id not in used_sources:
            errors.append(f"источник [{source_id}] не привязан ни к одному утверждению")

    return errors


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: publish_gate.py <article.md> <brief.json>")
    errors = gate(sys.argv[1], sys.argv[2])
    if errors:
        print("\n".join(f"ОШИБКА: {error}" for error in errors))
        raise SystemExit(1)
    print("Publish gate: статья, источники и проверки согласованы")
