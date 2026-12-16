#!/usr/bin/env python3
"""Preprocess doc/org-manual.upstream.org -> doc/org-manual.en.org and split into chunks.

1. Maps every exportable heading 1-to-1 to its baseline @node / @anchor name in
   build/baseline/org.texi and sets :ALT_TITLE: so HTML filenames stay identical
   to the official English manual after headings are translated to Chinese.
2. Assigns unique :CUSTOM_ID: sec-... to headings referenced by [[*...]] links
   (outside verbatim/code/example blocks) and rewrites [[*Target]] -> [[#sec-...]]
   (adding [Target] description when target is UNNUMBERED: notoc or level >= 5).
3. Splits doc/org-manual.en.org into clean chunks under chunks/en/ + chunks/manifest.json.
"""

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_ORG = ROOT / "doc" / "org-manual.upstream.org"
BASELINE_TEXI = ROOT / "build" / "baseline" / "org.texi"
OUT_EN_ORG = ROOT / "doc" / "org-manual.en.org"
CHUNKS_EN_DIR = ROOT / "chunks" / "en"
MANIFEST_PATH = ROOT / "chunks" / "manifest.json"


def parse_baseline_targets(texi_text: str):
    """Extract ordered list of (kind, name, heading_cmd) from baseline org.texi,
    excluding @node Top and the @anchor inside fdl.org.
    """
    lines = texi_text.splitlines()
    targets = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("@node "):
            name = line[6:].strip()
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if name != "Top":
                targets.append(("node", name, nxt))
        elif line.startswith("@anchor{"):
            if line.endswith("}"):
                name = line[8:-1]
            else:
                # e.g. @anchor{Summaries in deeply nested hierarchy}Summaries...
                m = re.match(r"^@anchor\{([^}]+)\}", line)
                name = m.group(1) if m else None
            if name and name not in (
                "ADDENDUM How to use this License for your documents",
                "x-overriding-factory-styles",
            ):
                nxt = lines[i + 1] if i + 1 < len(lines) else ""
                targets.append(("anchor", name, nxt))
        i += 1
    return targets


def parse_headings(lines):
    """Find all real headings and their property drawers in org-manual.upstream.org."""
    in_block = False
    headings = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^\s*#\+(begin_src|begin_example|begin_export)\b", line, re.I):
            in_block = True
            i += 1
            continue
        if re.match(r"^\s*#\+(end_src|end_example|end_export)\b", line, re.I):
            in_block = False
            i += 1
            continue
        if not in_block:
            m = re.match(r"^(\*+) (.+)$", line)
            if m:
                level = len(m.group(1))
                raw_title = m.group(2)
                has_noexport = bool(re.search(r"\s+:noexport:\s*$", raw_title))
                clean_title = re.sub(r"\s+:noexport:\s*$", "", raw_title).strip()
                props = {}
                prop_start = None
                prop_end = None
                j = i + 1
                if j < len(lines) and lines[j].strip() == ":PROPERTIES:":
                    prop_start = j
                    j += 1
                    while j < len(lines) and lines[j].strip() != ":END:":
                        pm = re.match(r"^:([A-Za-z0-9_-]+):\s*(.*)$", lines[j].strip())
                        if pm:
                            props[pm.group(1)] = pm.group(2)
                        j += 1
                    prop_end = j
                headings.append({
                    "line_idx": i,
                    "level": level,
                    "raw_title": raw_title,
                    "clean_title": clean_title,
                    "has_noexport": has_noexport,
                    "props": props,
                    "prop_start": prop_start,
                    "prop_end": prop_end,
                })
        i += 1
    return headings


def untexinfo_node_name(name: str) -> str:
    """Convert Texinfo commands inside a baseline @node/@anchor name back to plain text
    suitable for :ALT_TITLE: (since ox-texinfo escapes @ in :ALT_TITLE:).
    """
    s = name.replace("@LaTeX{}", "LaTeX").replace("@TeX{}", "TeX")
    s = re.sub(r"@(?:samp|code|kbd|var|cite)\{([^}]*)\}", r"\1", s)
    s = s.replace("@@", "@").replace("@{", "{").replace("@}", "}")
    return s


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"@kbd\{([^}]*)\}", r"\1", s)
    s = re.sub(r"@latex\{\}", "latex", s)
    s = re.sub(r"@tex\{\}", "tex", s)
    s = re.sub(r"@[a-z]+\{([^}]*)\}", r"\1", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return "sec-" + (s or "item")


def mask_inline_verbatim(line: str):
    """Return list of (start, end) ranges for =...= and ~...~ inline spans."""
    spans = []
    # Org inline code/verbatim rules (approximation sufficient for org-manual prose)
    for m in re.finditer(r"(?<![A-Za-z0-9])([=~])(?=\S)(.+?)(?<=\S)\1(?![A-Za-z0-9])", line):
        spans.append((m.start(), m.end()))
    return spans


def rewrite_links_in_lines(lines, title_to_heading):
    """Rewrite [[*Target]] and [[*Target][Desc]] outside code/example/verbatim spans."""
    # First identify non-rewriteable line indices (code, example, export, fixed-width)
    protected = [False] * len(lines)
    in_block = False
    for idx, l in enumerate(lines):
        if re.match(r"^\s*#\+(begin_src|begin_example|begin_export)\b", l, re.I):
            in_block = True
            protected[idx] = True
            continue
        if re.match(r"^\s*#\+(end_src|end_example|end_export)\b", l, re.I):
            in_block = False
            protected[idx] = True
            continue
        if in_block or l.lstrip().startswith(": "):
            protected[idx] = True

    # Process paragraph-by-paragraph on unprotected lines so multi-line links AND
    # multi-line =...= verbatim spans (like line 3229) are handled accurately!
    new_lines = list(lines)
    para_indices = []
    rewritten_count = 0
    referenced_headings = []

    def process_paragraph(indices):
        nonlocal rewritten_count
        if not indices:
            return
        para_text = "\n".join(new_lines[idx] for idx in indices)
        if "[[*" not in para_text:
            return

        # Find all inline =...= / ~...~ spans across the paragraph
        verbatim_spans = [
            (m.start(), m.end())
            for m in re.finditer(
                r"(?:^|(?<=[-\s('\"{]))([=~])(?=\S)(?:.|\n)*?(?<=\S)\1(?=$|[-\s.,:;!?'\")}\[\]])",
                para_text,
            )
        ]

        def in_verbatim(pos):
            return any(a <= pos < b for a, b in verbatim_spans)

        out = []
        last = 0
        for m in re.finditer(r"\[\[\*([^\]]+)\](?:\[([^\]]+)\])?\]", para_text):
            if in_verbatim(m.start()):
                continue
            raw_target = m.group(1)
            desc = m.group(2)
            norm_target = re.sub(r"\s+", " ", raw_target).strip()
            if norm_target not in title_to_heading:
                raise RuntimeError(f"Unmatched internal link [[*{raw_target}]] in:\n{para_text}")
            h = title_to_heading[norm_target]
            referenced_headings.append(h)
            cid = h["custom_id"]
            is_unnumbered = (h["props"].get("UNNUMBERED") == "notoc") or (h["level"] >= 5)
            out.append(para_text[last:m.start()])
            if desc is not None:
                out.append(f"[[#{cid}][{desc}]]")
            elif is_unnumbered:
                # Provide visible description so translator translates anchor link text
                clean_disp = re.sub(r"\s+", " ", raw_target).strip()
                out.append(f"[[#{cid}][{clean_disp}]]")
            else:
                out.append(f"[[#{cid}]]")
            last = m.end()
            rewritten_count += 1

        if last == 0:
            return
        out.append(para_text[last:])
        replaced = "".join(out)
        rep_lines = replaced.split("\n")
        if len(rep_lines) <= len(indices):
            for k, idx in enumerate(indices):
                new_lines[idx] = rep_lines[k] if k < len(rep_lines) else None
        else:
            new_lines[indices[0]] = replaced
            for idx in indices[1:]:
                new_lines[idx] = None

    for idx, l in enumerate(lines):
        if protected[idx] or l.strip() == "" or re.match(r"^\*+ ", l) or l.strip() in (":PROPERTIES:", ":END:") or re.match(r"^:[A-Za-z0-9_-]+:", l) or l.startswith("#+"):
            process_paragraph(para_indices)
            para_indices = []
        else:
            para_indices.append(idx)
    process_paragraph(para_indices)

    return new_lines, rewritten_count


def main():
    upstream_text = UPSTREAM_ORG.read_text(encoding="utf-8")
    texi_text = BASELINE_TEXI.read_text(encoding="utf-8")

    lines = upstream_text.splitlines(keepends=False)
    targets = parse_baseline_targets(texi_text)
    headings = parse_headings(lines)

    exportable = [
        h for h in headings
        if not h["has_noexport"] and h["clean_title"] not in ("Copying", "Footnotes")
    ]
    if len(exportable) != len(targets):
        raise RuntimeError(
            f"Heading count mismatch: exportable={len(exportable)} vs baseline targets={len(targets)}"
        )

    # Map each exportable heading to its baseline @node/@anchor name
    used_cids = {"my-custom-id"}
    title_to_heading = {}
    for h, (kind, texi_name, texi_cmd) in zip(exportable, targets):
        h["texi_kind"] = kind
        h["texi_name"] = untexinfo_node_name(texi_name)
        # Assign unique CUSTOM_ID
        existing_cid = h["props"].get("CUSTOM_ID")
        if existing_cid:
            cid = existing_cid
        else:
            base = slugify(texi_name)
            cid = base
            n = 2
            while cid in used_cids:
                cid = f"{base}-{n}"
                n += 1
        used_cids.add(cid)
        h["custom_id"] = cid
        # For duplicates, keep first occurrence unless already resolved (we verified none are targeted by [[*...]])
        if h["clean_title"] not in title_to_heading:
            title_to_heading[h["clean_title"]] = h

    # First, find which headings are actually referenced by [[*...]] links so we only
    # add :CUSTOM_ID: where needed (cleaner diff, fewer property lines).
    # Run rewrite on a copy of lines to collect referenced headings.
    # Actually rewrite_links_in_lines populates custom_id links right away!
    rewritten_lines, rewritten_count = rewrite_links_in_lines(lines, title_to_heading)

    # Check which custom_ids are actually used in rewritten_lines
    rewritten_joined = "\n".join(l for l in rewritten_lines if l is not None)
    used_in_links = set(re.findall(r"\[\[#(sec-[a-z0-9-]+)", rewritten_joined))
    print(f"Mapped {len(exportable)} exportable headings; rewrote {rewritten_count} [[*...]] links -> {len(used_in_links)} unique CUSTOM_IDs.")

    # Insert :ALT_TITLE: (if not already present) and :CUSTOM_ID: (if referenced by a link)
    # Walk headings in reverse line order so insertions don't shift earlier line indices.
    out_lines = list(rewritten_lines)
    for h in reversed(exportable):
        need_alt = "ALT_TITLE" not in h["props"]
        need_cid = (h["custom_id"] in used_in_links) and ("CUSTOM_ID" not in h["props"])
        if not need_alt and not need_cid:
            continue
        add_props = []
        if need_alt:
            add_props.append(f":ALT_TITLE: {h['texi_name']}")
        if need_cid:
            add_props.append(f":CUSTOM_ID: {h['custom_id']}")

        if h["prop_end"] is not None:
            # Insert right before :END:
            out_lines[h["prop_end"]:h["prop_end"]] = add_props
        else:
            # Create new :PROPERTIES: drawer right after heading line
            ins = h["line_idx"] + 1
            out_lines[ins:ins] = [":PROPERTIES:"] + add_props + [":END:"]

    out_lines = [l for l in out_lines if l is not None]
    en_text = "\n".join(out_lines) + ("\n" if upstream_text.endswith("\n") else "")
    OUT_EN_ORG.write_text(en_text, encoding="utf-8")
    print(f"Wrote {OUT_EN_ORG} ({len(out_lines)} lines)")

    # Split into clean chunks at * or ** heading boundaries
    CHUNKS_EN_DIR.mkdir(parents=True, exist_ok=True)
    for old in CHUNKS_EN_DIR.glob("chunk_*.org"):
        old.unlink()

    en_lines = en_text.splitlines(keepends=True)
    # Find valid split points: lines starting with "* " or "** " outside blocks
    split_points = []  # (line_idx, level, title)
    in_block = False
    for idx, l in enumerate(en_lines):
        if re.match(r"^\s*#\+(begin_src|begin_example|begin_export)\b", l, re.I):
            in_block = True
            continue
        if re.match(r"^\s*#\+(end_src|end_example|end_export)\b", l, re.I):
            in_block = False
            continue
        if not in_block:
            m = re.match(r"^(\*{1,2}) (.+)$", l.rstrip("\r\n"))
            if m:
                split_points.append((idx, len(m.group(1)), m.group(2).strip()))

    # Build chunks:
    # - chunk_000: preamble before first * heading
    # - Group * and ** sections into chunks of ~350-550 lines
    # - Keep GNU Free Documentation License..Export Setup together as one small chunk
    # - Keep * Footnotes as the final chunk
    chunks = []
    first_h_idx = split_points[0][0]
    chunks.append(("preamble", 0, first_h_idx))

    # Find special tail indices
    gfdl_idx = next(idx for idx, lvl, t in split_points if lvl == 1 and t == "GNU Free Documentation License")
    footnotes_idx = next(idx for idx, lvl, t in split_points if lvl == 1 and t == "Footnotes")

    # Normal body split points: all split_points before gfdl_idx
    body_points = [sp for sp in split_points if sp[0] < gfdl_idx]
    cur_start = body_points[0][0]
    cur_label = body_points[0][2]
    TARGET_LINES = 450
    MAX_LINES = 620

    for k in range(1, len(body_points)):
        nxt_idx, nxt_lvl, nxt_title = body_points[k]
        nxt_end = body_points[k + 1][0] if k + 1 < len(body_points) else gfdl_idx
        cur_len = nxt_idx - cur_start
        nxt_sec_len = nxt_end - nxt_idx
        # Split if we reached target length, or next heading is level 1 and current >= 220,
        # or adding next section would exceed MAX_LINES
        if cur_len >= TARGET_LINES or (nxt_lvl == 1 and cur_len >= 180) or (cur_len + nxt_sec_len > MAX_LINES and cur_len >= 120):
            chunks.append((cur_label, cur_start, nxt_idx))
            cur_start = nxt_idx
            cur_label = nxt_title

    chunks.append((cur_label, cur_start, gfdl_idx))
    chunks.append(("GNU Free Documentation License + Indexes + Copying", gfdl_idx, footnotes_idx))
    chunks.append(("Footnotes", footnotes_idx, len(en_lines)))

    manifest = []
    reconstructed = []
    for i, (label, start, end) in enumerate(chunks):
        cid = f"chunk_{i:03d}"
        fname = f"{cid}.org"
        content = "".join(en_lines[start:end])
        (CHUNKS_EN_DIR / fname).write_text(content, encoding="utf-8")
        reconstructed.append(content)
        manifest.append({
            "id": cid,
            "file": fname,
            "label": label,
            "start_line": start + 1,
            "end_line": end,
            "line_count": end - start,
        })

    assert "".join(reconstructed) == en_text, "Reconstructed chunks do not match doc/org-manual.en.org byte-for-byte!"
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Split into {len(manifest)} chunks in {CHUNKS_EN_DIR}; byte-for-byte reconstruction verified.")
    for item in manifest:
        print(f"  {item['id']}: {item['line_count']:4d} lines | {item['label']}")


if __name__ == "__main__":
    main()
