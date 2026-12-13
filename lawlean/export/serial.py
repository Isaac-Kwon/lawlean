# SPDX-License-Identifier: Apache-2.0
"""Canonical serialization, sort order and sharding (export.md §2-§4). Everything is written as bytes."""
from __future__ import annotations

import json
from pathlib import Path

MAX_BYTES = 5_000_000
_SEGMENTS = "APISHY"
_ESCAPES = str.maketrans({"\\": "\\\\", "\t": "\\t", "\n": "\\n", "\r": ""})


class ExportError(Exception):
    pass


def uid_key(uid: str):
    """Natural unit order: document id as a string, then (segment letter, number, branch) per segment."""
    doc, *segs = uid.split(".")
    out = []
    for s in segs:
        num, _, branch = s[1:].partition("_")
        out.append((_SEGMENTS.index(s[0]), int(num), int(branch or 0)))
    return (doc, out)


def json_line(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def json_doc(obj, limit: int | None = MAX_BYTES) -> bytes:
    data = (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")
    if limit is not None and len(data) > limit:
        raise ExportError(f"a .json file would be {len(data)} bytes; .json files are never sharded")
    return data


def tsv_line(fields) -> str:
    def cell(v) -> str:
        if v is None:
            return ""
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, (list, tuple)):
            v = ";".join(str(x) for x in v)
        return str(v).translate(_ESCAPES)
    return "\t".join(cell(v) for v in fields)


def write_bytes(root: Path, rel: str, data: bytes) -> None:
    """Write only when the content differs, so unchanged files keep their timestamps."""
    p = root / rel
    if p.is_file() and p.read_bytes() == data:
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def write_lines(root: Path, rel: str, lines: list[str], header: str | None = None,
                max_bytes: int = MAX_BYTES) -> list[str]:
    """Write `lines` to `rel`, splitting greedily into <stem>.001.<ext> … when over `max_bytes`.

    Returns the relative paths in reading order; a shard repeats the header. No lines and no header means no
    file (every file must end with a newline), so the list is empty."""
    if not lines and header is None:
        return []
    head = (header + "\n").encode("utf-8") if header is not None else b""
    chunks, cur, size = [], [], len(head)
    for line in lines:
        b = (line + "\n").encode("utf-8")
        if cur and size + len(b) > max_bytes:
            chunks.append(cur)
            cur, size = [], len(head)
        if size + len(b) > max_bytes:
            raise ExportError(f"{rel}: one line is larger than {max_bytes} bytes")
        cur.append(b)
        size += len(b)
    if cur or not chunks:
        chunks.append(cur)
    if len(chunks) == 1:
        names = [rel]
    else:
        stem, dot, ext = rel.rpartition(".")
        names = [f"{stem}.{i:03d}{dot}{ext}" for i in range(1, len(chunks) + 1)]
    for name, chunk in zip(names, chunks):
        write_bytes(root, name, head + b"".join(chunk))
    return names
