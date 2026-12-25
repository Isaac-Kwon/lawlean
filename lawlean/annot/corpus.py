# SPDX-License-Identifier: Apache-2.0
"""The text that annotation offsets index: the parsed unit text of the pinned legalize-kr corpus.

A unit is what `lawlean.survey.cannot.run.scan_doc` walks (조, 항, 호, 목, 부칙 block or article) and the text is that node's
`text` as `lawlean.corpus.parse` returns it (amendment tags removed, whitespace normalised). Offsets count Unicode code points.
One uid can have more than one text (repeated numbers in a source file), so records carry the text hash.
"""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lawlean.corpus.ids import law_uid
from lawlean.corpus.parse import parse_file
from lawlean.survey import common
from lawlean.survey.cannot import run as hs1

RE_LAW_ID = re.compile(r"^법령ID:\s*['\"]?([0-9A-Za-z]+)", re.M)


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def units_of_doc(doc: dict, kind: str, pin_date: str) -> list[tuple[str, str]]:
    """(uid, unit text) of one parsed law file."""
    def whole(text):
        return [{"offset": 0, "text": text}] if text else []
    return [(h["uid"], h["text"]) for h in hs1.scan_doc(doc, kind, pin_date, whole, lambda h: "")]


def _read_file(args: tuple[str, str]) -> tuple[str, list[tuple[str, str]], str]:
    path, pin_date = args
    f = Path(path)
    try:
        return path, units_of_doc(parse_file(f), f.stem, pin_date), ""
    except Exception as e:  # noqa: BLE001 - reported by the caller; the lines of that law stay unmatched
        return path, [], repr(e)


def law_files(repo: Path, law_uids: set[str] | None = None) -> list[Path]:
    """Law files of the corpus, only those of the given law uids (L000001) when given. Reads the frontmatter only."""
    files = sorted((Path(repo) / "kr").glob("*/*.md"))
    if law_uids is None:
        return files
    out = []
    for f in files:
        with f.open(encoding="utf-8") as fh:
            m = RE_LAW_ID.search(fh.read(2000))
        if m and law_uid(m.group(1)) in law_uids:
            out.append(f)
    return out


def unit_texts(repo: Path, uids: set[str] | None = None, workers: int = 1, pin_date: str | None = None, progress=None,
               files: list[Path] | None = None, errors: list | None = None) -> dict[str, list[str]]:
    """uid -> distinct unit texts, for the given uids (all when None). `progress(done, total)` is called per law file."""
    pin_date = pin_date or common.pinned_at()
    if files is None:
        files = law_files(repo, {u.split(".", 1)[0] for u in uids} if uids is not None else None)
    jobs = [(str(f), pin_date) for f in files]
    out: dict[str, list[str]] = {}
    ex = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    try:
        results = ex.map(_read_file, jobs, chunksize=4) if ex else map(_read_file, jobs)
        for i, (path, units, err) in enumerate(results, 1):
            if err and errors is not None:
                errors.append({"file": path, "error": err})
            for uid, text in units:
                if uids is None or uid in uids:
                    texts = out.setdefault(uid, [])
                    if text not in texts:
                        texts.append(text)
            if progress:
                progress(i, len(jobs))
    finally:
        if ex:
            ex.shutdown()
    return out


def text_of(rec: dict, texts: dict[str, list[str]]) -> str | None:
    """The unit text a record indexes (by uid and hash), None when the text has changed or is missing."""
    for t in texts.get(rec["uid"], []):
        if text_sha256(t) == rec["text_sha256"]:
            return t
    return None
