# SPDX-License-Identifier: Apache-2.0
"""Where the collected annex files are and how to read one safely.

law.go.kr annex rows (licbyl, admbyl, ordinbyl) carry download links with a file number `flSeq`. The collection stores
file `<flSeq>.<ext>` under `files/<flSeq mod 100, two digits>/`, ordinance files (links with `gubun=ELIS`) as
`ELIS-<flSeq>.<ext>`. Files are untrusted data: they are read as bytes, hashed and parsed by pure-Python readers."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import readers

EXTS = ("hwpx", "hwp", "bin", "pdf")
MAX_FILE = 128 * 1024 * 1024
RE_SEQ = re.compile(r"flSeq=(\d+)")


def seq_of(link: str | None) -> tuple[str, bool] | None:
    """(file number, is an ELIS file) of a download link."""
    m = RE_SEQ.search(link or "")
    return (m[1], "gubun=ELIS" in link) if m else None


def locate(root: Path, link: str | None) -> Path | None:
    got = seq_of(link)
    if got is None:
        return None
    seq, elis = got
    base = Path(root) / f"{int(seq) % 100:02d}"
    for ext in EXTS:
        p = base / f"{'ELIS-' if elis else ''}{seq}.{ext}"
        if p.is_file():
            return p
    return None


def read_file(path: Path) -> tuple[bytes | None, str, int]:
    """(bytes, sha256, size); bytes is None when the file is larger than the limit."""
    size = path.stat().st_size
    if size > MAX_FILE:
        return None, "", size
    data = path.read_bytes()
    return data, hashlib.sha256(data).hexdigest(), size


def open_doc(path: Path, marks: bool = False) -> tuple[readers.Doc, dict]:
    """The document of a file and its record {path, size, sha256, format, status, why}."""
    data, sha, size = read_file(path)
    rec = {"file": f"{path.parent.name}/{path.name}", "size": size, "sha256": sha}
    if data is None:
        doc = readers.Doc("other", "error", why="file larger than the limit")
    else:
        try:
            doc = readers.read_bytes(data, path.suffix.lstrip("."), marks)
        except Exception as e:      # noqa: BLE001  (a reader must never stop the run on one bad file)
            doc = readers.Doc("other", "error", why=f"{type(e).__name__}: {e}"[:200])
    rec.update(format=doc.format, status=doc.status, why=doc.why, tables=len(doc.tables))
    return doc, rec
