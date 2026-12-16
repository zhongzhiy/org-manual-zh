#!/usr/bin/env python3
"""Assemble chunks/zh/chunk_*.org -> doc/org-manual.org and run full structural check."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "chunks" / "manifest.json"
CHUNKS_ZH_DIR = ROOT / "chunks" / "zh"
EN_FULL = ROOT / "doc" / "org-manual.en.org"
ZH_FULL = ROOT / "doc" / "org-manual.org"

sys.path.insert(0, str(ROOT / "scripts"))
import validate_chunk  # noqa: E402


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    parts = []
    missing = []
    for item in manifest:
        p = CHUNKS_ZH_DIR / item["file"]
        if not p.exists():
            missing.append(item["file"])
            continue
        txt = p.read_text(encoding="utf-8")
        if txt and not txt.endswith("\n"):
            txt += "\n"
        parts.append(txt)

    if missing:
        print(f"ERROR: Missing {len(missing)} translated chunks: {missing}", file=sys.stderr)
        sys.exit(1)

    assembled = "".join(parts)
    ZH_FULL.write_text(assembled, encoding="utf-8")
    print(f"Assembled {len(manifest)} chunks -> {ZH_FULL} ({len(assembled.splitlines())} lines)")

    # Run full-file structural verification (non-prose checks + overall completeness)
    errs = validate_chunk.validate(EN_FULL, ZH_FULL)
    if errs:
        print(f"Full-file validation reported {len(errs)} issue(s):", file=sys.stderr)
        for e in errs[:30]:
            print("  -", e, file=sys.stderr)
        if len(errs) > 30:
            print(f"  ... and {len(errs) - 30} more", file=sys.stderr)
        sys.exit(1)
    print("Full-file structural validation PASSED!")


if __name__ == "__main__":
    main()
