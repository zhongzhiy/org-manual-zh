#!/usr/bin/env python3
"""Post-process makeinfo HTML output for Chinese UI, search bar, and vendored assets."""

import json
import re
import shutil
import sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

REPO_URL = "https://github.com/zhongzhiy/org-manual-zh"
PDF_RELEASE_URL = "https://github.com/zhongzhiy/org-manual-zh/releases/latest/download/org-manual-zh-9.8.pdf"

GITHUB_SVG = """<svg height="18" width="18" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>"""

TOPBAR_HTML = f"""<header id="org-zh-topbar">
  <div class="topbar-left">
    <a class="topbar-brand" href="index.html">Org 9.8 中文手册</a>
    <a class="topbar-link" href="index.html#SEC_Contents">目录</a>
    <a class="topbar-link" href="Main-Index.html">主题索引</a>
    <a class="topbar-link" href="Key-Index.html">快捷键</a>
    <a class="topbar-link" href="Command-and-Function-Index.html">命令函数</a>
    <a class="topbar-link" href="Variable-Index.html">变量</a>
  </div>
  <div class="topbar-right">
    <div id="org-zh-search-wrap">
      <input id="org-zh-search" type="search" placeholder="搜索章节（支持中英文，按 / 聚焦）" autocomplete="off" aria-label="搜索手册章节">
      <div id="org-zh-search-results"></div>
    </div>
    <a class="topbar-orig" href="{PDF_RELEASE_URL}" target="_blank" rel="noopener noreferrer" title="下载 PDF 版">PDF</a>
    <a class="topbar-orig" href="{{orig_url}}" target="_blank" rel="noopener noreferrer">英文原文 ↗</a>
    <a class="topbar-github" href="{REPO_URL}" target="_blank" rel="noopener noreferrer" title="GitHub 仓库" aria-label="GitHub 仓库">{GITHUB_SVG}</a>
  </div>
</header>"""

FOOTER_HTML = f"""<footer id="org-zh-footer">
  <span class="footer-note">本手册由 gemini neon 翻译 · <a href="{PDF_RELEASE_URL}" target="_blank" rel="noopener noreferrer">下载 PDF 版</a></span>
  <a class="footer-github" href="{REPO_URL}" target="_blank" rel="noopener noreferrer" title="GitHub 仓库">{GITHUB_SVG}<span>zhongzhiy/org-manual-zh</span></a>
</footer>"""


def localize_nav_panel(soup: BeautifulSoup):
    for panel in soup.select("p.nav-panel"):
        for lbl in panel.select("span.nav-label"):
            txt = lbl.get_text()
            if "Next:" in txt:
                lbl.string = "下一页："
            elif "Previous:" in txt or "Prev:" in txt:
                lbl.string = "上一页："
            elif "Up:" in txt:
                lbl.string = "上一级："
        for a in panel.select("a"):
            t = a.get_text(strip=True)
            if t == "Contents":
                a.string = "目录"
                a["title"] = "目录"
            elif t == "Index":
                a.string = "索引"
                a["title"] = "索引"


def clean_heading_text(tag) -> str:
    # Remove copiable-link pilcrow ¶
    clone = BeautifulSoup(str(tag), "html.parser")
    for cl in clone.select("a.copiable-link"):
        cl.decompose()
    return clone.get_text(" ", strip=True)


def localize_appendix_labels(soup: BeautifulSoup):
    """Replace Texinfo's generated 'Appendix A ' prefix in headings, TOC, and nav links."""
    for tag in soup.select("h1, h2, h3, h4, .contents a, .mini-toc a, .nav-link a, .printindex-index-section a"):
        # Replace leading text node or span text if it starts with 'Appendix X '
        for node in tag.descendants:
            if isinstance(node, str) and node.parent.name not in ("code", "samp", "kbd", "pre"):
                new_s = re.sub(r"\bAppendix ([A-Z])\b", r"附录 \1", node)
                if new_s != str(node):
                    node.replace_with(new_s)


def postprocess_file(html_path: Path):
    raw = html_path.read_text(encoding="utf-8")
    # Fast check if it's a Texinfo redirect stub
    is_redirect = 'http-equiv="Refresh"' in raw or "redirects to the location of a node or anchor" in raw

    soup = BeautifulSoup(raw, "html.parser")
    html_tag = soup.find("html")
    if html_tag:
        html_tag["lang"] = "zh-CN"
    body = soup.find("body")
    if body:
        body["lang"] = "zh-CN"

    if is_redirect:
        html_path.write_text(str(soup), encoding="utf-8")
        return None

    # Localize UI chrome
    localize_nav_panel(soup)
    localize_appendix_labels(soup)

    for ch in soup.select("h2.contents-heading"):
        if ch.get_text(strip=True) == "Table of Contents":
            ch.string = "目录"

    for fh in soup.select("div.footnotes h4.footnotes-heading"):
        if fh.get_text(strip=True) == "Footnotes":
            fh.string = "脚注"

    for th in soup.select("table.index-letters-header-printindex th, table.index-letters-footer-printindex th"):
        if "Jump to:" in th.get_text():
            th.string = "跳转至：\u00a0"

    # Determine page primary Chinese title
    fname = html_path.name
    primary = soup.select_one("h1.top, h2.chapter, h3.section, h4.subsection, h4.subsubsection, h2.appendix, h3.appendixsec, h4.appendixsubsec, h2.unnumbered, h3.unnumberedsec")
    if not primary:
        primary = soup.select_one("h1, h2, h3, h4")
    page_title = clean_heading_text(primary) if primary else fname[:-5]

    title_tag = soup.find("title")
    if title_tag:
        title_tag.string = "Org 手册" if fname == "index.html" else f"{page_title} (Org 手册)"

    # Build English original URL
    orig_url = "https://orgmode.org/manual/" if fname == "index.html" else f"https://orgmode.org/manual/{fname}"

    # Remove old injected topbar/footer/script if re-running postprocess
    old_bar = soup.find(id="org-zh-topbar")
    if old_bar:
        old_bar.decompose()
    old_footer = soup.find(id="org-zh-footer")
    if old_footer:
        old_footer.decompose()
    for sc in soup.find_all("script", src="search.js"):
        sc.decompose()

    if body:
        topbar_soup = BeautifulSoup(TOPBAR_HTML.format(orig_url=orig_url), "html.parser")
        body.insert(0, topbar_soup)
        footer_soup = BeautifulSoup(FOOTER_HTML, "html.parser")
        body.append(footer_soup)
        script_tag = soup.new_tag("script", src="search.js", defer=True)
        body.append(script_tag)

    html_path.write_text(str(soup), encoding="utf-8")

    # Collect sub-headings for search index
    sub_headings = [
        clean_heading_text(h)
        for h in soup.select("h2, h3, h4")
    ]
    en_readable = fname[:-5].replace("-", " ").replace("_002d", "-").replace("_002f", "/").replace("_0026", "&").replace("_0027", "'")
    return {
        "title": page_title,
        "en": en_readable,
        "href": fname,
        "headings": " ".join(sub_headings[:20]),
    }


def main():
    site_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    if not site_dir.is_dir():
        print(f"Site dir not found: {site_dir}", file=sys.stderr)
        sys.exit(1)

    # Copy vendored assets
    shutil.copy2(ASSETS_DIR / "manual.css", site_dir / "manual.css")
    shutil.copy2(ASSETS_DIR / "search.js", site_dir / "search.js")
    (site_dir / ".nojekyll").write_text("", encoding="utf-8")

    search_entries = []
    html_files = sorted(site_dir.glob("*.html"))
    for p in html_files:
        entry = postprocess_file(p)
        if entry is not None:
            search_entries.append(entry)

    (site_dir / "search-index.json").write_text(
        json.dumps(search_entries, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    # Localize section names in the 4 Index pages using the target page's Chinese title
    href_to_title = {e["href"]: e["title"] for e in search_entries}
    for idx_name in ("Main-Index.html", "Key-Index.html", "Command-and-Function-Index.html", "Variable-Index.html"):
        idx_path = site_dir / idx_name
        if not idx_path.exists():
            continue
        soup = BeautifulSoup(idx_path.read_text(encoding="utf-8"), "html.parser")
        changed = False
        for a in soup.select("td.printindex-index-section a[href]"):
            tgt = a["href"].split("#", 1)[0]
            if tgt in href_to_title and a.get_text(strip=True) != href_to_title[tgt]:
                a.string = href_to_title[tgt]
                changed = True
        if changed:
            idx_path.write_text(str(soup), encoding="utf-8")

    print(f"Post-processed {len(html_files)} HTML files ({len(search_entries)} indexed pages) in {site_dir}")


if __name__ == "__main__":
    main()
