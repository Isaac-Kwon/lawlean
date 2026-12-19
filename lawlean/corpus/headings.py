# SPDX-License-Identifier: Apache-2.0
"""XK19: rule-based detector for units whose text contains a heading line of the next article or paragraph.

Cause fixed in `parse.py`: legalize-kr renders some sub-headings as a bold line ("**제2항 재판상 파양 <개정 ...>**")
instead of a `#` heading, so the parser appended them to the article above. The parser now closes the article at such
a line; this module finds every remaining or older occurrence in unit records (01_enumerate `units.jsonl`) or in
parsed documents, so a rerun can be checked.

  find_in_text    pure: heading-like lines inside one text
  scan_units      iterable of unit dicts (id, text) -> findings
  scan_file       a legalize-kr markdown file -> findings (parses it with the current parser)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Iterator

from .parse import RE_ARTICLE, RE_BOLD_HEADING, parse_file

# A heading line may sit inside a flattened unit text (newlines collapsed), so search for the markers anywhere:
# a bold "제N항|관|절|장|편|속 <name>" run, or an article heading "##### 제N조".
RE_INLINE_BOLD = re.compile(r"\*\*제\d+(?:의\d+)?(?:편|장|절|관|항|속)\s+[^*]*\*\*")
RE_INLINE_ARTICLE = re.compile(r"#{4,6}\s*제\d+조(?:의\d+)?\s*\(")


def find_in_text(text: str) -> list[str]:
    """Heading-like fragments found in `text` (empty list for a clean unit)."""
    out = [m.group(0) for m in RE_INLINE_BOLD.finditer(text)]
    out += [m.group(0) for m in RE_INLINE_ARTICLE.finditer(text)]
    for line in text.splitlines():
        if RE_BOLD_HEADING.match(line) or RE_ARTICLE.match(line):
            if line.strip() not in out:
                out.append(line.strip())
    return out


def scan_units(units: Iterable[dict]) -> Iterator[dict]:
    for u in units:
        hits = find_in_text(str(u.get("text") or "")) + find_in_text(str(u.get("raw") or ""))
        if hits:
            yield {"uid": u.get("uid") or u.get("id"), "law": u.get("law_uid") or u.get("law_id"), "hits": sorted(set(hits))}


def _walk(node: dict, law_id: str, out: list[dict]) -> None:
    out.append({"id": f"{law_id}:{node.get('label')}", "law_id": law_id, "text": node.get("text", ""),
                "raw": node.get("raw", "")})
    for c in node.get("children", []):
        _walk(c, law_id, out)


def scan_file(path: Path) -> list[dict]:
    doc = parse_file(Path(path))
    law_id = str(doc["meta"].get("법령ID", ""))
    units: list[dict] = []
    for a in doc["articles"]:
        _walk(a, law_id, units)
    return list(scan_units(units))


def main(argv: list[str] | None = None) -> int:
    """`python -m lawlean.corpus.headings --units <01_enumerate>/units.jsonl`: list the units; plain text output (no
    long-running work, so no dashboard), findings and a run manifest under out/runs."""
    import argparse
    import json

    from lawlean.quality.runio import Run

    ap = argparse.ArgumentParser(description="XK19: units whose text holds a heading of the next article or paragraph")
    ap.add_argument("--units", required=True, type=Path, help="units.jsonl of the enumerate stage (read only)")
    ap.add_argument("--dest", type=Path, help="write here instead of a new run directory")
    a = ap.parse_args(argv)

    def units() -> Iterator[dict]:
        with a.units.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)

    def write(out: Path) -> int:
        found = list(scan_units(units()))
        (out / "findings.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in found),
                                            encoding="utf-8", newline="\n")
        for f in found:
            print(f["uid"], f["hits"][0][:60])
        print(f"{len(found)} units with a heading inside their text (review candidates)")
        return len(found)

    if a.dest:
        a.dest.mkdir(parents=True, exist_ok=True)
        write(a.dest)
    else:
        with Run("xk19-headings", params={"units": str(a.units), "rule": "bold or # heading line inside unit text"},
                 inputs=[a.units]) as run:
            run.stats = {"findings": write(run.dir)}
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
