#!/usr/bin/env python3
"""Конвейер статьи: идея -> исследование -> черновик -> ревью -> reader -> готово -> публикация."""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svg_cover_check import validate_svg_text  # noqa: E402

ROOT = Path(os.environ.get("BLOG_REPO", Path(__file__).resolve().parents[1]))
SKILL = ROOT / ".claude" / "skills" / "write-my-article"
STATES = ("idea", "research", "draft", "review", "reader", "ready", "published", "archived")
TRANSITIONS = {
    "idea": ("research", "archived"),
    "research": ("draft", "idea", "archived"),
    "draft": ("review", "research", "archived"),
    "review": ("reader", "draft", "archived"),
    "reader": ("ready", "review", "archived"),
    "ready": ("published", "reader", "archived"),
    "published": ("archived",),
    "archived": ("idea",),
}
SECTIONS = {"ai", "dev", "projects", "science", "mgmt", "ideas", "life", "knowledge"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SECTION_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$")
DRAFT_RE = re.compile(r"(?m)^draft:[ \t]*(true|false)[ \t]*$")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def flow_path(root, slug):
    return root / "drafts" / "articles" / slug / "flow.json"


def load_flow(root, slug):
    validate_slug(slug)
    path = flow_path(root, slug)
    if not path.exists():
        raise ValueError(f"нет flow.json для {slug}: {path}")
    flow = read_json(path)
    if flow.get("slug") != slug:
        raise ValueError("slug в flow.json не совпадает с каталогом")
    return flow


def save_flow(root, flow):
    flow["updated_at"] = now()
    write_json(flow_path(root, flow["slug"]), flow)


def validate_slug(slug):
    if not SLUG_RE.fullmatch(slug):
        raise ValueError("slug должен быть латиницей в kebab-case")


def validate_section(section):
    if not SECTION_RE.fullmatch(section) or section.split("/")[0] not in SECTIONS:
        raise ValueError(f"неизвестная секция: {section}")


def resolve_under(root, relative):
    path = Path(relative)
    if path.is_absolute():
        raise ValueError(f"путь в flow.json должен быть относительным: {relative}")
    resolved = (root / path).resolve()
    root = root.resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError(f"путь в flow.json выходит за репозиторий: {relative}")
    return resolved


def article_path(root, flow):
    return resolve_under(root, flow["article"])


def brief_path(root, flow):
    return resolve_under(root, flow["brief"])


def input_path(root, flow):
    return resolve_under(root, flow["input"])


def reader_dir(root, flow):
    return resolve_under(root, flow["reader_dir"])


def draft_state(article):
    match = DRAFT_RE.search(article.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def cover_slug(article_rel):
    return Path(article_rel).relative_to("src/content/blog").with_suffix("").as_posix()


def find_cover(root, article_rel):
    rel = cover_slug(article_rel)
    covers = root / "public" / "covers"
    svg_path = covers / f"{rel}.svg"
    webp_path = covers / f"{rel}.webp"
    has_svg = svg_path.exists()
    has_webp = webp_path.exists()
    return rel, svg_path if has_svg else None, webp_path if has_webp else None


def cover_errors(root, article_rel):
    rel, svg_path, webp_path = find_cover(root, article_rel)
    if not svg_path and not webp_path:
        return [f"нет обложки статьи: public/covers/{rel}.svg"]
    if svg_path and webp_path:
        return [f"дубликат обложки (.svg и .webp одновременно): public/covers/{rel}"]
    if svg_path:
        errors, _ = validate_svg_text(svg_path.read_text(encoding="utf-8"))
        return [f"невалидная SVG-обложка public/covers/{rel}.svg: {err}" for err in errors]
    return []


def init_flow(root, slug, section, source=None):
    validate_slug(slug)
    validate_section(section)
    target = flow_path(root, slug)
    if target.exists():
        raise ValueError(f"flow для {slug} уже существует")
    if source:
        source = Path(source)
        if not source.exists():
            raise ValueError(f"сырьё не найдено: {source}")
    work = root / "drafts" / "articles" / slug
    work.mkdir(parents=True)
    intake = work / "input.md"
    if source:
        shutil.copyfile(source, intake)
    else:
        intake.write_text(
            "# Сырьё\n\nТема или вопрос:\n\nМысль, которую хочет донести автор:\n\n"
            "Истории, цифры, имена, ссылки:\n\nЧто сознательно выброшено:\n",
            encoding="utf-8",
        )
    article = root / "src" / "content" / "blog" / section / f"{slug}.md"
    brief = root / "src" / "content" / "blog" / section / "_sources" / slug / "brief.json"
    if article.exists():
        raise ValueError(f"статья уже существует: {article}")
    brief.parent.mkdir(parents=True, exist_ok=True)
    template = read_json(SKILL / "templates" / "brief.json")
    template["article"] = str(article.relative_to(root))
    write_json(brief, template)
    flow = {
        "version": 1,
        "slug": slug,
        "section": section,
        "state": "idea",
        "article": str(article.relative_to(root)),
        "brief": str(brief.relative_to(root)),
        "input": str(intake.relative_to(root)),
        "reader_dir": str((work / "reader").relative_to(root)),
        "created_at": now(),
        "updated_at": now(),
        "history": [{"at": now(), "state": "idea", "note": "создан поток"}],
    }
    save_flow(root, flow)
    return flow


def create_draft(root, flow, title):
    validate_slug(flow["slug"])
    if not title or not title.strip():
        raise ValueError("для черновика нужен --title")
    path = article_path(root, flow)
    if path.exists():
        raise ValueError(f"статья уже существует: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    safe_title = json.dumps(title.strip(), ensure_ascii=False)
    path.write_text(
        f"---\ntitle: {safe_title}\ndate: {now()}\ndraft: true\n---\n\n"
        "Текст появится после шага 5 скилла.\n",
        encoding="utf-8",
    )
    return path


def _skill_scripts():
    scripts = str(SKILL / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)


def gate_errors(root, flow, require_quality=True, require_snapshots=True):
    _skill_scripts()
    from publish_gate import gate

    return gate(
        article_path(root, flow),
        brief_path(root, flow),
        require_quality=require_quality,
        require_snapshots=require_snapshots,
    )


def rehash_flow(root, slug):
    flow = load_flow(root, slug)
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from brief_sync import rehash

    return rehash(article, brief)


DEFAULT_DISCOVER_SOURCES = "openalex,europepmc,pmc,pubmed,arxiv,crossref,semantic"
DEFAULT_ACADEMIC_EMAIL = "iam@blinovcorp.ru"


def _find_paper_search_bin():
    candidates = [
        os.environ.get("PAPER_SEARCH_BIN"),
        shutil.which("paper-search"),
        str(Path.home() / ".local" / "bin" / "paper-search"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
    raise ValueError(
        "не найден CLI paper-search (ожидается в PATH, PAPER_SEARCH_BIN или ~/.local/bin/paper-search)"
    )


def _parse_extra_meta(extra):
    if isinstance(extra, dict):
        return extra
    if isinstance(extra, str) and extra.strip().startswith("{"):
        try:
            parsed = ast.literal_eval(extra)
            if isinstance(parsed, dict):
                return parsed
        except (ValueError, SyntaxError):
            return {}
    return {}


def _extract_json_payload(raw_stdout):
    text = (raw_stdout or "").strip()
    if not text:
        raise ValueError("paper-search вернул пустой ответ")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        for opener, closer in (("{", "}"), ("[", "]")):
            start = text.find(opener)
            end = text.rfind(closer)
            if start != -1 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    continue
    raise ValueError("не удалось распарсить JSON-ответ paper-search")


def _normalize_doi(doi):
    if not doi:
        return ""
    value = str(doi).strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if value.startswith(prefix):
            value = value[len(prefix) :].strip()
    return value


def _citation_count(paper, extra):
    raw_main = paper.get("citations") or paper.get("cited_by_count") or 0
    raw_extra = extra.get("citation_count") or 0
    try:
        val_main = int(raw_main)
    except (TypeError, ValueError):
        val_main = 0
    try:
        val_extra = int(raw_extra)
    except (TypeError, ValueError):
        val_extra = 0
    return max(val_main, val_extra)


def _paper_year(paper):
    year = paper.get("year")
    if year:
        return str(year)
    pub = str(paper.get("published_date") or "").strip()
    return pub[:4] if len(pub) >= 4 and pub[:4].isdigit() else "—"


def _truncate_text(text, limit=450):
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _format_candidates_md(query, sources, sort, papers, source_errors=None):
    lines = [
        "# Кандидаты источников",
        "",
        f"- **query**: `{query}`",
        f"- **sources**: `{sources}`",
        f"- **sort**: `{sort}`",
        f"- **уникальных работ**: {len(papers)}",
    ]
    if source_errors:
        if isinstance(source_errors, dict):
            err_text = "; ".join(f"{k}: {v}" for k, v in source_errors.items())
        elif isinstance(source_errors, list):
            err_text = "; ".join(str(item) for item in source_errors)
        else:
            err_text = str(source_errors)
        lines.append(f"- **ошибки источников (частичные результаты сохранены)**: {err_text}")
    lines.extend(["", "## Отобранный список", ""])
    if not papers:
        lines.append("Подходящие работы не найдены. Попробуй другой запрос или расширь `--sources`.")
        lines.append("")
        return "\n".join(lines)

    for idx, entry in enumerate(papers, 1):
        extra = entry["_extra"]
        title = re.sub(r"\s+", " ", str(entry.get("title") or "Без названия")).strip()
        year = _paper_year(entry)
        source = entry.get("source") or "—"
        cites = entry["_citations"]
        doi = entry.get("doi") or ""
        url = entry.get("url") or ""
        pdf_url = entry.get("pdf_url") or ""
        authors = _truncate_text(entry.get("authors") or "", limit=120)
        oa = extra.get("is_open_access")
        pmcid = extra.get("pmcid") or ""
        flags = []
        if pdf_url:
            flags.append("PDF")
        if oa is True:
            flags.append("OA")
        if pmcid:
            flags.append(str(pmcid))
        flag_str = f" [{', '.join(flags)}]" if flags else ""
        lines.append(f"{idx}. **{title}** ({year}, `{source}`, цит.: {cites}){flag_str}")
        if authors:
            lines.append(f"   - Авторы: {authors}")
        if doi:
            lines.append(f"   - DOI: `{doi}`")
        if pdf_url:
            lines.append(f"   - PDF: {pdf_url}")
        if url and url != pdf_url:
            lines.append(f"   - URL: {url}")
        abstract = _truncate_text(entry.get("abstract") or "", limit=450)
        if abstract:
            lines.append(f"   - Аннотация: {abstract}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def discover_flow(
    root,
    slug,
    query,
    sources=DEFAULT_DISCOVER_SOURCES,
    max_results=5,
    sort="citations",
    timeout=15.0,
):
    flow = load_flow(root, slug)
    if flow["state"] not in ("idea", "research", "draft"):
        raise ValueError("discover запускается из состояния idea, research или draft")
    query = (query or "").strip()
    if not query:
        raise ValueError("для discover нужен непустой --query")

    bin_path = _find_paper_search_bin()
    env = os.environ.copy()
    env.setdefault("PAPER_SEARCH_MCP_UNPAYWALL_EMAIL", DEFAULT_ACADEMIC_EMAIL)
    env.setdefault("PAPER_SEARCH_MCP_OPENALEX_EMAIL", DEFAULT_ACADEMIC_EMAIL)

    cmd = [
        bin_path,
        "search",
        query,
        "-s",
        sources,
        "-n",
        str(max_results),
        "--sort",
        sort,
        "--source-timeout",
        str(timeout),
    ]
    proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()[:500]
        raise ValueError(f"paper-search завершился с кодом {proc.returncode}: {detail}")

    payload = _extract_json_payload(proc.stdout)
    if isinstance(payload, dict):
        raw_papers = payload.get("papers") or payload.get("results") or []
        source_errors = payload.get("errors") or {}
    elif isinstance(payload, list):
        raw_papers = payload
        source_errors = {}
    else:
        raise ValueError("неожиданный формат ответа paper-search")

    # Дедупликация по DOI или нормализованному заголовку; сохраняем версию с PDF/OA и более полными данными.
    deduped = {}
    ordered_keys = []
    for paper in raw_papers:
        if not isinstance(paper, dict):
            continue
        extra = _parse_extra_meta(paper.get("extra"))
        doi_key = _normalize_doi(paper.get("doi"))
        title_key = re.sub(r"\s+", " ", str(paper.get("title") or "").strip().lower())
        key = f"doi:{doi_key}" if doi_key else f"title:{title_key}"
        if not title_key and not doi_key:
            continue

        item = dict(paper)
        item["_extra"] = extra
        item["_citations"] = _citation_count(paper, extra)
        has_pdf = bool(item.get("pdf_url"))
        rank = (
            1 if has_pdf else 0,
            1 if extra.get("is_open_access") else 0,
            1 if item.get("abstract") else 0,
            item["_citations"],
        )
        if key not in deduped:
            deduped[key] = (rank, item)
            ordered_keys.append(key)
        elif rank > deduped[key][0]:
            deduped[key] = (rank, item)

    unique = [deduped[key][1] for key in ordered_keys]
    unique.sort(
        key=lambda item: (
            1 if item.get("pdf_url") else 0,
            1 if item["_extra"].get("is_open_access") else 0,
            item["_citations"],
        ),
        reverse=True,
    )

    clean_papers = [
        {k: v for k, v in item.items() if not k.startswith("_")}
        for item in unique
    ]
    work = flow_path(root, slug).parent
    out_json = work / "candidates.json"
    out_md = work / "candidates.md"
    write_json(
        out_json,
        {
            "query": query,
            "sources": sources,
            "sort": sort,
            "generated_at": now(),
            "errors": source_errors,
            "count": len(clean_papers),
            "papers": clean_papers,
        },
    )
    out_md.write_text(
        _format_candidates_md(query, sources, sort, unique, source_errors=source_errors),
        encoding="utf-8",
    )
    with_pdf = sum(1 for item in unique if item.get("pdf_url"))
    return {
        "count": len(unique),
        "with_pdf": with_pdf,
        "json": str(out_json),
        "md": str(out_md),
    }


def evidence_flow(root, slug):
    flow = load_flow(root, slug)
    work = flow_path(root, slug).parent
    pack = work / "evidence-pack.json"
    out_md = work / "evidence-pack.md"
    brief = brief_path(root, flow)
    if not pack.exists():
        raise ValueError(f"нет evidence-pack.json: {pack}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from evidence_pack import verify_pack

    errors, info = verify_pack(pack, brief, out_md_path=out_md)
    if errors:
        raise ValueError("; ".join(errors))
    return info


def compile_brief_flow(root, slug):
    flow = load_flow(root, slug)
    work = flow_path(root, slug).parent
    pack = work / "evidence-pack.json"
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    if not pack.exists():
        raise ValueError(f"нет evidence-pack.json: {pack}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from evidence_pack import compile_brief

    return compile_brief(article, pack, brief)


def review_pack_flow(root, slug, window=500):
    flow = load_flow(root, slug)
    work = flow_path(root, slug).parent
    pack = work / "evidence-pack.json"
    out_md = work / "review-pack.md"
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from evidence_pack import build_review_pack

    return build_review_pack(
        article, brief, out_md, pack_path=pack if pack.exists() else None, window=window
    )


def approve_review_flow(root, slug, reviewer="blog-reviewer"):
    flow = load_flow(root, slug)
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from brief_sync import approve_review

    return approve_review(article, brief, reviewer=reviewer)


def apply_quality_flow(root, slug, approve=False):
    flow = load_flow(root, slug)
    if flow["state"] not in ("reader", "ready"):
        raise ValueError("apply-quality запускается из состояния reader или ready")
    report = reader_dir(root, flow) / "report.json"
    if not report.exists():
        raise ValueError(f"нет отчёта reader v2: {report}")
    _skill_scripts()
    from brief_sync import apply_quality

    return apply_quality(
        article_path(root, flow),
        brief_path(root, flow),
        report,
        blog_root=root / "src" / "content" / "blog",
        approve=approve,
    )


def approve_flow(root, slug, approved_by="author"):
    flow = load_flow(root, slug)
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    if not brief.exists():
        raise ValueError(f"нет brief.json: {flow['brief']}")
    _skill_scripts()
    from brief_sync import approve_quality

    return approve_quality(article, brief, approved_by=approved_by)


def voice_check_flow(root, slug, run_humanizer=True, record=False):
    flow = load_flow(root, slug)
    article = article_path(root, flow)
    if not article.exists():
        raise ValueError(f"нет статьи: {flow['article']}")
    record_brief = brief_path(root, flow) if record else None
    _skill_scripts()
    from brief_sync import voice_check

    return voice_check(article, repo_root=root, run_humanizer=run_humanizer, record_brief=record_brief)


def check_state(root, flow, state=None, require_snapshots=True):
    state = state or flow["state"]
    errors = []
    if state not in STATES:
        return [f"неизвестное состояние: {state}"]
    if not input_path(root, flow).exists():
        errors.append(f"нет сырья: {flow['input']}")
    if not brief_path(root, flow).exists():
        errors.append(f"нет brief.json: {flow['brief']}")
        return errors
    if state in ("idea", "research", "archived"):
        return errors

    article = article_path(root, flow)
    if not article.exists():
        errors.append(f"нет статьи: {flow['article']}")
        return errors
    if state != "published" and draft_state(article) != "true":
        errors.append("статья до публикации должна оставаться draft: true")
    if state == "published" and draft_state(article) != "false":
        errors.append("опубликованная статья должна иметь draft: false")
    if state in ("draft",):
        return errors
    if state == "reader" and not (reader_dir(root, flow) / ".manifest.json").exists():
        errors.append(f"нет manifest reader v2: {reader_dir(root, flow) / '.manifest.json'}")

    errors.extend(gate_errors(
        root,
        flow,
        require_quality=state in ("ready", "published"),
        require_snapshots=require_snapshots,
    ))
    if state in ("ready", "published"):
        errors.extend(cover_errors(root, flow["article"]))
        report = reader_dir(root, flow) / "report.json"
        if not report.exists():
            errors.append(f"нет отчёта reader v2: {report}")
        else:
            data = read_json(report)
            if data.get("protocol") != "reader-v2":
                errors.append("отчёт reader round сделан не по протоколу reader-v2")
            if data.get("calibrated") is not False:
                errors.append("reader v2 ещё не откалиброван на людях")
    return errors


def advance(root, slug, target, title=None, note=None):
    flow = load_flow(root, slug)
    current = flow["state"]
    if target not in TRANSITIONS.get(current, ()):
        raise ValueError(f"нельзя перейти из {current} в {target}")
    if target == "published":
        raise ValueError("для публикации используй article_flow.py publish")
    if target == "draft" and not article_path(root, flow).exists():
        create_draft(root, flow, title)
    errors = check_state(root, flow, target)
    if errors:
        raise ValueError("; ".join(errors))
    flow["history"].append({"at": now(), "from": current, "state": target, "note": note or ""})
    flow["state"] = target
    save_flow(root, flow)
    return flow


def run_reader(root, slug, model=None, personas=None, mode="lean"):
    flow = load_flow(root, slug)
    if flow["state"] not in ("review", "reader"):
        raise ValueError("reader round запускается из состояния review или reader")
    errors = check_state(root, flow, "review")
    if errors:
        raise ValueError("; ".join(errors))
    rdir = reader_dir(root, flow)
    if personas is not None:
        has_prior = any(rdir.glob("answers-*-a.json")) or any(rdir.glob("answers-*-b.json"))
        if not has_prior:
            raise ValueError("для --personas нужен завершённый полный первый прогон (нет answers-*.json)")
    article = str(Path(flow["article"]).relative_to("src/content/blog").with_suffix(""))
    env = os.environ.copy()
    env["BLOG_REPO"] = str(root)
    if model:
        env["READER_MODEL"] = model
    cmd = [
        sys.executable,
        str(SKILL / "scripts" / "reader_round.py"),
        "critics-v2",
        str(rdir),
        article,
        "--mode",
        mode,
    ]
    if personas is not None:
        cmd.extend(["--personas", ",".join(personas)])
    subprocess.run(cmd, cwd=root, env=env, check=True)
    if not (rdir / ".manifest.json").exists():
        raise ValueError("reader_round.py не создал .manifest.json")
    if flow["state"] == "review":
        flow["history"].append({"at": now(), "from": "review", "state": "reader", "note": f"собраны пакеты reader v2 ({mode})"})
        flow["state"] = "reader"
        save_flow(root, flow)
    return flow


def run_compare(root, slug, rev=None, old_file=None, model=None, mode="lean"):
    flow = load_flow(root, slug)
    if flow["state"] not in ("reader", "ready"):
        raise ValueError("compare запускается из состояния reader или ready")
    if not rev and not old_file:
        raise ValueError("для compare нужен --rev или --old-file")
    article = str(Path(flow["article"]).relative_to("src/content/blog").with_suffix(""))
    cdir = flow_path(root, slug).parent / "compare"
    env = os.environ.copy()
    env["BLOG_REPO"] = str(root)
    if model:
        env["READER_MODEL"] = model
    cmd = [
        sys.executable,
        str(SKILL / "scripts" / "reader_round.py"),
        "compare",
        str(cdir),
    ]
    if old_file:
        cmd.extend([article, "--old-file", str(Path(old_file).resolve())])
    else:
        cmd.extend([rev, article])
    cmd.extend(["--mode", mode])
    subprocess.run(cmd, cwd=root, env=env, check=True)
    if not (cdir / ".compare-manifest.json").exists():
        raise ValueError("reader_round.py не создал .compare-manifest.json")
    return cdir


def publish(root, slug):
    flow = load_flow(root, slug)
    if flow["state"] != "ready":
        raise ValueError("публиковать можно только состояние ready")
    errors = check_state(root, flow, "ready")
    if errors:
        raise ValueError("; ".join(errors))
    article = article_path(root, flow)
    brief = brief_path(root, flow)
    original_article = article.read_bytes()
    original_brief = brief.read_bytes()
    subprocess.run(
        [sys.executable, str(SKILL / "scripts" / "publish_gate.py"), str(article), str(brief), "--finalize"],
        cwd=root,
        check=True,
    )
    try:
        for command in (("npm", "run", "check"), ("npm", "run", "build"), ("npm", "run", "check:links")):
            subprocess.run(command, cwd=root, check=True)
    except Exception:
        article.write_bytes(original_article)
        brief.write_bytes(original_brief)
        raise
    flow["history"].append({"at": now(), "from": "ready", "state": "published", "note": "финализация и сборка прошли"})
    flow["state"] = "published"
    flow["published_at"] = now()
    flow["published_revision"] = hashlib.sha256(article.read_bytes()).hexdigest()
    save_flow(root, flow)
    return flow


def publish_batch(root, slugs):
    if not slugs:
        raise ValueError("нужен хотя бы один slug для publish-batch")
    if len(set(slugs)) != len(slugs):
        raise ValueError("в publish-batch есть повторяющиеся slug")
    prepared = []
    for slug in slugs:
        flow = load_flow(root, slug)
        if flow["state"] != "ready":
            raise ValueError(f"{slug}: публиковать можно только состояние ready (сейчас {flow['state']})")
        errors = check_state(root, flow, "ready")
        if errors:
            raise ValueError(f"{slug}: " + "; ".join(errors))
        article = article_path(root, flow)
        brief = brief_path(root, flow)
        prepared.append((flow, article, brief, article.read_bytes(), brief.read_bytes()))

    def rollback():
        for _, article, brief, orig_article, orig_brief in prepared:
            article.write_bytes(orig_article)
            brief.write_bytes(orig_brief)

    try:
        for _, article, brief, _, _ in prepared:
            subprocess.run(
                [sys.executable, str(SKILL / "scripts" / "publish_gate.py"), str(article), str(brief), "--finalize"],
                cwd=root,
                check=True,
            )
        for command in (("npm", "run", "check"), ("npm", "run", "build"), ("npm", "run", "check:links")):
            subprocess.run(command, cwd=root, check=True)
    except Exception:
        rollback()
        raise

    published = []
    for flow, article, _, _, _ in prepared:
        flow["history"].append({"at": now(), "from": "ready", "state": "published", "note": "пакетная финализация и сборка прошли"})
        flow["state"] = "published"
        flow["published_at"] = now()
        flow["published_revision"] = hashlib.sha256(article.read_bytes()).hexdigest()
        save_flow(root, flow)
        published.append(flow)
    return published


def feedback(root, slug, views, depth_25, depth_50, depth_75, depth_100, notes=""):
    flow = load_flow(root, slug)
    if flow["state"] != "published":
        raise ValueError("обратная связь записывается только после публикации")
    values = (views, depth_25, depth_50, depth_75, depth_100)
    if any(value < 0 for value in values) or any(value > views for value in values[1:]):
        raise ValueError("глубина чтения должна быть от 0 до числа просмотров")
    if not (depth_25 >= depth_50 >= depth_75 >= depth_100):
        raise ValueError("глубина чтения должна убывать: 25% >= 50% >= 75% >= 100%")
    data = {
        "measured_at": now(),
        "views": views,
        "depth": {"25": depth_25, "50": depth_50, "75": depth_75, "100": depth_100},
        "notes": notes,
    }
    write_json(flow_path(root, slug).parent / "feedback.json", data)
    flow["history"].append({"at": now(), "state": "published", "note": "записана обратная связь"})
    save_flow(root, flow)
    return data


def validate_all(root, require_snapshots=True):
    errors = []
    seen_articles = {}
    for path in sorted((root / "drafts" / "articles").glob("*/flow.json")):
        slug = path.parent.name
        try:
            flow = load_flow(root, slug)
            if flow.get("version") != 1:
                errors.append(f"{slug}: неподдерживаемая версия flow")
            article = flow.get("article", "")
            if article in seen_articles:
                errors.append(f"{slug}: статья {article} уже занята потоком {seen_articles[article]}")
            seen_articles[article] = slug
            errors.extend(
                f"{slug}: {error}"
                for error in check_state(root, flow, require_snapshots=require_snapshots)
            )
        except Exception as exc:
            errors.append(f"{slug}: {exc}")
    return errors


def check_new(root, base):
    if not base or set(base) == {"0"}:
        return []
    result = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", "--diff-filter=A", f"{base}...HEAD", "--", "src/content/blog"],
        text=True,
        capture_output=True,
        check=True,
    )
    added = [line for line in result.stdout.splitlines() if line.endswith(".md")]
    flows = {}
    for path in (root / "drafts" / "articles").glob("*/flow.json"):
        flow = read_json(path)
        flows[flow["article"]] = flow
    errors = []
    for article in added:
        if Path(article).name.startswith("about-") or "/_sources/" in article:
            continue
        flow = flows.get(article)
        if not flow:
            errors.append(f"новая статья без flow: {article}")
        elif flow["state"] not in ("ready", "published"):
            errors.append(f"новая статья {article} ещё не прошла flow: {flow['state']}")
        else:
            errors.extend(cover_errors(root, article))
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="завести поток и brief.json")
    init.add_argument("slug")
    init.add_argument("--section", required=True)
    init.add_argument("--source", help="путь к сырью; без него создаётся input.md")

    status = sub.add_parser("status", help="показать поток")
    status.add_argument("slug", nargs="?")

    advance_parser = sub.add_parser("advance", help="перейти в следующее состояние")
    advance_parser.add_argument("slug")
    advance_parser.add_argument("state", choices=STATES)
    advance_parser.add_argument("--title", help="заголовок для создания черновика")
    advance_parser.add_argument("--note", help="комментарий в историю")

    check = sub.add_parser("check", help="проверить текущее состояние")
    check.add_argument("slug")

    reader = sub.add_parser("reader", help="собрать пакеты reader v2")
    reader.add_argument("slug")
    reader.add_argument("--model", help="модель для manifest")
    reader.add_argument("--mode", choices=("lean", "full"), default="lean", help="режим: lean (4 агента, по умолчанию) или full (12)")
    reader.add_argument("--personas", help="точечная перепроверка линз через запятую (например, phone,skeptic)")

    compare_parser = sub.add_parser("compare", help="собрать слепое pairwise-сравнение A/B и B/A")
    compare_parser.add_argument("slug")
    compare_parser.add_argument("--rev", help="git-ревизия старой версии")
    compare_parser.add_argument("--old-file", help="путь к файлу старой версии черновика")
    compare_parser.add_argument("--model", help="модель для manifest")
    compare_parser.add_argument("--mode", choices=("lean", "full"), default="lean", help="режим: lean (3 линзы) или full (6)")

    discover_parser = sub.add_parser("discover", help="найти OA-кандидатов через paper-search CLI (candidates.json/.md)")
    discover_parser.add_argument("slug")
    discover_parser.add_argument("--query", required=True, help="поисковый запрос (обычно на английском)")
    discover_parser.add_argument("--sources", default=DEFAULT_DISCOVER_SOURCES)
    discover_parser.add_argument("--max-results", type=int, default=5)
    discover_parser.add_argument("--sort", choices=("relevance", "citations", "date"), default="citations")
    discover_parser.add_argument("--timeout", type=float, default=15.0)

    evidence_parser = sub.add_parser("evidence", help="проверить evidence-pack.json и собрать evidence-pack.md")
    evidence_parser.add_argument("slug")

    compile_parser = sub.add_parser("compile-brief", help="скомпилировать [Q#] в чипы, собрать claims/beats и сделать rehash")
    compile_parser.add_argument("slug")

    review_pack_parser = sub.add_parser("review-pack", help="собрать компактный review-pack.md с окнами источников")
    review_pack_parser.add_argument("slug")
    review_pack_parser.add_argument("--window", type=int, default=500)

    approve_review_parser = sub.add_parser("approve-review", help="подтвердить ревью после проверки источников и claims")
    approve_review_parser.add_argument("slug")
    approve_review_parser.add_argument("--reviewer", default="blog-reviewer")

    rehash_parser = sub.add_parser("rehash", help="пересчитать revision и хеши brief.json")
    rehash_parser.add_argument("slug")

    apply_quality_parser = sub.add_parser("apply-quality", help="перенести баллы reader v2 во frontmatter и brief.json")
    apply_quality_parser.add_argument("slug")
    apply_quality_parser.add_argument("--approve", action="store_true", help="сразу поставить approved_by=author")

    approve_parser = sub.add_parser("approve", help="явно одобрить quality (diagnostic/exception) в brief.json")
    approve_parser.add_argument("slug")
    approve_parser.add_argument("--by", default="author")

    voice_parser = sub.add_parser("voice-check", help="проверить чипы, голос, мобильный формат и humanizer-ru")
    voice_parser.add_argument("slug")
    voice_parser.add_argument("--no-humanizer", action="store_true", help="пропустить скан humanizer-ru")
    voice_parser.add_argument("--record", action="store_true", help="записать pass/score humanizer в brief.json при отсутствии ошибок")

    publish_parser = sub.add_parser("publish", help="финализировать и собрать сайт; без git push")
    publish_parser.add_argument("slug")

    publish_batch_parser = sub.add_parser("publish-batch", help="финализировать пакет статей и собрать сайт один раз; без git push")
    publish_batch_parser.add_argument("slugs", nargs="+")

    feedback_parser = sub.add_parser("feedback", help="записать агрегированную обратную связь")
    feedback_parser.add_argument("slug")
    feedback_parser.add_argument("--views", type=int, required=True)
    feedback_parser.add_argument("--depth-25", type=int, required=True)
    feedback_parser.add_argument("--depth-50", type=int, required=True)
    feedback_parser.add_argument("--depth-75", type=int, required=True)
    feedback_parser.add_argument("--depth-100", type=int, required=True)
    feedback_parser.add_argument("--notes", default="")

    validate_parser = sub.add_parser("validate-all", help="проверить все flow.json")
    validate_parser.add_argument(
        "--no-snapshots",
        action="store_true",
        help="не требовать локальные снимки источников, которых нет в Git",
    )
    check_new_parser = sub.add_parser("check-new", help="проверить новые статьи относительно ревизии")
    check_new_parser.add_argument("base")

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            flow = init_flow(ROOT, args.slug, args.section, args.source)
            print(f"создан {flow['slug']}: {flow['state']}")
        elif args.command == "status":
            if args.slug:
                flow = load_flow(ROOT, args.slug)
                print(f"{flow['slug']}: {flow['state']}")
                print(f"статья: {flow['article']}")
                print(f"brief:  {flow['brief']}")
                _, svg_cover, webp_cover = find_cover(ROOT, flow["article"])
                found_cover = svg_cover or webp_cover
                if found_cover:
                    print(f"обложка: {found_cover.relative_to(ROOT).as_posix()}")
                else:
                    print("обложка: нет (нужна перед ready)")
            else:
                found = False
                for path in sorted((ROOT / "drafts" / "articles").glob("*/flow.json")):
                    flow = read_json(path)
                    found = True
                    print(f"{flow['slug']}\t{flow['state']}\t{flow['article']}")
                if not found:
                    print("потоков пока нет")
        elif args.command == "advance":
            flow = advance(ROOT, args.slug, args.state, args.title, args.note)
            print(f"{flow['slug']}: {flow['state']}")
        elif args.command == "check":
            flow = load_flow(ROOT, args.slug)
            errors = check_state(ROOT, flow)
            if errors:
                raise ValueError("; ".join(errors))
            print(f"{flow['slug']}: {flow['state']} — проверки пройдены")
        elif args.command == "reader":
            personas = (
                [p.strip() for p in args.personas.split(",") if p.strip()]
                if args.personas is not None
                else None
            )
            flow = run_reader(ROOT, args.slug, args.model, personas=personas, mode=args.mode)
            print(f"{flow['slug']}: {flow['state']} ({args.mode}); пакеты в {flow['reader_dir']}")
        elif args.command == "compare":
            cdir = run_compare(ROOT, args.slug, rev=args.rev, old_file=args.old_file, model=args.model, mode=args.mode)
            print(f"{args.slug}: compare ({args.mode}); пакеты в {cdir.relative_to(ROOT).as_posix()}")
        elif args.command == "discover":
            info = discover_flow(
                ROOT,
                args.slug,
                args.query,
                sources=args.sources,
                max_results=args.max_results,
                sort=args.sort,
                timeout=args.timeout,
            )
            print(
                f"{args.slug}: discover OK (count={info['count']}, with_pdf={info['with_pdf']}, "
                f"md={info['md']})"
            )
        elif args.command == "evidence":
            info = evidence_flow(ROOT, args.slug)
            print(f"{args.slug}: evidence OK (sources={info['sources']}, quotes={info['quotes']}, md={info['out_md']})")
        elif args.command == "compile-brief":
            info = compile_brief_flow(ROOT, args.slug)
            print(
                f"{args.slug}: compile-brief OK (chips={info['chips']}, sources={info['sources_kept']}, "
                f"dropped={info['sources_dropped']}, claims={info['claims']}, beats={info['beats']}, "
                f"rev={info['revision'][:12]})"
            )
        elif args.command == "review-pack":
            info = review_pack_flow(ROOT, args.slug, window=args.window)
            print(
                f"{args.slug}: review-pack OK (claims={info['claims']}, "
                f"unchipped_flagged={info['unchipped_flagged']}, missing_quotes={info['missing_quotes']}, "
                f"md={info['out_md']})"
            )
        elif args.command == "approve-review":
            res = approve_review_flow(ROOT, args.slug, reviewer=args.reviewer)
            print(
                f"{args.slug}: approve-review OK (reviewer={res['reviewer']}, "
                f"sources={res['sources']}, claims={res['claims']})"
            )
        elif args.command == "rehash":
            revision = rehash_flow(ROOT, args.slug)
            print(f"{args.slug}: rehash OK (revision={revision[:12]})")
        elif args.command == "apply-quality":
            res = apply_quality_flow(ROOT, args.slug, approve=args.approve)
            print(
                f"{args.slug}: apply-quality OK (read={res['read']}, share={res['share']}, "
                f"approved_by={res['approved_by']}, checked_at={res['checked_at']})"
            )
        elif args.command == "approve":
            res = approve_flow(ROOT, args.slug, approved_by=args.by)
            print(f"{args.slug}: approve OK (status={res['status']}, approved_by={res['approved_by']})")
        elif args.command == "voice-check":
            res = voice_check_flow(ROOT, args.slug, run_humanizer=not args.no_humanizer, record=args.record)
            _skill_scripts()
            from brief_sync import _print_voice_result

            _print_voice_result(res)
            if res["errors"]:
                raise ValueError("voice-check не пройден")
            print(f"{args.slug}: voice-check OK")
        elif args.command == "publish":
            flow = publish(ROOT, args.slug)
            print(f"{flow['slug']}: {flow['state']}; статья готова, git push делается отдельно")
        elif args.command == "publish-batch":
            flows = publish_batch(ROOT, args.slugs)
            print(f"опубликовано {len(flows)} статей: " + ", ".join(f["slug"] for f in flows) + "; git push делается отдельно")
        elif args.command == "feedback":
            data = feedback(
                ROOT, args.slug, args.views, args.depth_25, args.depth_50,
                args.depth_75, args.depth_100, args.notes,
            )
            print(f"обратная связь записана: {data['measured_at']}")
        elif args.command == "validate-all":
            errors = validate_all(ROOT, require_snapshots=not args.no_snapshots)
            if errors:
                raise ValueError("\n".join(errors))
            print("article flow: все потоки валидны")
        elif args.command == "check-new":
            errors = check_new(ROOT, args.base)
            if errors:
                raise ValueError("\n".join(errors))
            print("article flow: новые статьи не обходят конвейер")
    except (ValueError, subprocess.CalledProcessError, OSError, json.JSONDecodeError) as exc:
        print(f"ОШИБКА: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
