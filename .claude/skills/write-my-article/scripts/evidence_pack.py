#!/usr/bin/env python3
"""Evidence pack: проверка цитат, компиляция [Q#] в чипы/brief.json и сборка review-pack.md."""
import html
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from article_lint import CHIP_RE, lint
from brief_sync import rehash
from publish_gate import (
    FRONT_RE,
    _decimal_candidates,
    _valid_rounding,
    extract_number_tokens,
    normalize,
    number_variants,
    plain_article,
)

QID_RE = re.compile(r"^Q\d+$")
QTAG_RE = re.compile(r"\[Q(\d+)\]")
QRUN_RE = re.compile(r"([ \t]*)((?:\[Q\d+\])+)")
CHIP_INLINE_RE = re.compile(r"\[\d+\]")
LIST_LINE_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?])(?:\s+)")
FACTUAL_CUE_RE = re.compile(
    r"(?i)(?:исслед|учён|эксперимент|опыт|опрос|показал|выяснил|доказал|"
    r"увелич|сниз|чаще|реже|процент|средн|выборк|участник|людей|данным|"
    r"авторы|университет|журнал|метаанализ|рандомизир)"
)
ABBREV_END_RE = re.compile(r"(?i)(?:\bт\.\s*д|\bт\.\s*е|\bт\.\s*п|\bсм|\bрис|\bдр|\bг|\bв|\bс|\bп|\bгл|\bср|\bок)\.$")
MIN_SNAPSHOT_BYTES = 200
OPTIONAL_PACK_KEYS = ("question", "answer", "form", "opening", "ending")


def _clean_tip(source):
    raw = str(source.get("tip") or source.get("title") or "").strip()
    return re.sub(r"\s+", " ", raw)


def _chip_html(chip_num, url, tip):
    esc_url = html.escape(url, quote=True)
    esc_tip = html.escape(tip, quote=True)
    return (
        f'<span class="ref-run"><a class="ref" href="{esc_url}" '
        f'data-tip="{esc_tip}" aria-label="Источник {chip_num}: {esc_tip}">[{chip_num}]</a></span>'
    )


def _split_front(raw):
    match = FRONT_RE.match(raw)
    if not match:
        return "", raw
    return raw[: match.end()], raw[match.end() :]


def _split_sentences(block):
    raw_parts = SENT_SPLIT_RE.split(block.strip())
    merged = []
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if merged and (ABBREV_END_RE.search(merged[-1]) or len(merged[-1]) <= 3):
            merged[-1] = merged[-1] + " " + part
        else:
            merged.append(part)
    return merged


def _split_body_units(body):
    """Разбивает тело статьи на (heading_path, unit_text) вне блоков кода."""
    units = []
    heading = "Начало"
    blocks = re.split(r"(```.*?```)", body, flags=re.S)
    for block in blocks:
        if block.startswith("```"):
            continue
        for chunk in re.split(r"\n\s*\n", block):
            chunk = chunk.strip()
            if not chunk:
                continue
            if chunk.startswith("## "):
                heading = chunk.splitlines()[0][3:].strip()
                rest = "\n".join(chunk.splitlines()[1:]).strip()
                if not rest:
                    continue
                chunk = rest
            elif chunk.startswith("#"):
                continue
            lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
            if all(ln.startswith("|") for ln in lines):
                units.append((heading, chunk))
            elif all(LIST_LINE_RE.match(ln) for ln in lines):
                for ln in lines:
                    units.append((heading, LIST_LINE_RE.sub("", ln, count=1).strip()))
            else:
                units.append((heading, " ".join(lines)))
    return units


def _load_source_texts(brief_path, brief):
    texts = {}
    errors = []
    brief_dir = Path(brief_path).parent
    for src in brief.get("sources", []):
        sid = src.get("id")
        rel = src.get("text_snapshot")
        if not rel:
            errors.append(f"источник [{sid}]: нет text_snapshot")
            continue
        tpath = brief_dir / rel
        if not tpath.exists():
            errors.append(f"источник [{sid}]: text_snapshot не найден: {rel}")
            continue
        size = tpath.stat().st_size
        if size <= MIN_SNAPSHOT_BYTES:
            errors.append(f"источник [{sid}]: text_snapshot слишком мал ({size} байт <= {MIN_SNAPSHOT_BYTES})")
            continue
        texts[sid] = normalize(tpath.read_text(encoding="utf-8", errors="replace"))
    return texts, errors


def _format_evidence_md(pack, brief, quotes):
    lines = [
        "# Evidence pack",
        "",
        f"- **reader_stake**: {pack['reader_stake']}",
        f"- **second_turn**: {pack['second_turn']}",
        f"- **why_link**: {pack['why_link']}",
    ]
    for key in OPTIONAL_PACK_KEYS:
        if pack.get(key):
            lines.append(f"- **{key}**: {pack[key]}")
    if pack.get("dropped_sources"):
        dropped = ", ".join(
            d.get("title") or d.get("url") or str(d) if isinstance(d, dict) else str(d)
            for d in pack["dropped_sources"]
        )
        lines.append(f"- **dropped_sources**: {dropped}")
    lines.extend(["", "## Источники", ""])
    for src in brief.get("sources", []):
        lines.append(f"- `[{src['id']}]` {src.get('title', '')} — {src.get('url', '')}")
    lines.extend(["", "## Проверенные цитаты", ""])
    for q in quotes:
        lines.append(f"### [{q['id']}] (источник `[{q['source_id']}]`, {q['locator']})")
        lines.append(f"> {q['quote']}")
        if q.get("numbers"):
            lines.append(f"- **numbers**: {json.dumps(q['numbers'], ensure_ascii=False)}")
        lines.append(f"- **limits**: {q['limits']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def verify_pack(pack_path, brief_path, out_md_path=None):
    """Проверяет evidence-pack.json против text_snapshot из brief.json и пишет evidence-pack.md."""
    pack_path = Path(pack_path)
    brief_path = Path(brief_path)
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    errors = []

    for key in ("reader_stake", "second_turn", "why_link"):
        val = pack.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"в evidence-pack.json отсутствует непустое поле {key}")

    if "dropped_sources" in pack and not isinstance(pack["dropped_sources"], list):
        errors.append("dropped_sources должен быть списком")

    sources = brief.get("sources", [])
    if len(sources) < 3:
        errors.append(f"нужно минимум 3 источника в brief.json (сейчас {len(sources)})")
    source_map = {s["id"]: s for s in sources}
    source_texts, snap_errors = _load_source_texts(brief_path, brief)
    errors.extend(snap_errors)

    quotes = pack.get("quotes", [])
    if not isinstance(quotes, list) or not quotes:
        errors.append("в evidence-pack.json нет непустого списка quotes")
        quotes = []

    seen_ids = set()
    for idx, q in enumerate(quotes, 1):
        qid = q.get("id")
        if not isinstance(qid, str) or not QID_RE.fullmatch(qid):
            errors.append(f"quote #{idx}: некорректный id {qid!r} (нужен Q1, Q2, ...)")
            continue
        if qid in seen_ids:
            errors.append(f"дубликат id цитаты: {qid}")
            continue
        seen_ids.add(qid)

        sid = q.get("source_id")
        if sid not in source_map:
            errors.append(f"{qid}: source_id={sid!r} отсутствует в brief.json")
        quote_text = q.get("quote")
        if not isinstance(quote_text, str) or not quote_text.strip():
            errors.append(f"{qid}: пустая цитата quote")
        elif sid in source_texts:
            if normalize(quote_text) not in source_texts[sid]:
                errors.append(f"{qid}: цитата не найдена дословно в text_snapshot источника [{sid}]")

        locator = q.get("locator")
        if not isinstance(locator, str) or not locator.strip():
            errors.append(f"{qid}: пустой locator")

        limits = q.get("limits")
        if not isinstance(limits, str) or not limits.strip():
            errors.append(f"{qid}: поле limits обязательно и должно быть непустой строкой")

        if "numbers" in q and q["numbers"] is not None:
            if not isinstance(q["numbers"], list):
                errors.append(f"{qid}: numbers должен быть списком")
            elif isinstance(quote_text, str) and quote_text.strip():
                q_vars = set()
                for tok in extract_number_tokens(quote_text):
                    q_vars |= number_variants(tok)
                for item in q["numbers"]:
                    val = item.get("value") if isinstance(item, dict) else item
                    if val is None or str(val).strip() == "":
                        continue
                    if not (number_variants(val) & q_vars):
                        errors.append(f"{qid}: объявленное число {val!r} не найдено в quote")

    if not errors and out_md_path is not None:
        out_path = Path(out_md_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(_format_evidence_md(pack, brief, quotes), encoding="utf-8")

    return errors, {
        "sources": len(sources),
        "quotes": len(quotes),
        "out_md": str(out_md_path) if (not errors and out_md_path is not None) else None,
    }


def _match_prose_numbers(claim_id, span_plain, q_items):
    """Сопоставляет числа из article_span с числами внутри evidence quotes."""
    span_clean = CHIP_INLINE_RE.sub("", span_plain)
    prose_tokens = extract_number_tokens(span_clean)
    if not prose_tokens:
        return [], []

    src_tokens = []
    for q in q_items:
        for tok in extract_number_tokens(q["quote"]):
            src_tokens.append((tok, number_variants(tok), q["id"], q["quote"][:120]))

    numbers = []
    errors = []
    seen_keys = set()
    for token in prose_tokens:
        tv = number_variants(token)
        key = min(tv)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        exact_hit = next((st for st in src_tokens if tv & st[1]), None)
        if exact_hit is not None:
            numbers.append({
                "value": token,
                "unit": "",
                "context": f"{exact_hit[2]}: {exact_hit[3]}",
            })
            continue

        # Контролируемое математическое округление: выбираем ближайшее исходное число.
        p_cands = _decimal_candidates(token)
        best = None
        for st in src_tokens:
            if not _valid_rounding(token, st[0]):
                continue
            dist = Decimal("Infinity")
            for p in p_cands:
                for s in _decimal_candidates(st[0]):
                    d = abs(p - s)
                    if d < dist:
                        dist = d
            if best is None or dist < best[0]:
                best = (dist, st)

        if best is not None:
            st = best[1]
            numbers.append({
                "value": token,
                "source_value": st[0],
                "unit": "",
                "context": f"{st[2]}: {st[3]}",
            })
        else:
            qids = ", ".join(q["id"] for q in q_items)
            errors.append(
                f"{claim_id}: число {token!r} в статье не найдено в цитатах [{qids}] "
                "(ни точно, ни как корректное округление)"
            )
    return numbers, errors


def _build_beats(section_claims, all_claim_ids):
    """Формирует 3..6 узлов beat plan из секций статьи."""
    ordered = [(sec, cids) for sec, cids in section_claims if cids]
    if not ordered:
        return []
    while len(ordered) > 6:
        sec_a, cids_a = ordered[-2]
        sec_b, cids_b = ordered[-1]
        ordered[-2:] = [(f"{sec_a} / {sec_b}", cids_a + cids_b)]

    if len(ordered) < 3:
        if len(all_claim_ids) >= 3:
            k = len(all_claim_ids)
            a = max(1, k // 3)
            b = max(a + 1, (2 * k) // 3)
            groups = [
                ("Зацеп и вопрос", all_claim_ids[:a]),
                ("Механизм и данные", all_claim_ids[a:b]),
                ("Вывод и финал", all_claim_ids[b:]),
            ]
        else:
            groups = [
                ("Зацеп и вопрос", [all_claim_ids[0]]),
                ("Механизм и данные", [all_claim_ids[min(1, len(all_claim_ids) - 1)]]),
                ("Вывод и финал", [all_claim_ids[-1]]),
            ]
        return [
            {"id": f"B{idx}", "purpose": purpose, "claim_ids": cids}
            for idx, (purpose, cids) in enumerate(groups, 1)
        ]

    return [
        {"id": f"B{idx}", "purpose": sec, "claim_ids": cids}
        for idx, (sec, cids) in enumerate(ordered, 1)
    ]


def compile_brief(article_path, pack_path, brief_path):
    """Компилирует inline-теги [Q#] в HTML-чипы [N], собирает claims/beats/numbers и делает rehash."""
    article_path = Path(article_path)
    pack_path = Path(pack_path)
    brief_path = Path(brief_path)

    verify_errors, _ = verify_pack(pack_path, brief_path)
    if verify_errors:
        raise ValueError("evidence-pack невалиден: " + "; ".join(verify_errors))

    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    raw_article = article_path.read_text(encoding="utf-8")
    front, body = _split_front(raw_article)

    if CHIP_RE.search(body):
        raise ValueError("в теле статьи уже есть скомпилированные HTML-чипы ref-run; используйте [Q#]")

    quote_map = {q["id"]: q for q in pack["quotes"]}
    old_sources = {s["id"]: s for s in brief["sources"]}

    # Обходим [Q#] вне code fences в порядке первого появления.
    old_to_new = {}
    new_sources = []
    used_old_ids = set()
    compile_errors = []

    def replace_qrun(match):
        run = match.group(2)
        qids = [f"Q{n}" for n in QTAG_RE.findall(run)]
        chip_nums = []
        for qid in qids:
            if qid not in quote_map:
                compile_errors.append(f"неизвестный тег [{qid}] в статье")
                continue
            old_sid = quote_map[qid]["source_id"]
            if old_sid not in old_to_new:
                new_id = len(new_sources) + 1
                old_to_new[old_sid] = new_id
                used_old_ids.add(old_sid)
                src_copy = dict(old_sources[old_sid])
                src_copy["id"] = new_id
                new_sources.append(src_copy)
            cnum = old_to_new[old_sid]
            if cnum not in chip_nums:
                chip_nums.append(cnum)
        return "".join(
            _chip_html(cnum, new_sources[cnum - 1]["url"], _clean_tip(new_sources[cnum - 1]))
            for cnum in chip_nums
        )

    parts = re.split(r"(```.*?```)", body, flags=re.S)
    compiled_parts = []
    raw_q_parts = []
    for part in parts:
        if part.startswith("```"):
            compiled_parts.append(part)
            raw_q_parts.append(part)
        else:
            compiled_parts.append(QRUN_RE.sub(replace_qrun, part))
            raw_q_parts.append(part)

    if compile_errors:
        raise ValueError("; ".join(compile_errors))
    if not new_sources:
        raise ValueError("в теле статьи не найдено ни одного тега [Q#]")

    compiled_body = "".join(compiled_parts)
    compiled_article = front + compiled_body
    article_norm = normalize(plain_article(compiled_article))

    # Собираем атомарные claims по предложениям/элементам списков, содержащим [Q#].
    claims = []
    section_claims = []
    section_index = {}
    claim_errors = []

    def convert_inline_to_plain_chips(text):
        def _repl(match):
            qids = [f"Q{n}" for n in QTAG_RE.findall(match.group(2))]
            nums = []
            for qid in qids:
                cnum = old_to_new[quote_map[qid]["source_id"]]
                if cnum not in nums:
                    nums.append(cnum)
            return "".join(f"[{n}]" for n in nums)

        return QRUN_RE.sub(_repl, text)

    for heading, unit in _split_body_units(body):
        if not QTAG_RE.search(unit):
            continue
        for sent in _split_sentences(unit):
            qids_in_sent = []
            for n in QTAG_RE.findall(sent):
                qid = f"Q{n}"
                if qid not in qids_in_sent:
                    qids_in_sent.append(qid)
            if not qids_in_sent:
                continue

            claim_id = f"C{len(claims) + 1}"
            span_plain = normalize(convert_inline_to_plain_chips(sent))
            occurrences = article_norm.count(span_plain)
            if occurrences != 1:
                claim_errors.append(
                    f"{claim_id}: article_span встречается {occurrences} раз (нужен 1): {span_plain[:90]}"
                )

            q_items = [quote_map[qid] for qid in qids_in_sent]
            numbers, num_errors = _match_prose_numbers(claim_id, span_plain, q_items)
            claim_errors.extend(num_errors)

            claim_source_ids = []
            evidence = []
            for q in q_items:
                new_sid = old_to_new[q["source_id"]]
                if new_sid not in claim_source_ids:
                    claim_source_ids.append(new_sid)
                src = new_sources[new_sid - 1]
                evidence.append({
                    "source_id": new_sid,
                    "quote": q["quote"],
                    "locator": q["locator"],
                    "limits": q["limits"],
                    "snapshot": src.get("snapshot"),
                    "sha256": src.get("sha256"),
                })

            claims.append({
                "id": claim_id,
                "text": CHIP_INLINE_RE.sub("", span_plain)[:180].strip(),
                "article_span": span_plain,
                "kind": "number" if numbers else "fact",
                "risk": "medium",
                "source_ids": claim_source_ids,
                "evidence": evidence,
                "numbers": numbers,
                "status": "pending",
                "reviewer": None,
                "reviewed_at": None,
                "hashes": {},
            })

            if heading not in section_index:
                section_index[heading] = len(section_claims)
                section_claims.append((heading, []))
            section_claims[section_index[heading]][1].append(claim_id)

    if claim_errors:
        raise ValueError("; ".join(claim_errors))
    if not claims:
        raise ValueError("не удалось извлечь ни одного утверждения с [Q#]")

    # Переносим неиспользованные источники в dropped_sources.
    dropped = list(brief.get("dropped_sources") or [])
    seen_dropped = {d.get("url") for d in dropped if isinstance(d, dict) and d.get("url")}
    for item in pack.get("dropped_sources") or []:
        url = item.get("url") if isinstance(item, dict) else None
        if url and url in seen_dropped:
            continue
        dropped.append(item)
        if url:
            seen_dropped.add(url)
    dropped_count = 0
    for src in brief["sources"]:
        if src["id"] not in used_old_ids:
            url = src.get("url")
            if not url or url not in seen_dropped:
                dropped.append({
                    "title": src.get("title", ""),
                    "url": src.get("url", ""),
                    "reason": "не процитирован в статье при compile-brief",
                })
                if url:
                    seen_dropped.add(url)
            dropped_count += 1

    beats = _build_beats(section_claims, [c["id"] for c in claims])

    brief["sources"] = new_sources
    brief["dropped_sources"] = dropped
    brief["claims"] = claims
    brief["beats"] = beats
    brief["reader_stake"] = pack["reader_stake"]
    brief["second_turn"] = pack["second_turn"]
    brief["why_link"] = pack["why_link"]
    for key in OPTIONAL_PACK_KEYS:
        if pack.get(key):
            brief[key] = pack[key]

    checks = brief.setdefault("checks", {})
    for name in ("review", "humanizer", "quality", "links"):
        checks[name] = {"status": "pending", "revision": None}

    article_path.write_text(compiled_article, encoding="utf-8")
    lint_errors = lint(article_path)
    if lint_errors:
        article_path.write_text(raw_article, encoding="utf-8")
        raise ValueError("скомпилированная статья не прошла article_lint: " + "; ".join(lint_errors))

    brief_path.write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    revision = rehash(article_path, brief_path)
    chips_count = len(list(CHIP_RE.finditer(compiled_article)))
    return {
        "chips": chips_count,
        "sources_kept": len(new_sources),
        "sources_dropped": dropped_count,
        "claims": len(claims),
        "beats": len(beats),
        "revision": revision,
    }


def _find_unchipped_factual_sentences(body):
    flagged = []
    for heading, unit in _split_body_units(body):
        for sent in _split_sentences(unit):
            clean = normalize(sent)
            if len(clean) < 40 or CHIP_INLINE_RE.search(clean):
                continue
            has_num = bool(re.search(r"\d", clean))
            has_cue = bool(FACTUAL_CUE_RE.search(clean))
            if has_num or has_cue:
                tag = "число" if has_num else "факт"
                flagged.append((heading, tag, clean))
    return flagged


def _snapshot_window(text, quote, window=500):
    q = normalize(quote)
    idx = text.find(q)
    if idx == -1:
        return None
    start = max(0, idx - window)
    end = min(len(text), idx + len(q) + window)
    prefix = "[...] " if start > 0 else ""
    suffix = " [...]" if end < len(text) else ""
    return prefix + text[start:end] + suffix


def build_review_pack(article_path, brief_path, out_md_path, pack_path=None, window=500):
    """Собирает компактный review-pack.md с окнами ±window вокруг каждой цитаты."""
    article_path = Path(article_path)
    brief_path = Path(brief_path)
    out_md_path = Path(out_md_path)
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    raw_article = article_path.read_text(encoding="utf-8")
    plain = plain_article(raw_article)
    _, plain_body = _split_front(plain)

    pack_limits = {}
    if pack_path and Path(pack_path).exists():
        pack = json.loads(Path(pack_path).read_text(encoding="utf-8"))
        for q in pack.get("quotes", []):
            pack_limits[normalize(q.get("quote", ""))] = q.get("limits", "")

    source_texts, snap_errors = _load_source_texts(brief_path, brief)
    source_map = {s["id"]: s for s in brief.get("sources", [])}
    flagged = _find_unchipped_factual_sentences(plain_body)
    missing_quotes = 0

    lines = [
        "# Review pack",
        "",
        f"- **article**: `{brief.get('article', article_path.name)}`",
        f"- **revision**: `{str(brief.get('revision') or '')[:12]}`",
        f"- **content_revision**: `{str(brief.get('content_revision') or '')[:12]}`",
        f"- **sources**: {len(brief.get('sources', []))}, **claims**: {len(brief.get('claims', []))}, **window**: ±{window} зн.",
        "",
    ]
    if snap_errors:
        lines.append("## Ошибки снимков")
        for err in snap_errors:
            lines.append(f"- {err}")
        lines.append("")

    lines.extend(["## Текст статьи", "", plain_body.strip(), ""])
    lines.extend(["## Предложения без чипов с цифрами или факт-маркерами (>= 40 зн.)", ""])
    if flagged:
        for heading, tag, sent in flagged:
            lines.append(f"- [{tag} | {heading}] {sent}")
    else:
        lines.append("- Не найдено.")
    lines.append("")

    lines.extend([f"## Утверждения и окна источников (±{window} зн.)", ""])
    for claim in brief.get("claims", []):
        cid = claim.get("id", "?")
        lines.append(f"### {cid} (status: `{claim.get('status')}`, sources: {claim.get('source_ids')})")
        lines.append(f"- **article_span**: {claim.get('article_span', '')}")
        nums = claim.get("numbers", [])
        if nums:
            formatted = []
            for num in nums:
                val = num.get("value", "")
                sv = num.get("source_value")
                if sv:
                    formatted.append(f"**{val} <- source_value={sv}**")
                else:
                    formatted.append(str(val))
            lines.append(f"- **numbers**: {', '.join(formatted)}")
        else:
            lines.append("- **numbers**: нет")

        for item in claim.get("evidence", []):
            sid = item.get("source_id")
            src = source_map.get(sid, {})
            quote = item.get("quote", "")
            limits = item.get("limits") or pack_limits.get(normalize(quote), "")
            lines.append(f"- **source `[{sid}]`**: {src.get('title', '')} ({src.get('url', '')}), locator: `{item.get('locator', '')}`")
            if limits:
                lines.append(f"  - **limits**: {limits}")
            lines.append(f"  - **quote**: {quote}")
            text = source_texts.get(sid)
            if text is None:
                missing_quotes += 1
                lines.append(f"  - **ОШИБКА**: текстовый снимок источника `[{sid}]` недоступен")
            else:
                snippet = _snapshot_window(text, quote, window=window)
                if snippet is None:
                    missing_quotes += 1
                    lines.append(f"  - **ОШИБКА**: цитата не найдена в text_snapshot источника `[{sid}]`")
                else:
                    lines.append(f"  - **window**: {snippet}")
        lines.append("")

    out_md_path.parent.mkdir(parents=True, exist_ok=True)
    out_md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return {
        "claims": len(brief.get("claims", [])),
        "unchipped_flagged": len(flagged),
        "missing_quotes": missing_quotes,
        "out_md": str(out_md_path),
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if args and args[0] == "verify" and len(args) in (3, 5):
            out_md = None
            if len(args) == 5:
                if args[3] != "--out":
                    raise ValueError(f"неизвестный флаг verify: {args[3]}")
                out_md = args[4]
            errors, info = verify_pack(args[1], args[2], out_md_path=out_md)
            if errors:
                print("\n".join(f"ОШИБКА: {e}" for e in errors), file=sys.stderr)
                raise SystemExit(1)
            print(f"evidence verify OK: sources={info['sources']} quotes={info['quotes']}" + (f" md={info['out_md']}" if info["out_md"] else ""))
        elif args and args[0] == "compile" and len(args) == 4:
            info = compile_brief(args[1], args[2], args[3])
            print(
                f"compile OK: chips={info['chips']} sources={info['sources_kept']} "
                f"(dropped={info['sources_dropped']}) claims={info['claims']} "
                f"beats={info['beats']} rev={info['revision'][:12]}"
            )
        elif args and args[0] == "review-pack" and len(args) >= 4:
            pack_opt = None
            window = 500
            idx = 4
            while idx < len(args):
                if args[idx] == "--pack" and idx + 1 < len(args):
                    pack_opt = args[idx + 1]
                    idx += 2
                elif args[idx] == "--window" and idx + 1 < len(args):
                    window = int(args[idx + 1])
                    idx += 2
                else:
                    raise ValueError(f"неизвестный аргумент review-pack: {args[idx]}")
            info = build_review_pack(args[1], args[2], args[3], pack_path=pack_opt, window=window)
            print(
                f"review-pack OK: claims={info['claims']} unchipped_flagged={info['unchipped_flagged']} "
                f"missing_quotes={info['missing_quotes']} md={info['out_md']}"
            )
        else:
            raise SystemExit(
                "usage:\n"
                "  evidence_pack.py verify <evidence-pack.json> <brief.json> [--out <evidence-pack.md>]\n"
                "  evidence_pack.py compile <article.md> <evidence-pack.json> <brief.json>\n"
                "  evidence_pack.py review-pack <article.md> <brief.json> <out.md> [--pack <evidence-pack.json>] [--window 500]"
            )
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"ОШИБКА: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
