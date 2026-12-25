# SPDX-License-Identifier: Apache-2.0
"""The sentence of each record, cut at the labelled words, from the pinned unit texts."""
from __future__ import annotations

from pathlib import Path

from lawlean.annot import corpus


class Sentences:
    def __init__(self, texts: dict) -> None:
        self.texts = texts

    @classmethod
    def read(cls, repo: Path, records: list[dict], workers: int = 1, progress=None) -> tuple["Sentences", list[Path]]:
        """Parse the law files of the records' units. Returns the object and the files read."""
        uids = {r["uid"] for r in records}
        files = corpus.law_files(repo, {u.split(".", 1)[0] for u in uids})
        return cls(corpus.unit_texts(repo, uids, workers, files=files, progress=progress)), files

    def __call__(self, rec: dict) -> tuple[str, str, str] | None:
        """(before, labelled words, after) of the record's sentence; None when the text is missing or has changed."""
        t = corpus.text_of(rec, self.texts)
        if t is None:
            return None
        a, b = rec["sentence_span"]
        return t[a:rec["start"]], t[rec["start"]:rec["end"]], t[rec["end"]:b]
