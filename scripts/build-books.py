#!/usr/bin/env python3
"""Build offline book editions of blinov.monster (PDF, Markdown, EPUB, FB2.zip) and manifest JSON."""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import markdown
import pymupdf
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "src" / "content" / "blog"
COVERS_DIR = ROOT / "public" / "covers"
PUBLIC_DIR = ROOT / "public"
SITE_URL = "https://blinov.monster"
BOOK_TITLE = "Блог Александра Блинова"
BOOK_AUTHOR = "Александр Блинов"
BOOK_TAGLINE = "Наука, ИИ, тело и код"
BOOK_SUBTITLE = BOOK_TAGLINE
BOOK_AUTHOR_BIO = (
    "Александр Блинов — технический директор EORA. Руководит разработкой платформ для "
    "ИИ-агентов и поиска по внутренним документам компаний, а в НГТУ делает серверную "
    "часть университетской системы и приложения YourNETI.",
    "В блоге разбирает, как устроены технологии, тело, психика и наука вокруг: опирается "
    "на исследования и старается объяснять ход мысли так, чтобы читать можно было без "
    "специальной подготовки.",
)

# Matches src/config.ts fallback section names
SECTION_TITLES: dict[str, str] = {
    "ai": "ИИ",
    "dev": "Разработка",
    "ideas": "Идеи",
    "knowledge": "База знаний",
    "life": "Личное",
    "mgmt": "Менеджмент",
    "projects": "Проекты",
    "science": "Научпоп",
    "body": "Тело",
    "human-body": "Тело человека",
    "body-and-environment": "Тело и среда",
    "environment": "Тело в разных условиях",
    "animals": "Животные",
    "tech": "Техника",
    "physics": "Физика вокруг",
    "mind": "Психика",
    "mental-health": "Психическое здоровье",
    "culture": "Культура и история",
    "thailand": "Таиланд и Пхукет",
    "myths": "Мифы",
    "antidepressants": "Антидепрессанты",
    "self-diagnosis": "Диагнозы, которые ставят себе сами",
    "agent": "Как устроен мой агент",
}

PART_ORDER = ["science", "ai", "dev", "projects", "life", "ideas", "knowledge", "mgmt"]

SCIENCE_CHAPTER_ORDER = [
    ("folder", "science/physics"),
    ("folder", "science/human-body"),
    ("series", "science/human-body/joint-hypermobility"),
    ("folder", "science/environment"),
    ("series", "science/body-and-environment"),
    ("folder", "science/animals"),
    ("folder", "science/tech"),
    ("folder", "science/mind"),
    ("folder", "science/mental-health"),
    ("series", "science/mental-health/antidepressants"),
    ("series", "science/mental-health/self-diagnosis"),
    ("folder", "science/culture"),
    ("series", "science/culture/thailand"),
]

RU_MONTHS_GEN = (
    "",
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)

FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)
REF_RUN_RE = re.compile(r'<span\s+class="ref-run">(.*?)</span>', re.S)
REF_A_RE = re.compile(
    r'<a\s+[^>]*class="ref"[^>]*href="([^"]+)"[^>]*data-tip="([^"]*)"[^>]*>\[(\d+)\]</a>'
    r'|<a\s+[^>]*href="([^"]+)"[^>]*class="ref"[^>]*data-tip="([^"]*)"[^>]*>\[(\d+)\]</a>',
    re.S,
)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
IMG_MD_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
LINK_MD_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")

PDF_TRIM_W_MM = 170
PDF_TRIM_H_MM = 240
PDF_MARGIN_TOP_MM = 18
PDF_MARGIN_BOTTOM_MM = 20
PDF_MARGIN_SIDE_MM = 15

COVER_JPG_W = 720
COVER_JPG_H = 405
COVER_JPG_QUALITY = 82

# Palette from DESIGN.md & docs/visual-identity.md
CHIP_STYLES: dict[str, tuple[str, str]] = {
    "science": ("#e3f2f6", "#1b6b7f"),
    "myths": ("#f9e6df", "#9a3b1f"),
    "ai": ("#e6f2e4", "#2b6a2e"),
    "dev": ("#fbf0dc", "#8a5610"),
    "projects": ("#eee9fa", "#553c9a"),
    "neutral": ("#f1eee7", "#4d4942"),
}

INTERACTIVE_NOTES: dict[str, str] = {
    "map": "Интерактивная карта препаратов доступна на сайте",
    "picker": "Интерактивный подборщик препаратов с ограничениями доступен на сайте",
    "tools": "Интерактивный чек-лист вопросов к врачу и трекер наблюдения доступны на сайте",
    "questionnaire": "Интерактивная анкета самопроверки доступна на сайте",
    "courseQuiz": "Интерактивный тест по урокам с проверкой ответов доступен на сайте",
}

DIAGRAM_ARTICLE_IDS: set[str] = {
    "science/physics/why-darkness-falls-so-fast-in-the-tropics",
    "science/human-body/why-your-back-locks-bending-for-a-sock",
    "science/tech/why-optical-heart-rate-sensors-fail-during-workouts",
    "science/physics/why-airplanes-fly-at-ten-kilometers-where-people-cant-breathe",
}


def series_book_slug(folder: str) -> str:
    """Matches src/utils/series.ts seriesBookSlug()."""
    return folder.rsplit("/", 1)[-1]

BOOK_COVER_BG = "#f7f4ec"
BOOK_COVER_INK = "#2b3542"
BOOK_COVER_MUTED = "#6b6860"
BOOK_COVER_ACCENT = "#c96a4a"
BOOK_COVER_BORDER = "#d6cebc"


@dataclass
class SourceRef:
    num: int
    url: str
    tip: str


@dataclass
class Article:
    id: str
    slug: str
    title: str
    date: datetime
    date_str: str
    minutes: int
    section_key: str
    section_title: str
    top_section: str
    series_folder: str | None
    series_title: str | None
    series_part: int | None
    series_total: int | None
    part_group: str | None
    group: str | None
    myth: bool
    cover_path: str | None
    cover_web: str | None
    body_md: str
    sources: list[SourceRef]
    interactive_note: str | None
    anchor_id: str
    md_hash: str
    is_course_part: bool = False


@dataclass
class Chapter:
    key: str
    kind: str  # "folder" or "series" or "course"
    title: str
    intro_md: str
    cover_path: str | None
    cover_web: str | None
    part_key: str
    articles: list[Article] = field(default_factory=list)
    anchor_id: str = ""
    use_part_groups: bool = False


@dataclass
class BookPart:
    key: str
    title: str
    intro_md: str
    chapters: list[Chapter] = field(default_factory=list)
    anchor_id: str = ""


def plural_ru(n: int, one: str, few: str, many: str) -> str:
    n100 = abs(n) % 100
    n10 = n100 % 10
    if 11 <= n100 <= 19:
        return many
    if n10 == 1:
        return one
    if 2 <= n10 <= 4:
        return few
    return many


_RU_PREP_RE = re.compile(
    r"(?<=[\s«„\"(\[>])(а|в|во|до|за|и|из|к|ко|на|не|ни|но|о|об|от|по|с|со|у|я)[ \t]+(?=[\w«„\"(\[])",
    re.I,
)
_RU_PREP_START_RE = re.compile(
    r"^(а|в|во|до|за|и|из|к|ко|на|не|ни|но|о|об|от|по|с|со|у|я)[ \t]+(?=[\w«„\"(\[])",
    re.I,
)
_RU_PARTICLE_RE = re.compile(
    r"(?<=\w)[ \t]+(ли|бы|же|ль)(?=[\s.,!?;:»”)\]<]|$)",
    re.I,
)
_RU_DASH_RE = re.compile(r"[ \t]+([\u2014\u2013]) ")
_RU_NUM_UNIT_RE = re.compile(
    r"(?<=\d)[ \t]+(%|°C|°F|°|мм|см|км|м|кг|мг|мкг|г|т|мл|л|сек|мин|мс|мкс|с|ч|"
    r"гг\.|г\.|вв\.|в\.|лет|года|году|год|раз|раза|тыс\.|млн|млрд|"
    r"КБ|МБ|ГБ|ТБ|кГц|МГц|ГГц|Гц|кВт|Вт|Па|бар|атм|ккал|кал|нм|мкм|"
    r"px|pt|mm|ms|Hz|KB|MB|GB|TB|UTC|GMT)(?=[\s.,!?;:»”)\]<]|$)"
)
_RU_SIGN_RE = re.compile(r"([№§])[ \t]*(?=\d)")
_RU_INIT2_RE = re.compile(r"\b([А-ЯЁ]\.)[ \t]*([А-ЯЁ]\.)[ \t]+([А-ЯЁ][а-яё]+)")
_RU_INIT1_RE = re.compile(r"\b([А-ЯЁ]\.)[ \t]+([А-ЯЁ][а-яё]+)")
_TYPO_SKIP_RE = re.compile(r"(<pre[\s\S]*?</pre>|<code[\s\S]*?</code>|<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>)")


_NBSP = "\u00a0"


def _apply_ru_typo_plain(s: str) -> str:
    s = _RU_INIT2_RE.sub(f"\\1{_NBSP}\\2{_NBSP}\\3", s)
    s = _RU_INIT1_RE.sub(f"\\1{_NBSP}\\2", s)
    s = _RU_SIGN_RE.sub(f"\\1{_NBSP}", s)
    s = _RU_NUM_UNIT_RE.sub(f"{_NBSP}\\1", s)
    s = _RU_PARTICLE_RE.sub(f"{_NBSP}\\1", s)
    # Run twice so chained prepositions like "и в доме" both stay bound
    for _ in range(2):
        s = _RU_PREP_START_RE.sub(f"\\1{_NBSP}", s)
        s = _RU_PREP_RE.sub(f"\\1{_NBSP}", s)
    s = _RU_DASH_RE.sub(f"{_NBSP}\\1 ", s)
    return s


def apply_ru_typography(text: str, is_html: bool = True) -> str:
    """Bind Russian short prepositions, particles, dashes, units, and initials with NBSP."""
    if not text:
        return text
    if not is_html:
        return _apply_ru_typo_plain(text)
    parts = _TYPO_SKIP_RE.split(text)
    for i in range(0, len(parts), 2):
        parts[i] = _apply_ru_typo_plain(parts[i])
    return "".join(parts)


def format_ru_date(dt: datetime) -> str:
    return f"{dt.day} {RU_MONTHS_GEN[dt.month]} {dt.year}"


def reading_minutes(body: str) -> int:
    text = re.sub(r"```.*?```", " ", body, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    words = re.findall(r"[0-9A-Za-zА-Яа-яЁё]+", text)
    return max(1, round(len(words) / 180))


def safe_anchor(prefix: str, key: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")
    return f"{prefix}-{clean}"


def parse_date(val: Any) -> datetime:
    if isinstance(val, datetime):
        return val.astimezone(timezone.utc) if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if hasattr(val, "year") and hasattr(val, "month") and hasattr(val, "day"):
        return datetime(val.year, val.month, val.day, tzinfo=timezone.utc)
    s = str(val).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)


def extract_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    m = FRONT_RE.match(raw)
    if not m:
        return {}, raw
    data = yaml.safe_load(m.group(1)) or {}
    return (data if isinstance(data, dict) else {}), raw[m.end():]


def find_cover(rel_id: str) -> tuple[str | None, str | None]:
    clean = rel_id.strip("/")
    for ext in ("svg", "webp"):
        cand = COVERS_DIR / f"{clean}.{ext}"
        if cand.exists():
            return str(cand), f"/covers/{clean}.{ext}"
    return None, None


def strip_ref_chips(body: str) -> tuple[str, list[SourceRef]]:
    sources_map: dict[int, SourceRef] = {}

    def replace_run(match: re.Match[str]) -> str:
        inner = match.group(1)
        tokens: list[str] = []
        for am in REF_A_RE.finditer(inner):
            href = html.unescape(am.group(1) or am.group(4) or "")
            tip = html.unescape(am.group(2) or am.group(5) or "").strip()
            num = int(am.group(3) or am.group(6))
            if num not in sources_map:
                sources_map[num] = SourceRef(num=num, url=href, tip=tip or href)
            tokens.append(f"[{num}]")
        return "".join(tokens) if tokens else ""

    cleaned = REF_RUN_RE.sub(replace_run, body)
    # Remove any stray standalone ref anchors not wrapped in ref-run
    cleaned = re.sub(
        r'<a\s+[^>]*class="ref"[^>]*>\[(\d+)\]</a>',
        lambda m: f"[{m.group(1)}]",
        cleaned,
    )
    return cleaned.strip(), [sources_map[k] for k in sorted(sources_map)]


def clean_book_prose(body_md: str, sources: list[SourceRef]) -> str:
    """Strip inline [N] citation markers and dangling level-sources link lines for clean offline reading."""
    valid = {s.num for s in sources}
    fence: str | None = None
    out: list[str] = []
    for line in body_md.split("\n"):
        fm = FENCE_RE.match(line)
        if fm:
            marker, rest = fm.group(1), fm.group(2).strip()
            if not fence:
                fence = marker
            elif marker.startswith(fence[0]) and len(marker) >= len(fence) and not rest:
                fence = None
            out.append(line)
            continue
        if fence:
            out.append(line)
            continue
        if re.match(r"^\s*\[Источники уровня\]\([^)]+\)\.?\s*$", line):
            continue
        if not valid:
            out.append(line)
            continue

        # Protect inline code spans from citation stripping
        codes: list[str] = []
        def save_code(m: re.Match[str]) -> str:
            idx = len(codes)
            codes.append(m.group(0))
            return f"\x00C{idx}\x00"
        s = re.sub(r"`[^`]+`", save_code, line)
        s = re.sub(
            r"\s*\[(\d+)\](?!\()",
            lambda m: "" if int(m.group(1)) in valid else m.group(0),
            s,
        )
        s = re.sub(r"[ \t]+([.,;:!?…])", r"\1", s)
        s = re.sub(r"([(\[«])[ \t]+", r"\1", s)
        s = re.sub(r"  +", " ", s)
        s = re.sub(r"\x00C(\d+)\x00", lambda m: codes[int(m.group(1))], s)
        out.append(s)
    return "\n".join(out).strip()


def topic_tone(top_section: str, myth: bool) -> str:
    if myth:
        return "myths"
    if top_section in ("science", "ai", "dev", "projects"):
        return top_section
    return "neutral"


def section_label(slug: str) -> str:
    return SECTION_TITLES.get(slug, slug)


def clean_about_title(raw_title: str, fallback: str) -> str:
    t = re.sub(r":\s*Об этой секции\s*$", "", raw_title).strip()
    return t or fallback


def format_bytes_ru(num: int) -> str:
    if num >= 1024 * 1024:
        val = num / (1024 * 1024)
        return f"{val:.1f}".replace(".", ",") + " МБ"
    val = max(1, round(num / 1024))
    return f"{val} КБ"


def format_total_time_ru(total_minutes: int) -> str:
    h, m = divmod(total_minutes, 60)
    if h == 0:
        return f"{m} мин"
    if m == 0:
        return f"{h} ч"
    return f"{h} ч {m} мин"


def strip_md_inline(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", s)
    return s.strip()


def load_corpus() -> tuple[list[BookPart], dict[str, Article], list[Article], list[str]]:
    abouts: dict[str, dict[str, Any]] = {}
    raw_entries: list[tuple[str, dict[str, Any], str, str]] = []

    for md_path in sorted(CONTENT_DIR.rglob("*.md")):
        rel_posix = md_path.relative_to(CONTENT_DIR).as_posix()
        if "/_sources/" in f"/{rel_posix}":
            continue
        raw = md_path.read_text(encoding="utf-8")
        fm, body = extract_frontmatter(raw)
        if fm.get("draft") is True:
            continue
        entry_id = md_path.relative_to(CONTENT_DIR).with_suffix("").as_posix()
        name = entry_id.split("/")[-1]
        if name.startswith("about-"):
            folder = entry_id.rsplit("/", 1)[0] if "/" in entry_id else ""
            cleaned_body, _ = strip_ref_chips(body)
            abouts[folder] = {
                "title": clean_about_title(str(fm.get("title", folder)), folder.split("/")[-1]),
                "body": cleaned_body,
                "seriesKind": fm.get("seriesKind", "series"),
            }
            continue
        md_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        raw_entries.append((entry_id, fm, body, md_hash))

    # Detect series folders (folders with at least one article carrying `part`)
    series_folders: set[str] = set()
    for entry_id, fm, _, _ in raw_entries:
        if fm.get("part") is not None and "/" in entry_id:
            series_folders.add(entry_id.rsplit("/", 1)[0])

    # Count parts per series
    series_counts: dict[str, int] = {}
    for entry_id, fm, _, _ in raw_entries:
        if fm.get("part") is not None and "/" in entry_id:
            folder = entry_id.rsplit("/", 1)[0]
            series_counts[folder] = series_counts.get(folder, 0) + 1

    # Folder titles: prefer about-<name>.md
    def get_folder_title(folder: str) -> str:
        if folder in abouts and abouts[folder]["title"]:
            return abouts[folder]["title"]
        return section_label(folder.split("/")[-1])

    all_articles: list[Article] = []
    by_id: dict[str, Article] = {}
    for entry_id, fm, body, md_hash in raw_entries:
        parts = entry_id.split("/")
        top = parts[0]
        folder = entry_id.rsplit("/", 1)[0] if "/" in entry_id else top
        is_series_part = fm.get("part") is not None and folder in series_folders
        s_folder = folder if is_series_part else None
        s_title = get_folder_title(s_folder) if s_folder else None
        s_kind = abouts.get(s_folder, {}).get("seriesKind", "series") if s_folder else None
        clean_body, sources = strip_ref_chips(body)
        dt = parse_date(fm.get("date", "2026-01-01"))
        notes: list[str] = []
        for key, label in INTERACTIVE_NOTES.items():
            if fm.get(key):
                notes.append(label)
        if entry_id in DIAGRAM_ARTICLE_IDS:
            notes.append("Интерактивная схема к этой статье доступна на сайте")
        interactive_note = " - ".join(notes) if notes else None
        cov_path, cov_web = find_cover(entry_id)

        sec_key = s_folder if s_folder else folder
        sec_title = s_title if s_title else get_folder_title(folder)
        art = Article(
            id=entry_id,
            slug=parts[-1],
            title=str(fm.get("title", parts[-1])).strip(),
            date=dt,
            date_str=format_ru_date(dt),
            minutes=reading_minutes(clean_body),
            section_key=sec_key,
            section_title=sec_title,
            top_section=top,
            series_folder=s_folder,
            series_title=s_title,
            series_part=int(fm["part"]) if is_series_part else None,
            series_total=series_counts.get(s_folder) if s_folder else None,
            part_group=str(fm["partGroup"]).strip() if fm.get("partGroup") else None,
            group=str(fm["group"]).strip() if fm.get("group") else None,
            myth=bool(fm.get("myth")),
            cover_path=cov_path,
            cover_web=cov_web,
            body_md=clean_body,
            sources=sources,
            interactive_note=interactive_note,
            anchor_id=safe_anchor("art", entry_id),
            md_hash=md_hash,
            is_course_part=(s_kind == "course"),
        )
        all_articles.append(art)
        by_id[entry_id] = art

    def sort_ordinary(arts: list[Article]) -> list[Article]:
        # Match Astro folder page: group with newest article first, ungrouped last; date desc within group
        grouped: dict[str, list[Article]] = {}
        ungrouped: list[Article] = []
        for a in arts:
            if a.group:
                grouped.setdefault(a.group, []).append(a)
            else:
                ungrouped.append(a)
        for lst in grouped.values():
            lst.sort(key=lambda x: x.date, reverse=True)
        ungrouped.sort(key=lambda x: x.date, reverse=True)
        ordered: list[Article] = []
        for _, lst in sorted(grouped.items(), key=lambda kv: max(x.date for x in kv[1]), reverse=True):
            ordered.extend(lst)
        ordered.extend(ungrouped)
        return ordered

    def make_chapter(kind: str, folder: str, part_key: str) -> Chapter | None:
        if kind in ("series", "course"):
            # Include both numbered `part` files and unnumbered companion pages in the same series folder
            # (e.g. antidepressants/map, picker, tools, combinations, when-to-see-doctor) so no duplicate chapter appears.
            in_dir = [
                a for a in all_articles
                if (a.id.rsplit("/", 1)[0] if "/" in a.id else a.top_section) == folder
            ]
            if not in_dir:
                return None
            numbered = sorted([a for a in in_dir if a.series_part is not None], key=lambda x: x.series_part or 0)
            companions = sorted([a for a in in_dir if a.series_part is None], key=lambda x: (x.date, x.title))
            arts = numbered + companions
            s_kind = abouts.get(folder, {}).get("seriesKind", "series")
            c_path, c_web = find_cover(folder)
            return Chapter(
                key=folder,
                kind="course" if s_kind == "course" else "series",
                title=get_folder_title(folder),
                intro_md=abouts.get(folder, {}).get("body", ""),
                cover_path=c_path,
                cover_web=c_web,
                part_key=part_key,
                articles=arts,
                anchor_id=safe_anchor("ch", folder),
                use_part_groups=any(a.part_group for a in numbered),
            )
        arts = [
            a for a in all_articles
            if (a.id.rsplit("/", 1)[0] if "/" in a.id else a.top_section) == folder
            and folder not in series_folders
        ]
        if not arts:
            return None
        return Chapter(
            key=folder,
            kind="folder",
            title=get_folder_title(folder),
            intro_md=abouts.get(folder, {}).get("body", ""),
            cover_path=None,
            cover_web=None,
            part_key=part_key,
            articles=sort_ordinary(arts),
            anchor_id=safe_anchor("ch", folder),
        )

    present_tops = sorted({a.top_section for a in all_articles})
    ordered_tops = [t for t in PART_ORDER if t in present_tops] + [t for t in present_tops if t not in PART_ORDER]

    parts_out: list[BookPart] = []
    placed_ids: set[str] = set()

    for top in ordered_tops:
        part = BookPart(
            key=top,
            title=get_folder_title(top),
            intro_md=abouts.get(top, {}).get("body", ""),
            anchor_id=safe_anchor("part", top),
        )
        if top == "science":
            used_ch_keys: set[str] = set()
            for kind, folder in SCIENCE_CHAPTER_ORDER:
                ch = make_chapter(kind, folder, top)
                if ch:
                    part.chapters.append(ch)
                    used_ch_keys.add((kind, folder))
                    placed_ids.update(a.id for a in ch.articles)
            # Pick up any remaining science folders/series dynamically
            extra_folders = sorted({
                (a.id.rsplit("/", 1)[0] if "/" in a.id else top)
                for a in all_articles
                if a.top_section == "science" and a.id not in placed_ids and a.series_folder is None
            })
            for ef in extra_folders:
                if ("folder", ef) not in used_ch_keys:
                    ch = make_chapter("folder", ef, top)
                    if ch:
                        part.chapters.append(ch)
                        placed_ids.update(a.id for a in ch.articles)
            extra_series = sorted({
                a.series_folder for a in all_articles
                if a.top_section == "science" and a.id not in placed_ids and a.series_folder
            })
            for es in extra_series:
                ch = make_chapter("series", es, top)
                if ch:
                    part.chapters.append(ch)
                    placed_ids.update(a.id for a in ch.articles)
        else:
            # Direct articles first, then series/courses under this top section
            ch_direct = make_chapter("folder", top, top)
            if ch_direct:
                part.chapters.append(ch_direct)
                placed_ids.update(a.id for a in ch_direct.articles)
            top_series = sorted(
                {a.series_folder for a in all_articles if a.top_section == top and a.series_folder},
                key=lambda f: (0 if abouts.get(f, {}).get("seriesKind") != "course" else 1, get_folder_title(f)),
            )
            for sf in top_series:
                ch = make_chapter("series", sf, top)
                if ch:
                    part.chapters.append(ch)
                    placed_ids.update(a.id for a in ch.articles)
            # Any nested non-series subfolders
            nested_folders = sorted({
                a.id.rsplit("/", 1)[0]
                for a in all_articles
                if a.top_section == top and a.id not in placed_ids and a.series_folder is None
            })
            for nf in nested_folders:
                ch = make_chapter("folder", nf, top)
                if ch:
                    part.chapters.append(ch)
                    placed_ids.update(a.id for a in ch.articles)

        if part.chapters:
            parts_out.append(part)

    # Sanity check: every published article must be placed exactly once
    assert len(placed_ids) == len(all_articles), f"Placed {len(placed_ids)} != {len(all_articles)}"
    myths = sorted([a for a in all_articles if a.myth], key=lambda x: x.date, reverse=True)
    return parts_out, by_id, myths, sorted(series_folders)


def _rasterize_cover_worker(args: tuple[str, str, str]) -> tuple[str, str]:
    src_str, dst_str, sha = args
    dst = Path(dst_str)
    if dst.exists() and dst.stat().st_size > 0:
        return src_str, dst_str
    dst.parent.mkdir(parents=True, exist_ok=True)
    src = Path(src_str)
    tmp = dst.with_suffix(".tmp.jpg")
    if src.suffix.lower() == ".svg":
        doc = pymupdf.open(str(src))
        page = doc[0]
        scale_x = COVER_JPG_W / max(1.0, page.rect.width)
        scale_y = COVER_JPG_H / max(1.0, page.rect.height)
        scale = min(scale_x, scale_y)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        if img.size != (COVER_JPG_W, COVER_JPG_H):
            canvas = Image.new("RGB", (COVER_JPG_W, COVER_JPG_H), (247, 244, 236))
            canvas.paste(img, ((COVER_JPG_W - img.width) // 2, (COVER_JPG_H - img.height) // 2))
            img = canvas
        doc.close()
    else:
        img = Image.open(src).convert("RGB")
        # Cover-fit 16:9
        tw, th = COVER_JPG_W, COVER_JPG_H
        sw, sh = img.size
        src_r = sw / sh
        tgt_r = tw / th
        if src_r > tgt_r:
            nw = int(sh * tgt_r)
            left = (sw - nw) // 2
            img = img.crop((left, 0, left + nw, sh))
        elif src_r < tgt_r:
            nh = int(sw / tgt_r)
            top = (sh - nh) // 2
            img = img.crop((0, top, sw, top + nh))
        img = img.resize((tw, th), Image.Resampling.LANCZOS)
    img.save(str(tmp), format="JPEG", quality=COVER_JPG_QUALITY, optimize=True)
    tmp.replace(dst)
    return src_str, dst_str


def build_cover_jpegs(cover_paths: set[str], cache_dir: Path, workers: int) -> dict[str, str]:
    jpg_dir = cache_dir / "covers_jpg"
    jpg_dir.mkdir(parents=True, exist_ok=True)
    tasks: list[tuple[str, str, str]] = []
    out_map: dict[str, str] = {}
    for src_str in sorted(cover_paths):
        sha = hashlib.sha256(Path(src_str).read_bytes()).hexdigest()[:16]
        dst = jpg_dir / f"{sha}.jpg"
        out_map[src_str] = str(dst)
        if not dst.exists() or dst.stat().st_size == 0:
            tasks.append((src_str, str(dst), sha))
    if tasks:
        print(f"Rasterizing {len(tasks)} covers to {COVER_JPG_W}x{COVER_JPG_H} JPEG...")
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(tasks)))) as pool:
            for _ in pool.map(_rasterize_cover_worker, tasks):
                pass
    return out_map


def font_css_block() -> str:
    """Use distinct @font-face family names (no unicode-range) so WeasyPrint never drops digits, punctuation, or Latin."""
    lit_dir = ROOT / "node_modules/@fontsource-variable/literata/files"
    onest_dir = ROOT / "node_modules/@fontsource-variable/onest/files"
    mono_reg = ROOT / "node_modules/@expo-google-fonts/jetbrains-mono/400Regular/JetBrainsMono_400Regular.ttf"
    mono_bold = ROOT / "node_modules/@expo-google-fonts/jetbrains-mono/700Bold/JetBrainsMono_700Bold.ttf"

    rules: list[str] = []

    def add_woff(family: str, path: Path, weight: str, style: str = "normal") -> None:
        if path.exists():
            rules.append(
                f"@font-face {{ font-family: '{family}'; font-style: {style}; font-weight: {weight}; "
                f"src: url('{path.resolve().as_uri()}') format('woff2'); }}"
            )

    def add_ttf(family: str, path: Path, weight: str) -> None:
        if path.exists():
            rules.append(
                f"@font-face {{ font-family: '{family}'; font-style: normal; font-weight: {weight}; "
                f"src: url('{path.resolve().as_uri()}') format('truetype'); }}"
            )

    for style, suf in (("normal", "normal"), ("italic", "italic")):
        add_woff("LitCyr", lit_dir / f"literata-cyrillic-wght-{suf}.woff2", "200 900", style)
        add_woff("LitLat", lit_dir / f"literata-latin-wght-{suf}.woff2", "200 900", style)
        add_woff("LitCyrExt", lit_dir / f"literata-cyrillic-ext-wght-{suf}.woff2", "200 900", style)
        add_woff("LitLatExt", lit_dir / f"literata-latin-ext-wght-{suf}.woff2", "200 900", style)
        add_woff("LitGrk", lit_dir / f"literata-greek-wght-{suf}.woff2", "200 900", style)

    add_woff("OnestCyr", onest_dir / "onest-cyrillic-wght-normal.woff2", "100 900")
    add_woff("OnestLat", onest_dir / "onest-latin-wght-normal.woff2", "100 900")
    add_woff("OnestCyrExt", onest_dir / "onest-cyrillic-ext-wght-normal.woff2", "100 900")
    add_woff("OnestLatExt", onest_dir / "onest-latin-ext-wght-normal.woff2", "100 900")
    add_woff("OnestSym", onest_dir / "onest-symbols-wght-normal.woff2", "100 900")
    add_woff("OnestMath", onest_dir / "onest-math-wght-normal.woff2", "100 900")

    add_ttf("JBM", mono_reg, "400")
    add_ttf("JBM", mono_bold, "700")
    return "\n".join(rules)


FONT_SERIF = "'LitCyr', 'LitLat', 'LitCyrExt', 'LitLatExt', 'LitGrk', Georgia, serif"
FONT_SANS = "'OnestCyr', 'OnestLat', 'OnestCyrExt', 'OnestLatExt', 'OnestSym', 'OnestMath', sans-serif"
FONT_MONO = "'JBM', monospace"


def book_cover_illustration_svg() -> str:
    """Flat mid-century editorial illustration strictly using docs/visual-identity.md palette (no text, no gradients)."""
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="640" height="360">
  <rect x="0" y="0" width="640" height="360" fill="#F7F4EC"/>
  <circle cx="320" cy="176" r="136" fill="#F0ECE0"/>
  <circle cx="222" cy="136" r="54" fill="#B7D4D8" opacity="0.55"/>
  <circle cx="426" cy="146" r="46" fill="#EED29A" opacity="0.6"/>
  <circle cx="364" cy="112" r="34" fill="#A7C4A8" opacity="0.55"/>
  <ellipse cx="320" cy="296" rx="196" ry="18" fill="#EAE3D2"/>
  <ellipse cx="320" cy="296" rx="142" ry="10" fill="#D6CEBC"/>
  <path d="M138 192 Q210 64 320 62 Q430 64 502 192" fill="none" stroke="#2B3542" stroke-width="1.3" stroke-dasharray="4 6" stroke-linecap="round"/>
  <path d="M174 206 Q256 122 320 120 Q384 122 466 206" fill="none" stroke="#5A8E96" stroke-width="1.2" stroke-dasharray="2 5" stroke-linecap="round"/>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="196" cy="126" r="34" fill="#88B8BE" stroke-width="2.4"/>
    <circle cx="196" cy="126" r="24" fill="#F7F4EC" stroke-width="1.6"/>
    <ellipse cx="196" cy="126" rx="34" ry="12" transform="rotate(-26 196 126)" fill="none" stroke-width="1.6"/>
    <circle cx="196" cy="126" r="8" fill="#E2B86B" stroke-width="1.8"/>
    <circle cx="223" cy="109" r="5" fill="#C96A4A" stroke-width="1.6"/>
    <circle cx="166" cy="144" r="3.5" fill="#78A27A" stroke-width="1.4"/>
  </g>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <path d="M312 184 C312 146 306 112 318 76" fill="none" stroke-width="2.2"/>
    <path d="M310 148 C286 144 274 128 278 112 C294 114 308 128 310 148 Z" fill="#78A27A" stroke-width="2"/>
    <path d="M312 132 C336 126 350 110 348 92 C330 94 316 110 312 132 Z" fill="#A7C4A8" stroke-width="2"/>
    <path d="M314 102 C296 94 290 78 298 64 C312 72 318 86 314 102 Z" fill="#537C55" stroke-width="2"/>
    <path d="M318 76 C332 70 338 56 332 46 C320 52 314 64 318 76 Z" fill="#78A27A" stroke-width="1.8"/>
    <line x1="283" y1="120" x2="306" y2="143" stroke-width="1.2"/>
    <line x1="342" y1="100" x2="316" y2="127" stroke-width="1.2"/>
  </g>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <path d="M396 120 L432 92 L470 116 L444 156 Z" fill="#B7D4D8" stroke-width="2"/>
    <line x1="396" y1="120" x2="470" y2="116" stroke-width="1.4"/>
    <line x1="432" y1="92" x2="444" y2="156" stroke-width="1.4"/>
    <circle cx="396" cy="120" r="6.5" fill="#E2B86B" stroke-width="1.8"/>
    <circle cx="432" cy="92" r="7.5" fill="#C96A4A" stroke-width="1.8"/>
    <circle cx="470" cy="116" r="6" fill="#5A8E96" stroke-width="1.8"/>
    <circle cx="444" cy="156" r="6.5" fill="#78A27A" stroke-width="1.8"/>
    <circle cx="434" cy="120" r="4" fill="#F7F4EC" stroke-width="1.5"/>
  </g>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <path d="M126 196 L154 196 L154 226 L126 226 Z" fill="#EED29A" stroke-width="2"/>
    <path d="M126 196 L140 176 L154 196 Z" fill="#C96A4A" stroke-width="2"/>
    <rect x="135" y="206" width="10" height="20" rx="5" fill="#F7F4EC" stroke-width="1.4"/>
  </g>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <rect x="484" y="190" width="32" height="36" fill="#DF9A82" stroke-width="2"/>
    <path d="M478 190 Q500 162 522 190 Z" fill="#C96A4A" stroke-width="2"/>
    <path d="M493 226 L493 209 Q500 201 507 209 L507 226 Z" fill="#F7F4EC" stroke-width="1.5"/>
    <circle cx="500" cy="166" r="3.5" fill="#E2B86B" stroke-width="1.5"/>
  </g>
  <circle cx="256" cy="84" r="3.5" fill="#C96A4A" stroke="#2B3542" stroke-width="1.4"/>
  <circle cx="384" cy="74" r="3.5" fill="#88B8BE" stroke="#2B3542" stroke-width="1.4"/>
  <path d="M148 118 L156 118 M152 114 L152 122" stroke="#2B3542" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M484 134 L492 134 M488 130 L488 138" stroke="#2B3542" stroke-width="1.6" stroke-linecap="round"/>
  <g stroke="#2B3542" stroke-linecap="round" stroke-linejoin="round">
    <path d="M128 242 L298 258 L320 278 L342 258 L512 242 L512 282 L338 296 Q320 302 302 296 L128 282 Z" fill="#C96A4A" stroke-width="2.5"/>
    <path d="M138 232 L302 246 L320 264 L338 246 L502 232 L502 272 L336 286 Q320 290 304 286 L138 272 Z" fill="#EAE3D2" stroke-width="2"/>
    <path d="M144 224 C196 206 258 208 320 248 L320 276 C258 244 196 244 144 260 Z" fill="#F7F4EC" stroke-width="2.4"/>
    <path d="M496 224 C444 206 382 208 320 248 L320 276 C382 244 444 244 496 260 Z" fill="#F0ECE0" stroke-width="2.4"/>
    <path d="M320 250 L314 316 L322 308 L330 318 L325 250 Z" fill="#9E4B31" stroke-width="1.8"/>
    <rect x="172" y="228" width="54" height="6" rx="2" fill="#88B8BE" stroke-width="1.2"/>
    <line x1="172" y1="242" x2="276" y2="246" stroke="#2B3542" stroke-width="1.3"/>
    <line x1="172" y1="250" x2="264" y2="253" stroke="#2B3542" stroke-width="1.3"/>
    <rect x="366" y="228" width="52" height="18" rx="3" fill="#E2B86B" stroke-width="1.3"/>
    <line x1="428" y1="232" x2="466" y2="229" stroke="#2B3542" stroke-width="1.3"/>
    <line x1="428" y1="240" x2="458" y2="238" stroke="#2B3542" stroke-width="1.3"/>
    <line x1="366" y1="253" x2="462" y2="248" stroke="#2B3542" stroke-width="1.3"/>
  </g>
</svg>"""


def book_monogram_svg(size: int = 64) -> str:
    """Site dot-free [Б] monogram matching public/favicon.svg."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}">'
        '<rect width="64" height="64" rx="14" fill="#F7F4EC"/>'
        '<rect x="2" y="2" width="60" height="60" rx="12" fill="none" stroke="#D6CEBC" stroke-width="1.6"/>'
        '<path d="M16.5 14.5 H10.5 V49.5 H16.5" fill="none" stroke="#2B3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M47.5 14.5 H53.5 V49.5 H47.5" fill="none" stroke="#2B3542" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path fill-rule="evenodd" d="M22 17.5 H41.2 V22.8 H27.8 V29.2 H33.6 C39.4 29.2 42.6 32.4 42.6 37.8 C42.6 43.2 39.2 46.5 33.2 46.5 H22 Z M27.8 34 V41.6 H32.6 C35.6 41.6 37.1 40.2 37.1 37.8 C37.1 35.4 35.6 34 32.6 34 Z" fill="#2B3542"/>'
        "</svg>"
    )


def build_book_cover_jpg(articles_count: int, series_count: int, cache_dir: Path) -> Path:
    import weasyprint

    dst = cache_dir / f"book-cover-v5-{articles_count}-{series_count}.jpg"
    if dst.exists() and dst.stat().st_size > 0:
        return dst
    year = datetime.now(timezone.utc).year
    cover_html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
    {font_css_block()}
    @page {{ size: 225mm 320mm; margin: 0; }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; width: 225mm; height: 320mm; background: {BOOK_COVER_BG}; color: {BOOK_COVER_INK}; }}
    .wrap {{ width: 225mm; height: 320mm; padding: 20mm 20mm 18mm; display: flex; flex-direction: column; justify-content: space-between; align-items: center; text-align: center; }}
    .top {{ width: 100%; display: flex; justify-content: flex-start; }}
    .center {{ width: 100%; margin-bottom: 8mm; }}
    .art {{ width: 176mm; margin: 0 auto 10mm; }}
    .art svg {{ width: 100%; height: auto; display: block; }}
    h1 {{ font: 700 40pt/1.08 {FONT_SERIF}; letter-spacing: -0.015em; margin: 0 0 6mm; color: {BOOK_COVER_INK}; }}
    .sub {{ font: 400 14.5pt/1.45 {FONT_SANS}; color: {BOOK_COVER_MUTED}; margin: 0; }}
    .year {{ font: 400 9.5pt {FONT_MONO}; color: {BOOK_COVER_MUTED}; letter-spacing: 0.1em; }}
    </style></head><body>
    <div class="wrap">
      <div class="top">{book_monogram_svg(56)}</div>
      <div class="center">
        <div class="art">{book_cover_illustration_svg()}</div>
        <h1>Блог Александра<br/>Блинова</h1>
        <p class="sub">{html.escape(BOOK_TAGLINE)}</p>
      </div>
      <div class="year">{year}</div>
    </div>
    </body></html>"""
    pdf_bytes = weasyprint.HTML(string=cover_html).write_pdf()
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(900 / doc[0].rect.width, 1280 / doc[0].rect.height), alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img.save(str(dst), format="JPEG", quality=88, optimize=True)
    doc.close()
    return dst


def build_series_cover_jpg(ch: Chapter, cover_jpg_map: dict[str, str], cache_dir: Path) -> Path:
    import weasyprint

    slug = series_book_slug(ch.key)
    cov_src = cover_jpg_map.get(ch.cover_path) if ch.cover_path else None
    cov_hash = hashlib.sha256((ch.title + ch.kind + str(len(ch.articles)) + (cov_src or "")).encode("utf-8")).hexdigest()[:10]
    dst = cache_dir / f"series-cover-v1-{slug}-{cov_hash}.jpg"
    if dst.exists() and dst.stat().st_size > 0:
        return dst
    year = datetime.now(timezone.utc).year
    kind_lbl = "Курс" if ch.kind == "course" else "Серия"
    count = len(ch.articles)
    total_min = sum(a.minutes for a in ch.articles)
    art_html = (
        f'<div class="art"><img src="{Path(cov_src).resolve().as_uri()}" alt="" /></div>'
        if cov_src
        else ""
    )
    cover_html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
    {font_css_block()}
    @page {{ size: 225mm 320mm; margin: 0; }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; width: 225mm; height: 320mm; background: {BOOK_COVER_BG}; color: {BOOK_COVER_INK}; }}
    .wrap {{ position: relative; width: 225mm; height: 320mm; padding: 20mm 20mm 22mm; display: flex; flex-direction: column; justify-content: space-between; align-items: center; text-align: center; }}
    .top {{ width: 100%; display: flex; justify-content: space-between; align-items: center; }}
    .badge {{ font: 700 10pt {FONT_MONO}; color: {BOOK_COVER_ACCENT}; letter-spacing: 0.08em; text-transform: uppercase; }}
    .center {{ width: 100%; margin: auto 0; }}
    .art {{ width: 172mm; margin: 0 auto 12mm; border-radius: 6pt; overflow: hidden; border: 0.8pt solid {BOOK_COVER_BORDER}; background: #ffffff; }}
    .art img {{ width: 100%; height: auto; display: block; }}
    h1 {{ font: 700 32pt/1.14 {FONT_SERIF}; letter-spacing: -0.015em; margin: 0 0 6mm; color: {BOOK_COVER_INK}; }}
    .sub {{ font: 400 13pt/1.45 {FONT_SANS}; color: {BOOK_COVER_MUTED}; margin: 0; }}
    .meta {{ font: 400 9.5pt {FONT_MONO}; color: {BOOK_COVER_MUTED}; letter-spacing: 0.06em; }}
    .bar {{ position: absolute; left: 0; right: 0; bottom: 0; height: 6mm; background: {BOOK_COVER_ACCENT}; }}
    </style></head><body>
    <div class="wrap">
      <div class="top">{book_monogram_svg(52)}<span class="badge">{kind_lbl}</span></div>
      <div class="center">
        {art_html}
        <h1>{html.escape(apply_ru_typography(ch.title, is_html=False))}</h1>
        <p class="sub">{count} {plural_ru(count, "материал", "материала", "материалов")} - {format_total_time_ru(total_min)} чтения</p>
      </div>
      <div class="meta">{html.escape(BOOK_AUTHOR)} - blinov.monster - {year}</div>
      <div class="bar"></div>
    </div>
    </body></html>"""
    pdf_bytes = weasyprint.HTML(string=cover_html).write_pdf()
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(900 / doc[0].rect.width, 1280 / doc[0].rect.height), alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img.save(str(dst), format="JPEG", quality=88, optimize=True)
    doc.close()
    return dst


def build_series_epub(
    ch: Chapter,
    cover_jpg_map: dict[str, str],
    series_cover_jpg: Path,
    out_path: Path,
    edition_date: str,
) -> int:
    slug = series_book_slug(ch.key)
    book_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{SITE_URL}/book/series/{slug}/{edition_date}"))
    series_by_id = {a.id: a for a in ch.articles}
    total_arts = len(ch.articles)
    total_min = sum(a.minutes for a in ch.articles)
    kind_lbl = "Курс" if ch.kind == "course" else "Серия"
    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))

    epub_hrefs: dict[str, str] = {}
    art_files: dict[str, str] = {}
    for idx, art in enumerate(ch.articles, 1):
        fname = f"ch-{idx:03d}.xhtml"
        art_files[art.id] = fname
        epub_hrefs[art.id] = fname

    manifest_items: list[tuple[str, str, str, str]] = []
    spine_ids: list[str] = []
    files_to_write: list[tuple[str, bytes]] = []
    added_images: dict[str, str] = {}

    def add_image(local_path: str, media_type: str) -> str:
        if local_path in added_images:
            return added_images[local_path]
        ext = "png" if media_type == "image/png" else "jpg"
        digest = hashlib.sha256(local_path.encode("utf-8")).hexdigest()[:12]
        href = f"images/{digest}.{ext}"
        item_id = f"img-{digest}"
        added_images[local_path] = href
        manifest_items.append((item_id, href, media_type, ""))
        files_to_write.append((f"OEBPS/{href}", Path(local_path).read_bytes()))
        return href

    manifest_items.append(("css", "styles.css", "text/css", ""))
    files_to_write.append(("OEBPS/styles.css", EPUB_CSS.encode("utf-8")))

    cov_href = add_image(str(series_cover_jpg), "image/jpeg")
    cov_item_id = f"img-{Path(cov_href).stem}"
    manifest_items = [
        (i, h, mt, "cover-image" if h == cov_href else pr)
        for i, h, mt, pr in manifest_items
    ]
    manifest_items.append(("cover", "cover.xhtml", "application/xhtml+xml", ""))
    spine_ids.append("cover")
    files_to_write.append((
        "OEBPS/cover.xhtml",
        xhtml_wrap(ch.title, f'<div class="cover-page"><img src="{cov_href}" alt="{html.escape(ch.title)}" /></div>').encode("utf-8"),
    ))

    col_html = (
        f'<p class="eyebrow">{kind_lbl}</p>'
        f'<h1>{html.escape(ch.title)}</h1>'
        f'<p class="meta">Автор: {html.escape(BOOK_AUTHOR)}</p>'
        f'<p class="meta">Редакция от {html.escape(edition_date_ru)} - '
        f'{total_arts} {plural_ru(total_arts, "статья", "статьи", "статей")} - '
        f'{format_total_time_ru(total_min)} чтения</p>'
        f'<p>{apply_ru_typography("В книжной версии убраны сноски и внешние ссылки, чтобы ничто не отвлекало от чтения. Полный список первоисточников и интерактивные блоки доступны на blinov.monster.", is_html=False)}</p>'
    )
    manifest_items.append(("colophon", "colophon.xhtml", "application/xhtml+xml", ""))
    spine_ids.append("colophon")
    files_to_write.append(("OEBPS/colophon.xhtml", xhtml_wrap("Об издании", col_html).encode("utf-8")))

    nav_ol: list[str] = []
    ncx_points: list[str] = []
    play_order = 1

    def next_po() -> int:
        nonlocal play_order
        play_order += 1
        return play_order

    if ch.intro_md:
        intro_html = (
            f'<p class="eyebrow">{kind_lbl}</p>'
            f'<h1>О содержании</h1>'
            f'{md_to_html(rewrite_links_in_md(ch.intro_md, series_by_id, 1, "epub", epub_hrefs, strip_external_links=True), [], "intro", for_epub=True)}'
        )
        manifest_items.append(("intro", "intro.xhtml", "application/xhtml+xml", ""))
        spine_ids.append("intro")
        files_to_write.append(("OEBPS/intro.xhtml", xhtml_wrap("О содержании", intro_html).encode("utf-8")))
        po_i = next_po()
        nav_ol.append('<li><a href="intro.xhtml">О содержании</a></li>')
        ncx_points.append(
            f'<navPoint id="np-{po_i}" playOrder="{po_i}"><navLabel><text>О содержании</text></navLabel><content src="intro.xhtml"/></navPoint>'
        )

    def epub_img_resolver(src: str) -> str:
        if src.startswith("/"):
            local = PUBLIC_DIR / src.lstrip("/")
            if local.exists():
                mt = "image/png" if local.suffix.lower() == ".png" else "image/jpeg"
                return add_image(str(local), mt)
        return src

    for art in ch.articles:
        af = art_files[art.id]
        aid_safe = art.anchor_id
        prefix = f"{art.series_part}. " if art.series_part is not None else ""
        meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
        if art.series_part is not None and art.series_total is not None:
            meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")
        cov_html = ""
        if art.cover_path and art.cover_path in cover_jpg_map:
            ih = add_image(cover_jpg_map[art.cover_path], "image/jpeg")
            cov_html = f'<figure class="cover-fig"><img src="{ih}" alt="Обложка: {html.escape(art.title)}" /></figure>'
        clean_md = clean_book_prose(art.body_md, art.sources)
        body_md_rw = rewrite_links_in_md(clean_md, series_by_id, 1, "epub", epub_hrefs, strip_external_links=True)
        content_html = md_to_html(body_md_rw, [], aid_safe, for_epub=True, img_resolver=epub_img_resolver)
        note_html = (
            f'<p class="note-box">{html.escape(art.interactive_note)} (blinov.monster).</p>'
            if art.interactive_note
            else ""
        )
        art_xhtml = (
            f'<p class="eyebrow">{html.escape(ch.title)}</p>'
            f'<h1>{html.escape(prefix + art.title)}</h1>'
            f'<p class="meta">{" - ".join(html.escape(b) for b in meta_bits)}</p>'
            f'{cov_html}{note_html}{content_html}'
        )
        manifest_items.append((aid_safe, af, "application/xhtml+xml", ""))
        spine_ids.append(aid_safe)
        files_to_write.append((f"OEBPS/{af}", xhtml_wrap(art.title, art_xhtml).encode("utf-8")))
        po_a = next_po()
        nav_ol.append(f'<li><a href="{af}">{html.escape(prefix + art.title)}</a></li>')
        ncx_points.append(
            f'<navPoint id="np-{po_a}" playOrder="{po_a}">'
            f'<navLabel><text>{html.escape(prefix + art.title)}</text></navLabel>'
            f'<content src="{af}"/></navPoint>'
        )

    nav_xhtml = xhtml_wrap(
        "Оглавление",
        f'<nav epub:type="toc" id="toc"><h1>Оглавление</h1><ol class="toc-list">{"".join(nav_ol)}</ol></nav>',
    )
    manifest_items.append(("nav", "nav.xhtml", "application/xhtml+xml", "nav"))
    spine_ids.insert(2, "nav")
    files_to_write.append(("OEBPS/nav.xhtml", nav_xhtml.encode("utf-8")))

    ncx_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        f'<head><meta name="dtb:uid" content="urn:uuid:{book_uuid}" /><meta name="dtb:depth" content="2" /></head>\n'
        f'<docTitle><text>{html.escape(ch.title)}</text></docTitle>\n'
        f'<navMap>{"".join(ncx_points)}</navMap>\n'
        '</ncx>\n'
    )
    manifest_items.append(("ncx", "toc.ncx", "application/x-dtbncx+xml", ""))
    files_to_write.append(("OEBPS/toc.ncx", ncx_xml.encode("utf-8")))

    manifest_xml = "\n".join(
        f'  <item id="{i}" href="{h}" media-type="{mt}"' + (f' properties="{pr}"' if pr else "") + " />"
        for i, h, mt, pr in manifest_items
    )
    spine_xml = "\n".join(f'  <itemref idref="{sid}" />' for sid in spine_ids)
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    opf_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="ru">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'  <dc:identifier id="uid">urn:uuid:{book_uuid}</dc:identifier>\n'
        f'  <dc:title>{html.escape(ch.title)}</dc:title>\n'
        f'  <dc:creator>{html.escape(BOOK_AUTHOR)}</dc:creator>\n'
        '  <dc:language>ru</dc:language>\n'
        f'  <dc:description>{html.escape(f"{kind_lbl} из блога blinov.monster: {ch.title}")}</dc:description>\n'
        f'  <meta property="dcterms:modified">{modified}</meta>\n'
        f'  <meta name="cover" content="{cov_item_id}" />\n'
        '</metadata>\n'
        f'<manifest>\n{manifest_xml}\n</manifest>\n'
        f'<spine toc="ncx">\n{spine_xml}\n</spine>\n'
        '</package>\n'
    )
    files_to_write.append(("OEBPS/content.opf", opf_xml.encode("utf-8")))

    container_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml" /></rootfiles>\n'
        '</container>\n'
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml.encode("utf-8"))
        for name, data in files_to_write:
            zf.writestr(name, data)
    tmp.replace(out_path)
    return out_path.stat().st_size


def render_series_pdf(
    ch: Chapter,
    cover_jpg_map: dict[str, str],
    series_cover_jpg: Path,
    cache_dir: Path,
    out_path: Path,
    edition_date: str,
    workers: int,
) -> tuple[int, int]:
    import weasyprint

    slug = series_book_slug(ch.key)
    series_by_id = {a.id: a for a in ch.articles}
    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))
    kind_lbl = "Курс" if ch.kind == "course" else "Серия"
    total_arts = len(ch.articles)
    total_min = sum(a.minutes for a in ch.articles)
    css = pdf_base_css()
    css_hash = hashlib.sha256(css.encode("utf-8")).hexdigest()[:12]
    chunks_dir = cache_dir / "series_pdf_chunks" / slug
    chunks_dir.mkdir(parents=True, exist_ok=True)

    def pdf_img_resolver(src: str) -> str:
        if src.startswith("/"):
            local = PUBLIC_DIR / src.lstrip("/")
            if local.exists():
                return local.resolve().as_uri()
        return src

    batches = [ch.articles[i:i + 12] for i in range(0, len(ch.articles), 12)]
    art_payloads: list[dict[str, Any]] = []
    for b_idx, batch in enumerate(batches):
        arts_html: list[str] = []
        for art in batch:
            tone = topic_tone(art.top_section, art.myth)
            pbg, pink = CHIP_STYLES[tone]
            pill_txt = "Мифы" if art.myth else section_label(art.top_section)
            num_pref = f"{art.series_part}. " if art.series_part is not None else ""
            meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
            if art.series_part is not None and art.series_total is not None:
                meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")
            cov_tag = ""
            if art.cover_path:
                cov_file = art.cover_path if art.cover_path.endswith(".svg") else cover_jpg_map[art.cover_path]
                cov_tag = f'<figure class="entry-cover"><img src="{Path(cov_file).resolve().as_uri()}" alt="" /></figure>'
            note_tag = (
                f'<div class="note-box">{html.escape(apply_ru_typography(art.interactive_note, is_html=False))} (blinov.monster).</div>'
                if art.interactive_note
                else ""
            )
            clean_md = clean_book_prose(art.body_md, art.sources)
            md_rw = rewrite_links_in_md(clean_md, series_by_id, 1, "pdf", strip_external_links=True)
            body_html = md_to_html(md_rw, [], art.anchor_id, img_resolver=pdf_img_resolver)
            title_typo = apply_ru_typography(num_pref + art.title, is_html=False)
            arts_html.append(
                f'<article class="entry" id="{art.anchor_id}">'
                f'<div class="entry-eyebrow">'
                f'<span class="pill" style="background:{pbg};color:{pink};">{html.escape(pill_txt)}</span>'
                f'<span class="eyebrow-path">{html.escape(ch.title)}</span>'
                f'</div>'
                f'<h1 class="entry-title">{html.escape(title_typo)}</h1>'
                f'<p class="entry-meta">{" - ".join(html.escape(b) for b in meta_bits)}</p>'
                f'{cov_tag}{note_tag}'
                f'<div class="prose">{body_html}</div>'
                f'</article>'
            )
        ch_html = f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(arts_html)}</body></html>'
        ch_hash = hashlib.sha256((css_hash + ch_html).encode("utf-8")).hexdigest()[:16]
        art_payloads.append({
            "cache_file": str(chunks_dir / f"s-{slug}-{b_idx}-{ch_hash}.pdf"),
            "html": ch_html,
            "opener_anchors": [],
            "chapter_title": ch.title,
            "part_title": ch.title,
        })

    if len(art_payloads) > 1:
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(art_payloads)))) as pool:
            art_results = list(pool.map(_render_pdf_chunk_worker, art_payloads))
    else:
        art_results = [_render_pdf_chunk_worker(art_payloads[0])]

    def render_series_fm(page_map: dict[str, int]) -> bytes:
        toc_rows: list[str] = []
        prev_pg: str | None = None
        for a in ch.articles:
            if ch.use_part_groups and a.part_group and a.part_group != prev_pg:
                prev_pg = a.part_group
                toc_rows.append(f'<div class="toc-ch"><span>{html.escape(apply_ru_typography(a.part_group, is_html=False))}</span></div>')
            an = page_map.get(a.anchor_id, 0) + 1
            num_pref = f"{a.series_part}. " if a.series_part is not None else ""
            toc_rows.append(
                f'<div class="toc-art"><a href="http://toc.local/p/{an}">'
                f'<span class="t-lbl">{html.escape(apply_ru_typography(num_pref + a.title, is_html=False))}</span>'
                f'<span class="t-dots"></span><span class="t-num">{an}</span></a></div>'
            )
        intro_html = ""
        if ch.intro_md:
            intro_html = f'<div class="colophon-intro">{md_to_html(rewrite_links_in_md(ch.intro_md, series_by_id, 2, "pdf", strip_external_links=True), [], "intro", img_resolver=pdf_img_resolver)}</div>'
        verso_note = apply_ru_typography(
            "В книжной версии убраны сноски и внешние ссылки, чтобы не рвать поток чтения. Все первоисточники и интерактивные блоки остаются на blinov.monster.",
            is_html=False,
        )
        fm_html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
        {font_css_block()}
        @page {{ size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm; margin: 18mm 15mm 20mm; background: #fcfbfa; }}
        @page cover {{ size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm; margin: 0; background: {BOOK_COVER_BG}; }}
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; font-family: {FONT_SANS}; color: #242320; }}
        .cover-wrap {{ page: cover; width: {PDF_TRIM_W_MM}mm; height: {PDF_TRIM_H_MM}mm; overflow: hidden; }}
        .cover-wrap img {{ display: block; width: {PDF_TRIM_W_MM}mm; height: {PDF_TRIM_H_MM}mm; object-fit: cover; }}
        .colophon {{ break-before: page; min-height: 198mm; display: flex; flex-direction: column; justify-content: space-between; padding-top: 8mm; }}
        .colophon h1 {{ font: 700 18pt/1.2 {FONT_SERIF}; color: #141413; margin: 0 0 5mm; }}
        .colophon p {{ font: 400 9.1pt/1.56 {FONT_SANS}; color: #4d4942; margin: 0 0 3.2mm; }}
        .colophon-intro {{ margin-top: 4mm; padding-top: 4mm; border-top: 0.6pt solid #e7e3da; font: 400 8.8pt/1.5 {FONT_SANS}; color: #4d4942; }}
        .colophon-intro a {{ color: inherit; text-decoration: none; }}
        .stats {{ padding-top: 5mm; border-top: 0.7pt solid #d6cebc; font: 400 8.2pt/1.68 {FONT_MONO}; color: #6b6860; }}
        .toc-wrap {{ break-before: page; }}
        .toc-h {{ font: 700 18pt {FONT_SERIF}; color: #141413; margin: 0 0 5mm; padding-bottom: 3mm; border-bottom: 0.8pt solid #d6cebc; }}
        .toc-ch {{ margin: 3.4mm 0 1mm; font: 600 8.6pt/1.3 {FONT_SANS}; color: #2d6a4f; break-after: avoid; }}
        .toc-art {{ margin: 0.8mm 0; }}
        .toc-art a {{ display: flex; align-items: baseline; gap: 3pt; color: #242320; text-decoration: none; font: 400 8.1pt/1.34 {FONT_SANS}; }}
        .t-lbl {{ flex: 0 1 auto; }}
        .t-dots {{ flex: 1 1 8mm; border-bottom: 0.5pt dotted #cbc3b2; margin: 0 1.5pt; transform: translateY(-1.5pt); }}
        .t-num {{ flex: 0 0 auto; min-width: 8mm; text-align: right; font: 400 7.1pt {FONT_MONO}; color: #6b6860; }}
        </style></head><body>
        <div class="cover-wrap"><img src="{series_cover_jpg.resolve().as_uri()}" alt="{html.escape(ch.title)}" /></div>
        <section class="colophon">
          <div>
            <h1>{html.escape(apply_ru_typography(ch.title, is_html=False))}</h1>
            <p>{html.escape(verso_note)}</p>
            {intro_html}
          </div>
          <div class="stats">
            {kind_lbl} - Автор: {html.escape(BOOK_AUTHOR)}<br/>
            Объём: {total_arts} {plural_ru(total_arts, 'статья', 'статьи', 'статей')}, {format_total_time_ru(total_min)} чтения<br/>
            Редакция от {html.escape(edition_date_ru)} - blinov.monster
          </div>
        </section>
        <section class="toc-wrap">
          <h1 class="toc-h">Оглавление</h1>
          {"".join(toc_rows)}
        </section>
        </body></html>"""
        return weasyprint.HTML(string=fm_html).write_pdf(optimize_images=True)

    fm_pass1 = render_series_fm({})
    d1 = pymupdf.open(stream=fm_pass1, filetype="pdf")
    fm_pages = len(d1)
    d1.close()

    def map_pages(offset: int) -> dict[str, int]:
        gmap: dict[str, int] = {}
        cur_p = offset
        for res in art_results:
            for anch, lp in res["anchors"].items():
                gmap[anch] = cur_p + lp
            cur_p += res["pages"]
        return gmap

    for _attempt in range(2):
        gmap = map_pages(fm_pages)
        fm_bytes = render_series_fm(gmap)
        d_fm = pymupdf.open(stream=fm_bytes, filetype="pdf")
        new_fm = len(d_fm)
        d_fm.close()
        if new_fm == fm_pages:
            break
        fm_pages = new_fm

    bio_ps = "".join(f"<p>{html.escape(apply_ru_typography(para, is_html=False))}</p>" for para in BOOK_AUTHOR_BIO)
    back_html = (
        f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>'
        f'<section class="back-colophon" id="back-colophon"><div class="back-frame">'
        f'<div class="back-top">{book_monogram_svg(44)}<span class="back-brand">blinov.monster</span></div>'
        f'<div class="back-body"><p class="back-kicker">Об авторе и издании</p>'
        f'<h1 class="back-title">{html.escape(BOOK_AUTHOR)}</h1>{bio_ps}</div>'
        f'<div class="back-meta"><strong>{html.escape(ch.title)}</strong> - {kind_lbl}<br/>'
        f'Редакция: {html.escape(edition_date_ru)} - {total_arts} {plural_ru(total_arts, "статья", "статьи", "статей")}<br/>'
        f'Лицензия MIT - {html.escape(BOOK_AUTHOR)}, {edition_date[:4]} - blinov.monster</div>'
        f'</div><div class="part-bar"></div></section></body></html>'
    )
    back_bytes = weasyprint.HTML(string=back_html).write_pdf(optimize_images=True)

    merged = pymupdf.open()
    d_fm = pymupdf.open(stream=fm_bytes, filetype="pdf")
    merged.insert_pdf(d_fm)
    d_fm.close()

    final_pages: dict[str, int] = {}
    cur = fm_pages
    for res in art_results:
        sub = pymupdf.open(res["pdf_path"])
        merged.insert_pdf(sub)
        sub.close()
        for anch, lp in res["anchors"].items():
            final_pages[anch] = cur + lp
        cur += res["pages"]

    back_start = cur
    d_back = pymupdf.open(stream=back_bytes, filetype="pdf")
    merged.insert_pdf(d_back)
    d_back.close()

    art_start_pages = {final_pages[a.anchor_id] for a in ch.articles if a.anchor_id in final_pages}
    total_pages = len(merged)

    for pno in range(fm_pages):
        page = merged[pno]
        for lk in list(page.get_links()):
            uri = lk.get("uri", "")
            if uri.startswith("http://toc.local/p/"):
                target = int(uri.rsplit("/", 1)[-1]) - 1
                if 0 <= target < total_pages:
                    rect = lk["from"]
                    page.delete_link(lk)
                    page.insert_link({"kind": pymupdf.LINK_GOTO, "from": rect, "page": target})

    mono_ttf = ROOT / "node_modules/@expo-google-fonts/jetbrains-mono/400Regular/JetBrainsMono_400Regular.ttf"
    if mono_ttf.exists():
        hdr_font = pymupdf.Font(fontfile=str(mono_ttf))
        side_pt = PDF_MARGIN_SIDE_MM * 72 / 25.4
        for pno in range(total_pages):
            if pno < 2 or pno >= back_start:
                continue
            page = merged[pno]
            w = page.rect.width
            h = page.rect.height
            num_str = str(pno + 1)
            tw = hdr_font.text_length(num_str, fontsize=7.5)
            page.insert_text(
                pymupdf.Point((w - tw) / 2, h - 26),
                num_str,
                fontname="jbmono",
                fontfile=str(mono_ttf),
                fontsize=7.5,
                color=(0.42, 0.41, 0.38),
            )
            if pno >= fm_pages and pno not in art_start_pages:
                label = ch.title if ((pno + 1) % 2 == 0) else "blinov.monster"
                if len(label) > 48:
                    label = label[:47] + "…"
                lw = hdr_font.text_length(label, fontsize=6.5)
                x = side_pt if ((pno + 1) % 2 == 0) else (w - side_pt - lw)
                page.insert_text(
                    pymupdf.Point(x, 28),
                    label,
                    fontname="jbmono",
                    fontfile=str(mono_ttf),
                    fontsize=6.5,
                    color=(0.56, 0.54, 0.50),
                )
                page.draw_line(
                    pymupdf.Point(side_pt, 33.5),
                    pymupdf.Point(w - side_pt, 33.5),
                    color=(0.906, 0.890, 0.855),
                    width=0.4,
                )

    outline: list[list[Any]] = [
        [1, "Обложка", 1],
        [1, "Оглавление", 3],
    ]
    for a in ch.articles:
        num_pref = f"{a.series_part}. " if a.series_part is not None else ""
        outline.append([2, f"{num_pref}{a.title}", final_pages.get(a.anchor_id, 0) + 1])
    outline.append([1, "Об авторе и издании", back_start + 1])
    merged.set_toc(outline)
    merged.set_metadata({
        "title": ch.title,
        "author": BOOK_AUTHOR,
        "subject": f"{kind_lbl} из блога blinov.monster",
        "creator": "blinov.monster build-books.py",
    })
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp.pdf")
    merged.save(str(tmp), garbage=4, deflate=True)
    merged.close()
    tmp.replace(out_path)
    return out_path.stat().st_size, total_pages


def rewrite_links_in_md(
    body_md: str,
    by_id: dict[str, Article],
    heading_offset: int,
    mode: str,  # "md", "pdf", "epub", "fb2"
    epub_hrefs: dict[str, str] | None = None,
    strip_external_links: bool = True,
) -> str:
    fence: str | None = None
    out_lines: list[str] = []

    def rewrite_link_match(m: re.Match[str]) -> str:
        label = m.group(1)
        clean = m.group(2).strip()
        if clean.startswith("#"):
            return f"[{label}]({clean})"
        if clean.startswith(("mailto:", "tel:")):
            return label if strip_external_links else f"[{label}]({clean})"
        if clean.startswith(SITE_URL):
            clean_path = clean[len(SITE_URL):] or "/"
        elif clean.startswith("/"):
            clean_path = clean
        else:
            return label if strip_external_links else f"[{label}]({clean})"

        m_art = re.match(r"^/blog/(.+?)/?(#[^)]+)?$", clean_path)
        if m_art:
            target_id = m_art.group(1)
            if target_id in by_id:
                art = by_id[target_id]
                if mode == "md":
                    return f"[{label}](#{art.anchor_id})"
                if mode == "pdf":
                    return f"[{label}](http://toc.local/art/{art.id})"
                if mode == "epub" and epub_hrefs and target_id in epub_hrefs:
                    return f"[{label}]({epub_hrefs[target_id]})"
                if mode == "fb2":
                    return f"[{label}](#{art.anchor_id})"
        return label if strip_external_links else f"[{label}]({SITE_URL}{clean_path})"

    for line in body_md.split("\n"):
        fm = FENCE_RE.match(line)
        if fm:
            marker, rest = fm.group(1), fm.group(2).strip()
            if not fence:
                fence = marker
                if rest.lower() == "mermaid":
                    out_lines.append("```text")
                    out_lines.append("[Схема Mermaid — интерактивный вид доступен на blinov.monster]")
                else:
                    out_lines.append(line)
            elif marker.startswith(fence[0]) and len(marker) >= len(fence) and not rest:
                fence = None
                out_lines.append("```")
            else:
                out_lines.append(line)
            continue
        if fence:
            out_lines.append(line)
            continue

        line = re.sub(
            r"^(#{1,6})(?=\s)",
            lambda m: "#" * min(6, len(m.group(1)) + heading_offset),
            line,
        )
        if mode == "md":
            line = IMG_MD_RE.sub(
                lambda m: f"![{m.group(1)}]({SITE_URL}{m.group(2)})" if m.group(2).startswith("/") else m.group(0),
                line,
            )
        line = LINK_MD_RE.sub(rewrite_link_match, line)
        out_lines.append(line)
    return "\n".join(out_lines).strip()


# ---------------------------------------------------------------------------
# Output 1: Markdown Book
# ---------------------------------------------------------------------------
def build_markdown_book(
    parts: list[BookPart],
    by_id: dict[str, Article],
    myths: list[Article],
    series_count: int,
    out_path: Path,
    edition_date: str,
) -> int:
    total_arts = len(by_id)
    total_min = sum(a.minutes for a in by_id.values())

    toc_lines: list[str] = ["## Оглавление", ""]
    body_blocks: list[str] = []

    for p_idx, part in enumerate(parts, 1):
        toc_lines.append(f"- [Часть {p_idx}. {part.title}](#{part.anchor_id})")
        body_blocks.append(f'<a id="{part.anchor_id}"></a>\n\n## Часть {p_idx}. {part.title}')
        if part.intro_md:
            body_blocks.append(rewrite_links_in_md(part.intro_md, by_id, 2, "md"))
        for ch in part.chapters:
            badge = " (курс)" if ch.kind == "course" else (" (серия)" if ch.kind == "series" else "")
            toc_lines.append(f"  - [{ch.title}{badge} ({len(ch.articles)})](#{ch.anchor_id})")
            body_blocks.append(f'<a id="{ch.anchor_id}"></a>\n\n### {ch.title}{badge}')
            if ch.cover_web:
                body_blocks.append(f"![Обложка: {ch.title}]({SITE_URL}{ch.cover_web})")
            if ch.intro_md:
                body_blocks.append(rewrite_links_in_md(ch.intro_md, by_id, 3, "md"))

            prev_pg: str | None = None
            for art in ch.articles:
                if ch.use_part_groups and art.part_group and art.part_group != prev_pg:
                    prev_pg = art.part_group
                    toc_lines.append(f"    - **{art.part_group}**")
                    body_blocks.append(f"#### {art.part_group}")
                num_prefix = f"{art.series_part}. " if art.series_part is not None else ""
                toc_lines.append(f"    - [{num_prefix}{art.title}](#{art.anchor_id})")

                meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
                if art.series_part is not None and art.series_total is not None:
                    meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")
                if art.myth:
                    meta_bits.insert(0, "Мифы")
                meta_line = " - ".join(meta_bits)

                art_parts = [
                    "---",
                    f'<a id="{art.anchor_id}"></a>',
                    f"#### {num_prefix}{art.title}",
                    f"_{meta_line}_",
                ]
                if art.cover_web:
                    art_parts.append(f"![Обложка: {art.title}]({SITE_URL}{art.cover_web})")
                if art.interactive_note:
                    art_parts.append(f"> {art.interactive_note} (blinov.monster).")
                clean_md = clean_book_prose(art.body_md, art.sources)
                art_parts.append(rewrite_links_in_md(clean_md, by_id, 4, "md", strip_external_links=True))
                body_blocks.append("\n\n".join(art_parts))

    if myths:
        toc_lines.append(f"- [Указатель разборов мифов ({len(myths)})](#index-myths)")
        myth_lines = ["---", "", '<a id="index-myths"></a>', "", "## Указатель разборов мифов", ""]
        for m in myths:
            myth_lines.append(f"- [{m.title}](#{m.anchor_id}) - {m.date_str}")
        body_blocks.append("\n".join(myth_lines))

    header = [
        f"# {BOOK_TITLE}",
        f"{BOOK_SUBTITLE}.",
        f"Автор: {BOOK_AUTHOR} - {SITE_URL}",
        f"Редакция: {format_ru_date(datetime.strptime(edition_date, '%Y-%m-%d'))} - {total_arts} {plural_ru(total_arts, 'статья', 'статьи', 'статей')} - "
        f"{series_count} {plural_ru(series_count, 'серия', 'серии', 'серий')} - {format_total_time_ru(total_min)} чтения",
        "В книжной версии убраны сноски и внешние ссылки, чтобы ничто не отвлекало от чтения. Полный список первоисточников к каждой статье доступен на blinov.monster.",
    ]
    closing = [
        "---",
        "## Об авторе и издании",
        BOOK_AUTHOR_BIO[0],
        BOOK_AUTHOR_BIO[1],
        f"Сайт: {SITE_URL} - Лицензия MIT - {BOOK_AUTHOR}, {edition_date[:4]}",
    ]
    full_md = "\n\n".join(header + ["\n".join(toc_lines)] + body_blocks + closing) + "\n"
    out_path.write_text(full_md, encoding="utf-8")
    return out_path.stat().st_size


# ---------------------------------------------------------------------------
# Markdown -> HTML helper (for PDF & EPUB)
# ---------------------------------------------------------------------------
def md_to_html(
    md_text: str,
    sources: list[SourceRef],
    art_id: str,
    for_epub: bool = False,
    img_resolver: Any = None,
) -> str:
    md_parser = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "smarty"])
    rendered = md_parser.convert(md_text)
    if for_epub:
        # Ensure strict XHTML self-closing tags
        rendered = re.sub(r"<(br|hr)(\s[^>]*)?(?<!/)>", r"<\1\2 />", rendered)
        rendered = re.sub(r"<img(\s[^>]*?)(?<!/)>", r"<img\1 />", rendered)
    if img_resolver:
        rendered = re.sub(
            r'src="([^"]+)"',
            lambda m: f'src="{img_resolver(m.group(1))}"',
            rendered,
        )
    if sources:
        valid_nums = {s.num for s in sources}
        # Convert standalone [N] outside tags/code/pre into footnote links
        seen_refs: set[int] = set()
        parts = re.split(r"(<pre[\s\S]*?</pre>|<code[\s\S]*?</code>|<[^>]+>)", rendered)
        for i in range(0, len(parts), 2):
            def link_chip(m: re.Match[str]) -> str:
                n = int(m.group(1))
                if n not in valid_nums:
                    return m.group(0)
                if for_epub:
                    id_attr = ""
                    if n not in seen_refs:
                        seen_refs.add(n)
                        id_attr = f' id="ref-{art_id}-{n}"'
                    return f'<a class="ref"{id_attr} href="#src-{art_id}-{n}">[{n}]</a>'
                return f'<a class="ref" href="#src-{art_id}-{n}">[{n}]</a>'
            parts[i] = re.sub(r"\[(\d+)\]", link_chip, parts[i])
        rendered = "".join(parts)
    rendered = apply_ru_typography(rendered, is_html=True)
    if for_epub:
        # Remove any named HTML entities except XML core ones
        rendered = rendered.replace("&nbsp;", "&#160;").replace("&mdash;", "&#8212;").replace("&ndash;", "&#8211;")
        rendered = rendered.replace("&laquo;", "&#171;").replace("&raquo;", "&#187;").replace("&hellip;", "&#8230;")
        rendered = rendered.replace("&ldquo;", "&#8220;").replace("&rdquo;", "&#8221;").replace("&lsquo;", "&#8216;").replace("&rsquo;", "&#8217;")
        rendered = rendered.replace("&times;", "&#215;").replace("&minus;", "&#8722;").replace("&deg;", "&#176;")
        rendered = rendered.replace("&plusmn;", "&#177;").replace("&copy;", "&#169;").replace("&rarr;", "&#8594;")
    return rendered


# ---------------------------------------------------------------------------
# Output 2: EPUB 3 + NCX
# ---------------------------------------------------------------------------
EPUB_CSS = """
body { font-family: Georgia, serif; line-height: 1.58; margin: 0; padding: 0 2%; }
h1, h2, h3, h4 { font-family: sans-serif; line-height: 1.25; margin-top: 1.2em; margin-bottom: 0.45em; text-align: left; hyphens: none; }
h1 { font-size: 1.55em; }
h2 { font-size: 1.25em; }
h3 { font-size: 1.08em; }
p, li { margin: 0.55em 0; text-align: justify; hyphens: auto; -webkit-hyphens: auto; }
.eyebrow { font-family: sans-serif; font-size: 0.78em; font-weight: bold; letter-spacing: 0.03em; opacity: 0.8; margin-bottom: 0.25em; text-align: left; hyphens: none; }
.meta { font-family: sans-serif; font-size: 0.82em; opacity: 0.75; margin-top: 0; margin-bottom: 1em; text-align: left; hyphens: none; }
.cover-fig { margin: 0.8em 0 1.2em; text-align: center; }
.cover-fig img { max-width: 100%; height: auto; border-radius: 6px; }
.note-box { border-left: 3px solid #c96a4a; padding: 0.5em 0.8em; margin: 1em 0; font-family: sans-serif; font-size: 0.88em; text-align: left; hyphens: none; }
.ref { font-family: monospace; font-size: 0.74em; vertical-align: super; text-decoration: none; margin-left: 1px; }
pre { font-family: monospace; font-size: 0.82em; white-space: pre-wrap; word-wrap: break-word; padding: 0.6em; border: 1px solid #888; border-radius: 4px; text-align: left; hyphens: none; }
code { font-family: monospace; font-size: 0.86em; padding: 0 2px; border-radius: 3px; }
hr { border: 0; border-top: 1px solid #c9c2b2; width: 32%; margin: 1.4em auto; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; font-size: 0.86em; text-align: left; hyphens: none; }
th, td { border: 1px solid #999; padding: 0.35em 0.5em; text-align: left; hyphens: none; }
blockquote { border-left: 3px solid #c96a4a; margin: 0.9em 0; padding: 0.4em 0.85em; opacity: 0.92; }
.sources { margin-top: 1.6em; padding-top: 0.8em; border-top: 1px solid #999; font-size: 0.84em; }
.sources ol { padding-left: 1.4em; margin: 0.4em 0; }
.sources li { margin: 0.25em 0; word-wrap: break-word; text-align: left; hyphens: none; }
.toc-list { list-style: none; padding-left: 0; }
.toc-list ol { list-style: none; padding-left: 1.2em; margin: 0.2em 0 0.5em; }
.toc-list li { margin: 0.25em 0; text-align: left; hyphens: none; }
.part-page { margin-top: 22%; }
.part-kicker { font-family: sans-serif; font-size: 0.85em; text-transform: uppercase; letter-spacing: 0.1em; opacity: 0.7; text-align: left; }
.cover-page { text-align: center; margin: 0; padding: 0; }
.cover-page img { max-width: 100%; max-height: 98%; height: auto; }
""".strip()


def xhtml_wrap(title: str, body_inner: str) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ru" xml:lang="ru">\n'
        f'<head><meta charset="utf-8" /><title>{html.escape(title)}</title>'
        '<link rel="stylesheet" type="text/css" href="styles.css" /></head>\n'
        f'<body>\n{body_inner}\n</body>\n</html>\n'
    )


def build_epub_book(
    parts: list[BookPart],
    by_id: dict[str, Article],
    myths: list[Article],
    series_count: int,
    cover_jpg_map: dict[str, str],
    book_cover_jpg: Path,
    out_path: Path,
    edition_date: str,
) -> int:
    book_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{SITE_URL}/book/{edition_date}"))
    total_arts = len(by_id)
    total_min = sum(a.minutes for a in by_id.values())

    epub_hrefs: dict[str, str] = {}
    art_files: dict[str, str] = {}
    art_seq = 0
    for part in parts:
        for ch in part.chapters:
            for art in ch.articles:
                art_seq += 1
                fname = f"ch-{art_seq:03d}.xhtml"
                art_files[art.id] = fname
                epub_hrefs[art.id] = fname

    manifest_items: list[tuple[str, str, str, str]] = []  # id, href, media_type, props
    spine_ids: list[str] = []
    files_to_write: list[tuple[str, bytes]] = []
    added_images: dict[str, str] = {}  # local_path -> OEBPS relative href

    def add_image(local_path: str, media_type: str) -> str:
        if local_path in added_images:
            return added_images[local_path]
        ext = "png" if media_type == "image/png" else "jpg"
        digest = hashlib.sha256(local_path.encode("utf-8")).hexdigest()[:12]
        href = f"images/{digest}.{ext}"
        item_id = f"img-{digest}"
        added_images[local_path] = href
        manifest_items.append((item_id, href, media_type, ""))
        files_to_write.append((f"OEBPS/{href}", Path(local_path).read_bytes()))
        return href

    manifest_items.append(("css", "styles.css", "text/css", ""))
    files_to_write.append(("OEBPS/styles.css", EPUB_CSS.encode("utf-8")))

    cov_href = add_image(str(book_cover_jpg), "image/jpeg")
    cov_item_id = f"img-{Path(cov_href).stem}"
    # Mark cover image property in OPF
    manifest_items = [
        (i, h, mt, "cover-image" if h == cov_href else pr)
        for i, h, mt, pr in manifest_items
    ]
    manifest_items.append(("cover", "cover.xhtml", "application/xhtml+xml", ""))
    spine_ids.append("cover")
    files_to_write.append((
        "OEBPS/cover.xhtml",
        xhtml_wrap(BOOK_TITLE, f'<div class="cover-page"><img src="{cov_href}" alt="{html.escape(BOOK_TITLE)}" /></div>').encode("utf-8"),
    ))

    # Colophon (title verso)
    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))
    col_html = (
        f'<h1>Об издании</h1>'
        f'<p class="meta">Автор: {html.escape(BOOK_AUTHOR)}</p>'
        f'<p class="meta">Редакция от {html.escape(edition_date_ru)} - '
        f'{total_arts} {plural_ru(total_arts, "статья", "статьи", "статей")} - '
        f'{format_total_time_ru(total_min)} чтения</p>'
        f'<p>{apply_ru_typography("В книжной версии убраны сноски и внешние ссылки, чтобы ничто не отвлекало от чтения. Полный список первоисточников, интерактивные карты и свежие правки доступны на blinov.monster.", is_html=False)}</p>'
    )
    manifest_items.append(("colophon", "colophon.xhtml", "application/xhtml+xml", ""))
    spine_ids.append("colophon")
    files_to_write.append(("OEBPS/colophon.xhtml", xhtml_wrap("О книге", col_html).encode("utf-8")))

    # Build chapters & nav structures
    nav_ol: list[str] = []
    toc_html_parts: list[str] = []
    ncx_points: list[str] = []
    play_order = 1

    def next_po() -> int:
        nonlocal play_order
        play_order += 1
        return play_order

    for p_idx, part in enumerate(parts, 1):
        part_file = f"part-{p_idx}.xhtml"
        part_id = f"part-{p_idx}"
        part_body = (
            f'<div class="part-page">'
            f'<p class="part-kicker">Часть {p_idx}</p>'
            f'<h1>{html.escape(part.title)}</h1>'
            f'{md_to_html(rewrite_links_in_md(part.intro_md, by_id, 1, "epub", epub_hrefs), [], part_id, for_epub=True) if part.intro_md else ""}'
            f'</div>'
        )
        manifest_items.append((part_id, part_file, "application/xhtml+xml", ""))
        spine_ids.append(part_id)
        files_to_write.append((f"OEBPS/{part_file}", xhtml_wrap(f"Часть {p_idx}. {part.title}", part_body).encode("utf-8")))

        part_label = f"Часть {p_idx}. {part.title}"
        sub_nav: list[str] = []
        sub_ncx: list[str] = []
        po_part = next_po()

        for c_idx, ch in enumerate(part.chapters, 1):
            ch_file = f"sec-{p_idx}-{c_idx}.xhtml"
            ch_id = f"sec-{p_idx}-{c_idx}"
            ch_badge = "Курс" if ch.kind == "course" else ("Серия" if ch.kind == "series" else "Раздел")
            ch_img_html = ""
            if ch.cover_path and ch.cover_path in cover_jpg_map:
                ih = add_image(cover_jpg_map[ch.cover_path], "image/jpeg")
                ch_img_html = f'<figure class="cover-fig"><img src="{ih}" alt="{html.escape(ch.title)}" /></figure>'
            ch_links = "\n".join(
                f'<li><a href="{art_files[a.id]}">{html.escape((f"{a.series_part}. " if a.series_part else "") + a.title)}</a></li>'
                for a in ch.articles
            )
            ch_body = (
                f'<p class="eyebrow">{ch_badge}</p>'
                f'<h1>{html.escape(ch.title)}</h1>'
                f'{ch_img_html}'
                f'{md_to_html(rewrite_links_in_md(ch.intro_md, by_id, 1, "epub", epub_hrefs), [], ch_id, for_epub=True) if ch.intro_md else ""}'
                f'<ol>{ch_links}</ol>'
            )
            manifest_items.append((ch_id, ch_file, "application/xhtml+xml", ""))
            spine_ids.append(ch_id)
            files_to_write.append((f"OEBPS/{ch_file}", xhtml_wrap(ch.title, ch_body).encode("utf-8")))

            art_nav: list[str] = []
            art_ncx: list[str] = []
            po_ch = next_po()

            for art in ch.articles:
                af = art_files[art.id]
                aid_safe = art.anchor_id
                prefix = f"{art.series_part}. " if art.series_part is not None else ""
                meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
                if art.series_part is not None and art.series_total is not None:
                    meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")
                eyebrow = f"{art.section_title} - Мифы" if art.myth and art.section_title != "Мифы" else art.section_title

                cov_html = ""
                if art.cover_path and art.cover_path in cover_jpg_map:
                    ih = add_image(cover_jpg_map[art.cover_path], "image/jpeg")
                    cov_html = f'<figure class="cover-fig"><img src="{ih}" alt="Обложка: {html.escape(art.title)}" /></figure>'

                def epub_img_resolver(src: str) -> str:
                    if src.startswith("/"):
                        local = PUBLIC_DIR / src.lstrip("/")
                        if local.exists():
                            mt = "image/png" if local.suffix.lower() == ".png" else "image/jpeg"
                            return add_image(str(local), mt)
                    return src

                clean_md = clean_book_prose(art.body_md, art.sources)
                body_md_rw = rewrite_links_in_md(clean_md, by_id, 1, "epub", epub_hrefs, strip_external_links=True)
                content_html = md_to_html(body_md_rw, [], aid_safe, for_epub=True, img_resolver=epub_img_resolver)
                note_html = (
                    f'<p class="note-box">{html.escape(art.interactive_note)} (blinov.monster).</p>'
                    if art.interactive_note
                    else ""
                )

                art_xhtml = (
                    f'<p class="eyebrow">{html.escape(eyebrow)}</p>'
                    f'<h1>{html.escape(prefix + art.title)}</h1>'
                    f'<p class="meta">{" - ".join(html.escape(b) for b in meta_bits)}</p>'
                    f'{cov_html}{note_html}{content_html}'
                )
                manifest_items.append((aid_safe, af, "application/xhtml+xml", ""))
                spine_ids.append(aid_safe)
                files_to_write.append((f"OEBPS/{af}", xhtml_wrap(art.title, art_xhtml).encode("utf-8")))

                po_art = next_po()
                art_nav.append(f'<li><a href="{af}">{html.escape(prefix + art.title)}</a></li>')
                art_ncx.append(
                    f'<navPoint id="np-{po_art}" playOrder="{po_art}">'
                    f'<navLabel><text>{html.escape(prefix + art.title)}</text></navLabel>'
                    f'<content src="{af}"/></navPoint>'
                )

            sub_nav.append(f'<li><a href="{ch_file}">{html.escape(ch.title)} ({len(ch.articles)})</a><ol>{"".join(art_nav)}</ol></li>')
            sub_ncx.append(
                f'<navPoint id="np-{po_ch}" playOrder="{po_ch}">'
                f'<navLabel><text>{html.escape(ch.title)}</text></navLabel>'
                f'<content src="{ch_file}"/>{"".join(art_ncx)}</navPoint>'
            )

        nav_ol.append(f'<li><a href="{part_file}">{html.escape(part_label)}</a><ol>{"".join(sub_nav)}</ol></li>')
        ncx_points.append(
            f'<navPoint id="np-{po_part}" playOrder="{po_part}">'
            f'<navLabel><text>{html.escape(part_label)}</text></navLabel>'
            f'<content src="{part_file}"/>{"".join(sub_ncx)}</navPoint>'
        )

    if myths:
        myth_lis = "\n".join(
            f'<li><a href="{art_files[m.id]}">{html.escape(m.title)}</a> ({html.escape(m.date_str)})</li>'
            for m in myths
        )
        manifest_items.append(("myths", "myths.xhtml", "application/xhtml+xml", ""))
        spine_ids.append("myths")
        files_to_write.append(("OEBPS/myths.xhtml", xhtml_wrap("Указатель разборов мифов", f"<h1>Указатель разборов мифов</h1><ul>{myth_lis}</ul>").encode("utf-8")))
        nav_ol.append(f'<li><a href="myths.xhtml">Указатель разборов мифов ({len(myths)})</a></li>')
        po_m = next_po()
        ncx_points.append(
            f'<navPoint id="np-{po_m}" playOrder="{po_m}">'
            f'<navLabel><text>Указатель разборов мифов</text></navLabel>'
            f'<content src="myths.xhtml"/></navPoint>'
        )

    # Closing page: About the author & edition
    about_html = (
        '<p class="eyebrow">Об издании</p>'
        '<h1>Об авторе и книге</h1>'
        + "".join(f"<p>{html.escape(apply_ru_typography(para, is_html=False))}</p>" for para in BOOK_AUTHOR_BIO)
        + '<hr />'
        + f'<p class="meta">blinov.monster - Редакция: {html.escape(edition_date_ru)} - Лицензия MIT - {html.escape(BOOK_AUTHOR)}, {edition_date[:4]}</p>'
    )
    manifest_items.append(("about", "about.xhtml", "application/xhtml+xml", ""))
    spine_ids.append("about")
    files_to_write.append(("OEBPS/about.xhtml", xhtml_wrap("Об авторе и книге", about_html).encode("utf-8")))
    nav_ol.append('<li><a href="about.xhtml">Об авторе и книге</a></li>')
    po_about = next_po()
    ncx_points.append(
        f'<navPoint id="np-{po_about}" playOrder="{po_about}">'
        '<navLabel><text>Об авторе и книге</text></navLabel>'
        '<content src="about.xhtml"/></navPoint>'
    )

    # nav.xhtml (EPUB 3) + inline HTML TOC
    nav_xhtml = xhtml_wrap(
        "Оглавление",
        f'<nav epub:type="toc" id="toc"><h1>Оглавление</h1><ol class="toc-list">{"".join(nav_ol)}</ol></nav>',
    )
    manifest_items.append(("nav", "nav.xhtml", "application/xhtml+xml", "nav"))
    # Put TOC right after colophon in spine so readers see it immediately
    spine_ids.insert(2, "nav")
    files_to_write.append(("OEBPS/nav.xhtml", nav_xhtml.encode("utf-8")))

    # toc.ncx (EPUB 2 compatibility)
    ncx_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        f'<head><meta name="dtb:uid" content="urn:uuid:{book_uuid}" /><meta name="dtb:depth" content="3" /></head>\n'
        f'<docTitle><text>{html.escape(BOOK_TITLE)}</text></docTitle>\n'
        f'<navMap>{"".join(ncx_points)}</navMap>\n'
        '</ncx>\n'
    )
    manifest_items.append(("ncx", "toc.ncx", "application/x-dtbncx+xml", ""))
    files_to_write.append(("OEBPS/toc.ncx", ncx_xml.encode("utf-8")))

    # content.opf
    manifest_xml = "\n".join(
        f'  <item id="{i}" href="{h}" media-type="{mt}"' + (f' properties="{pr}"' if pr else "") + " />"
        for i, h, mt, pr in manifest_items
    )
    spine_xml = "\n".join(f'  <itemref idref="{sid}" />' for sid in spine_ids)
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    opf_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="ru">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'  <dc:identifier id="uid">urn:uuid:{book_uuid}</dc:identifier>\n'
        f'  <dc:title>{html.escape(BOOK_TITLE)}</dc:title>\n'
        f'  <dc:creator>{html.escape(BOOK_AUTHOR)}</dc:creator>\n'
        '  <dc:language>ru</dc:language>\n'
        f'  <dc:description>{html.escape(BOOK_SUBTITLE)}</dc:description>\n'
        f'  <meta property="dcterms:modified">{modified}</meta>\n'
        f'  <meta name="cover" content="{cov_item_id}" />\n'
        '</metadata>\n'
        f'<manifest>\n{manifest_xml}\n</manifest>\n'
        f'<spine toc="ncx">\n{spine_xml}\n</spine>\n'
        '</package>\n'
    )
    files_to_write.append(("OEBPS/content.opf", opf_xml.encode("utf-8")))

    container_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml" /></rootfiles>\n'
        '</container>\n'
    )

    tmp = out_path.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml.encode("utf-8"))
        for name, data in files_to_write:
            zf.writestr(name, data)
    tmp.replace(out_path)
    return out_path.stat().st_size


# ---------------------------------------------------------------------------
# Output 3: FB2.zip (FictionBook 2.0)
# ---------------------------------------------------------------------------
def xml_esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fb2_inline_from_html(frag: str, art_anchor: str, valid_nums: set[int]) -> str:
    # Convert small subset of HTML inline markup into valid FB2 inline XML
    frag = re.sub(r"<br\s*/?>", " ", frag)
    frag = re.sub(r"</?span[^>]*>", "", frag)
    frag = re.sub(r"<strong>([\s\S]*?)</strong>", lambda m: f"<strong>{m.group(1)}</strong>", frag)
    frag = re.sub(r"<b>([\s\S]*?)</b>", lambda m: f"<strong>{m.group(1)}</strong>", frag)
    frag = re.sub(r"<em>([\s\S]*?)</em>", lambda m: f"<emphasis>{m.group(1)}</emphasis>", frag)
    frag = re.sub(r"<i>([\s\S]*?)</i>", lambda m: f"<emphasis>{m.group(1)}</emphasis>", frag)
    frag = re.sub(r"<code>([\s\S]*?)</code>", lambda m: f"<code>{m.group(1)}</code>", frag)
    frag = re.sub(r"<del>([\s\S]*?)</del>", lambda m: f"<strikethrough>{m.group(1)}</strikethrough>", frag)

    def repl_a(m: re.Match[str]) -> str:
        href = m.group(1)
        inner = re.sub(r"<[^>]+>", "", m.group(2))
        if href.startswith("#src-"):
            return f'<a l:href="#n-{href[5:]}" type="note">{inner}</a>'
        if href.startswith("#art-"):
            return f'<a l:href="{xml_esc(href)}">{xml_esc(html.unescape(inner))}</a>'
        return f'<a l:href="{xml_esc(href)}">{xml_esc(html.unescape(inner))}</a>'

    frag = re.sub(r'<a\s+[^>]*href="([^"]+)"[^>]*>([\s\S]*?)</a>', repl_a, frag)
    # Strip any remaining unknown tags while keeping valid FB2 inline tags
    allowed = {"strong", "emphasis", "code", "strikethrough", "a", "sup", "sub"}

    def filter_tag(m: re.Match[str]) -> str:
        raw = m.group(0)
        name_m = re.match(r"^</?([a-zA-Z0-9]+)", raw)
        if name_m and name_m.group(1) in allowed:
            return raw
        return ""

    frag = re.sub(r"<[^>]+>", filter_tag, frag)
    # Decode HTML entities then re-escape safely outside tags
    parts = re.split(r"(<[^>]+>)", frag)
    out: list[str] = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)
        else:
            txt = xml_esc(apply_ru_typography(html.unescape(part), is_html=False))
            if valid_nums:
                txt = re.sub(
                    r"\[(\d+)\]",
                    lambda m: f'<a l:href="#n-{art_anchor}-{m.group(1)}" type="note">[{m.group(1)}]</a>'
                    if int(m.group(1)) in valid_nums
                    else m.group(0),
                    txt,
                )
            out.append(txt)
    return "".join(out)


def md_to_fb2_blocks(md_text: str, art_anchor: str, sources: list[SourceRef], bin_resolver: Any) -> str:
    valid_nums = {s.num for s in sources}
    blocks: list[str] = []
    lines = md_text.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()
        if not stripped:
            i += 1
            continue
        fm = FENCE_RE.match(ln)
        if fm:
            marker = fm.group(1)
            i += 1
            code_lines: list[str] = []
            while i < len(lines):
                em = FENCE_RE.match(lines[i])
                if em and em.group(1).startswith(marker[0]) and len(em.group(1)) >= len(marker) and not em.group(2).strip():
                    i += 1
                    break
                code_lines.append(lines[i])
                i += 1
            blocks.append("<empty-line/>")
            for cl in code_lines:
                blocks.append(f"<p><code>{xml_esc(cl) if cl else ' '}</code></p>")
            blocks.append("<empty-line/>")
            continue
        if stripped.startswith("#"):
            text = re.sub(r"^#{1,6}\s+", "", stripped)
            blocks.append(f"<subtitle>{fb2_inline_from_html(markdown.markdown(text)[3:-4], art_anchor, valid_nums)}</subtitle>")
            i += 1
            continue
        im = IMG_MD_RE.fullmatch(stripped)
        if im:
            bid = bin_resolver(im.group(2))
            if bid:
                blocks.append(f'<image l:href="#{bid}"/>')
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tbl = ["<table>"]
            tbl.append("<tr>" + "".join(f"<th>{fb2_inline_from_html(c, art_anchor, set())}</th>" for c in header) + "</tr>")
            for r in rows:
                tbl.append("<tr>" + "".join(f"<td>{fb2_inline_from_html(c, art_anchor, valid_nums)}</td>" for c in r) + "</tr>")
            tbl.append("</table>")
            blocks.append("".join(tbl))
            continue
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            inner_html = markdown.markdown(" ".join(q_lines)).strip()
            inner_html = re.sub(r"^<p>|</p>$", "", inner_html)
            blocks.append(f"<cite><p>{fb2_inline_from_html(inner_html, art_anchor, valid_nums)}</p></cite>")
            continue
        if re.match(r"^(?:[-*+]|\d+\.)\s+", stripped):
            while i < len(lines) and re.match(r"^\s*(?:[-*+]|\d+\.)\s+", lines[i]):
                item_raw = re.sub(r"^\s*([-*+]|\d+\.)\s+", r"\1 ", lines[i]).strip()
                item_raw = re.sub(r"^[-*+]\s+", "- ", item_raw)
                inner_html = markdown.markdown(item_raw).strip()
                inner_html = re.sub(r"^<p>|</p>$|^<(?:ul|ol)><li>|</li></(?:ul|ol)>$", "", inner_html)
                blocks.append(f"<p>{fb2_inline_from_html(inner_html, art_anchor, valid_nums)}</p>")
                i += 1
            continue
        if re.match(r"^[-*_]{3,}$", stripped):
            blocks.append("<empty-line/>")
            i += 1
            continue
        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "|", ">", "```", "~~~")) or re.match(r"^(?:[-*+]|\d+\.)\s+", nxt) or IMG_MD_RE.fullmatch(nxt):
                break
            p_lines.append(nxt)
            i += 1
        inner_html = markdown.markdown(" ".join(p_lines)).strip()
        inner_html = re.sub(r"^<p>|</p>$", "", inner_html)
        blocks.append(f"<p>{fb2_inline_from_html(inner_html, art_anchor, valid_nums)}</p>")
    return "\n".join(blocks)


def build_fb2_zip(
    parts: list[BookPart],
    by_id: dict[str, Article],
    myths: list[Article],
    series_count: int,
    cover_jpg_map: dict[str, str],
    book_cover_jpg: Path,
    out_path: Path,
    edition_date: str,
) -> int:
    binaries: dict[str, tuple[str, bytes]] = {}

    def register_binary(local_path: str, mime: str) -> str:
        digest = hashlib.sha256(local_path.encode("utf-8")).hexdigest()[:12]
        ext = "png" if mime == "image/png" else "jpg"
        bid = f"img-{digest}.{ext}"
        if bid not in binaries:
            binaries[bid] = (mime, Path(local_path).read_bytes())
        return bid

    book_cov_id = register_binary(str(book_cover_jpg), "image/jpeg")
    total_arts = len(by_id)
    total_min = sum(a.minutes for a in by_id.values())
    doc_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{SITE_URL}/fb2/{edition_date}"))

    body_sections: list[str] = []
    notes_sections: list[str] = []

    for p_idx, part in enumerate(parts, 1):
        ch_xmls: list[str] = []
        for ch in part.chapters:
            art_xmls: list[str] = []
            for art in ch.articles:
                prefix = f"{art.series_part}. " if art.series_part is not None else ""
                meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
                if art.series_part is not None and art.series_total is not None:
                    meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")
                if art.myth:
                    meta_bits.insert(0, "Мифы")

                cov_tag = ""
                if art.cover_path and art.cover_path in cover_jpg_map:
                    cid = register_binary(cover_jpg_map[art.cover_path], "image/jpeg")
                    cov_tag = f'<image l:href="#{cid}"/>'

                def fb2_bin_resolver(src: str) -> str | None:
                    if src.startswith("/"):
                        local = PUBLIC_DIR / src.lstrip("/")
                        if local.exists():
                            mt = "image/png" if local.suffix.lower() == ".png" else "image/jpeg"
                            return register_binary(str(local), mt)
                    return None

                note_tag = (
                    f'<cite><p>{xml_esc(art.interactive_note)} (blinov.monster).</p></cite>'
                    if art.interactive_note
                    else ""
                )
                clean_md = clean_book_prose(art.body_md, art.sources)
                md_rw = rewrite_links_in_md(clean_md, by_id, 1, "fb2", strip_external_links=True)
                blocks_xml = md_to_fb2_blocks(md_rw, art.anchor_id, [], fb2_bin_resolver)
                art_xmls.append(
                    f'<section id="{art.anchor_id}">'
                    f'<title><p>{xml_esc(prefix + art.title)}</p></title>'
                    f'<subtitle>{xml_esc(" - ".join(meta_bits))}</subtitle>'
                    f'{cov_tag}{note_tag}{blocks_xml}'
                    f'</section>'
                )
            ch_cov = ""
            if ch.cover_path and ch.cover_path in cover_jpg_map:
                cid = register_binary(cover_jpg_map[ch.cover_path], "image/jpeg")
                ch_cov = f'<image l:href="#{cid}"/>'
            ch_xmls.append(
                f'<section id="{ch.anchor_id}">'
                f'<title><p>{xml_esc(ch.title)}</p></title>'
                f'{ch_cov}'
                f'{"".join(art_xmls)}'
                f'</section>'
            )
        body_sections.append(
            f'<section id="{part.anchor_id}">'
            f'<title><p>Часть {p_idx}. {xml_esc(part.title)}</p></title>'
            f'{"".join(ch_xmls)}'
            f'</section>'
        )

    if myths:
        myth_ps = "\n".join(
            f'<p><a l:href="#{m.anchor_id}">{xml_esc(m.title)}</a> - {xml_esc(m.date_str)}</p>'
            for m in myths
        )
        body_sections.append(f'<section id="index-myths"><title><p>Указатель разборов мифов</p></title>{myth_ps}</section>')

    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))
    about_ps = "".join(f"<p>{xml_esc(apply_ru_typography(para, is_html=False))}</p>" for para in BOOK_AUTHOR_BIO)
    body_sections.append(
        '<section id="about-edition"><title><p>Об авторе и книге</p></title>'
        f'{about_ps}'
        f'<p>blinov.monster - Редакция: {xml_esc(edition_date_ru)} - Лицензия MIT - {xml_esc(BOOK_AUTHOR)}, {edition_date[:4]}</p>'
        '</section>'
    )

    bin_xml = "\n".join(
        f'<binary id="{bid}" content-type="{mime}">{base64.b64encode(data).decode("ascii")}</binary>'
        for bid, (mime, data) in binaries.items()
    )
    annotation = (
        f"{BOOK_TAGLINE}. Редакция: {edition_date_ru}. "
        f"{total_arts} {plural_ru(total_arts, 'статья', 'статьи', 'статей')}, "
        f"{series_count} {plural_ru(series_count, 'серия', 'серии', 'серий')}, "
        f"{format_total_time_ru(total_min)} чтения. {SITE_URL}"
    )
    notes_xml = (
        f'<body name="notes"><title><p>Источники</p></title>\n{"".join(notes_sections)}\n</body>\n'
        if notes_sections
        else ""
    )
    fb2_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">\n'
        '<description><title-info>'
        '<genre>science</genre>'
        '<author><first-name>Александр</first-name><last-name>Блинов</last-name></author>'
        f'<book-title>{xml_esc(BOOK_TITLE)}</book-title>'
        f'<annotation><p>{xml_esc(annotation)}</p></annotation>'
        f'<date value="{edition_date}">{edition_date}</date>'
        f'<coverpage><image l:href="#{book_cov_id}"/></coverpage>'
        '<lang>ru</lang>'
        '</title-info>'
        '<document-info>'
        '<author><first-name>Александр</first-name><last-name>Блинов</last-name></author>'
        '<program-used>blinov.monster build-books.py</program-used>'
        f'<date value="{edition_date}">{edition_date}</date>'
        f'<id>{doc_id}</id><version>2.0</version>'
        '</document-info></description>\n'
        f'<body><title><p>{xml_esc(BOOK_TITLE)}</p></title>\n{"".join(body_sections)}\n</body>\n'
        f'{notes_xml}'
        f'{bin_xml}\n'
        '</FictionBook>\n'
    )
    # Validate strict XML before zipping
    ET.fromstring(fb2_xml.encode("utf-8"))
    tmp = out_path.with_suffix(".tmp.zip")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("blinov-blog.fb2", fb2_xml.encode("utf-8"))
    tmp.replace(out_path)
    return out_path.stat().st_size


# ---------------------------------------------------------------------------
# Output 4: Editorial PDF (WeasyPrint parallel chunks + PyMuPDF merge)
# ---------------------------------------------------------------------------
def pdf_base_css() -> str:
    return f"""
{font_css_block()}
@page {{
  size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm;
  margin: {PDF_MARGIN_TOP_MM}mm {PDF_MARGIN_SIDE_MM}mm {PDF_MARGIN_BOTTOM_MM}mm;
  background: #fcfbfa;
}}
@page opener {{
  size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm;
  margin: 0;
  background: #f7f4ec;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  font-family: {FONT_SERIF};
  font-size: 9.4pt;
  line-height: 1.54;
  color: #242320;
}}
a {{ color: inherit; text-decoration: none; }}
.part-opener {{
  page: opener;
  break-before: page;
  break-after: page;
  position: relative;
  width: {PDF_TRIM_W_MM}mm;
  height: {PDF_TRIM_H_MM}mm;
  background: #f7f4ec;
  padding: 28mm 20mm 22mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.part-opener:first-child {{ break-before: auto; }}
.part-kicker {{ font: 700 9.5pt {FONT_MONO}; color: #c96a4a; letter-spacing: 0.08em; text-transform: uppercase; margin: 0 0 6mm; }}
.part-title {{ font: 700 28pt/1.12 {FONT_SERIF}; color: #2b3542; margin: 0 0 6mm; text-align: left; hyphens: none; }}
.part-intro {{ font: 400 10.5pt/1.54 {FONT_SANS}; color: #55524b; margin: 0; max-width: 122mm; text-align: left; hyphens: none; }}
.part-list {{ border-top: 0.7pt solid #d6cebc; padding-top: 5.5mm; font: 400 8.8pt/1.48 {FONT_SANS}; color: #4d4942; text-align: left; hyphens: none; }}
.part-toc-row {{ margin: 1.2mm 0; }}
.part-toc-row a {{ display: flex; align-items: baseline; gap: 3pt; color: #2b3542; text-decoration: none; }}
.part-toc-row .t-num {{ flex: 0 0 auto; min-width: 9mm; text-align: right; font: 400 7.8pt {FONT_MONO}; color: #6b6860; }}
.part-toc-row .t-lbl {{ flex: 0 1 auto; }}
.part-toc-row .t-dots {{ flex: 1 1 8mm; border-bottom: 0.5pt dotted #cbc3b2; margin: 0 1.5pt; transform: translateY(-1.5pt); }}
.part-toc-count {{ color: #6b6860; font-size: 7.9pt; }}
.part-bar {{ position: absolute; left: 0; right: 0; bottom: 0; height: 4mm; background: #c96a4a; }}
.ch-opener {{
  padding-top: 6mm;
  margin-bottom: 5mm;
  border-bottom: 0.8pt solid #e7e3da;
  padding-bottom: 4.5mm;
}}
.ch-kicker {{ font: 600 7.6pt {FONT_SANS}; color: #6b6860; text-transform: uppercase; letter-spacing: 0.06em; margin: 0 0 2mm; text-align: left; hyphens: none; }}
.ch-title {{ font: 700 18pt/1.2 {FONT_SERIF}; color: #141413; margin: 0 0 3mm; text-align: left; hyphens: none; }}
.ch-cover {{ margin: 4mm 0; }}
.ch-cover img {{ display: block; width: 100%; max-height: 68mm; object-fit: contain; border-radius: 5pt; border: 0.6pt solid #e7e3da; background: #f7f4ec; }}
.ch-intro {{ font: 400 9.4pt/1.52 {FONT_SANS}; color: #55524b; margin: 2mm 0 0; text-align: left; hyphens: none; }}
.ch-list {{ text-align: left; hyphens: none; }}
.ch-toc-row {{ margin: 0.75mm 0; }}
.ch-toc-row a {{ display: flex; align-items: baseline; gap: 3pt; font: 400 8.1pt/1.38 {FONT_SANS}; color: #242320; text-decoration: none; }}
.ch-toc-row .t-lbl {{ flex: 0 1 auto; }}
.ch-toc-row .t-dots {{ flex: 1 1 8mm; border-bottom: 0.5pt dotted #d2cbbe; margin: 0 1.5pt; transform: translateY(-1.5pt); }}
.ch-toc-row .t-num {{ flex: 0 0 auto; min-width: 9mm; text-align: right; font: 400 7.2pt {FONT_MONO}; color: #6b6860; }}
.part-group-h {{ font: 600 9.4pt {FONT_SANS}; color: #2d6a4f; margin: 5mm 0 1.8mm; break-after: avoid; text-align: left; hyphens: none; }}
.back-colophon {{
  page: opener;
  position: relative;
  width: {PDF_TRIM_W_MM}mm;
  height: {PDF_TRIM_H_MM}mm;
  background: #f7f4ec;
  padding: 16mm;
  display: flex;
  flex-direction: column;
}}
.back-frame {{
  flex: 1 1 auto;
  border: 0.75pt solid #d6cebc;
  border-radius: 3mm;
  padding: 14mm 14mm 12mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.back-top {{ display: flex; align-items: center; gap: 4.5mm; }}
.back-brand {{ font: 700 9.5pt {FONT_MONO}; color: #2b3542; letter-spacing: 0.03em; }}
.back-body {{ margin: auto 0; max-width: 118mm; }}
.back-body .back-kicker {{ font: 700 8pt {FONT_MONO}; color: #c96a4a; letter-spacing: 0.08em; text-transform: uppercase; margin: 0 0 4mm; text-align: left; }}
.back-title {{ font: 700 20pt/1.18 {FONT_SERIF}; color: #2b3542; margin: 0 0 6mm; text-align: left; hyphens: none; }}
.back-body p {{ font: 400 9.6pt/1.58 {FONT_SANS}; color: #4d4942; margin: 0 0 4mm; text-align: left; hyphens: none; }}
.back-meta {{ border-top: 0.7pt solid #d6cebc; padding-top: 5mm; font: 400 8.1pt/1.62 {FONT_MONO}; color: #6b6860; text-align: left; }}
.back-meta strong {{ color: #2b3542; font-weight: 700; }}
article.entry {{
  break-before: page;
}}
.entry-eyebrow {{ margin: 0 0 2.5mm; font: 600 7.4pt {FONT_SANS}; text-align: left; hyphens: none; }}
.pill {{
  display: inline-block;
  padding: 1pt 6pt;
  border-radius: 999pt;
  margin-right: 4pt;
}}
.eyebrow-path {{ color: #6b6860; font-weight: 500; }}
h1.entry-title {{
  font: 700 16pt/1.22 {FONT_SERIF};
  color: #141413;
  margin: 0 0 2.5mm;
  break-after: avoid;
  text-align: left;
  hyphens: none;
}}
.entry-meta {{
  font: 400 8pt {FONT_SANS};
  color: #6b6860;
  margin: 0 0 4.5mm;
  padding-bottom: 3mm;
  border-bottom: 0.6pt solid #e7e3da;
  text-align: left;
  hyphens: none;
}}
figure.entry-cover {{
  margin: 0 0 5mm;
  padding: 0;
  border-radius: 5pt;
  overflow: hidden;
  border: 0.6pt solid #e7e3da;
  background: #f7f4ec;
  break-inside: avoid;
}}
figure.entry-cover img {{
  display: block;
  width: 100%;
  max-height: 70mm;
  object-fit: contain;
}}
.note-box {{
  background: #f7f4ec;
  border-left: 2.2pt solid #c96a4a;
  padding: 2.5mm 3.5mm;
  margin: 0 0 4mm;
  font: 400 8.2pt/1.45 {FONT_SANS};
  color: #4d4942;
  break-inside: avoid;
  text-align: left;
  hyphens: none;
}}
.prose p {{
  margin: 0 0 2.8mm;
  orphans: 3;
  widows: 3;
  text-align: justify;
  hyphens: auto;
  hyphenate-character: "-";
  hyphenate-limit-chars: 6 3 3;
  hyphenate-limit-lines: 2;
}}
.prose h2 {{ font: 700 11.8pt/1.28 {FONT_SERIF}; color: #141413; margin: 5.5mm 0 2.2mm; break-after: avoid; text-align: left; hyphens: none; }}
.prose h3 {{ font: 700 10.3pt/1.3 {FONT_SERIF}; color: #141413; margin: 4.5mm 0 1.8mm; break-after: avoid; text-align: left; hyphens: none; }}
.prose h4 {{ font: 600 9.6pt/1.3 {FONT_SANS}; color: #242320; margin: 4mm 0 1.6mm; break-after: avoid; text-align: left; hyphens: none; }}
.prose ul, .prose ol {{ margin: 0 0 3mm; padding-left: 5.5mm; }}
.prose li {{
  margin-bottom: 1.2mm;
  text-align: justify;
  hyphens: auto;
  hyphenate-character: "-";
  hyphenate-limit-chars: 6 3 3;
  hyphenate-limit-lines: 2;
}}
.prose hr {{
  border: 0;
  border-top: 0.75pt solid #d6cebc;
  width: 34mm;
  margin: 5.5mm auto;
}}
.prose blockquote {{
  margin: 3.5mm 0;
  padding: 2.2mm 3.5mm;
  border-left: 2pt solid #c96a4a;
  background: #f8f5ee;
  border-radius: 0 3pt 3pt 0;
  color: #3d3a34;
  break-inside: avoid;
}}
.prose blockquote p {{ margin: 0 0 1.6mm; }}
.prose blockquote p:last-child {{ margin-bottom: 0; }}
.prose pre {{
  background: #24292e;
  color: #e1e4e8;
  font: 400 7.4pt/1.45 {FONT_MONO};
  padding: 3mm 3.5mm;
  border-radius: 4pt;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 3.2mm 0;
  break-inside: avoid;
  text-align: left;
  hyphens: none;
}}
.prose code {{
  font-family: {FONT_MONO};
  font-size: 0.83em;
  background: #f4f1ea;
  border: 0.35pt solid #e5dfd1;
  padding: 0.35pt 1.6pt;
  border-radius: 2pt;
  hyphens: none;
}}
.prose pre code {{ background: transparent; border: 0; padding: 0; font-size: inherit; }}
.prose table {{
  width: 100%;
  border-collapse: collapse;
  margin: 3.5mm 0;
  font: 400 8pt/1.38 {FONT_SANS};
  break-inside: avoid;
  text-align: left;
  hyphens: none;
}}
.prose th, .prose td {{
  border: 0.6pt solid #ddd7ca;
  padding: 1.6mm 2.2mm;
  text-align: left;
  vertical-align: top;
  hyphens: none;
}}
.prose th {{ background: #f4f1ea; font-weight: 600; color: #141413; }}
.prose img {{ max-width: 100%; height: auto; border-radius: 4pt; margin: 2mm 0; }}
.prose a.ref {{
  font: 500 6.7pt {FONT_MONO};
  color: #575249;
  background: #f1ede4;
  border: 0.5pt solid #ddd7ca;
  border-radius: 2pt;
  padding: 0 2pt;
  vertical-align: super;
  margin-left: 1pt;
  text-decoration: none;
}}
.entry-sources {{
  margin-top: 5.5mm;
  padding-top: 3mm;
  border-top: 0.6pt solid #e7e3da;
  font: 400 7.4pt/1.42 {FONT_SANS};
  color: #55524b;
}}
.entry-sources h2 {{
  font: 600 8pt {FONT_SANS};
  color: #141413;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin: 0 0 2mm;
}}
.entry-sources ol {{ margin: 0; padding-left: 4.5mm; }}
.entry-sources li {{ margin-bottom: 1.2mm; overflow-wrap: anywhere; }}
.entry-sources a {{ color: #2d6a4f; }}
.entry-sources .src-url {{ color: #6b6860; font-family: {FONT_MONO}; font-size: 6.5pt; display: block; }}
"""


def _render_pdf_chunk_worker(payload: dict[str, Any]) -> dict[str, Any]:
    import weasyprint

    cache_file = Path(payload["cache_file"])
    meta_file = cache_file.with_suffix(".json")
    if cache_file.exists() and meta_file.exists():
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        return {"pdf_path": str(cache_file), **meta}

    doc = weasyprint.HTML(string=payload["html"]).render()
    anchors: dict[str, int] = {}
    for p_idx, page in enumerate(doc.pages):
        for name in page.anchors:
            anchors.setdefault(name, p_idx)
    pdf_bytes = doc.write_pdf(optimize_images=True)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_bytes(pdf_bytes)
    meta = {
        "pages": len(doc.pages),
        "anchors": anchors,
        "opener_pages": [anchors[a] for a in payload["opener_anchors"] if a in anchors],
        "chapter_title": payload["chapter_title"],
        "part_title": payload["part_title"],
    }
    meta_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return {"pdf_path": str(cache_file), **meta}


def _render_opener_worker(payload: dict[str, Any]) -> dict[str, Any]:
    import weasyprint

    doc = weasyprint.HTML(string=payload["html"]).render()
    anchors: dict[str, int] = {}
    for p_idx, page in enumerate(doc.pages):
        for name in page.anchors:
            anchors.setdefault(name, p_idx)
    pdf_bytes = doc.write_pdf(optimize_images=True)
    return {
        "key": payload["key"],
        "pdf_bytes": pdf_bytes,
        "pages": len(doc.pages),
        "anchors": anchors,
    }


def render_pdf_book(
    parts: list[BookPart],
    by_id: dict[str, Article],
    myths: list[Article],
    series_count: int,
    cover_jpg_map: dict[str, str],
    book_cover_jpg: Path,
    cache_dir: Path,
    out_path: Path,
    edition_date: str,
    workers: int,
) -> tuple[int, int]:
    import weasyprint

    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))
    css = pdf_base_css()
    css_hash = hashlib.sha256(css.encode("utf-8")).hexdigest()[:12]
    chunks_dir = cache_dir / "pdf_chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)

    def pdf_img_resolver(src: str) -> str:
        if src.startswith("/"):
            local = PUBLIC_DIR / src.lstrip("/")
            if local.exists():
                return local.resolve().as_uri()
        return src

    # 1. Render heavy article batches first (cached independently of opener page numbers)
    art_payloads: list[dict[str, Any]] = []
    # Ordered assembly slots: ("part", p_idx, part), ("ch", p_idx, part, ch), ("arts", slot_idx, part, ch), ("back", ...)
    slots: list[tuple[str, Any]] = []
    art_slot_idx = 0
    MAX_CHUNK_ARTS = 14

    for p_idx, part in enumerate(parts, 1):
        slots.append(("part", (p_idx, part)))
        for ch in part.chapters:
            slots.append(("ch", (p_idx, part, ch)))
            batches = [ch.articles[i:i + MAX_CHUNK_ARTS] for i in range(0, len(ch.articles), MAX_CHUNK_ARTS)]
            for b_idx, batch in enumerate(batches):
                arts_html: list[str] = []
                for art in batch:
                    tone = topic_tone(art.top_section, art.myth)
                    pbg, pink = CHIP_STYLES[tone]
                    pill_txt = "Мифы" if art.myth else section_label(art.top_section)
                    path_tail = ""
                    if art.series_title:
                        path_tail = art.series_title
                    elif art.section_title != pill_txt:
                        path_tail = art.section_title
                    num_pref = f"{art.series_part}. " if art.series_part is not None else ""
                    meta_bits = [art.date_str, f"{art.minutes} {plural_ru(art.minutes, 'минута', 'минуты', 'минут')}"]
                    if art.series_part is not None and art.series_total is not None:
                        meta_bits.insert(0, f"Часть {art.series_part} из {art.series_total}")

                    cov_tag = ""
                    if art.cover_path:
                        cov_file = art.cover_path if art.cover_path.endswith(".svg") else cover_jpg_map[art.cover_path]
                        cov_tag = f'<figure class="entry-cover"><img src="{Path(cov_file).resolve().as_uri()}" alt="" /></figure>'

                    note_tag = (
                        f'<div class="note-box">{html.escape(apply_ru_typography(art.interactive_note, is_html=False))} (blinov.monster).</div>'
                        if art.interactive_note
                        else ""
                    )
                    clean_md = clean_book_prose(art.body_md, art.sources)
                    md_rw = rewrite_links_in_md(clean_md, by_id, 1, "pdf", strip_external_links=True)
                    body_html = md_to_html(md_rw, [], art.anchor_id, img_resolver=pdf_img_resolver)
                    title_typo = apply_ru_typography(num_pref + art.title, is_html=False)

                    arts_html.append(
                        f'<article class="entry" id="{art.anchor_id}">'
                        f'<div class="entry-eyebrow">'
                        f'<span class="pill" style="background:{pbg};color:{pink};">{html.escape(pill_txt)}</span>'
                        f'{f"<span class=\"eyebrow-path\">{html.escape(path_tail)}</span>" if path_tail else ""}'
                        f'</div>'
                        f'<h1 class="entry-title">{html.escape(title_typo)}</h1>'
                        f'<p class="entry-meta">{" - ".join(html.escape(b) for b in meta_bits)}</p>'
                        f'{cov_tag}{note_tag}'
                        f'<div class="prose">{body_html}</div>'
                        f'</article>'
                    )

                ch_html = f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(arts_html)}</body></html>'
                ch_hash = hashlib.sha256((css_hash + ch_html).encode("utf-8")).hexdigest()[:16]
                art_payloads.append({
                    "cache_file": str(chunks_dir / f"art-{ch.anchor_id}-{b_idx}-{ch_hash}.pdf"),
                    "html": ch_html,
                    "opener_anchors": [],
                    "chapter_title": ch.title,
                    "part_title": f"Часть {p_idx}. {part.title}",
                })
                slots.append(("arts", (art_slot_idx, part, ch)))
                art_slot_idx += 1

    print(f"Rendering {len(art_payloads)} PDF article chunks across {workers} workers...")
    with ProcessPoolExecutor(max_workers=max(1, min(workers, len(art_payloads)))) as pool:
        art_results = list(pool.map(_render_pdf_chunk_worker, art_payloads))

    total_arts = len(by_id)
    total_min = sum(a.minutes for a in by_id.values())

    def render_part_opener_html(p_idx: int, part: BookPart, page_fn: Any) -> str:
        ch_rows: list[str] = []
        for ch in part.chapters:
            cn = page_fn(ch.anchor_id)
            cnt = len(ch.articles)
            ch_rows.append(
                f'<div class="part-toc-row"><a href="http://toc.local/p/{cn}">'
                f'<span class="t-lbl">{html.escape(apply_ru_typography(ch.title, is_html=False))} '
                f'<span class="part-toc-count">({cnt})</span></span>'
                f'<span class="t-dots"></span>'
                f'<span class="t-num">{cn}</span></a></div>'
            )
        intro_txt = apply_ru_typography(strip_md_inline(part.intro_md)[:420], is_html=False) if part.intro_md else ""
        return (
            f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'<section class="part-opener" id="{part.anchor_id}">'
            f'<div><p class="part-kicker">Часть {p_idx}</p>'
            f'<h1 class="part-title">{html.escape(apply_ru_typography(part.title, is_html=False))}</h1>'
            f'{f"<p class=\"part-intro\">{html.escape(intro_txt)}</p>" if intro_txt else ""}'
            f'</div>'
            f'<div class="part-list">{"".join(ch_rows)}</div>'
            f'<div class="part-bar"></div>'
            f'</section></body></html>'
        )

    def render_chapter_opener_html(ch: Chapter, page_fn: Any) -> str:
        ch_badge = "Курс" if ch.kind == "course" else ("Серия" if ch.kind == "series" else "Раздел")
        ch_cov_html = ""
        if ch.cover_path:
            cov_file = ch.cover_path if ch.cover_path.endswith(".svg") else cover_jpg_map[ch.cover_path]
            ch_cov_html = f'<div class="ch-cover"><img src="{Path(cov_file).resolve().as_uri()}" alt="" /></div>'
        ch_intro_html = ""
        if ch.intro_md:
            ch_intro_html = (
                f'<div class="ch-intro">'
                f'{md_to_html(rewrite_links_in_md(ch.intro_md, by_id, 2, "pdf", strip_external_links=True), [], ch.anchor_id, img_resolver=pdf_img_resolver)}'
                f'</div>'
            )
        items_html = ""
        if len(ch.articles) > 1:
            items_li: list[str] = []
            prev_pg: str | None = None
            for a in ch.articles:
                if ch.use_part_groups and a.part_group and a.part_group != prev_pg:
                    prev_pg = a.part_group
                    items_li.append(f'<div class="part-group-h">{html.escape(apply_ru_typography(a.part_group, is_html=False))}</div>')
                num_pref = f"{a.series_part}. " if a.series_part is not None else ""
                an = page_fn(a.anchor_id)
                title_typo = apply_ru_typography(num_pref + a.title, is_html=False)
                items_li.append(
                    f'<div class="ch-toc-row"><a href="http://toc.local/art/{a.id}">'
                    f'<span class="t-lbl">{html.escape(title_typo)}</span>'
                    f'<span class="t-dots"></span>'
                    f'<span class="t-num">{an}</span></a></div>'
                )
            items_html = f'<div class="ch-list">{"".join(items_li)}</div>'

        return (
            f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'<section class="ch-opener" id="{ch.anchor_id}">'
            f'<p class="ch-kicker">{ch_badge} - {len(ch.articles)} {plural_ru(len(ch.articles), "статья", "статьи", "статей")}</p>'
            f'<h1 class="ch-title">{html.escape(apply_ru_typography(ch.title, is_html=False))}</h1>'
            f'{ch_cov_html}{ch_intro_html}'
            f'</section>{items_html}</body></html>'
        )

    def render_back_colophon_html() -> str:
        bio_ps = "".join(f"<p>{html.escape(apply_ru_typography(para, is_html=False))}</p>" for para in BOOK_AUTHOR_BIO)
        return (
            f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'<section class="back-colophon" id="back-colophon">'
            f'<div class="back-frame">'
            f'<div class="back-top">{book_monogram_svg(44)}<span class="back-brand">blinov.monster</span></div>'
            f'<div class="back-body">'
            f'<p class="back-kicker">Об авторе и издании</p>'
            f'<h1 class="back-title">{html.escape(BOOK_AUTHOR)}</h1>'
            f'{bio_ps}'
            f'</div>'
            f'<div class="back-meta">'
            f'<strong>{html.escape(BOOK_TITLE)}</strong> - {html.escape(BOOK_TAGLINE)}<br/>'
            f'Редакция: {html.escape(edition_date_ru)} - {total_arts} {plural_ru(total_arts, "статья", "статьи", "статей")} - {series_count} {plural_ru(series_count, "серия", "серии", "серий")}<br/>'
            f'Лицензия MIT - {html.escape(BOOK_AUTHOR)}, {edition_date[:4]} - blinov.monster'
            f'</div>'
            f'</div>'
            f'<div class="part-bar"></div>'
            f'</section></body></html>'
        )

    def render_front_matter(fm_offset: int, page_map: dict[str, int]) -> bytes:
        def pno(anchor: str) -> int:
            return page_map.get(anchor, fm_offset) + 1

        toc_rows: list[str] = []
        for p_idx, part in enumerate(parts, 1):
            pn = pno(part.anchor_id)
            toc_rows.append(
                f'<div class="toc-part"><a href="http://toc.local/p/{pn}">'
                f'<span class="t-lbl">Часть {p_idx}. {html.escape(apply_ru_typography(part.title, is_html=False))}</span>'
                f'<span class="t-dots"></span><span class="t-num">{pn}</span></a></div>'
            )
            for ch in part.chapters:
                cn = pno(ch.anchor_id)
                toc_rows.append(
                    f'<div class="toc-ch"><a href="http://toc.local/p/{cn}">'
                    f'<span class="t-lbl">{html.escape(apply_ru_typography(ch.title, is_html=False))} ({len(ch.articles)})</span>'
                    f'<span class="t-dots"></span><span class="t-num">{cn}</span></a></div>'
                )
                for a in ch.articles:
                    an = pno(a.anchor_id)
                    num_pref = f"{a.series_part}. " if a.series_part is not None else ""
                    toc_rows.append(
                        f'<div class="toc-art"><a href="http://toc.local/p/{an}">'
                        f'<span class="t-lbl">{html.escape(apply_ru_typography(num_pref + a.title, is_html=False))}</span>'
                        f'<span class="t-dots"></span><span class="t-num">{an}</span></a></div>'
                    )

        myth_rows = ""
        if myths:
            m_items = []
            for m in myths:
                mn = pno(m.anchor_id)
                m_items.append(
                    f'<div class="toc-art"><a href="http://toc.local/p/{mn}">'
                    f'<span class="t-lbl">{html.escape(apply_ru_typography(m.title, is_html=False))}</span>'
                    f'<span class="t-dots"></span><span class="t-num">{mn}</span></a></div>'
                )
            myth_rows = f'<h2 class="myth-h" id="index-myths">Указатель разборов мифов ({len(myths)})</h2>{"".join(m_items)}'

        verso_note_1 = apply_ru_typography(
            "Все статьи, серии и обложки собраны в одну офлайн-книгу с кликабельным оглавлением, закладками PDF и началом каждой статьи с новой страницы.",
            is_html=False,
        )
        verso_note_2 = apply_ru_typography(
            "В книжной версии убраны сноски и внешние ссылки, чтобы ничто не отвлекало от чтения. Полный список первоисточников к каждой статье есть на blinov.monster.",
            is_html=False,
        )

        fm_html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
        {font_css_block()}
        @page {{ size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm; margin: 18mm 15mm 20mm; background: #fcfbfa; }}
        @page cover {{ size: {PDF_TRIM_W_MM}mm {PDF_TRIM_H_MM}mm; margin: 0; background: {BOOK_COVER_BG}; }}
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; font-family: {FONT_SANS}; color: #242320; }}
        .cover-wrap {{ page: cover; width: {PDF_TRIM_W_MM}mm; height: {PDF_TRIM_H_MM}mm; overflow: hidden; }}
        .cover-wrap img {{ display: block; width: {PDF_TRIM_W_MM}mm; height: {PDF_TRIM_H_MM}mm; object-fit: cover; }}
        .colophon {{ break-before: page; min-height: 198mm; display: flex; flex-direction: column; justify-content: space-between; padding-top: 8mm; }}
        .colophon-top {{ max-width: 124mm; }}
        .colophon h1 {{ font: 700 18pt/1.2 {FONT_SERIF}; color: #141413; margin: 0 0 7mm; }}
        .colophon p {{ font: 400 9.4pt/1.6 {FONT_SANS}; color: #4d4942; margin: 0 0 3.5mm; }}
        .colophon .stats {{ max-width: 124mm; padding-top: 5.5mm; border-top: 0.7pt solid #d6cebc; font: 400 8.4pt/1.72 {FONT_MONO}; color: #6b6860; }}
        .toc-wrap {{ break-before: page; }}
        .toc-h {{ font: 700 18pt {FONT_SERIF}; color: #141413; margin: 0 0 5mm; padding-bottom: 3mm; border-bottom: 0.8pt solid #d6cebc; }}
        .myth-h {{ break-before: page; font: 700 15pt {FONT_SERIF}; color: #9a3b1f; margin: 0 0 4mm; padding-bottom: 2.5mm; border-bottom: 0.8pt solid #e7e3da; }}
        .toc-part a, .toc-ch a, .toc-art a {{
          display: flex;
          align-items: baseline;
          color: #242320;
          text-decoration: none;
          gap: 3pt;
        }}
        .toc-part {{ margin: 4mm 0 1mm; break-after: avoid; }}
        .toc-part a {{ font: 700 9.4pt/1.35 {FONT_SANS}; color: #141413; }}
        .toc-ch {{ margin: 2.2mm 0 0.7mm 3mm; break-after: avoid; }}
        .toc-ch a {{ font: 600 8.1pt/1.3 {FONT_SANS}; color: #2d6a4f; }}
        .toc-art {{ margin: 0.5mm 0 0.5mm 6mm; }}
        .toc-art a {{ font: 400 7.1pt/1.28 {FONT_SANS}; color: #4d4942; }}
        .t-lbl {{ flex: 0 1 auto; }}
        .t-dots {{ flex: 1 1 8mm; border-bottom: 0.5pt dotted #cbc3b2; margin: 0 1.5pt; transform: translateY(-1.5pt); }}
        .t-num {{ flex: 0 0 auto; min-width: 8mm; text-align: right; font: 400 6.9pt {FONT_MONO}; color: #6b6860; }}
        </style></head><body>
        <div class="cover-wrap"><img src="{book_cover_jpg.resolve().as_uri()}" alt="{html.escape(BOOK_TITLE)}" /></div>
        <section class="colophon">
          <div class="colophon-top">
            <h1>Об издании</h1>
            <p>{html.escape(verso_note_1)}</p>
            <p>{html.escape(verso_note_2)}</p>
          </div>
          <div class="stats">
            Автор: {html.escape(BOOK_AUTHOR)}<br/>
            Объём: {total_arts} {plural_ru(total_arts, 'статья', 'статьи', 'статей')}, {format_total_time_ru(total_min)} чтения<br/>
            Редакция от {html.escape(edition_date_ru)}
          </div>
        </section>
        <section class="toc-wrap">
          <h1 class="toc-h">Оглавление</h1>
          {"".join(toc_rows)}
          {myth_rows}
        </section>
        </body></html>"""
        return weasyprint.HTML(string=fm_html).write_pdf(optimize_images=True)

    def render_openers(page_fn: Any) -> dict[str, dict[str, Any]]:
        reqs: list[dict[str, Any]] = []
        for skind, sdata in slots:
            if skind == "part":
                p_idx, part = sdata
                reqs.append({"key": f"part:{part.anchor_id}", "html": render_part_opener_html(p_idx, part, page_fn)})
            elif skind == "ch":
                _, _, ch = sdata
                reqs.append({"key": f"ch:{ch.anchor_id}", "html": render_chapter_opener_html(ch, page_fn)})
        with ProcessPoolExecutor(max_workers=max(1, min(workers, len(reqs)))) as pool:
            return {r["key"]: r for r in pool.map(_render_opener_worker, reqs)}

    def compute_global_pages(fm_count: int, openers: dict[str, dict[str, Any]]) -> dict[str, int]:
        gmap: dict[str, int] = {}
        cur = fm_count
        for skind, sdata in slots:
            if skind == "part":
                _, part = sdata
                res = openers[f"part:{part.anchor_id}"]
                gmap[part.anchor_id] = cur
                cur += res["pages"]
            elif skind == "ch":
                _, _, ch = sdata
                res = openers[f"ch:{ch.anchor_id}"]
                gmap[ch.anchor_id] = cur
                cur += res["pages"]
            else:
                a_idx, _, _ = sdata
                res = art_results[a_idx]
                for anch, lp in res["anchors"].items():
                    gmap[anch] = cur + lp
                cur += res["pages"]
        return gmap

    # 2. Pass 1: render front matter, all part/chapter openers (placeholder 8888), and back colophon
    print(f"Rendering front matter, {len(parts)} part openers, chapter openers, and back colophon (pass 1)...")
    back_res = _render_opener_worker({"key": "back", "html": render_back_colophon_html()})
    openers_map = render_openers(lambda _: 8888)
    placeholder_map = compute_global_pages(0, openers_map)
    fm_pass1 = render_front_matter(0, placeholder_map)
    d1 = pymupdf.open(stream=fm_pass1, filetype="pdf")
    fm_pages = len(d1)
    d1.close()

    # 3. Pass 2 (+ recalibration if any count shifts): stamp exact global page numbers everywhere
    for _attempt in range(3):
        global_pages = compute_global_pages(fm_pages, openers_map)
        fm_bytes = render_front_matter(fm_pages, global_pages)
        d_fm = pymupdf.open(stream=fm_bytes, filetype="pdf")
        new_fm_pages = len(d_fm)
        d_fm.close()

        openers_new = render_openers(lambda anch, gm=global_pages: gm.get(anch, 0) + 1)
        counts_same = (new_fm_pages == fm_pages) and all(
            openers_new[k]["pages"] == openers_map[k]["pages"] for k in openers_map
        )
        fm_pages = new_fm_pages
        openers_map = openers_new
        if counts_same:
            break
    else:
        global_pages = compute_global_pages(fm_pages, openers_map)
        fm_bytes = render_front_matter(fm_pages, global_pages)

    # 4. Assemble final PDF
    merged = pymupdf.open()
    d_fm = pymupdf.open(stream=fm_bytes, filetype="pdf")
    merged.insert_pdf(d_fm)
    d_fm.close()

    no_header_or_num_pages: set[int] = {0, 1}  # cover + title verso
    suppress_header_only_pages: set[int] = set(range(fm_pages))  # TOC / myths pages
    header_info: dict[int, tuple[str, str]] = {}
    final_global_pages: dict[str, int] = {}

    cur = fm_pages
    for skind, sdata in slots:
        if skind == "part":
            _, part = sdata
            res = openers_map[f"part:{part.anchor_id}"]
            sub = pymupdf.open(stream=res["pdf_bytes"], filetype="pdf")
            merged.insert_pdf(sub)
            sub.close()
            final_global_pages[part.anchor_id] = cur
            for lp in range(res["pages"]):
                no_header_or_num_pages.add(cur + lp)
            cur += res["pages"]
        elif skind == "ch":
            _, _, ch = sdata
            res = openers_map[f"ch:{ch.anchor_id}"]
            sub = pymupdf.open(stream=res["pdf_bytes"], filetype="pdf")
            merged.insert_pdf(sub)
            sub.close()
            final_global_pages[ch.anchor_id] = cur
            for lp in range(res["pages"]):
                suppress_header_only_pages.add(cur + lp)
            cur += res["pages"]
        else:
            a_idx, _, _ = sdata
            res = art_results[a_idx]
            sub = pymupdf.open(res["pdf_path"])
            merged.insert_pdf(sub)
            sub.close()
            for anch, lp in res["anchors"].items():
                final_global_pages[anch] = cur + lp
            for lp in range(res["pages"]):
                header_info[cur + lp] = (res["part_title"], res["chapter_title"])
            cur += res["pages"]

    back_start = cur
    d_back = pymupdf.open(stream=back_res["pdf_bytes"], filetype="pdf")
    merged.insert_pdf(d_back)
    d_back.close()
    for lp in range(back_res["pages"]):
        no_header_or_num_pages.add(back_start + lp)

    # Map article id -> global 0-based page; suppress running header on article start pages
    art_page_by_id = {aid: final_global_pages[art.anchor_id] for aid, art in by_id.items() if art.anchor_id in final_global_pages}
    suppress_header_only_pages.update(art_page_by_id.values())

    # Convert synthetic internal links into native LINK_GOTO
    total_pages = len(merged)
    for pno in range(total_pages):
        page = merged[pno]
        for lk in list(page.get_links()):
            uri = lk.get("uri", "")
            target: int | None = None
            if uri.startswith("http://toc.local/p/"):
                target = int(uri.rsplit("/", 1)[-1]) - 1
            elif uri.startswith("http://toc.local/art/"):
                tid = uri[len("http://toc.local/art/"):]
                target = art_page_by_id.get(tid)
            if target is not None and 0 <= target < total_pages:
                rect = lk["from"]
                page.delete_link(lk)
                page.insert_link({"kind": pymupdf.LINK_GOTO, "from": rect, "page": target})

    # Stamp crisp page numbers & running headers ONLY on article continuation pages
    mono_ttf = ROOT / "node_modules/@expo-google-fonts/jetbrains-mono/400Regular/JetBrainsMono_400Regular.ttf"
    if mono_ttf.exists():
        hdr_font = pymupdf.Font(fontfile=str(mono_ttf))
        side_pt = PDF_MARGIN_SIDE_MM * 72 / 25.4
        for pno in range(total_pages):
            if pno in no_header_or_num_pages:
                continue
            page = merged[pno]
            w = page.rect.width
            h = page.rect.height
            # Bottom center page number
            num_str = str(pno + 1)
            tw = hdr_font.text_length(num_str, fontsize=7.5)
            page.insert_text(
                pymupdf.Point((w - tw) / 2, h - 26),
                num_str,
                fontname="jbmono",
                fontfile=str(mono_ttf),
                fontsize=7.5,
                color=(0.42, 0.41, 0.38),
            )
            # Subtle top running header + warm hairline on article continuation pages only
            if pno in header_info and pno not in suppress_header_only_pages:
                _, ch_t = header_info[pno]
                is_even = ((pno + 1) % 2 == 0)
                label = BOOK_TITLE if is_even else ch_t
                if len(label) > 48:
                    label = label[:47] + "…"
                lw = hdr_font.text_length(label, fontsize=6.5)
                x = side_pt if is_even else (w - side_pt - lw)
                page.insert_text(
                    pymupdf.Point(x, 28),
                    label,
                    fontname="jbmono",
                    fontfile=str(mono_ttf),
                    fontsize=6.5,
                    color=(0.56, 0.54, 0.50),
                )
                page.draw_line(
                    pymupdf.Point(side_pt, 33.5),
                    pymupdf.Point(w - side_pt, 33.5),
                    color=(0.906, 0.890, 0.855),
                    width=0.4,
                )

    # 3-level native PDF Bookmarks / Outlines
    outline: list[list[Any]] = [
        [1, "Обложка", 1],
        [1, "Оглавление", 3],
    ]
    for p_idx, part in enumerate(parts, 1):
        outline.append([1, f"Часть {p_idx}. {part.title}", final_global_pages.get(part.anchor_id, 0) + 1])
        for ch in part.chapters:
            outline.append([2, ch.title, final_global_pages.get(ch.anchor_id, 0) + 1])
            for a in ch.articles:
                num_pref = f"{a.series_part}. " if a.series_part is not None else ""
                outline.append([3, f"{num_pref}{a.title}", final_global_pages.get(a.anchor_id, 0) + 1])
    outline.append([1, "Об авторе и издании", back_start + 1])
    merged.set_toc(outline)
    merged.set_metadata({
        "title": BOOK_TITLE,
        "author": BOOK_AUTHOR,
        "subject": BOOK_TAGLINE,
        "creator": "blinov.monster build-books.py",
    })
    tmp = out_path.with_suffix(".tmp.pdf")
    merged.save(str(tmp), garbage=4, deflate=True)
    merged.close()
    tmp.replace(out_path)
    return out_path.stat().st_size, total_pages


def compute_input_digest(parts: list[BookPart], cover_paths: set[str]) -> str:
    h = hashlib.sha256()
    h.update(Path(__file__).read_bytes())
    for p in parts:
        h.update(p.key.encode("utf-8"))
        h.update(p.title.encode("utf-8"))
        for ch in p.chapters:
            h.update(ch.key.encode("utf-8"))
            h.update(ch.title.encode("utf-8"))
            h.update(ch.intro_md.encode("utf-8"))
            for a in ch.articles:
                h.update(a.id.encode("utf-8"))
                h.update(a.md_hash.encode("utf-8"))
    for cp in sorted(cover_paths):
        h.update(cp.encode("utf-8"))
        h.update(hashlib.sha256(Path(cp).read_bytes()).digest())
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", default="dist", help="dist directory")
    parser.add_argument("--cache", default=".cache/books", help="cache directory")
    parser.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 4))
    parser.add_argument("--force", action="store_true", help="ignore top-level output cache")
    args = parser.parse_args()

    t0 = time.time()
    dist_book = (ROOT / args.dist / "book").resolve()
    cache_dir = (ROOT / args.cache).resolve()
    out_cache = cache_dir / "out"
    dist_book.mkdir(parents=True, exist_ok=True)
    out_cache.mkdir(parents=True, exist_ok=True)

    parts, by_id, myths, series_list = load_corpus()
    cover_paths: set[str] = set()
    for p in parts:
        for ch in p.chapters:
            if ch.cover_path:
                cover_paths.add(ch.cover_path)
            for a in ch.articles:
                if a.cover_path:
                    cover_paths.add(a.cover_path)

    digest = compute_input_digest(parts, cover_paths)
    stamp_file = out_cache / "digest.txt"
    expected_files = (
        "blinov-blog.md",
        "blinov-blog.epub",
        "blinov-blog.fb2.zip",
        "blinov-blog.pdf",
        "book-manifest.json",
    )

    series_chapters = [ch for p in parts for ch in p.chapters if ch.kind in ("series", "course")]
    series_slugs = [series_book_slug(ch.key) for ch in series_chapters]
    assert len(series_slugs) == len(set(series_slugs)), f"duplicate series book slugs: {series_slugs}"
    out_series_dir = out_cache / "series"
    dist_series_dir = dist_book / "series"
    out_series_dir.mkdir(parents=True, exist_ok=True)
    dist_series_dir.mkdir(parents=True, exist_ok=True)
    expected_series_files = [
        f"series/{slug}.{ext}" for slug in series_slugs for ext in ("epub", "pdf")
    ]

    if not args.force and stamp_file.exists() and stamp_file.read_text(encoding="utf-8").strip() == digest:
        if all((out_cache / fn).exists() for fn in (*expected_files, *expected_series_files)):
            for fn in (*expected_files, *expected_series_files):
                dst_f = dist_book / fn
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(out_cache / fn, dst_f)
            print(f"build-books: cache hit ({len(by_id)} articles, {len(series_chapters)} series), copied in {time.time() - t0:.2f}s")
            return 0

    edition_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cover_jpg_map = build_cover_jpegs(cover_paths, cache_dir, args.workers)
    book_cover_jpg = build_book_cover_jpg(len(by_id), len(series_list), cache_dir)

    md_bytes = build_markdown_book(parts, by_id, myths, len(series_list), out_cache / "blinov-blog.md", edition_date)
    print(f"  Markdown: {format_bytes_ru(md_bytes)}")
    epub_bytes = build_epub_book(parts, by_id, myths, len(series_list), cover_jpg_map, book_cover_jpg, out_cache / "blinov-blog.epub", edition_date)
    print(f"  EPUB:     {format_bytes_ru(epub_bytes)}")
    fb2_bytes = build_fb2_zip(parts, by_id, myths, len(series_list), cover_jpg_map, book_cover_jpg, out_cache / "blinov-blog.fb2.zip", edition_date)
    print(f"  FB2.zip:  {format_bytes_ru(fb2_bytes)}")
    pdf_bytes, pdf_pages = render_pdf_book(
        parts, by_id, myths, len(series_list), cover_jpg_map, book_cover_jpg,
        cache_dir, out_cache / "blinov-blog.pdf", edition_date, args.workers,
    )
    print(f"  PDF:      {format_bytes_ru(pdf_bytes)}, {pdf_pages} pages")

    series_manifest: list[dict[str, Any]] = []
    for ch in series_chapters:
        slug = series_book_slug(ch.key)
        s_cov = build_series_cover_jpg(ch, cover_jpg_map, cache_dir)
        s_epub_bytes = build_series_epub(ch, cover_jpg_map, s_cov, out_series_dir / f"{slug}.epub", edition_date)
        s_pdf_bytes, s_pdf_pages = render_series_pdf(
            ch, cover_jpg_map, s_cov, cache_dir, out_series_dir / f"{slug}.pdf", edition_date, args.workers,
        )
        print(f"  Series {slug}: EPUB {format_bytes_ru(s_epub_bytes)}, PDF {format_bytes_ru(s_pdf_bytes)} ({s_pdf_pages} p.)")
        series_manifest.append({
            "slug": slug,
            "folder": ch.key,
            "title": ch.title,
            "kind": ch.kind,
            "articlesCount": len(ch.articles),
            "minutes": sum(a.minutes for a in ch.articles),
            "pdfPages": s_pdf_pages,
            "epub": {
                "url": f"/book/series/{slug}.epub",
                "bytes": s_epub_bytes,
                "sizeLabel": format_bytes_ru(s_epub_bytes),
            },
            "pdf": {
                "url": f"/book/series/{slug}.pdf",
                "bytes": s_pdf_bytes,
                "sizeLabel": format_bytes_ru(s_pdf_bytes),
                "pages": s_pdf_pages,
            },
        })

    edition_date_ru = format_ru_date(datetime.strptime(edition_date, "%Y-%m-%d"))
    manifest = {
        "generatedAt": edition_date,
        "editionDateRu": edition_date_ru,
        "articlesCount": len(by_id),
        "seriesCount": len(series_list),
        "mythsCount": len(myths),
        "totalMinutes": sum(a.minutes for a in by_id.values()),
        "pdfPages": pdf_pages,
        "files": {
            "pdf": {"url": "/book/blinov-blog.pdf", "bytes": pdf_bytes, "sizeLabel": format_bytes_ru(pdf_bytes), "pages": pdf_pages},
            "md": {"url": "/book/blinov-blog.md", "bytes": md_bytes, "sizeLabel": format_bytes_ru(md_bytes)},
            "epub": {"url": "/book/blinov-blog.epub", "bytes": epub_bytes, "sizeLabel": format_bytes_ru(epub_bytes)},
            "fb2": {"url": "/book/blinov-blog.fb2.zip", "bytes": fb2_bytes, "sizeLabel": format_bytes_ru(fb2_bytes)},
        },
        "series": series_manifest,
    }
    (out_cache / "book-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    stamp_file.write_text(digest + "\n", encoding="utf-8")
    for fn in (*expected_files, *expected_series_files):
        dst_f = dist_book / fn
        dst_f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_cache / fn, dst_f)
    print(f"build-books: done in {time.time() - t0:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
