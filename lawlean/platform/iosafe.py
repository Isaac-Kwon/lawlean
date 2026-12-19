# SPDX-License-Identifier: Apache-2.0
"""Writes that cannot reach an input of a run through a hard link.

The executor puts the input artifacts of a stage into its work directory as hard links to the files of the adopted
run (copies where linking fails). A hard link is the same inode: opening the work path for writing rewrites the file
of the source run, and every other link of it. These helpers write to a temporary file beside the target and
`os.replace` it over the target, so the target name gets a new inode and the other links keep the old content.

Linked inputs are deliberately NOT made read-only: the read-only bit (POSIX mode, Windows attribute) belongs to the
inode, not to the link, so it would change the source run's file too (on Windows a read-only file also makes
`shutil.rmtree` of the source run fail). The executor therefore verifies the inputs after the stage instead
(`executor.verify_inputs`), and the stages never name an output like an input (`check_output_name`).
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

# names of the graph artifacts a stage receives as inputs; no stage writes a table of its own under one of them
RESERVED_NAMES = frozenset({
    "laws.jsonl", "units.jsonl", "edges.jsonl", "terms.jsonl", "term_uses.jsonl", "law_nodes.csv", "law_edges.csv",
    "law_order.json", "aliases_global.json",
    *(f"{k}_{c}.jsonl" for k in ("docs", "units", "edges", "terms", "term_uses")
      for c in ("admrule", "ordinance", "precedent")),
})


def check_output_name(path: str | Path) -> None:
    """Raise when a stage writes its own file under the name of an input artifact (the name is a single file name)."""
    p = Path(path)
    if p.name in RESERVED_NAMES and p.parent.name != "steps":      # steps/<id>.jsonl is not a work directory input
        raise ValueError(f"{p.name} is the name of an input artifact; give the output another name (it is a hard link "
                         "to the file of the source run in a platform work directory)")


def break_link(path: Path) -> None:
    """Make `path` a file of its own: copy it away from its other links, so that later in-place writes are private."""
    path = Path(path)
    if path.is_file() and path.stat().st_nlink > 1:
        data = path.read_bytes()
        write_bytes(path, data)


def write_bytes(path: Path, data: bytes) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    write_bytes(path, text.encode(encoding))


class fresh_open:
    """`with fresh_open(path) as fh:` like `path.open("w", encoding="utf-8", newline="\\n")`, but into a new file that
    replaces `path` on a clean exit (an error leaves `path` as it was)."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, self.tmp = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
        self.fh = os.fdopen(fd, "w", encoding="utf-8", newline="\n")
        return self.fh

    def __exit__(self, et, ev, tb) -> None:
        self.fh.close()
        if et is None:
            os.replace(self.tmp, self.path)
        else:
            try:
                os.unlink(self.tmp)
            except OSError:
                pass
