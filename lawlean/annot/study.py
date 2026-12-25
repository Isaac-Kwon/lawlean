# SPDX-License-Identifier: Apache-2.0
"""What the label studies know about each labelled line: the fields the labeller saw and the sampling frame.

A record keeps only the label and the span. The sentence, the verb, the text's force and the sample the line came from stay
in the files of the study runs that the record's lineage names; this module reads them. Label lines that could not be
located (`unmatched.jsonl`) are labels too and are kept beside the records.

Lines copied from a representative (`lineage.copied_from`) are one label on several identical sentences. `Line.copy` marks
them: no count of labels, interval, kappa or support may include them.

A pid is not unique by itself (a source file that repeats unit numbers gives two lines one pid), so a line is named by
(packet, pid) of its first labelling.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.annot import record, store

FIRST_SOURCES = ("hs2", "hs2c", "hs5")
SECOND_SOURCES = ("hs2-second", "hs2c-second", "hs5-second")
RE_BUCHIK = re.compile(r"\.B\d*(?:\.|$)")
CENSUS, STRATIFIED, NO_FRAME = "census", "stratified", "none"


@dataclass
class Line:
    """One labelled line: the effective label of a first labelling, located or not."""
    codebook: str
    packet: str
    pid: str
    uid: str
    labels: dict
    copy: bool
    tier: str
    fields: dict                 # what the study run recorded about the line (sentence, attached, force, ...)
    rec: dict | None             # the record, None when the line was not located

    @property
    def key(self) -> tuple[str, str]:
        return self.packet, self.pid

    @property
    def sense(self) -> str | None:
        return self.labels.get(record.codebooks()[self.codebook]["label_field"])


@dataclass
class Frame:
    status: str                  # census | stratified | none
    reason: str
    weights: dict = field(default_factory=dict)       # (packet, pid) -> weight
    population: int | None = None                     # distinct lines of the sampled population
    pools: dict = field(default_factory=dict)         # pool -> {population, sampled, labelled}


class Study:
    """Store records, unmatched label lines and the files of the study runs they come from."""

    def __init__(self, workspace: Path, records: list[dict], unmatched: list[dict]) -> None:
        self.ws = Path(workspace)
        self.records, self.unmatched = records, unmatched
        self.files: set[Path] = set()
        self._hits: dict[str, dict] = {}
        self._labelfiles: dict[str, dict] = {}

    @classmethod
    def open(cls, workspace: Path, path: Path) -> "Study":
        path = Path(path)
        base = path if path.is_dir() else path.parent
        um = base / "unmatched.jsonl"
        unmatched = [json.loads(x) for x in um.read_text(encoding="utf-8").splitlines() if x.strip()] if um.is_file() else []
        st = cls(workspace, list(store.read_records(path)), unmatched)
        st.files.add(base / store.RECORDS if path.is_dir() else path)
        if um.is_file():
            st.files.add(um)
        return st

    # ── study files ─────────────────────────────────────────────────────────────────────────────

    def _jsonl(self, path: Path, by_packet: bool = False) -> dict:
        """pid (or (packet, pid)) -> row of a JSONL study file ({} when it is absent)."""
        out: dict = {}
        if not path.is_file():
            return out
        self.files.add(path)
        with path.open(encoding="utf-8") as fh:
            for text in fh:
                if text.strip():
                    row = json.loads(text)
                    out[(row["packet"], row["pid"]) if by_packet else row["pid"]] = row
        return out

    def run_dir(self, name: str) -> Path:
        return self.ws / "out" / "runs" / name

    def fields_of(self, lineage: dict, pid: str, packet: str = "") -> dict:
        """The study's line for a pid: the extraction hits of the `수 없다` study, or the labelled file of the sense study."""
        if lineage["source"].startswith("hs5"):
            name = lineage["file"]
            if lineage["source"] != "hs5":
                return {}
            if name not in self._labelfiles:
                self._labelfiles[name] = self._jsonl(self.ws / name, by_packet=True)
            return self._labelfiles[name].get((packet or lineage.get("packet", ""), pid), {})
        run = lineage["extraction_run"]
        if run not in self._hits:
            self._hits[run] = self._jsonl(self.run_dir(run) / "hits.jsonl")
        return self._hits[run].get(pid, {})

    # ── lines ───────────────────────────────────────────────────────────────────────────────────

    def lines(self) -> list[Line]:
        """One line per (codebook, packet, pid) of the first labellings. An `owner`, `consensus` or `contested` record of the same
        line replaces the silver one (in that order of preference)."""
        rank = {"owner": 3, "consensus": 2, "contested": 1}
        out: dict[tuple, Line] = {}
        for r in self.records:
            ln = r["lineage"]
            if ln["source"] not in FIRST_SOURCES:
                continue
            out[(r["codebook"], ln["packet"], ln["pid"])] = Line(r["codebook"], ln["packet"], ln["pid"], r["uid"], r["labels"],
                                                                 bool(ln["copied_from"]), r["tier"], self.fields_of(ln, ln["pid"]), r)
        for u in self.unmatched:
            if u["source"] not in FIRST_SOURCES:
                continue
            book, lineage = self._unmatched_lineage(u)
            out.setdefault((book, u["packet"], u["pid"]),
                           Line(book, u["packet"], u["pid"], u["uid"], u["labels"], bool(u["copied_from"]), "silver",
                                self.fields_of(lineage, u["pid"], u["packet"]), None))
        for r in sorted((r for r in self.records if r["tier"] in rank and r["lineage"]["source"] not in FIRST_SOURCES),
                        key=lambda r: rank[r["tier"]]):
            line = out.get((r["codebook"], r["lineage"]["packet"], r["lineage"]["pid"]))
            if line:
                line.labels, line.tier = r["labels"], r["tier"]
        return [out[k] for k in sorted(out)]

    def _unmatched_lineage(self, u: dict) -> tuple[str, dict]:
        source = u["source"]
        if source == "hs5":
            row = self.fields_of({"source": "hs5", "file": u["file"]}, u["pid"], u["packet"])
            return f"hs5-{row.get('modality')}", {"source": source, "file": u["file"]}
        book = "hs2-cannot" if source == "hs2" else "hs2c-other"
        run = next((r["lineage"]["extraction_run"] for r in self.records if r["lineage"]["source"] == source), "")
        return book, {"source": source, "extraction_run": run}

    def pairs(self) -> dict[str, list[tuple[str, str]]]:
        """codebook -> (first label, second label) of the independent lines that were labelled twice."""
        field_of = {k: v["label_field"] for k, v in record.codebooks().items()}
        first, second = {}, {}
        rows = [(r["codebook"], r["lineage"]["source"], (r["uid"], r["lineage"]["pid"]), r["labels"], r["lineage"]["copied_from"])
                for r in self.records]
        for book, source, pid, labels, copied in rows:
            if copied or source not in FIRST_SOURCES + SECOND_SOURCES:
                continue
            (first if source in FIRST_SOURCES else second)[(book, pid)] = labels.get(field_of[book])
        out: dict[str, list] = {}
        for key in sorted(second):
            if key in first:
                out.setdefault(key[0], []).append((first[key], second[key]))
        return out

    # ── sampling frames ─────────────────────────────────────────────────────────────────────────

    def extraction_run(self, codebook: str) -> str:
        return next((r["lineage"]["extraction_run"] for r in self.records
                     if r["codebook"] == codebook and r["lineage"]["source"] in FIRST_SOURCES), "")

    def frame(self, codebook: str, lines: list[Line]) -> Frame:
        """The sampling frame of one codebook's lines, from the study's own files."""
        own = [x for x in lines if x.codebook == codebook and not x.copy]
        run = self.extraction_run(codebook)
        if codebook.startswith("hs2"):
            if codebook == "hs2-cannot":
                self.fields_of({"source": "hs2", "extraction_run": run}, "")
                alias = self.run_dir(run) / "pid_alias.tsv"
                if not self._hits.get(run) or not alias.is_file():
                    return Frame(NO_FRAME, "the hits or the copy list of the study run are missing")
                self.files.add(alias)
                copies = {x.split("\t")[0] for x in alias.read_text(encoding="utf-8").splitlines()[1:] if x}
                population = set(self._hits[run]) - copies
            else:
                population = {x.pid for x in lines if x.codebook == "hs2-cannot" and not x.copy and x.sense == "other"}
            have = {x.pid for x in own}
            if not population or population - have:
                return Frame(NO_FRAME, f"{len(population - have)} of {len(population)} lines of the population have no label "
                                       "and the study recorded no sampling design for them", population=len(population))
            return Frame(CENSUS, "every line of the population was labelled", {x.key: 1.0 for x in own}, len(population))
        groups = self.run_dir(run) / "groups.tsv"
        if not groups.is_file():
            return Frame(NO_FRAME, "groups.tsv of the extraction run is missing")
        self.files.add(groups)
        modality = codebook.split("-", 1)[1]
        pool_of, pools = {}, {}
        with groups.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row["modality"] != modality or not row["pool"]:
                    continue
                pool_of[f"{modality}|{row['attached']}"] = row["pool"]
                p = pools.setdefault(row["pool"], {"population": 0, "sampled": 0, "labelled": 0})
                p["population"] += int(row["reps"])
                p["sampled"] += int(row["sampled"])
        pool_of.update({name: name for name in pools})        # a line of a pooled verb names the pool as its group
        lost = [x.pid for x in own if pool_of.get(x.fields.get("group", "")) is None]
        if lost:
            return Frame(NO_FRAME, f"{len(lost)} labelled lines have no pool in groups.tsv", pools=pools)
        for x in own:
            pools[pool_of[x.fields["group"]]]["labelled"] += 1
        empty = [n for n, p in pools.items() if p["sampled"] and not p["labelled"]]
        if empty:
            return Frame(NO_FRAME, f"{len(empty)} sampled pools have no labelled line", pools=pools)
        weights = {x.key: pools[pool_of[x.fields["group"]]]["population"] / pools[pool_of[x.fields["group"]]]["labelled"]
                   for x in own}
        return Frame(STRATIFIED, "weight = distinct lines of the pool / labelled lines of the pool (groups.tsv)", weights,
                     sum(p["population"] for p in pools.values()), pools)
