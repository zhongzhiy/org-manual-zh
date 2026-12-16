#!/usr/bin/env python3
"""Build Chinese PDF (pdf/org-manual-zh-9.8.pdf) from doc/org.texi via single-page HTML + Chromium + PyMuPDF."""

import re
import subprocess
import sys
from pathlib import Path
from bs4 import BeautifulSoup
import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parent.parent
DOC_ORG = ROOT / "doc" / "org-manual.org"
DOC_TEXI = ROOT / "doc" / "org.texi"
BUILD_PDF_DIR = ROOT / "build" / "pdf"
SINGLE_HTML = BUILD_PDF_DIR / "org.html"
PDF_CSS = ROOT / "assets" / "pdf.css"
OUT_PDF = ROOT / "pdf" / "org-manual-zh-9.8.pdf"

COVER_HTML = """<section id="pdf-cover">
  <div class="cover-kicker">GNU ORG MODE MANUAL · RELEASE 9.8</div>
  <h1 class="cover-title">Org 9.8 官方手册中文版</h1>
  <p class="cover-subtitle">基于 GNU Org Mode 上游源码（<code>doc/org-manual.org</code>）完整翻译</p>
  <div class="cover-meta">
    <p><strong>版本：</strong>Org 9.8（简体中文版）</p>
    <p><strong>译注：</strong>本手册由 gemini neon 翻译</p>
    <p><strong>在线阅读：</strong><a href="https://zhongzhiy.github.io/org-manual-zh/">https://zhongzhiy.github.io/org-manual-zh/</a></p>
    <p><strong>GitHub 仓库：</strong><a href="https://github.com/zhongzhiy/org-manual-zh">https://github.com/zhongzhiy/org-manual-zh</a></p>
  </div>
</section>"""


def run(cmd):
    print("+", " ".join(str(x) for x in cmd))
    subprocess.run(cmd, check=True)


def clean_heading_text(tag) -> str:
    clone = BeautifulSoup(str(tag), "html.parser")
    for cl in clone.select("a.copiable-link"):
        cl.decompose()
    return clone.get_text(" ", strip=True)


def localize_single_html(html_path: Path):
    raw = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw, "html.parser")

    html_tag = soup.find("html")
    if html_tag:
        html_tag["lang"] = "zh-CN"
    body = soup.find("body")
    if body:
        body["lang"] = "zh-CN"

    # Remove web nav panels & pilcrows
    for el in soup.select("p.nav-panel, a.copiable-link, ul.mini-toc"):
        el.decompose()

    # Localize Appendix prefix in headings, TOC, refs, and index sections
    for tag in soup.select("h1, h2, h3, h4, .contents a, a.ref, .printindex-index-section a"):
        for node in list(tag.descendants):
            if isinstance(node, str) and node.parent.name not in ("code", "samp", "kbd", "pre"):
                new_s = re.sub(r"\bAppendix ([A-Z])\b", r"附录 \1", str(node))
                if new_s != str(node):
                    node.replace_with(new_s)

    for ch in soup.select("h2.contents-heading"):
        if ch.get_text(strip=True) == "Table of Contents":
            ch.string = "目录"
    for fh in soup.select("div.footnotes h4.footnotes-heading"):
        if fh.get_text(strip=True) == "Footnotes":
            fh.string = "脚注"
    for th in soup.select("table.index-letters-header-printindex th, table.index-letters-footer-printindex th"):
        if "Jump to:" in th.get_text():
            th.string = "跳转至：\u00a0"

    # Map anchor IDs -> localized Chinese heading title for the 4 Index tables
    id_to_title = {}
    for h in soup.select("h1, h2, h3, h4"):
        txt = clean_heading_text(h)
        if not txt:
            continue
        if h.get("id"):
            id_to_title[h["id"]] = txt
        parent = h.parent
        if parent and parent.get("id"):
            id_to_title[parent["id"]] = txt
        # Also look at preceding <a class="anchor" id="...">
        prev = h.find_previous_sibling()
        if prev and prev.name == "a" and prev.get("id"):
            id_to_title[prev["id"]] = txt

    for a in soup.select("td.printindex-index-section a[href^='#']"):
        target_id = a["href"][1:]
        if target_id in id_to_title:
            a.string = id_to_title[target_id]

    # Replace inline/external styles with dedicated A4 pdf.css
    head = soup.find("head")
    if head:
        for st in head.find_all(["style", "link"]):
            if st.name == "style" or (st.name == "link" and "stylesheet" in (st.get("rel") or [])):
                st.decompose()
        style_tag = soup.new_tag("style", type="text/css")
        style_tag.string = PDF_CSS.read_text(encoding="utf-8")
        head.append(style_tag)

    if soup.title:
        soup.title.string = "Org 9.8 官方手册中文版"

    if body:
        cover = BeautifulSoup(COVER_HTML, "html.parser")
        body.insert(0, cover)

    html_path.write_text(str(soup), encoding="utf-8")

    # Extract hierarchical TOC structure from #SEC_Contents for PDF bookmarks fallback
    toc_entries = []  # (level, title, target_id)
    sec_contents = soup.find(id="SEC_Contents")
    if sec_contents:
        def walk_ul(ul, level):
            for li in ul.find_all("li", recursive=False):
                a = li.find("a", recursive=False)
                if a and a.get("href", "").startswith("#"):
                    toc_entries.append((level, a.get_text(" ", strip=True), a["href"][1:]))
                sub = li.find("ul", recursive=False)
                if sub:
                    walk_ul(sub, level + 1)
        top_ul = sec_contents.select_one("div.contents > ul")
        if top_ul:
            walk_ul(top_ul, 1)
    return toc_entries


def build_pdf_bookmarks_and_metadata(pdf_path: Path, toc_entries):
    doc = fitz.open(str(pdf_path))
    doc.set_metadata({
        "title": "Org 9.8 官方手册中文版",
        "author": "Org Mode 开发团队（本手册由 gemini neon 翻译）",
        "subject": "The Org Manual 9.8 Simplified Chinese Translation",
        "keywords": "Org mode, Emacs, Org Manual, 中文手册, Release 9.8",
        "creator": "Emacs ox-texinfo + GNU Texinfo + Chromium",
    })

    existing_toc = doc.get_toc()
    if len(existing_toc) < 20 and toc_entries:
        # Resolve exact page numbers for TOC links directly from rendered TOC pages!
        dest_to_page = {}
        title_to_page = {}
        for pno in range(min(30, len(doc))):
            page = doc[pno]
            for lk in page.get_links():
                if lk.get("kind") in (fitz.LINK_GOTO, fitz.LINK_NAMED) and isinstance(lk.get("page"), int) and lk["page"] >= 0:
                    pnum = lk["page"] + 1  # 1-based
                    dest = lk.get("nameddest") or ""
                    if dest and dest not in dest_to_page:
                        dest_to_page[dest] = pnum
                    rect = fitz.Rect(lk["from"])
                    txt = re.sub(r"\s+", " ", page.get_text("text", clip=rect)).strip()
                    if txt and txt not in title_to_page:
                        title_to_page[txt] = pnum

        new_toc = [[1, "Org 9.8 官方手册中文版", 1], [1, "目录", 3]]
        last_page = 3
        for lvl, title, target_id in toc_entries:
            tnorm = re.sub(r"\s+", " ", title).strip()
            pnum = dest_to_page.get(target_id) or title_to_page.get(tnorm) or last_page
            if pnum < last_page:
                pnum = last_page
            last_page = pnum
            new_toc.append([min(lvl, 4), tnorm, pnum])
        doc.set_toc(new_toc)

    tmp_pdf = pdf_path.with_suffix(".tmp.pdf")
    doc.save(str(tmp_pdf), garbage=4, deflate=True)
    doc.close()
    tmp_pdf.replace(pdf_path)


def main():
    BUILD_PDF_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

    if not DOC_TEXI.exists():
        run(["emacs", "--batch", "-l", str(ROOT / "scripts" / "build_manual.el"), str(DOC_ORG), str(DOC_TEXI)])

    run([
        "makeinfo", "--html", "--no-split", "--number-sections",
        "-c", "NODE_NAME_IN_INDEX=0",
        "-c", "NODE_NAME_IN_MENU=0",
        "-c", "XREF_USE_NODE_NAME_ARG=0",
        "-o", str(SINGLE_HTML), str(DOC_TEXI),
    ])

    toc_entries = localize_single_html(SINGLE_HTML)
    print(f"Prepared single-page print HTML ({len(toc_entries)} TOC entries)")

    run([
        "chromium",
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        f"file://{SINGLE_HTML}",
    ])

    build_pdf_bookmarks_and_metadata(OUT_PDF, toc_entries)
    doc = fitz.open(str(OUT_PDF))
    size_mb = OUT_PDF.stat().st_size / (1024 * 1024)
    print(f"Built {OUT_PDF}: {len(doc)} pages, {size_mb:.2f} MB, {len(doc.get_toc())} PDF bookmarks")
    doc.close()


if __name__ == "__main__":
    main()
