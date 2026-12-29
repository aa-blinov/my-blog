#!/usr/bin/env python3
"""Утилиты синхронизации brief.json, одобрений, оценок Reader v2 и проверки голоса."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from article_lint import body_word_count, lint, voice_lint
from publish_gate import FRONT_RE, claim_payload, content_revision, digest

INVALIDATED_ON_EDIT = ("review", "humanizer", "quality")
HUMANIZER_SCORE_RE = re.compile(r"ЧИСТОТА:\s*(\d+)/100")


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _set_frontmatter_field(head, key, raw_value):
    pattern = re.compile(rf"(?m)^{re.escape(key)}:.*$")
    line = f"{key}: {raw_value}"
    if pattern.search(head):
        return pattern.sub(lambda _: line, head, count=1)
    return head.rstrip("\n") + "\n" + line


def rehash(article_path, brief_path):
    """Пересчитывает revision, content_revision и хеши claims/evidence/sources.

    Если content_revision уже был записан и текст статьи изменился (не только
    quality_* или draft), сбрасывает review, humanizer и quality в pending,
    чтобы изменённая проза не могла пройти publish_gate без повторной проверки.
    """
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    revision = hashlib.sha256(article_path.read_bytes()).hexdigest()
    crev = content_revision(article_path)
    prev_crev = data.get("content_revision")
    content_changed = prev_crev is not None and prev_crev != crev

    data["revision"] = revision
    data["content_revision"] = crev

    sources = {source["id"]: source for source in data.get("sources", [])}
    for claim in data.get("claims", []):
        for item in claim.get("evidence", []):
            source = sources.get(item.get("source_id"))
            if source:
                item["snapshot"] = source.get("snapshot")
                item["sha256"] = source.get("sha256")
        claim["hashes"] = {
            "article": revision,
            "claim": digest(claim_payload(claim)),
            "evidence": digest(claim.get("evidence", [])),
            "sources": {
                str(source_id): sources[source_id]["sha256"]
                for source_id in claim.get("source_ids", [])
                if source_id in sources and sources[source_id].get("sha256")
            },
        }

    checks = data.setdefault("checks", {})
    invalidated = []
    if content_changed:
        for name in INVALIDATED_ON_EDIT:
            if name in checks and isinstance(checks[name], dict) and checks[name].get("status") != "pending":
                invalidated.append(name)
            checks[name] = {"status": "pending", "revision": None}
        for name, check in checks.items():
            if name in INVALIDATED_ON_EDIT:
                continue
            if isinstance(check, dict) and check.get("status") != "pending":
                check["revision"] = revision
    else:
        for check in checks.values():
            if isinstance(check, dict) and check.get("status") != "pending":
                check["revision"] = revision
                if check.get("content_revision") is not None:
                    check["content_revision"] = crev

    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return revision


def record_humanizer(article_path, brief_path, score):
    """Фиксирует успешный прогон voice-check/humanizer для текущей ревизии текста."""
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    revision = rehash(article_path, brief_path)
    crev = content_revision(article_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    data.setdefault("checks", {})["humanizer"] = {
        "status": "pass",
        "score": score,
        "checked_at": _utc_now(),
        "revision": revision,
        "content_revision": crev,
    }
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"revision": revision, "content_revision": crev, "score": score}


def approve_review(article_path, brief_path, reviewer="blog-reviewer"):
    """Подтверждает независимое ревью: требует verified у всех источников и supported у всех claims."""
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    reviewer = (reviewer or "").strip()
    if not reviewer:
        raise ValueError("нужно указать непустое имя проверяющего (--reviewer)")
    lint_errors = lint(article_path)
    if lint_errors:
        raise ValueError("чипы не проходят article_lint: " + "; ".join(lint_errors))

    data = json.loads(brief_path.read_text(encoding="utf-8"))
    sources = data.get("sources", [])
    if not sources:
        raise ValueError("в brief.json нет источников")
    unverified = [s.get("id") for s in sources if s.get("status") != "verified"]
    if unverified:
        raise ValueError(f"не все источники verified: {unverified}")

    claims = data.get("claims", [])
    if not claims:
        raise ValueError("в brief.json нет утверждений (claims)")
    unsupported = [c.get("id") for c in claims if c.get("status") != "supported"]
    if unsupported:
        raise ValueError(f"не все утверждения supported: {unsupported}")

    checked_at = _utc_now()
    for claim in claims:
        if not claim.get("reviewer"):
            claim["reviewer"] = reviewer
        if not claim.get("reviewed_at"):
            claim["reviewed_at"] = checked_at
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    revision = rehash(article_path, brief_path)
    crev = content_revision(article_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    checks = data.setdefault("checks", {})
    checks["review"] = {
        "status": "pass",
        "reviewer": reviewer,
        "checked_at": checked_at,
        "revision": revision,
        "content_revision": crev,
    }
    checks["links"] = {
        "status": "pass",
        "checked_at": checked_at,
        "revision": revision,
        "content_revision": crev,
    }
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "reviewer": reviewer,
        "checked_at": checked_at,
        "revision": revision,
        "content_revision": crev,
        "claims": len(claims),
        "sources": len(sources),
    }


def apply_quality(article_path, brief_path, report_path, blog_root=None, approve=False):
    """Записывает диагностические баллы Reader v2 во frontmatter и brief.json.

    По умолчанию оставляет approved_by=None: для прохождения publish_gate требуется
    отдельное подтверждение через approve_quality() или флаг --approve.
    """
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    report_path = Path(report_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    articles = report.get("articles", [])

    rel_article = None
    if blog_root is not None:
        resolved_blog = Path(blog_root).resolve()
        resolved_article = article_path.resolve()
        if resolved_blog in resolved_article.parents:
            rel_article = resolved_article.relative_to(resolved_blog).with_suffix("").as_posix()
    else:
        parts = article_path.resolve().parts
        for idx in range(len(parts) - 2):
            if parts[idx : idx + 3] == ("src", "content", "blog"):
                rel_article = Path(*parts[idx + 3 :]).with_suffix("").as_posix()
                break

    entry = None
    if rel_article is not None:
        entry = next((item for item in articles if item.get("article") == rel_article), None)
    if entry is None and len(articles) == 1:
        entry = articles[0]
        rel_article = entry.get("article")
    if entry is None:
        raise ValueError(f"статья {rel_article or article_path.name} не найдена в {report_path}")
    if entry.get("warnings"):
        raise ValueError(f"неполный отчёт reader-v2 для {rel_article}: {entry['warnings']}")

    read_mean = entry.get("read_mean")
    share_mean = entry.get("share_mean")
    if read_mean is None or share_mean is None:
        raise ValueError(f"в отчёте reader-v2 нет read_mean/share_mean для {rel_article}")

    checked_at = _utc_now()
    raw = article_path.read_text(encoding="utf-8")
    match = FRONT_RE.match(raw)
    if not match:
        raise ValueError(f"в статье отсутствует frontmatter: {article_path}")
    head = match.group(1)
    head = _set_frontmatter_field(head, "quality_status", "diagnostic")
    head = _set_frontmatter_field(head, "quality_read", str(read_mean))
    head = _set_frontmatter_field(head, "quality_share", str(share_mean))
    head = _set_frontmatter_field(head, "quality_checked_at", f'"{checked_at}"')
    article_path.write_text(raw[: match.start(1)] + head + raw[match.end(1) :], encoding="utf-8")

    crev = content_revision(article_path)
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    data.setdefault("checks", {})["quality"] = {
        "status": "diagnostic",
        "read": read_mean,
        "share": share_mean,
        "calibrated": False,
        "approved_by": "author" if approve else None,
        "checked_at": checked_at,
        "revision": None,
        "content_revision": crev,
    }
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    revision = rehash(article_path, brief_path)
    return {
        "article": rel_article,
        "read": read_mean,
        "share": share_mean,
        "checked_at": checked_at,
        "approved_by": "author" if approve else None,
        "revision": revision,
    }


def approve_quality(article_path, brief_path, approved_by="author"):
    """Явно одобряет диагностическую или exception-оценку quality в brief.json."""
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    approved_by = (approved_by or "").strip()
    if not approved_by:
        raise ValueError("нужно указать непустое имя в --by")
    data = json.loads(brief_path.read_text(encoding="utf-8"))
    quality = data.setdefault("checks", {}).get("quality", {})
    status = quality.get("status")
    if status not in ("diagnostic", "exception"):
        raise ValueError(f"approve требует quality.status diagnostic или exception (сейчас {status!r})")
    quality["approved_by"] = approved_by
    quality["approved_at"] = _utc_now()
    brief_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    revision = rehash(article_path, brief_path)
    return {"status": status, "approved_by": approved_by, "revision": revision}


def _find_humanizer_python(repo_root):
    candidates = []
    env_py = os.environ.get("HUMANIZER_PY")
    if env_py:
        candidates.append(Path(env_py))
    if repo_root is not None:
        candidates.append(Path(repo_root) / ".venv" / "bin" / "python")
    candidates.append(Path.home() / ".venvs" / "humanizer-ru" / "bin" / "python")
    candidates.append(Path(sys.executable))
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def _clean_prose_for_humanizer(text):
    """Убирает HTML-чипы источников и URL ссылок, чтобы scan.py считал только прозу автора."""
    text = re.sub(r'<span class="ref-run">.*?</a></span>', "", text, flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\((?:https?://|/)[^)]+\)", r"\1", text)
    return text


def voice_check(article_path, repo_root=None, run_humanizer=True, record_brief=None):
    """Запускает проверку чипов, голоса, мобильной читабельности и опционально humanizer-ru."""
    article_path = Path(article_path)
    errors = list(lint(article_path))
    voice_errors, warnings = voice_lint(article_path)
    errors.extend(voice_errors)
    words = body_word_count(article_path)
    humanizer_output = ""
    humanizer_exit = None
    humanizer_score = None

    if run_humanizer:
        prose_py = Path(
            os.environ.get("PROSE_PY")
            or (Path.home() / ".claude" / "skills" / "blog-humanize" / "scripts" / "prose.py")
        )
        scan_py = Path(
            os.environ.get("HUMANIZER_SCAN_PY")
            or (
                Path.home()
                / ".claude"
                / "plugins"
                / "marketplaces"
                / "ilyautov-plugins"
                / "skills"
                / "humanizer-ru"
                / "scripts"
                / "scan.py"
            )
        )
        if not prose_py.exists() or not scan_py.exists():
            warnings.append("humanizer-ru или prose.py не найден; скан пропущен")
        else:
            prose_proc = subprocess.run(
                [sys.executable, str(prose_py), str(article_path)],
                capture_output=True,
                text=True,
            )
            if prose_proc.returncode != 0:
                warnings.append(f"prose.py завершился с кодом {prose_proc.returncode}: {prose_proc.stderr.strip()}")
            else:
                humanizer_py = _find_humanizer_python(repo_root)
                # scan.py ожидает путь к файлу, а не stdin.
                with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=True) as tmp:
                    tmp.write(_clean_prose_for_humanizer(prose_proc.stdout))
                    tmp.flush()
                    scan_proc = subprocess.run(
                        [humanizer_py, str(scan_py), "--genre", "academic", tmp.name],
                        capture_output=True,
                        text=True,
                    )
                humanizer_exit = scan_proc.returncode
                humanizer_output = (scan_proc.stdout + scan_proc.stderr).strip()
                score_match = HUMANIZER_SCORE_RE.search(humanizer_output)
                if score_match:
                    humanizer_score = int(score_match.group(1))
                if scan_proc.returncode != 0:
                    warnings.append(f"humanizer scan завершился с кодом {scan_proc.returncode}")

    recorded = None
    if record_brief is not None and not errors:
        recorded = record_humanizer(article_path, record_brief, humanizer_score)

    return {
        "word_count": words,
        "errors": errors,
        "warnings": warnings,
        "humanizer_output": humanizer_output,
        "humanizer_exit": humanizer_exit,
        "humanizer_score": humanizer_score,
        "recorded_brief": str(record_brief) if recorded is not None else None,
    }


def _print_voice_result(result):
    print(f"слов в теле: {result['word_count']}")
    if result["humanizer_output"]:
        print(f"humanizer (exit={result['humanizer_exit']}):")
        print(result["humanizer_output"][:2000])
    if result.get("recorded_brief"):
        print(f"humanizer записан в brief.json (score={result.get('humanizer_score')})")
    if result["warnings"]:
        print("ПРЕДУПРЕЖДЕНИЯ:")
        for warning in result["warnings"]:
            print(f"  - {warning}")
    if result["errors"]:
        print("ОШИБКИ:")
        for error in result["errors"]:
            print(f"  - {error}")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if len(args) == 3 and args[0] == "rehash":
            revision = rehash(args[1], args[2])
            print(f"rehash OK: {Path(args[2]).name} revision={revision[:12]}")
        elif args and args[0] == "apply-quality" and len(args) in (4, 5):
            approve = "--approve" in args[4:]
            extra = [a for a in args[4:] if a != "--approve"]
            if extra:
                raise ValueError(f"неизвестные флаги apply-quality: {extra}")
            res = apply_quality(args[1], args[2], args[3], approve=approve)
            print(
                f"apply-quality OK: {res['article']} read={res['read']} "
                f"share={res['share']} approved_by={res['approved_by']} checked_at={res['checked_at']}"
            )
        elif args and args[0] == "approve" and len(args) in (3, 5):
            by = "author"
            if len(args) == 5:
                if args[3] != "--by":
                    raise ValueError(f"неизвестные флаги approve: {args[3:]}")
                by = args[4]
            res = approve_quality(args[1], args[2], approved_by=by)
            print(f"approve OK: status={res['status']} approved_by={res['approved_by']}")
        elif args and args[0] == "approve-review" and len(args) in (3, 5):
            reviewer = "blog-reviewer"
            if len(args) == 5:
                if args[3] != "--reviewer":
                    raise ValueError(f"неизвестные флаги approve-review: {args[3:]}")
                reviewer = args[4]
            res = approve_review(args[1], args[2], reviewer=reviewer)
            print(
                f"approve-review OK: reviewer={res['reviewer']} "
                f"sources={res['sources']} claims={res['claims']}"
            )
        elif args and args[0] == "voice-check" and len(args) >= 2:
            run_hum = True
            record_brief = None
            idx = 2
            while idx < len(args):
                if args[idx] == "--no-humanizer":
                    run_hum = False
                    idx += 1
                elif args[idx] == "--record" and idx + 1 < len(args):
                    record_brief = args[idx + 1]
                    idx += 2
                else:
                    raise ValueError(f"неизвестный аргумент voice-check: {args[idx]}")
            res = voice_check(args[1], run_humanizer=run_hum, record_brief=record_brief)
            _print_voice_result(res)
            if res["errors"]:
                raise SystemExit(1)
            print("voice-check OK")
        else:
            raise SystemExit(
                "usage:\n"
                "  brief_sync.py rehash <article.md> <brief.json>\n"
                "  brief_sync.py apply-quality <article.md> <brief.json> <report.json> [--approve]\n"
                "  brief_sync.py approve <article.md> <brief.json> [--by <name>]\n"
                "  brief_sync.py approve-review <article.md> <brief.json> [--reviewer <name>]\n"
                "  brief_sync.py voice-check <article.md> [--no-humanizer] [--record <brief.json>]"
            )
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"ОШИБКА: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
