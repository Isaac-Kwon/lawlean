# SPDX-License-Identifier: Apache-2.0
"""The optional label hint of the sym prompt: a clause table with the facets of the annotation records of an article
(prompt version sym-labels/v1). Off unless asked for (`13_sym_run.py --label-hints STORE`); without it the prompt is
the file prompts/task_sym.md unchanged.

A label is a hint from one model, not an answer: the fragment prompts/task_sym_labels.md lets the model disagree and
say why in the norm's `note`. A clause whose reading-table row is a draft is left out unless the run opts in to drafts
(`--label-drafts`). The expected kinds are the existing norm and skip kinds only.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from lawlean.annot import corpus, irscore, readings, readings_review, record, store
from lawlean.quality import coverage

VERSION = "sym-labels/v1"
FRAGMENT = "task_sym_labels.md"
CANDIDATES = "task_sym_candidates.md"
STATE = "label_hints.json"
_MARK = "### 어휘 목록"


def build_template(prompts: Path, candidates: bool = False, labels: bool = False) -> str:
    """The sym task prompt: task_sym.md, with the optional fragments before the lexicon section."""
    tmpl = (prompts / "task_sym.md").read_text(encoding="utf-8")
    for on, name in ((candidates, CANDIDATES), (labels, FRAGMENT)):
        if on:
            at = tmpl.index(_MARK)
            tmpl = tmpl[:at] + (prompts / name).read_text(encoding="utf-8") + tmpl[at:]
    return tmpl


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Hints:
    """The annotation records of a store, by article, and the reading table."""

    def __init__(self, records, table: readings.Table, drafts: bool = False, info: dict | None = None) -> None:
        self.table, self.drafts, self.info = table, drafts, info or {}
        self.by_article: dict[str, list] = defaultdict(list)
        for r in records:
            self.by_article[".".join(r["uid"].split(".")[:2])].append(r)

    @classmethod
    def load(cls, records: Path, table: Path | None = None, drafts: bool = False) -> "Hints":
        """TableError (DraftError) when the table is malformed, or every row is a draft and `drafts` is false."""
        records = Path(records)
        if records.is_dir():
            records = records / store.RECORDS
        table = Path(table or readings.TABLE)
        rows = readings.read_rows(table)
        problems = readings.row_problems(rows)
        if problems:
            raise readings.TableError("; ".join(problems[:10]))
        if not drafts and all(r["status"] == "draft" for r in rows):
            raise readings.DraftError(f"every row of {table.name} is a draft: hints would be empty; pass --label-drafts "
                                      "to use draft readings")
        review = readings_review.LIST
        listed = readings_review.read(review)
        info = {"version": VERSION, "store": records.parent.name, "records_sha256": _sha(records),
                "table_sha256": _sha(table), "review_sha256": _sha(review) if review.is_file() else None, "drafts": drafts}
        return cls(store.read_records(records), readings.Table(rows, drafts, listed), drafts, info)

    def rows(self, lid: str, art: dict, split: bool = False) -> list[dict]:
        """The table rows of one article: one per labelled clause whose text is the article's, in text order."""
        article = coverage.units(lid, art)[0]["uid"]
        recs = self.by_article.get(article)
        if not recs:
            return []
        texts = {u["uid"]: u["text"] for u in coverage.units(lid, art)}
        recs = [r for r in recs if r["uid"] in texts and corpus.text_sha256(texts[r["uid"]]) == r["text_sha256"]]
        clauses = irscore.group_labels(recs, self.table)
        spans = irscore.slot_spans(lid, art, split)
        ids: dict[tuple, list] = defaultdict(list)
        for r in recs:
            ids[record.key_of(r)].append(r["id"])
        by_key = {record.key_of(r): r for r in recs}
        out = []
        for key, c in sorted(clauses.items()):
            uid, start, end, _ = key
            if not self.drafts and any(x["status"] != "decided" for x in c["rows"]):
                continue
            hit = [s for s in spans if s["uid"] == uid and s["text"] == texts[uid] and s["start"] < end and start < s["end"]]
            head = (len(hit) == 1 and c["function"] in (None, "rule")
                    and not texts[uid][min(end, hit[0]["end"]):hit[0]["end"]].strip(" .,·"))
            facets = by_key[key].get("facets") or {}
            out.append({"slot": hit[0]["slot"] if len(hit) == 1 else "-", "span_text": c["span_text"], "head": head,
                        "clause": c, "facets": facets, "ids": sorted(ids[key])})
        return out

    def block(self, lid: str, art: dict, split: bool = False) -> tuple[str, list[str]]:
        """(the section to append to the article packet, the record ids it shows); ('', []) when there is none."""
        rows = self.rows(lid, art, split)
        if not rows:
            return "", []
        lines = ["[절 라벨 표] 한 모델이 붙인 참고 라벨. 원문과 다르면 원문을 따르고 note 에 이유를 적는다."]
        lines += [_line(r) for r in rows]
        return "\n".join(lines), sorted(i for r in rows for i in r["ids"])


def _expected(rows: list[dict]) -> str:
    kinds = sorted({k for x in rows for k in x["ir_kinds"].split("|") if k})
    out = []
    for k in kinds:
        out.append("규범 아님(다른 규범의 조건 안의 술어)" if k == readings.ATOM else
                   f"skip {k.removeprefix('skip:')}" if k.startswith("skip:") else f"kind {k}")
    return " 또는 ".join(out)


def _line(row: dict) -> str:
    c, f = row["clause"], row["facets"]
    bits = [f"- {row['slot']} \"{row['span_text']}\""]
    if c["reading"] in (readings.NONE, "conflict"):
        bits.append("읽기: 정해지지 않음")
    else:
        bits.append(f"읽기: {c['reading']}")
        if row["head"]:
            bits.append(f"맞는 값: {_expected(c['rows'])}")
            if {x["act_polarity"] for x in c["rows"]} == {"text"}:
                bits.append("원문의 행위 부정: " + ("있음" if irscore.text_negated(row["span_text"]) else "없음"))
    if not row["head"]:
        bits.append("규범의 서술어 아님 (조건·안긴 절)")
    if c["function"]:
        bits.append(f"기능: {c['function']}")
    for key, name in (("bearer", "수범자"), ("counterparty", "상대방")):
        v = f.get(key)
        if v and v.get("type"):
            bits.append(f"{name} 유형: {v['type']}")
    if f.get("frame"):
        bits.append("위치: " + ",".join(f["frame"]))
    if f.get("quantity"):
        bits.append("수량: " + json.dumps(f["quantity"], ensure_ascii=False))
    bits.append(f"라벨: {c['labels']} ({' '.join(c['tiers'])})")
    return " | ".join(bits)


def check_resume(run_dir: Path, info: dict | None) -> str:
    """'' when this invocation may continue the run directory, else why not: one run holds one prompt version and one
    label input. Writes the state file of a new run that uses hints."""
    run_dir = Path(run_dir)
    state, answers = run_dir / STATE, run_dir / "answers.jsonl"
    started = (run_dir / "batch_state.json").exists() or (answers.exists() and answers.stat().st_size > 0)
    stored = json.loads(state.read_text(encoding="utf-8")) if state.exists() else None
    if started and stored != info:
        return ("this run was started " + ("without label hints" if stored is None else "with other label hints "
                f"({STATE})") + "; give the same --label-hints options to continue it, or use another --name")
    if info:
        run_dir.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    elif stored:
        state.unlink()           # nothing was asked yet: the run is now one without hints
    return ""
