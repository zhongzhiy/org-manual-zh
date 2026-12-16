#!/usr/bin/env python3
"""Strict structural & translation validator for Org manual chunks.

Usage:
    python3 scripts/validate_chunk.py chunks/en/chunk_001.org chunks/zh/chunk_001.org
"""

import re
import sys
from collections import Counter
from pathlib import Path

VERBATIM_DIRECTIVES = {
    "cindex", "findex", "vindex", "kindex", "pindex",
    "texinfo", "attr_texinfo", "include", "setupfile",
    "export_file_name", "texinfo_dir_category", "texinfo_dir_name",
    "texinfo_dir_desc", "startup", "options", "name", "tblfm", "header",
}

BLOCK_RE_BEGIN = re.compile(r"^\s*#\+begin_([a-z0-9_-]+)\b", re.I)
BLOCK_RE_END = re.compile(r"^\s*#\+end_([a-z0-9_-]+)\b", re.I)


def extract_features(text: str):
    lines = text.splitlines()
    headings = []
    non_desc_props = []
    desc_count = 0
    verbatim_lines = []
    block_begins = Counter()
    block_ends = Counter()
    prose_lines = []

    in_code_block = False  # src / example / export
    in_quote_block = False
    in_drawer = False
    current_heading = ""

    for idx, line in enumerate(lines, 1):
        mb = BLOCK_RE_BEGIN.match(line)
        me = BLOCK_RE_END.match(line)
        if mb:
            btype = mb.group(1).lower()
            block_begins[btype] += 1
            if btype in ("src", "example", "export"):
                in_code_block = True
            elif btype == "quote":
                in_quote_block = True
            continue
        if me:
            btype = me.group(1).lower()
            block_ends[btype] += 1
            if btype in ("src", "example", "export"):
                in_code_block = False
            elif btype == "quote":
                in_quote_block = False
            continue

        if in_code_block:
            continue

        # Headings
        hm = re.match(r"^(\*+) (.+)$", line)
        if hm:
            stars = len(hm.group(1))
            title = hm.group(2).strip()
            headings.append((idx, stars, title))
            current_heading = title
            continue

        # Property drawers
        stripped = line.strip()
        if stripped == ":PROPERTIES:":
            in_drawer = True
            continue
        if stripped == ":END:" and in_drawer:
            in_drawer = False
            continue
        if in_drawer:
            pm = re.match(r"^:([A-Za-z0-9_-]+):\s*(.*)$", stripped)
            if pm:
                key, val = pm.group(1), pm.group(2)
                if key == "DESCRIPTION":
                    desc_count += 1
                else:
                    non_desc_props.append(f":{key}: {val}".strip())
            else:
                non_desc_props.append(stripped)
            continue

        # Directives
        dm = re.match(r"^\s*#\+([A-Za-z0-9_-]+):\s*(.*)$", line)
        if dm:
            kw = dm.group(1).lower()
            if kw in VERBATIM_DIRECTIVES:
                verbatim_lines.append(f"#+{kw}: {dm.group(2).strip()}")
            continue

        # Fixed-width lines / table separator / formula lines
        if line.lstrip().startswith(": ") or line.lstrip() == ":":
            continue

        if not in_quote_block:
            prose_lines.append((idx, line, current_heading))

    # Extract macros, link targets, footnotes outside src/example/export blocks
    non_code_text = "\n".join(l for _, l, _ in prose_lines)
    # Macros from full non-code text (including quote blocks!)
    non_code_all_lines = []
    in_c = False
    for line in lines:
        mb = BLOCK_RE_BEGIN.match(line)
        me = BLOCK_RE_END.match(line)
        if mb and mb.group(1).lower() in ("src", "example", "export"):
            in_c = True
            non_code_all_lines.append("")
            continue
        if me and me.group(1).lower() in ("src", "example", "export"):
            in_c = False
            non_code_all_lines.append("")
            continue
        non_code_all_lines.append("" if in_c or line.lstrip().startswith(": ") else line)

    non_code_all = "\n".join(non_code_all_lines)

    macros = Counter()
    for m in re.finditer(r"\{\{\{([^}]+)\}\}\}", non_code_all):
        raw_m = re.sub(r"\s+", " ", m.group(1)).strip()
        # Allow cite(...) text translation while still checking macro presence
        if raw_m.startswith("cite("):
            macros["cite(...)"] += 1
        else:
            macros[raw_m] += 1

    # Strip inline =...= and ~...~ before extracting link targets
    stripped_verb = re.sub(
        r"(?:^|(?<=[-\s('\"{\u3001\u3002\uff0c\uff1a\uff1b\uff01\uff1f\uff08\u3010\u300a\u300c\u300e\u201c\u2018\u2014]))([=~])(?=\S)(?:.|\n)*?(?<=\S)\1(?=$|[-\s.,:;!?'\")}\[\]\u3001\u3002\uff0c\uff1a\uff1b\uff01\uff1f\uff09\u3011\u300b\u300d\u300f\u201d\u2019\u2014])",
        " ",
        non_code_all,
    )
    link_targets = Counter()
    for m in re.finditer(r"\[\[([^\]]+)\](?:\[[^\]]+\])?\]", stripped_verb):
        tgt = re.sub(r"\s+", " ", m.group(1)).strip()
        link_targets[tgt] += 1

    footnotes = Counter(re.findall(r"\[fn:[0-9]+\]", non_code_all))

    # Paragraph / list-item count (non-empty prose blocks)
    para_count = 0
    in_para = False
    for _, line, _ in prose_lines:
        s = line.strip()
        if not s or s.startswith("|"):
            in_para = False
            continue
        if re.match(r"^(?:[-+*]|[0-9]+[.)])\s+", s):
            para_count += 1
            in_para = True
        elif not in_para:
            para_count += 1
            in_para = True

    return {
        "headings": headings,
        "non_desc_props": non_desc_props,
        "desc_count": desc_count,
        "verbatim_lines": verbatim_lines,
        "block_begins": block_begins,
        "block_ends": block_ends,
        "macros": macros,
        "link_targets": link_targets,
        "footnotes": footnotes,
        "prose_lines": prose_lines,
        "para_count": para_count,
        "non_code_all": non_code_all,
    }


def check_untranslated_prose(zh_feat, en_path: Path):
    errors = []
    # History/Acknowledgments has many proper names & lists of contributors
    is_history = any("History and Acknowledgments" in h[2] or "历史与致谢" in h[2] or "From Carsten" in h[2] for h in zh_feat["headings"])
    word_limit = 35 if is_history else 18

    # Group prose_lines into paragraphs
    paras = []
    cur = []
    cur_heading = ""
    cur_start = 0
    for idx, line, hd in zh_feat["prose_lines"]:
        s = line.strip()
        if not s or s.startswith("|") or s.startswith("#"):
            if cur:
                paras.append((cur_start, " ".join(cur), cur_heading))
                cur = []
            continue
        if not cur:
            cur_start = idx
            cur_heading = hd
        cur.append(s)
    if cur:
        paras.append((cur_start, " ".join(cur), cur_heading))

    for ln, ptext, hd in paras:
        # Remove code/verbatim spans, macros, link targets, footnote markers, URLs
        cleaned = re.sub(r"~[^~]+~|=[^=]+=", " ", ptext)
        cleaned = re.sub(r"\{\{\{[^}]+\}\}\}", " ", cleaned)
        cleaned = re.sub(r"\[fn:[0-9]+\]", " ", cleaned)
        cleaned = re.sub(r"\[\[([^\]]+)\]\[([^\]]+)\]\]", r"\2", cleaned)
        cleaned = re.sub(r"\[\[[^\]]+\]\]", " ", cleaned)
        cleaned = re.sub(r"https?://\S+", " ", cleaned)
        # Check if paragraph has NO Chinese chars and many English words
        if not re.search(r"[\u4e00-\u9fff]", cleaned):
            words = re.findall(r"\b[A-Za-z]{2,}\b", cleaned)
            if len(words) >= word_limit:
                errors.append(
                    f"L{ln} ({hd}): Untranslated English paragraph ({len(words)} words, 0 CJK chars): {cleaned[:120]!r}"
                )
    return errors


def check_cjk_emphasis_collisions(zh_feat):
    """Detect CJK characters immediately adjacent to ~code~ or =verbatim= without space."""
    errors = []
    cjk = r"[\u4e00-\u9fff]"
    # Scan each non-code, non-property, non-directive line
    for idx, line, _ in zh_feat["prose_lines"]:
        if line.strip().startswith("|") or line.strip().startswith("#"):
            continue
        # Remove {{{...}}} and [[...]] targets first so URLs/macros don't trigger
        s = re.sub(r"\{\{\{[^}]+\}\}\}", " ", line)
        s = re.sub(r"\[\[[^\]]+\](?:\[([^\]]+)\])?\]", lambda m: m.group(1) or " ", s)
        # Check patterns like 中文~code~ or ~code~中文 or 中文=verb= or =verb=中文
        for m in re.finditer(
            rf"(?:{cjk}[~=][^\s~=]|[^\s~=][~=]{cjk})",
            s,
        ):
            # Verify there is a matching delimiter on the same line (avoid false positive on literal ~ or = alone)
            snippet = s[max(0, m.start() - 12):min(len(s), m.end() + 12)]
            delim = "~" if "~" in m.group(0) else "="
            if s.count(delim) >= 2:
                errors.append(
                    f"L{idx}: Missing space between Chinese character and `{delim}` marker: {snippet!r}"
                )
    return errors


def validate(en_path: Path, zh_path: Path):
    if not en_path.exists():
        return [f"Missing English source chunk: {en_path}"]
    if not zh_path.exists():
        return [f"Missing Chinese translated chunk: {zh_path}"]

    en_text = en_path.read_text(encoding="utf-8")
    zh_text = zh_path.read_text(encoding="utf-8")
    en = extract_features(en_text)
    zh = extract_features(zh_text)

    errors = []

    # 1. Headings count & star levels
    if len(en["headings"]) != len(zh["headings"]):
        errors.append(
            f"Heading count mismatch: en={len(en['headings'])}, zh={len(zh['headings'])}"
        )
    else:
        for i, ((_, es, et), (zl, zs, zt)) in enumerate(zip(en["headings"], zh["headings"])):
            if es != zs:
                errors.append(f"Heading #{i+1} L{zl}: star level {zs} != expected {es} ({zt!r})")
            if ":noexport:" in et and ":noexport:" not in zt:
                errors.append(f"Heading #{i+1} L{zl}: missing :noexport: tag in {zt!r}")

    # 2. Non-DESCRIPTION properties
    if en["non_desc_props"] != zh["non_desc_props"]:
        en_c = Counter(en["non_desc_props"])
        zh_c = Counter(zh["non_desc_props"])
        missing = list((en_c - zh_c).elements())
        extra = list((zh_c - en_c).elements())
        errors.append(
            f"Non-DESCRIPTION properties mismatch! Missing={missing[:5]}, Extra={extra[:5]}"
        )
    if en["desc_count"] != zh["desc_count"]:
        errors.append(f":DESCRIPTION: count mismatch: en={en['desc_count']}, zh={zh['desc_count']}")

    # 3. Verbatim directives
    if en["verbatim_lines"] != zh["verbatim_lines"]:
        en_v = Counter(en["verbatim_lines"])
        zh_v = Counter(zh["verbatim_lines"])
        missing = list((en_v - zh_v).elements())
        extra = list((zh_v - en_v).elements())
        errors.append(
            f"Verbatim directive lines mismatch! Missing={missing[:5]}, Extra={extra[:5]}"
        )

    # 4. Block counts
    if en["block_begins"] != zh["block_begins"] or en["block_ends"] != zh["block_ends"]:
        errors.append(
            f"Block count mismatch: en_begin={dict(en['block_begins'])}, zh_begin={dict(zh['block_begins'])}, en_end={dict(en['block_ends'])}, zh_end={dict(zh['block_ends'])}"
        )

    # 5. Macros
    if en["macros"] != zh["macros"]:
        missing = dict(en["macros"] - zh["macros"])
        extra = dict(zh["macros"] - en["macros"])
        errors.append(f"Macros {{{{...}}}} mismatch! Missing={missing}, Extra={extra}")

    # 6. Link targets
    if en["link_targets"] != zh["link_targets"]:
        missing = dict(en["link_targets"] - zh["link_targets"])
        extra = dict(zh["link_targets"] - en["link_targets"])
        errors.append(f"Link targets mismatch! Missing={missing}, Extra={extra}")

    # 7. Footnotes
    if en["footnotes"] != zh["footnotes"]:
        missing = dict(en["footnotes"] - zh["footnotes"])
        extra = dict(zh["footnotes"] - en["footnotes"])
        errors.append(f"Footnote markers [fn:N] mismatch! Missing={missing}, Extra={extra}")

    # 8. Completeness (paragraphs / list items)
    if en["para_count"] >= 4 and zh["para_count"] < int(en["para_count"] * 0.72):
        errors.append(
            f"Possible truncation: zh paragraph/item count ({zh['para_count']}) < 72% of en ({en['para_count']})"
        )

    # 9. Untranslated prose
    errors.extend(check_untranslated_prose(zh, en_path))

    # 10. CJK letter + ~/= collision
    errors.extend(check_cjk_emphasis_collisions(zh))

    return errors


def main():
    if len(sys.argv) != 3:
        print("Usage: validate_chunk.py <en_chunk> <zh_chunk>", file=sys.stderr)
        sys.exit(2)
    en_path = Path(sys.argv[1])
    zh_path = Path(sys.argv[2])
    errs = validate(en_path, zh_path)
    if errs:
        print(f"FAILED {zh_path} ({len(errs)} error(s)):", file=sys.stderr)
        for e in errs:
            print("  -", e, file=sys.stderr)
        sys.exit(1)
    print(f"OK {zh_path}")


if __name__ == "__main__":
    main()
