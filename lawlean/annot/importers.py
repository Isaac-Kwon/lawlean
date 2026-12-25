# SPDX-License-Identifier: Apache-2.0
"""Import the label studies into annotation records.

Sources (each is one labelling; two labellings of a line stay two records):
  hs2, hs2-second    '<verb> 수 없다' study and its second labelling
  hs2c, hs2c-second  sub-kinds of its `other` label and their second labelling
  hs5, hs5-second    sense labels per modality and their second sample
Representative lines of the `수 없다` studies stand for identical sentences: their labels are copied to those lines
(`lineage.copied_from`). Label files are read only.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.annot import corpus, locate, record
from lawlean.quality import runio

SOURCES = ("hs2", "hs2-second", "hs2c", "hs2c-second", "hs5", "hs5-second")
REASONS = {
    "reading": "maps through the reading table, which is not decided; the importer does not set it",
    "function": "the source has no clause-function judgement",
    "bearer_cannot": "the source judged no bearer (its actor field, when present, names the unable party of a fallback)",
    "bearer_hs2": "the source judged no bearer",
    "counterparty": "no source judged a counterparty",
    "quantity": "no source judged quantities",
}
_PROVISO = re.compile(r"^(?:다만|단)\s*,")


@dataclass
class Item:
    """One label line waiting to be located."""
    source: str
    role: str                  # first | second
    uid: str
    pid: str
    packet: str
    file: str                  # path relative to the workspace
    line: int
    codebook: str
    labels: dict
    source_run: str
    extraction_run: str
    model: str
    prompts: list
    sentence: str = ""
    word: str = ""             # HS2: the verb word before 수
    offset: int | None = None  # HS2: extraction offset
    clause: str = ""           # HS5
    form: str = ""
    clause_role: str = ""
    copied_from: str | None = None
    error: str = ""            # set when the line cannot be joined to its sentence


@dataclass
class Sources:
    items: list = field(default_factory=list)
    non_label_lines: Counter = field(default_factory=Counter)
    files: set = field(default_factory=set)     # every file read


class Reader:
    def __init__(self, workspace: Path, repo_root: Path) -> None:
        self.ws, self.repo = Path(workspace).resolve(), Path(repo_root)
        self.out = Sources()

    def rel(self, p: Path) -> str:
        p = Path(p).resolve()
        try:
            return p.relative_to(self.ws).as_posix()
        except ValueError:
            return p.as_posix()

    def lines(self, p: Path):
        """(line number, object) of a JSONL file."""
        self.out.files.add(Path(p))
        with Path(p).open(encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    yield n, json.loads(line)

    def manifest(self, run: Path) -> dict:
        p = run / "manifest.json"
        self.out.files.add(p)
        return json.loads(p.read_text(encoding="utf-8"))

    def prompt(self, p: Path, label: str | None = None, prefix: str = "") -> dict:
        """{file, sha256} of a prompt file; only the recorded prefix when the file at hand is not the one used."""
        name = label or self.rel(p)
        if p.is_file():
            sha = runio.sha256(p)
            if sha.startswith(prefix):
                if label is None:
                    self.out.files.add(p)
                return {"file": name, "sha256": sha}
        return {"file": name, "sha256_prefix": prefix} if prefix else {"file": name}


def model_name(m) -> str:
    return str(m or "not recorded").split(" (")[0]


# ── 수 없다 (HS2, HS2c) ─────────────────────────────────────────────────────────────────────────────

class CannotIndex:
    """pid -> hit (uid, sentence, verb word, offset) and the copy lists of the HS2 study run."""

    def __init__(self, rd: Reader, study: Path) -> None:
        self.hits = {h["pid"]: h for _, h in rd.lines(study / "hits.jsonl")}
        self.copies: dict[str, list[str]] = {}
        alias = study / "pid_alias.tsv"
        rd.out.files.add(alias)
        for row in alias.read_text(encoding="utf-8").splitlines()[1:]:
            pid, rep = row.split("\t")[:2]
            self.copies.setdefault(rep, []).append(pid)
        self.extraction = study.name

    def item(self, pid: str, **kw) -> Item:
        h = self.hits.get(pid)
        if h is None:
            return Item(uid="", pid=pid, error="pid not in the source hits", extraction_run=self.extraction, **kw)
        return Item(uid=h["uid"], pid=pid, sentence=h["sentence"], word=h["word"], offset=h.get("offset"),
                    extraction_run=self.extraction, **kw)

    def with_copies(self, pid: str, **kw):
        yield self.item(pid, **kw)
        for c in self.copies.get(pid, []):
            yield self.item(c, copied_from=pid, **kw)


def read_hs2(rd: Reader, idx: CannotIndex, study: Path) -> None:
    metas = {}
    for p in sorted((study / "labels").glob("*.meta.json")):
        rd.out.files.add(p)
        metas[p.name.split(".")[0]] = json.loads(p.read_text(encoding="utf-8"))
    path = study / "labels_merged.jsonl"
    prompts = {}
    for n, o in rd.lines(path):
        pid, rep, packet = o["pid"], o.get("representative", o["pid"]), o.get("packet", "")
        meta = metas.get(packet, {})
        prefix = meta.get("prompt_sha256_prefix", "")
        if prefix not in prompts:
            prompts[prefix] = rd.prompt(rd.repo / "prompts" / "cannot" / "label.md", "prompts/cannot/label.md", prefix)
        rd.out.items.append(idx.item(pid, source="hs2", role="first", packet=packet, file=rd.rel(path), line=n,
                                     codebook="hs2-cannot", labels={"pid": rep, "label": o.get("label"), "reason": o.get("reason", "")},
                                     source_run=study.name, model=model_name(meta.get("model")), prompts=[prompts[prefix]],
                                     copied_from=None if pid == rep else rep))


def _read_cannot_files(rd: Reader, idx: CannotIndex, files: list[Path], source: str, role: str, codebook: str,
                       run: Path, strip: str = "") -> None:
    model = model_name(rd.manifest(run).get("model"))
    prompts = [rd.prompt(run / "label.md")]
    for path in files:
        packet = path.name.split(".")[0].removeprefix(strip)
        for n, o in rd.lines(path):
            if "pid" not in o:                       # per-group summary lines at the end of a packet
                rd.out.non_label_lines[source] += 1
                continue
            rd.out.items.extend(idx.with_copies(o["pid"], source=source, role=role, packet=packet, file=rd.rel(path), line=n,
                                                codebook=codebook, labels=o, source_run=run.name, model=model, prompts=prompts))


# ── sense labels (HS5) ──────────────────────────────────────────────────────────────────────────────

HS5_LABELS = ("sense", "actor", "clause_function", "script_error", "note")


def read_hs5(rd: Reader, run: Path) -> None:
    man = rd.manifest(run)
    model = model_name(man.get("model"))
    m = re.search(r"\d{8}-\d{6}-modal_study-[0-9a-f]{4}", str(man.get("packets", "")))
    extraction = m.group(0) if m else "not recorded"
    prompts: dict[str, list] = {}

    def prompt_of(mod: str) -> list:
        if mod not in prompts:
            prompts[mod] = [rd.prompt(run / "design" / "common.md"), rd.prompt(run / "design" / f"label_{mod}.md")]
        return prompts[mod]

    def item(source, role, o, labels, packet, path, n) -> Item:
        return Item(source=source, role=role, uid=o.get("uid", ""), pid=o["pid"], packet=packet, file=rd.rel(path), line=n,
                    codebook=f"hs5-{o.get('modality')}", labels=labels, source_run=run.name, extraction_run=extraction, model=model,
                    prompts=prompt_of(o.get("modality")), sentence=o.get("sentence", ""), clause=o.get("clause", ""),
                    form=o.get("form", ""), clause_role=o.get("role", ""))

    path = run / "merged" / "labels_all.jsonl"
    for n, o in rd.lines(path):
        labels = {"pid": o["pid"], **{k: o.get("l1_" + k) for k in HS5_LABELS}}
        rd.out.items.append(item("hs5", "first", o, labels, o["packet"], path, n))
    for lf in sorted((run / "second" / "labels").glob("*.labels.jsonl")):
        packet = lf.name.split(".")[0]
        lines = {o["pid"]: o for _, o in rd.lines(run / "second" / "packets" / f"{packet}.jsonl")}
        for n, lab in rd.lines(lf):
            o = lines.get(lab.get("pid"))
            if o is None:
                rd.out.items.append(Item(source="hs5-second", role="second", uid="", pid=str(lab.get("pid")), packet=packet,
                                         file=rd.rel(lf), line=n, codebook="hs5-" + packet.rsplit("_", 1)[0], labels=lab,
                                         source_run=run.name, extraction_run=extraction, model=model, prompts=[],
                                         error="pid not in the source packet"))
                continue
            rd.out.items.append(item("hs5-second", "second", o, lab, packet, lf, n))


def read_sources(workspace: Path, repo_root: Path, study: Path, agree: Path, other: Path, modal: Path) -> Sources:
    rd = Reader(workspace, repo_root)
    idx = CannotIndex(rd, study)
    read_hs2(rd, idx, study)
    _read_cannot_files(rd, idx, sorted((agree / "labels").glob("*.labels.jsonl")), "hs2-second", "second", "hs2-cannot", agree)
    first = sorted((other / "labels").glob("o*.labels.jsonl"))
    second = sorted((other / "labels").glob("x_*.labels.jsonl"))
    _read_cannot_files(rd, idx, first, "hs2c", "first", "hs2c-other", other)
    _read_cannot_files(rd, idx, second, "hs2c-second", "second", "hs2c-other", other, strip="x_")
    read_hs5(rd, modal)
    return rd.out


# ── records ─────────────────────────────────────────────────────────────────────────────────────────

def frame_of(uid: str, sentence: str) -> list[str]:
    """Read from the uid and the sentence, not a labeller judgement."""
    out = []
    if _PROVISO.match(sentence):
        out.append("proviso")
    if re.search(r"\.[IS]\d", uid):
        out.append("list_item")
    if re.search(r"\.B\d*(?:\.|$)", uid):
        out.append("buchik")
    if "준용" in sentence:
        out.append("junyong")
    return out or ["main"]


def facets_of(item: Item, frame: list[str]) -> tuple[dict, dict]:
    facets = dict.fromkeys(record.FACETS)
    facets["frame"] = frame
    lab = item.labels
    facets["sense"] = lab.get(record.codebooks()[item.codebook]["label_field"])
    if item.codebook.startswith("hs5-"):
        facets["function"] = lab["clause_function"]
        facets["bearer"] = {"type": lab["actor"], "span": None}
    unset = {f: REASONS.get(f, "") for f, v in facets.items() if v is None}
    if "bearer" in unset:
        unset["bearer"] = REASONS["bearer_cannot" if item.codebook == "hs2c-other" else "bearer_hs2"]
    return facets, unset


def record_id(item: Item) -> str:
    return f"{item.source}:{item.packet}:{item.pid}"


def build(item: Item, texts: dict[str, list[str]]) -> tuple[dict | None, dict | None]:
    """(record, None) for a located line, else (None, unmatched row)."""
    bad = record.check_labels(item.codebook, item.labels)
    if item.error:
        res = locate.Result(locate.UNMATCHED, item.error)
    elif bad:
        res = locate.Result(locate.UNMATCHED, "invalid label: " + "; ".join(bad))
    elif item.clause:
        res = locate.locate_clause(texts.get(item.uid, []), item.uid, item.sentence, item.clause, item.form, item.clause_role, item.pid)
    else:
        res = locate.locate_hit(texts.get(item.uid, []), item.sentence, item.word, item.offset)
    if res.status != locate.MATCHED:
        return None, {"id": record_id(item), "source": item.source, "status": res.status, "reason": res.reason, "uid": item.uid,
                      "pid": item.pid, "copied_from": item.copied_from, "file": item.file, "line": item.line, "packet": item.packet,
                      "candidates": [list(c) for c in res.candidates], "sentence": item.sentence, "clause": item.clause,
                      "labels": item.labels}
    facets, unset = facets_of(item, frame_of(item.uid, item.sentence))
    rec = {
        "schema": record.SCHEMA_ID, "id": record_id(item), "uid": item.uid, "start": res.start, "end": res.end,
        "text_sha256": corpus.text_sha256(res.text), "span_text": res.text[res.start:res.end], "sentence_span": list(res.sentence),
        "modality": record.codebooks()[item.codebook]["modality"], "codebook": item.codebook, "tier": "silver",
        "facets": facets, "unset": unset, "labels": item.labels,
        "lineage": {"source": item.source, "source_run": item.source_run, "extraction_run": item.extraction_run, "file": item.file,
                    "line": item.line, "packet": item.packet, "pid": item.pid, "copied_from": item.copied_from,
                    "labellers": [{"model": item.model, "role": item.role}], "prompts": item.prompts},
        "match": {"method": res.method},
    }
    return rec, None


# ── tables ──────────────────────────────────────────────────────────────────────────────────────────

def summarise(records: list[dict], unmatched: list[dict], non_label: Counter) -> dict:
    out = {}
    for src in SOURCES:
        rows = [(r, "matched", bool(r["lineage"]["copied_from"])) for r in records if r["lineage"]["source"] == src]
        rows += [(u, u["status"], bool(u["copied_from"])) for u in unmatched if u["source"] == src]
        c = Counter(s for _, s, _ in rows)
        out[src] = {
            "total": len(rows), "matched": c["matched"], "ambiguous": c["ambiguous"], "unmatched": c["unmatched"],
            "match_rate": round(c["matched"] / len(rows), 4) if rows else None,
            "own_lines": {s: sum(1 for _, x, cp in rows if x == s and not cp) for s in ("matched", "ambiguous", "unmatched")},
            "copied_lines": {s: sum(1 for _, x, cp in rows if x == s and cp) for s in ("matched", "ambiguous", "unmatched")},
            "methods": dict(sorted(Counter(r["match"]["method"] for r, s, _ in rows if s == "matched").items())),
            "reasons": dict(Counter(r["reason"] for r, s, _ in rows if s != "matched").most_common()),
            "non_label_lines": non_label.get(src, 0),
        }
    return out


def summary_md(summary: dict) -> str:
    out = ["# Annotation import", "",
           "Labels are silver (one labeller each) readings for review. Both labellings of a line stay separate records.", "",
           "| source | total | matched | ambiguous | unmatched | match rate | of total: copied lines |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for src, s in summary["sources"].items():
        rate = "" if s["match_rate"] is None else format(s["match_rate"], ".2%")
        out.append(f"| {src} | {s['total']} | {s['matched']} | {s['ambiguous']} | {s['unmatched']} | {rate} | "
                   f"{sum(s['copied_lines'].values())} |")
    out += ["", f"Records: {summary['records']}; distinct spans: {summary['spans']}; spans with two or more records: "
            f"{summary['spans_labelled_twice']}.", "", "## Not located, by reason", ""]
    for src, s in summary["sources"].items():
        out += [f"- {src}: {n} x {reason}" for reason, n in s["reasons"].items()]
    return "\n".join(out) + "\n"
