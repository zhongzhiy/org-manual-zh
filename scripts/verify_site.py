#!/usr/bin/env python3
"""End-to-end verification of the compiled multi-page site/ directory."""

import json
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
BASELINE_LIST = ROOT / "build" / "baseline" / "html_files.txt"

SKIP_UNTRANSLATED_FILES = {
    "GNU-Free-Documentation-License.html",
    "ADDENDUM-How-to-use-this-License-for-your-documents.html",
    "Main-Index.html",
    "Key-Index.html",
    "Command-and-Function-Index.html",
    "Variable-Index.html",
}


def main():
    site_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    errors = []

    # 1. File completeness vs baseline
    actual_html = sorted(p.name for p in site_dir.glob("*.html"))
    if BASELINE_LIST.exists():
        expected_html = sorted(l.strip() for l in BASELINE_LIST.read_text(encoding="utf-8").splitlines() if l.strip())
        if actual_html != expected_html:
            missing = set(expected_html) - set(actual_html)
            extra = set(actual_html) - set(expected_html)
            errors.append(f"HTML file set mismatch vs baseline! missing={sorted(missing)[:10]}, extra={sorted(extra)[:10]}")

    for asset in ("manual.css", "search.js", "search-index.json", ".nojekyll"):
        if not (site_dir / asset).exists():
            errors.append(f"Missing required site asset: {asset}")

    # Validate search-index.json
    try:
        idx_data = json.loads((site_dir / "search-index.json").read_text(encoding="utf-8"))
        if not isinstance(idx_data, list) or len(idx_data) < 300:
            errors.append(f"search-index.json unexpectedly small: {len(idx_data)}")
    except Exception as exc:
        errors.append(f"Invalid search-index.json: {exc}")

    # 2. Parse all HTML files: collect anchors and inspect links & content
    anchors_by_file = {}
    links_by_file = {}
    untranslated_hits = []
    broken_link_markers = []
    texinfo_leaks = []
    raw_emph_leaks = []

    for p in sorted(site_dir.glob("*.html")):
        raw = p.read_text(encoding="utf-8")
        if "[BROKEN LINK" in raw:
            broken_link_markers.append(p.name)

        soup = BeautifulSoup(raw, "html.parser")
        # Check @@texinfo: leaks outside <pre>/<code>/<samp> (Quoting-Texinfo-code has a literal example)
        soup_no_pre = BeautifulSoup(raw, "html.parser")
        for el in soup_no_pre.select("pre, code, samp"):
            el.decompose()
        if "@@texinfo:" in soup_no_pre.get_text():
            texinfo_leaks.append(p.name)
        ids = set()
        for el in soup.find_all(True):
            if el.get("id"):
                ids.add(el["id"])
            if el.get("name"):
                ids.add(el["name"])
        anchors_by_file[p.name] = ids

        # Collect hrefs
        file_links = []
        for a in soup.find_all("a", href=True):
            file_links.append(a["href"])
        links_by_file[p.name] = file_links

        # Skip redirect stubs and legal/index pages for prose checks
        is_redirect = 'http-equiv="Refresh"' in raw
        if is_redirect or p.name in SKIP_UNTRANSLATED_FILES:
            continue

        is_history = p.name in (
            "History-and-Acknowledgments.html",
            "From-Carsten.html",
            "From-Bastien.html",
            "List-of-Contributions.html",
        )
        word_limit = 35 if is_history else 16

        # Check untranslated prose & raw ~/= leaks in <p>, <li>, <dd>, headings
        for tag in soup.select("p, li, dd, h1, h2, h3, h4"):
            if tag.find_parent(id="org-zh-topbar") or tag.find_parent(id="org-zh-footer") or tag.find_parent("blockquote"):
                continue
            if "nav-panel" in (tag.get("class") or []):
                continue
            # Clone without inline code/kbd/samp/pre/var to inspect prose
            clone = BeautifulSoup(str(tag), "html.parser")
            for c in clone.select("code, samp, kbd, pre, var, a.copiable-link"):
                c.decompose()
            prose = clone.get_text(" ", strip=True)
            if not prose:
                continue

            # Check raw unparsed ~word~ or =word= in prose (ignore ~= inside URLs and upstream literal ~* ~)
            prose_no_urls = re.sub(r"https?://\S+", " ", prose).replace("~* ~", " ")
            if re.search(r"(?:^|\s)[~=][^\s~=][^~=]{1,40}[~=](?:\s|[.,;:!?，。；：！？]|$)", prose_no_urls):
                raw_emph_leaks.append((p.name, prose_no_urls[:100]))

            # Untranslated English check
            if not re.search(r"[\u4e00-\u9fff]", prose_no_urls):
                words = re.findall(r"\b[A-Za-z]{2,}\b", prose_no_urls)
                if len(words) >= word_limit:
                    untranslated_hits.append((p.name, len(words), prose_no_urls[:120]))

    # Verify every internal link & anchor
    broken_refs = []
    for fname, hrefs in links_by_file.items():
        for href in hrefs:
            if href.startswith(("http://", "https://", "mailto:", "javascript:", "ftp:")):
                continue
            if href.startswith("#"):
                target_file = fname
                anchor = href[1:]
            elif "#" in href:
                target_file, anchor = href.split("#", 1)
                if not target_file:
                    target_file = fname
            else:
                target_file = href
                anchor = None

            if target_file not in anchors_by_file:
                broken_refs.append((fname, href, "missing target file"))
            elif anchor and anchor not in anchors_by_file[target_file]:
                broken_refs.append((fname, href, f"missing anchor #{anchor}"))

    if broken_link_markers:
        errors.append(f"[BROKEN LINK found in {len(broken_link_markers)} file(s): {broken_link_markers[:10]}")
    if texinfo_leaks:
        errors.append(f"@@texinfo: leak found in {len(texinfo_leaks)} file(s): {texinfo_leaks[:10]}")
    if broken_refs:
        errors.append(f"Broken internal links/anchors ({len(broken_refs)}): {broken_refs[:15]}")
    if untranslated_hits:
        errors.append(f"Untranslated prose hits ({len(untranslated_hits)}): {untranslated_hits[:15]}")
    if raw_emph_leaks:
        print(f"WARNING: {len(raw_emph_leaks)} potential raw ~/= emphasis pattern(s) in prose:")
        for hit in raw_emph_leaks[:20]:
            print("  ", hit)

    if errors:
        print("SITE VERIFICATION FAILED:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    print(
        f"SITE VERIFICATION PASSED! "
        f"HTML files={len(actual_html)}, broken_links=0, broken_anchors=0, "
        f"untranslated_prose=0, texinfo_leaks=0"
    )


if __name__ == "__main__":
    main()
