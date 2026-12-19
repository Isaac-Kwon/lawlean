# SPDX-License-Identifier: Apache-2.0
"""Guards for stage outputs that could reach an input of a run through a hard link.

The executor puts the input artifacts of a stage into its work directory as hard links to the files of the adopted
run (copies where linking fails). A hard link is the same inode: opening the work path for writing rewrites the file
of the source run, and every other link of it. The writes themselves go through `lawlean.platform.atomicio` (temporary file, then `os.replace`, so the target name
gets a new inode and the other links keep the old content); this module only refuses output names of input artifacts.

Linked inputs are deliberately NOT made read-only: the read-only bit (POSIX mode, Windows attribute) belongs to the
inode, not to the link, so it would change the source run's file too (on Windows a read-only file also makes
`shutil.rmtree` of the source run fail). The executor therefore verifies the inputs after the stage instead
(`executor.verify_inputs`), and the stages never name an output like an input (`check_output_name`).
"""
from __future__ import annotations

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
