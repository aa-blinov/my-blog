#!/usr/bin/env python3
"""Validate generated offline book editions in dist/book/."""
from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pymupdf


def check_pdf(pdf_path: Path, render_dir: Path | None) -> None:
    assert pdf_path.exists(), f"missing {pdf_path}"
    doc = pymupdf.open(str(pdf_path))
    pages = len(doc)
    toc = doc.get_toc()
    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    print(f"PDF: {pages} pages, {size_mb:.2f} MB, {len(toc)} outline entries")
    assert pages >= 500, f"unexpectedly few PDF pages: {pages}"
    assert len(toc) >= 400, f"unexpectedly few PDF bookmarks: {len(toc)}"
    assert size_mb <= 60, f"PDF too large: {size_mb:.2f} MB"
    goto_links = 0
    for pno in range(min(25, pages)):
        for lk in doc[pno].get_links():
            if lk.get("kind") == pymupdf.LINK_GOTO:
                assert 0 <= lk["page"] < pages, f"bad GOTO target on page {pno + 1}: {lk['page']}"
                goto_links += 1
    assert goto_links >= 50, f"too few GOTO links in front matter TOC: {goto_links}"
    print(f"  PDF TOC GOTO links checked: {goto_links}")

    # Assert zero duplicate chapter titles at outline level 2
    l2_titles = [t for lvl, t, _ in toc if lvl == 2]
    dups = sorted({t for t in l2_titles if l2_titles.count(t) > 1})
    assert not dups, f"duplicate PDF level-2 chapters: {dups}"

    # Verify Cyrillic + Latin + digits + punctuation extracted cleanly from representative pages
    verso_txt = doc[1].get_text()
    for must in ("Об издании", "Автор:", "Редакция от ", "blinov.monster"):
        assert must in verso_txt, f"Title verso missing {must!r}: {verso_txt[:300]!r}"
    for forbidden in ("170 × 240 мм", "Лицензия", "Темы:"):
        assert forbidden not in verso_txt, f"Title verso should not contain {forbidden!r}: {verso_txt[:300]!r}"
    assert not re.search(r"\d+\s+сери[яий]", verso_txt), f"Title verso should not contain series count: {verso_txt[:300]!r}"
    assert not re.search(r"Редакция(?::|\s+от)\s+\d{4}-\d{2}-\d{2}", verso_txt), f"Title verso still uses ISO date: {verso_txt[:300]!r}"

    toc_txt = doc[2].get_text()
    for must in ("Оглавление", "Часть 1", "Физика вокруг"):
        assert must in toc_txt, f"TOC missing expected text {must!r}: {toc_txt[:300]!r}"

    part_p = next((p - 1 for lvl, t, p in toc if lvl == 1 and t.startswith("Часть 1")), None)
    assert part_p is not None, "could not find Часть 1 in PDF outline"
    part_links = [lk for lk in doc[part_p].get_links() if lk.get("kind") == pymupdf.LINK_GOTO]
    assert len(part_links) >= 10, f"expected >= 10 GOTO links on Part 1 opener, got {len(part_links)}"

    phys_ch_p = next((p - 1 for lvl, t, p in toc if lvl == 2 and t == "Физика вокруг"), None)
    assert phys_ch_p is not None, "could not find Физика вокруг chapter opener in PDF outline"
    phys_ch_txt = doc[phys_ch_p].get_text()
    phys_ch_links = [lk for lk in doc[phys_ch_p].get_links() if lk.get("kind") == pymupdf.LINK_GOTO]
    assert len(phys_ch_links) >= 29, f"expected >= 29 GOTO links on Физика вокруг opener, got {len(phys_ch_links)}"
    assert "декабря 2026" not in phys_ch_txt and "декабря\xa02026" not in phys_ch_txt, "unexpected date noise on chapter opener"
    phys_hdr = [w for w in doc[phys_ch_p].get_text("words") if w[1] < 36]
    assert not phys_hdr, f"unexpected top running header on chapter opener: {phys_hdr[:5]}"

    y2038_p = next((p - 1 for lvl, t, p in toc if lvl == 3 and "2038" in t), None)
    assert y2038_p is not None, "could not find 2038 article in PDF outline"
    y2038_txt = doc[y2038_p].get_text()
    for must in ("2038", "1901", "UNIX", "POSIX.1", "time()", "32"):
        assert must in y2038_txt, f"2038 PDF page missing {must!r}: {y2038_txt[:400]!r}"

    eng_p = next((p - 1 for lvl, t, p in toc if lvl == 3 and "английское письмо" in t.lower()), None)
    assert eng_p is not None, "could not find english spelling article in PDF outline"
    eng_txt = doc[eng_p].get_text()
    for must in ("through", "cough", "dough", "1490", "?"):
        assert must in eng_txt, f"english spelling PDF page missing {must!r}: {eng_txt[:400]!r}"

    webp_p = next((p - 1 for lvl, t, p in toc if lvl == 3 and ("пхукет" in t.lower() or "олово" in t.lower())), None)
    assert webp_p is not None, "could not find Phuket article in PDF outline"

    # Verify running headers are suppressed on article start pages and present on continuation pages
    for label, pno in (("eng", eng_p), ("webp", webp_p), ("y2038", y2038_p)):
        hdr_words = [w for w in doc[pno].get_text("words") if w[1] < 36]
        assert not hdr_words, f"unexpected top running header on article start page {label} (p.{pno+1}): {hdr_words[:5]}"
    cont_p = eng_p + 1
    cont_hdr_words = [w for w in doc[cont_p].get_text("words") if w[1] < 36]
    assert cont_hdr_words, f"expected top running header on continuation page p.{cont_p+1}"

    # Verify clean link-free mode (no inline [1] citation chips) and Russian NBSP typography
    assert "[1]" not in eng_txt and "[1]" not in y2038_txt, "unexpected [1] citation chip in clean PDF prose"
    nbsp_count = sum(doc[p].get_text().count("\xa0") for p in (eng_p, eng_p + 1, webp_p, y2038_p, y2038_p + 1))
    assert nbsp_count >= 50, f"expected >= 50 NBSP characters in sampled PDF articles, got {nbsp_count}"

    # Verify back colophon page & bookmark
    assert toc[-1][0] == 1 and "Об авторе" in toc[-1][1], f"expected back colophon outline entry, got {toc[-1]}"
    back_p = pages - 1
    back_txt = doc[back_p].get_text()
    back_low = back_txt.lower()
    for must in ("об авторе", "александр блинов", "blinov.monster", "mit"):
        assert must in back_low, f"back colophon missing {must!r}: {back_txt[:300]!r}"
    back_footer_words = [w for w in doc[back_p].get_text("words") if w[3] > doc[back_p].rect.height - 40]
    assert not back_footer_words, f"unexpected page number on back colophon: {back_footer_words}"
    print(f"  PDF typography, headers, mini-TOCs & colophon checks passed (NBSP sample={nbsp_count})")

    if render_dir:
        render_dir.mkdir(parents=True, exist_ok=True)
        # Find a table+<hr> continuation page in the LLM course
        table_hr_p = next(
            (i for i in range(pages) if "Ключевые термины лекции" in doc[i].get_text()),
            y2038_p + 1,
        )
        assert "Источники уровня." not in doc[table_hr_p].get_text(), f"dangling 'Источники уровня.' on page {table_hr_p + 1}"
        picks: list[tuple[str, int]] = [
            ("01-cover.png", 0),
            ("02-colophon.png", 1),
            ("03-toc.png", 2),
            ("04-part-opener.png", part_p),
            ("05-chapter-opener.png", phys_ch_p),
            ("06-article-svg.png", eng_p),
            ("07-article-continuation.png", eng_p + 1),
            ("08-article-webp.png", webp_p),
            ("09-article-code.png", y2038_p),
            ("10-article-table-hr.png", table_hr_p),
            ("11-back-colophon.png", back_p),
        ]
        for fname, pno in picks:
            pno = max(0, min(pages - 1, pno))
            pix = doc[pno].get_pixmap(dpi=130)
            pix.save(str(render_dir / fname))
            print(f"  rendered {fname} (page {pno + 1})")
    doc.close()


def check_epub(epub_path: Path) -> None:
    assert epub_path.exists(), f"missing {epub_path}"
    with zipfile.ZipFile(epub_path, "r") as zf:
        infos = zf.infolist()
        assert infos[0].filename == "mimetype", f"first entry is {infos[0].filename}, expected mimetype"
        assert infos[0].compress_type == zipfile.ZIP_STORED, "mimetype must be ZIP_STORED"
        assert zf.read("mimetype") == b"application/epub+zip"
        names = set(zf.namelist())
        for req in ("META-INF/container.xml", "OEBPS/content.opf", "OEBPS/nav.xhtml", "OEBPS/toc.ncx"):
            assert req in names, f"EPUB missing {req}"
            ET.fromstring(zf.read(req))
        opf = ET.fromstring(zf.read("OEBPS/content.opf"))
        ns = {"opf": "http://www.idpf.org/2007/opf"}
        for item in opf.findall(".//opf:manifest/opf:item", ns):
            href = "OEBPS/" + item.attrib["href"]
            assert href in names, f"EPUB manifest item missing: {href}"
        xhtml_files = [n for n in names if n.endswith(".xhtml")]
        for xf in xhtml_files:
            ET.fromstring(zf.read(xf))
    print(f"EPUB: ok ({len(xhtml_files)} xhtml files, {epub_path.stat().st_size / (1024 * 1024):.2f} MB)")


def check_fb2(fb2_zip_path: Path) -> None:
    assert fb2_zip_path.exists(), f"missing {fb2_zip_path}"
    with zipfile.ZipFile(fb2_zip_path, "r") as zf:
        names = zf.namelist()
        assert names == ["blinov-blog.fb2"], f"unexpected FB2 zip entries: {names}"
        raw = zf.read("blinov-blog.fb2")
    root = ET.fromstring(raw)
    ns = {"fb": "http://www.gribuser.ru/xml/fictionbook/2.0", "l": "http://www.w3.org/1999/xlink"}
    assert root.find(".//fb:coverpage", ns) is not None, "FB2 missing <coverpage>"
    bins = {el.attrib["id"] for el in root.findall("fb:binary", ns)}
    img_hrefs = {el.attrib.get("{http://www.w3.org/1999/xlink}href", "").lstrip("#") for el in root.findall(".//fb:image", ns)}
    missing_bins = img_hrefs - bins
    assert not missing_bins, f"FB2 missing binaries: {sorted(missing_bins)[:5]}"
    print(f"FB2.zip: ok ({len(bins)} binaries, {fb2_zip_path.stat().st_size / (1024 * 1024):.2f} MB)")


def check_markdown(md_path: Path, expected_count: int) -> None:
    assert md_path.exists(), f"missing {md_path}"
    txt = md_path.read_text(encoding="utf-8")
    assert "## Оглавление" in txt, "Markdown missing TOC heading"
    assert '<span class="ref-run">' not in txt, "Markdown contains raw ref-run HTML"
    anchors = re.findall(r'<a id="(art-[^"]+)"></a>', txt)
    assert len(anchors) == expected_count, f"Markdown anchors {len(anchors)} != {expected_count}"
    print(f"Markdown: ok ({len(anchors)} articles, {md_path.stat().st_size / (1024 * 1024):.2f} MB)")


def check_series_pdf(pdf_path: Path, expected_title: str, expected_articles: int) -> None:
    assert pdf_path.exists(), f"missing series PDF {pdf_path}"
    doc = pymupdf.open(str(pdf_path))
    pages = len(doc)
    toc = doc.get_toc()
    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    assert pages >= 5, f"{pdf_path.name}: unexpectedly few pages: {pages}"
    assert size_mb <= 25, f"{pdf_path.name}: PDF too large: {size_mb:.2f} MB"
    assert len(toc) >= expected_articles + 2, f"{pdf_path.name}: too few TOC entries: {len(toc)}"
    verso_txt = doc[1].get_text()
    verso_norm = re.sub(r"\s+", " ", verso_txt)
    assert "blinov.monster" in verso_norm, f"{pdf_path.name}: verso missing blinov.monster"
    assert re.sub(r"\s+", " ", expected_title) in verso_norm, (
        f"{pdf_path.name}: verso missing title {expected_title!r} in {verso_norm[:200]!r}"
    )
    goto_links = 0
    for pno in range(min(5, pages)):
        for lk in doc[pno].get_links():
            if lk.get("kind") == pymupdf.LINK_GOTO:
                assert 0 <= lk["page"] < pages, f"{pdf_path.name}: bad GOTO on p.{pno + 1}: {lk['page']}"
                goto_links += 1
    assert goto_links >= expected_articles, f"{pdf_path.name}: expected >= {expected_articles} GOTO links, got {goto_links}"
    back_txt = doc[pages - 1].get_text().lower()
    assert "об авторе" in back_txt and "александр блинов" in back_txt, f"{pdf_path.name}: missing back colophon"
    doc.close()


def check_json(book_dir: Path) -> tuple[int, list[dict]]:
    manifest = json.loads((book_dir / "book-manifest.json").read_text(encoding="utf-8"))
    count = manifest["articlesCount"]
    assert count >= 389, f"expected >= 389 published articles, got {count}"
    assert manifest["pdfPages"] >= 500, f"unexpectedly few pdfPages: {manifest['pdfPages']}"
    for fmt in ("pdf", "md", "epub", "fb2"):
        assert fmt in manifest["files"], f"manifest missing {fmt}"
    series = manifest.get("series", [])
    assert len(series) == manifest["seriesCount"] and len(series) >= 8, (
        f"expected >= 8 series mini-books matching seriesCount, got {len(series)} / {manifest['seriesCount']}"
    )
    slugs = [s["slug"] for s in series]
    assert len(slugs) == len(set(slugs)), f"duplicate series slugs: {slugs}"
    assert not (book_dir / "book-corpus.json").exists(), "unexpected book-corpus.json in dist/book"
    print(f"JSON: ok ({count} articles, {manifest['seriesCount']} series, {manifest['mythsCount']} myths)")
    return count, series


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", default="dist")
    parser.add_argument("--render-dir", default=None)
    args = parser.parse_args()
    book_dir = Path(args.dist) / "book"
    count, series = check_json(book_dir)
    check_markdown(book_dir / "blinov-blog.md", count)
    check_epub(book_dir / "blinov-blog.epub")
    check_fb2(book_dir / "blinov-blog.fb2.zip")
    check_pdf(book_dir / "blinov-blog.pdf", Path(args.render_dir) if args.render_dir else None)
    for s in series:
        slug = s["slug"]
        check_epub(book_dir / "series" / f"{slug}.epub")
        check_series_pdf(book_dir / "series" / f"{slug}.pdf", s["title"], s["articlesCount"])
        print(f"  series {slug}: ok ({s['articlesCount']} arts, {s['pdfPages']} p.)")
    print("ALL BOOK CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
