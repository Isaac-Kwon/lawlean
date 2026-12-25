# SPDX-License-Identifier: Apache-2.0
"""The annexes (별표) the pinned corpus lists, and their rows in the official annex list (licbyl).

The front matter of a pinned statute file lists its attachments (`첨부파일`). The file numbers (`flSeq`) of the pin and of
licbyl never coincide, so a pinned annex is matched by (법령MST = 관련법령일련번호, 별표번호 + 가지번호). A match is then
confirmed by the title: see `title_match`."""
from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

from lawlean.llmops import lawgo

Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
ANNEX = "별표"


@dataclass(frozen=True)
class Annex:
    uid: str          # law uid L<법령ID>
    law: str          # law title
    level: str        # 법령구분 (법률, 대통령령, ...)
    mst: str
    number: int
    branch: int
    title: str
    link: str
    pdf_link: str
    file: str         # corpus file, relative to the corpus root

    @property
    def id(self) -> str:
        return f"{self.uid}.T{self.number}" + (f"_{self.branch}" if self.branch else "")

    @property
    def key(self) -> tuple[str, str]:
        return self.mst, f"{self.number:04d}{self.branch:02d}"


def front_matter(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        if fh.readline().strip() != "---":
            return {}
        lines = []
        for line in fh:
            if line.strip() == "---":
                return yaml.load("".join(lines), Loader=Loader) or {}
            lines.append(line)
    return {}


def _int(value) -> int:
    s = str(value or "").strip()
    return int(s) if s.isdigit() else 0


def pinned_annexes(corpus: Path) -> Iterator[Annex]:
    """Every attachment of kind 별표 of every statute file under <corpus>/kr, in a stable order."""
    for path in sorted(Path(corpus, "kr").rglob("*.md")):
        meta = front_matter(path)
        for a in meta.get("첨부파일") or ():
            if str(a.get("별표구분")) != ANNEX:
                continue
            yield Annex("L" + str(meta.get("법령ID", "")).zfill(6), str(meta.get("제목", "")),
                        str(meta.get("법령구분", "")), str(meta.get("법령MST", "")), _int(a.get("별표번호")),
                        _int(a.get("별표가지번호")), str(a.get("제목", "")).strip(), str(a.get("파일링크") or ""),
                        str(a.get("PDF링크") or ""), path.relative_to(corpus).as_posix())


def licbyl_index(cache: Path) -> dict[tuple[str, str], list[dict]]:
    """(관련법령일련번호, 6-digit annex number) -> licbyl rows of kind 별표."""
    out: dict[tuple[str, str], list[dict]] = {}
    for path in sorted(Path(cache, "licbyl").rglob("*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for d in lawgo.dicts(doc):
            if d.get("별표종류") == ANNEX and d.get("별표서식파일링크"):
                rows = out.setdefault((str(d.get("관련법령일련번호", "")), str(d.get("별표번호", ""))), [])
                if d not in rows:
                    rows.append(d)
    return out


# ---- title check ----------------------------------------------------------------------------------------------
_PAREN_TAIL = re.compile(r"[(（\[][^()（）\[\]]*(?:관련|관계)[^()（）\[\]]*[)）\]]\s*$")
_NOTE = re.compile(r"<[^<>]*>|〈[^〈〉]*〉")


def norm(s: str) -> str:
    return re.sub(r"[\W\u318d]", "", html.unescape(s or ""))          # U+318D (araea) is used as a middle dot


def core(s: str) -> str:
    """The title without amendment notes ("<개정 ...>"), the cited-article tail "(제5조 관련)" and punctuation."""
    s = _NOTE.sub("", html.unescape(s or ""))
    while True:
        cut = _PAREN_TAIL.sub("", s.strip())
        if cut == s:
            break
        s = cut
    return norm(s)


def title_match(pinned: str, listed: str) -> str:
    """same | citation_differs (only the "(... 관련)" tail or an amendment note differs) | truncated (one title is the
    start of the other) | similar (>= 0.8 of the character pairs in common) | different."""
    a, b = norm(pinned), norm(listed)
    if a == b:
        return "same"
    ca, cb = core(pinned), core(listed)
    if ca and ca == cb:
        return "citation_differs"
    short, long_ = sorted((a, b), key=len)
    if len(short) >= 8 and long_.startswith(short):
        return "truncated"
    pa, pb = {ca[i:i + 2] for i in range(len(ca) - 1)}, {cb[i:i + 2] for i in range(len(cb) - 1)}
    if pa and pb and 2 * len(pa & pb) / (len(pa) + len(pb)) >= 0.8:
        return "similar"
    return "different"
