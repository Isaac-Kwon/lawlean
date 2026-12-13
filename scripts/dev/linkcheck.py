#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check relative links (files and heading anchors) in the repository's Markdown files.

  python scripts/dev/linkcheck.py                 # tracked and new .md files, website/ excluded
  python scripts/dev/linkcheck.py README.md docs  # only these files or directories
  python scripts/dev/linkcheck.py --all           # include website/ (mkdocs resolves suffix-i18n links itself)

External links (http, mailto, …) are not fetched. Exit 1 if any link is broken.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REFDEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)>?", re.M)
HTML = re.compile(r"<(?:a|img)\b[^>]*?\b(?:href|src)=\"([^\"]+)\"")
SCHEME = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]+:|//)")


def strip_code(text: str) -> str:
    """Blank out comments, fenced blocks and inline code, keeping line numbers."""
    blank = lambda m: "\n" * m.group(0).count("\n")
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", blank, text)
    return re.sub(r"`[^`\n]*`", "", text)


def anchors(path: Path) -> set[str]:
    """GitHub-style heading anchors plus explicit id/name attributes."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", "", text)
    out: set[str] = set(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", text))
    seen: dict[str, int] = {}
    for h in re.findall(r"(?m)^#{1,6}[ \t]+(.+?)[ \t#]*$", text):
        h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
        slug = re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        out.add(f"{slug}-{n}" if n else slug)
    return out


def markdown_files(args: list[str], everything: bool) -> list[Path]:
    if args:
        out: list[Path] = []
        for a in map(Path, args):
            out += sorted(a.rglob("*.md")) if a.is_dir() else [a]
        return [p.resolve() for p in out]
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.md"],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    names = sorted(n for n in r.stdout.split("\0") if n and n != "LANE_STATE.md")
    return [ROOT / n for n in names if (everything or not n.startswith("website/")) and (ROOT / n).is_file()]


def check(path: Path) -> list[str]:
    text = strip_code(path.read_text(encoding="utf-8"))
    errors = []
    for rx in (LINK, REFDEF, HTML):
        for m in rx.finditer(text):
            url = m.group(1)
            if SCHEME.match(url):
                continue
            target, _, frag = url.partition("#")
            target = unquote(target.split("?")[0])
            if target.startswith("/"):
                dest = ROOT / target.lstrip("/")
            else:
                dest = (path.parent / target) if target else path
            line = text.count("\n", 0, m.start()) + 1
            where = f"{path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path}:{line}"
            if not dest.exists():
                errors.append(f"{where}: missing file: {url}")
            elif frag and dest.suffix == ".md" and unquote(frag) not in anchors(dest):
                errors.append(f"{where}: missing anchor: {url}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--all", action="store_true", help="include website/")
    a = ap.parse_args()
    files = markdown_files(a.paths, a.all)
    errors = [e for f in files for e in check(f)]
    for e in errors:
        print(e)
    print(f"{len(files)} files, {len(errors)} broken relative links")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
