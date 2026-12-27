# SPDX-License-Identifier: Apache-2.0
"""sym.jsonl and vocab.jsonl records from a 13_sym_run answers.jsonl, and the symbol indexes."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from lawlean.export.serial import ExportError, uid_key
from lawlean.corpus.slots import article_slots, clauses, modal_parts, segmentation, sentences
from lawlean.lean.symir import tokenize, SymError

NORM_KEYS = ("id", "src", "slot", "kind", "vars", "subject", "cond", "act", "exempt", "alt", "overrides",
             "tgt", "tgt_class", "obj", "obj_class", "axes", "note", "qualifiers")
VOCAB_KEYS = ("name", "kind", "arity", "src", "params", "def", "gloss", "phrase", "instrument", "what", "see",
              "note")
VOCAB_KINDS = {"prim", "def", "delegated", "ot", "timely", "measure", "ext"}
LIFTED = ("tgt", "tgt_class", "obj", "obj_class")


def read_answers(path: Path, laws: set[str]) -> dict[str, dict[str, dict]]:
    """law -> article uid -> row: the accepted answer, else the last failed one."""
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            law, key = row.get("law"), row.get("key")
            if law not in laws or row.get("empty") or not (row.get("ok") or row.get("final")):
                continue
            prev = out[law].get(key)
            if row.get("ok") or not (prev and prev.get("ok")):
                out[law][key] = row
    return dict(out)


def read_docs(paths: list[Path], laws: set[str]) -> tuple[dict[str, dict[str, dict]], dict[str, dict]]:
    """Sym documents as (rows in the shape of `read_answers`, group -> document).

    A document is one symbol group; its items are split into one row per article."""
    rows: dict[str, dict[str, dict]] = defaultdict(dict)
    docs: dict[str, dict] = {}
    for path in paths:
        doc = json.loads(path.read_text(encoding="utf-8"))
        group = doc.get("law")
        if group not in laws:
            continue
        if group in docs:
            raise ExportError(f"two sym documents for {group}")
        docs[group] = doc
        for kind in ("norms", "sanctions", "deemings"):
            for item in doc.get(kind) or []:
                key = ".".join(str(item.get("src", "")).split(".")[:2])
                law = key.partition(".")[0]
                if law not in laws:
                    raise ExportError(f"{path.name}: item {item.get('id')} has no article of a known law")
                row = rows[law].setdefault(key, {
                    "key": key, "law": law, "ok": True, "model": "manual",
                    "part": {"vocab": doc.get("vocab") or [], "norms": [], "sanctions": [], "deemings": []}})
                row["part"][kind].append(item)
    return dict(rows), docs


def spans(article: dict, law: str, row: dict | None = None) -> list[dict]:
    """slot records: unit and [start, end) in code points of the unit text, null when not locatable."""
    texts = {}

    def walk(node, uid):
        texts[uid] = node.get("text") or ""
        for c in node.get("children") or []:
            letter = {"paragraph": "P", "item": "I", "subitem": "S"}[c["kind"]]
            walk(c, f"{uid}.{letter}{c['num']}" + (f"_{c['branch']}" if c.get("branch") else ""))

    walk(article, f"{law}.A{article['num']}" + (f"_{article['branch']}" if article.get("branch") else ""))
    located: dict[str, list[tuple[str, int, int]]] = {}
    out = []
    seg = segmentation((row or {}).get("answer"))     # a stored answer is read with the segmentation it was made with
    split = seg["split"]
    for s in article_slots(law, article, **seg):
        unit = s["unit"]
        if unit not in located:
            found, pos, text = [], 0, texts.get(unit, "").strip()
            lead = len(texts.get(unit, "")) - len(texts.get(unit, "").lstrip())
            for sent in sentences(text):
                cut = clauses(sent)
                for c in ([p for x in cut for p in modal_parts(x)] if split else []) + cut + [sent]:
                    at = text.find(c, pos)
                    if at >= 0:
                        found.append((c, at + lead, at + lead + len(c)))
                pos = max(pos, text.find(sent, pos) + len(sent))
            located[unit] = found
        span = None
        if s.get("item"):
            raw = texts.get(unit, "")
            span = [len(raw) - len(raw.lstrip()), len(raw.rstrip())]
        else:
            for i, (c, a, b) in enumerate(located[unit]):
                if c[-30:] == s["tail"]:
                    span = [a, b]
                    del located[unit][i]
                    break
        rec = {"slot": s["slot"], "unit": unit, "span": span}
        if s.get("hint"):
            rec["hint"] = s["hint"]
        out.append(rec)
    return out


def _norm(n: dict) -> dict:
    axes = dict(n.get("axes") or {})
    rec = {k: v for k, v in n.items() if k in NORM_KEYS and k != "axes" and v not in (None, "", [])}
    for k in LIFTED:
        if not rec.get(k) and axes.get(k):
            rec[k] = axes[k]
        axes.pop(k, None)
    if axes:
        rec["axes"] = axes
    rec.setdefault("vars", [])
    return rec


def record(row: dict, run_id: str, slots: list[dict], model: str = "") -> dict:
    ok = bool(row.get("ok"))
    part = row.get("part") or {}
    answer = row.get("answer") if isinstance(row.get("answer"), dict) else {}
    skipped = [{"slot": str(n.get("slot", "")), "reason": str(n["skip"]),
                **({"qualifiers": n["qualifiers"]} if n.get("qualifiers") else {})}
               for n in answer.get("norms") or [] if isinstance(n, dict) and n.get("skip")]
    rec = {"article": row["key"], "ok": ok, "run_id": row.get("run_id") or run_id, "model": row.get("model") or model,
           "method": "file" if row.get("model") == "manual" else "model",
           "slots": slots,
           "norms": [_norm(n) for n in part.get("norms") or []] if ok else [],
           "sanctions": list(part.get("sanctions") or []) if ok else [],
           "deemings": list(part.get("deemings") or []) if ok else [],
           "skipped": skipped if ok else []}
    if "unread" in (row.get("review_candidate"), answer.get("review_candidate")):
        rec["review_candidate"] = "unread"
    open_ = sorted({str(n.get("slot", "")) for n in [*(part.get("norms") or []), *(answer.get("norms") or [])]
                    if isinstance(n, dict) and n.get("qualifiers")}) if ok else []
    if open_:                                   # quoted qualifiers the formulas of these slots do not carry
        rec["openly_incomplete"] = open_
    if not ok:
        rec["errors"] = [str(e) for e in row.get("errors") or []]
    return rec


def _formulas(rec: dict):
    """(owner id, formula texts, extra symbol names) for every item of a sym record."""
    for n in rec["norms"]:
        yield n["id"], [n.get(f) for f in ("subject", "cond", "act", "exempt", "alt")], []
    for s in rec["sanctions"]:
        yield s["id"], [s.get("subject"), s.get("trigger")] + [c.get("when") for c in s.get("cap") or []], \
            [c.get("of") for c in s.get("cap") or []]
    for d in rec["deemings"]:
        yield d["id"], [d.get("who")], [d.get("as")]


def _names(text: str) -> set[str]:
    try:
        return set(tokenize(text))
    except SymError:
        return set()


def uses(rec: dict) -> dict[str, set[str]]:
    """symbol name -> owner ids in this record."""
    out: dict[str, set[str]] = defaultdict(set)
    for owner, texts, extra in _formulas(rec):
        for t in texts:
            if isinstance(t, str):
                for name in _names(t):
                    out[name].add(owner)
        for name in extra:
            if name:
                out[name].add(owner)
    return out


def vocab_for_law(records: list[dict], group_vocab: dict[str, dict]) -> list[dict]:
    """The group's symbols that this law's records use (definitions pull in the symbols they use)."""
    need, todo = set(), [n for r in records for n in uses(r)]
    while todo:
        name = todo.pop()
        if name in need or name not in group_vocab:
            continue
        need.add(name)
        todo += _names(group_vocab[name].get("def") or "")
    return [group_vocab[n] for n in sorted(need)]


def group_vocab(rows: list[dict]) -> dict[str, dict]:
    """name -> symbol, first declaration wins, over one group's accepted rows in article order."""
    out: dict[str, dict] = {}
    for row in sorted(rows, key=lambda r: uid_key(r["key"])):
        for v in (row.get("part") or {}).get("vocab") or []:
            if v.get("name") in out or v.get("kind") not in VOCAB_KINDS or not isinstance(v.get("arity"), int):
                continue
            rec = {k: x for k, x in v.items() if k in VOCAB_KEYS and x is not None}
            rec.setdefault("src", "")
            out[v["name"]] = rec
    return out
