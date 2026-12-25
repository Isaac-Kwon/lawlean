# SPDX-License-Identifier: Apache-2.0
"""The label guide `vocab/label_guide.json` (schema lawlean.label_guide/v1): what every reading and every codebook label
means, in English and Korean, with sentences of the pinned statute text (docs/contracts/readings.md §6).

The file is the only source of the guide text. Finer labels have the id `codebook/label`; readings have their own name.
`status`, `reading`, `ir_kinds` and `violable` of a finer label repeat the reading table and are checked against it.
"""
from __future__ import annotations

import json
from pathlib import Path

from lawlean.annot import corpus, readings, record
from lawlean.corpus.ids import label_ko, law_uid
from lawlean.corpus.parse import parse_file

GUIDE = Path(__file__).resolve().parents[2] / "vocab" / "label_guide.json"
SCHEMA = "lawlean.label_guide/v1"
NOTES = ("how_to_read", "ranks", "tiers", "caution", "gaps")
VIOLABLE = ("yes", "no", "depends")
ENTRY = ("id", "name", "status", "meaning", "test", "applies", "not_applies", "result", "confused_with")
CASE = ("uid", "start", "end", "law", "article", "quote", "mark", "why")


def load(path: Path = GUIDE) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def article(uid: str) -> str:
    """The Korean article reference of a unit id (L001444.A37.P2 -> 제37조제2항)."""
    out = ""
    for p in uid.split(".")[1:]:
        if p == "부칙":
            out = "부칙"
            continue
        if p[0] == "B":
            out = f"부칙(공포번호 {p[1:]})"
            continue
        num, _, branch = p[1:].partition("_")
        kind = {"A": "article", "P": "paragraph", "I": "item", "S": "subitem"}[p[0]]
        sep = " " if out.startswith("부칙") and kind == "article" else ""
        out += sep + label_ko(kind, int(num), int(branch or 0))
    return out


def derived(table: readings.Table, codebook: str, label: str) -> dict:
    """What the reading table says about a finer label: status, reading, ir_kinds (the nine kinds only) and violable."""
    row = table.get(codebook, label)
    none = row["reading"] == readings.NONE
    return {"status": "decided" if row["status"] == "decided" else "provisional",
            "reading": None if none else row["reading"],
            "ir_kinds": [] if none else [k for k in row["ir_kinds"].split("|") if k in readings.KINDS],
            "violable": {"yes": "yes", "no": "no"}.get(row["violated_by"], "depends")}


def entries(guide: dict) -> list[dict]:
    return guide["readings"] + [e for cb in guide["codebooks"] for e in cb["labels"]]


def cases(entry: dict) -> list[dict]:
    return entry["applies"] + entry["not_applies"] + entry.get("contrast", {}).get("pair", [])


def label_ids() -> set[str]:
    """Every id a guide entry may point at: the readings and `codebook/label` of every codebook value."""
    return set(readings.READINGS) | {f"{c}/{v}" for c, cb in record.codebooks().items() for v in cb["values"]}


def _both(x) -> bool:
    return isinstance(x, dict) and bool(str(x.get("en", "")).strip()) and bool(str(x.get("ko", "")).strip())


def problems(guide: dict, table: readings.Table | None = None) -> list[str]:
    """Everything wrong with the shape of the guide (the quoted text is `quote_problems`)."""
    table = table or readings.load(drafts=True)
    out: list[str] = []
    known = label_ids()
    if guide.get("schema") != SCHEMA:
        out.append(f"schema is not {SCHEMA}")
    if [e["id"] for e in guide["readings"]] != list(readings.READINGS):
        out.append("readings: not the ten readings in order")
    books = record.codebooks()
    for cb in guide["codebooks"]:
        want = [f"{cb['id']}/{v}" for v in books[cb["id"]]["values"]]
        have = [e["id"] for e in cb["labels"]]
        out += [f"{i}: no entry" for i in want if i not in have]
        out += [f"{i}: not a label or repeated" for i in have if i not in want or have.count(i) > 1]
        if not (_both(cb.get("title")) and _both(cb.get("intro"))):
            out.append(f"{cb['id']}: title or intro missing")
    for e in entries(guide):
        name = e.get("id", "?")

        def bad(msg):
            out.append(f"{name}: {msg}")
        missing = [k for k in ENTRY if k not in e]
        if missing:
            bad(f"missing {', '.join(missing)}")
            continue
        if e["status"] not in ("decided", "provisional"):
            bad("status")
        for k in ("name", "meaning", "test"):
            if not _both(e[k]):
                bad(f"{k} needs English and Korean")
        if not e["applies"] and not _both(e.get("applies_none")):
            bad("applies is empty and applies_none does not say why")
        if not e["not_applies"]:
            bad("not_applies is empty")
        res = e["result"]
        if not _both(res.get("text")) or res.get("violable") not in VIOLABLE:
            bad("result needs text and violable")
        if res.get("reading") is not None and res["reading"] not in readings.READINGS:
            bad(f"result reading {res.get('reading')}")
        if any(k not in readings.KINDS for k in res.get("ir_kinds", [""])):
            bad("result ir_kinds")
        for o in res.get("otherwise", []):
            if not _both(o.get("when")) or o.get("label") not in known:
                bad("otherwise needs when and a known label")
        if any(i not in known for i in e["confused_with"]):
            bad("confused_with names an unknown label")
        for c in e["not_applies"]:
            if c.get("instead") not in known or c.get("instead") == name:
                bad(f"instead {c.get('instead')!r}")
        for c in cases(e):
            if any(k not in c for k in CASE) or not _both(c.get("why")):
                bad("a case misses a field")
            elif c["end"] - c["start"] != len(c["quote"]) or c["mark"] not in c["quote"] or c["article"] != article(c["uid"]):
                bad(f"case {c['uid']}: offsets, mark or article do not fit")
        if "/" in name:
            cb, label = name.split("/", 1)
            want = derived(table, cb, label)
            got = {"status": e["status"], **{k: res.get(k) for k in ("reading", "ir_kinds", "violable")}}
            if got != want:
                bad(f"differs from the reading table: {got} != {want}")
    for p in guide["paths"]:
        for s in p["steps"]:
            if not _both(s.get("question")) or (s.get("yes") is not None and s["yes"] not in readings.READINGS):
                out.append(f"path {p['ending']}: a step needs a question and a reading or null")
    notes = {n["id"] for n in guide["notes"] if _both(n.get("title")) and _both(n.get("text"))}
    out += [f"note {n} is missing" for n in NOTES if n not in notes]
    return out


def quote_problems(guide: dict, repo: Path, workers: int = 1) -> list[str]:
    """Cases whose quote is not the pinned unit text at its offsets, or whose law title differs from the frontmatter."""
    found = [(e["id"], c) for e in entries(guide) for c in cases(e)]
    uids = {c["uid"] for _, c in found}
    files = corpus.law_files(repo, {u.split(".", 1)[0] for u in uids})
    texts = corpus.unit_texts(repo, uids, workers=workers, files=files)
    titles = {}
    for f in files:
        meta = parse_file(f)["meta"]
        titles.setdefault(law_uid(str(meta.get("법령ID", "")).strip()), set()).add(str(meta.get("제목", "")).strip())
    out = []
    for name, c in found:
        if not any(t[c["start"]:c["end"]] == c["quote"] for t in texts.get(c["uid"], [])):
            out.append(f"{name}: the quote of {c['uid']} is not the pinned text")
        if c["law"] not in titles.get(c["uid"].split(".", 1)[0], set()):
            out.append(f"{name}: {c['uid']} is not in {c['law']}")
    return out
