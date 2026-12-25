# SPDX-License-Identifier: Apache-2.0
"""The label guide `vocab/label_guide.json` (schema lawlean.label_guide/v1): what every reading and every codebook label
means, in English and Korean, with sentences of the pinned statute text (docs/contracts/readings.md §9).

The file is the only source of the guide text. Finer labels have the id `codebook/label`; readings have their own name.
`status`, `reading`, `ir_kinds` and `violable` of a finer label repeat the reading table and are checked against it.
"""
from __future__ import annotations

import json
import re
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


def _kinds(cell: str) -> list[str]:
    """The norm kinds of an `ir_kinds` cell, in its order. `skip:deeming` (the sym IR records the clause in `deemings`,
    not as a norm) is the kind deeming; the other skips are no kind of rule."""
    kinds = ["deeming" if k == "skip:deeming" else k for k in cell.split("|")]
    return list(dict.fromkeys(k for k in kinds if k in readings.KINDS))


def derived(table: readings.Table, codebook: str, label: str) -> dict:
    """What the reading table says about a finer label: status, reading, ir_kinds (the nine kinds only) and violable."""
    row = table.get(codebook, label)
    none = row["reading"] == readings.NONE
    return {"status": "decided" if row["status"] == "decided" else "provisional",
            "reading": None if none else row["reading"],
            "ir_kinds": [] if none else _kinds(row["ir_kinds"]),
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
    out += [f"codebook {c}: no entries" for c in books if c not in {cb["id"] for cb in guide["codebooks"]}]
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


# --------------------------------------------------------------------------------- the two documents and the lookup

DOCS = {"en": "docs/labels.md", "ko": "docs/labels.ko.md"}
ROOT = GUIDE.parents[1]
WORDS = {
    "en": {"title": "What the labels mean", "other": "docs/labels.ko.md", "other_name": "한국어",
           "generated": "Generated from `vocab/label_guide.json` by `python scripts/annot_readings.py --guide`. Do not edit.",
           "contents": "Contents", "paths": "Which reading? Start from the ending", "yes": "yes", "none": "no single reading",
           "next": "next question", "readings": "The ten readings", "labels": "The finer labels", "meaning": "Meaning",
           "test": "Question that decides", "applies": "Applies", "not": "Does not apply", "instead": "gets instead",
           "result": "Resulting classification", "reading": "Reading", "kinds": "Formal kind", "violable": "Can be violated",
           "yesno": {"yes": "yes", "no": "no", "depends": "depends"}, "otherwise": "It is classed differently when",
           "confused": "Often confused with", "decided": "decided", "provisional": "provisional (not yet settled)",
           "status": "Status", "pair": "A contrasting pair", "fact": "none (a fact inside another rule)", "no_reading": "none"},
    "ko": {"title": "라벨이 뜻하는 것", "other": "docs/labels.md", "other_name": "English",
           "generated": "`vocab/label_guide.json`에서 `python scripts/annot_readings.py --guide`로 만든 문서다. 직접 고치지 않는다.",
           "contents": "차례", "paths": "어느 읽기인가: 끝말에서 시작하기", "yes": "그렇다면", "none": "읽기를 하나로 정하지 않음",
           "next": "다음 질문으로", "readings": "열 가지 읽기", "labels": "세부 라벨", "meaning": "뜻",
           "test": "가르는 질문", "applies": "해당하는 경우", "not": "해당하지 않는 경우", "instead": "대신 붙는 라벨",
           "result": "분류 결과", "reading": "읽기", "kinds": "형식 종류", "violable": "위반할 수 있는가",
           "yesno": {"yes": "있다", "no": "없다", "depends": "경우에 따라 다르다"}, "otherwise": "달리 분류되는 경우",
           "confused": "자주 헷갈리는 것", "decided": "결정됨", "provisional": "잠정(아직 확정하지 않음)",
           "status": "상태", "pair": "대조되는 두 문장", "fact": "없음(다른 규칙 속의 사실)", "no_reading": "없음"},
}


def _anchor(entry_id: str) -> str:
    return re.sub(r"[^a-z0-9_-]", "-", entry_id.lower())


def _link(entry_id: str, names: dict, lang: str) -> str:
    return f"[{names[entry_id]['name'][lang]} (`{entry_id}`)](#{_anchor(entry_id)})"


def _case(c: dict, lang: str, names: dict, instead: bool = False) -> list[str]:
    w = WORDS[lang]
    marked = c["quote"].replace(c["mark"], f"**{c['mark']}**", 1)
    line = f"- {marked} ({c['law']} {c['article']})"
    why = f"  {c['why'][lang]}"
    if instead:
        why += f" {w['instead']}: {_link(c['instead'], names, lang)}"
    return [line, "", why, ""]


def entry_lines(e: dict, names: dict, lang: str, level: int = 3) -> list[str]:
    """One entry in its four parts, as Markdown lines."""
    w, h = WORDS[lang], "#" * level
    res = e["result"]
    out = [f'<a id="{_anchor(e["id"])}"></a>', "", f"{h} {e['name'][lang]} (`{e['id']}`)", "",
           f"{w['status']}: {w[e['status']]}", "",
           f"{h}# {w['meaning']}", "", e["meaning"][lang], "", f"{w['test']}: {e['test'][lang]}", "",
           f"{h}# {w['applies']}", ""]
    for c in e["applies"]:
        out += _case(c, lang, names)
    if not e["applies"]:
        out += [e["applies_none"][lang], ""]
    out += [f"{h}# {w['not']}", ""]
    for c in e["not_applies"]:
        out += _case(c, lang, names, True)
    if res["reading"] is None:
        reading = w["no_reading"]
    else:
        reading = _link(res["reading"], names, lang)
    kinds = ", ".join(f"`{k}`" for k in res["ir_kinds"]) or (w["fact"] if res["reading"] == "factual" else w["no_reading"])
    out += [f"{h}# {w['result']}", "",
            f"- {w['reading']}: {reading}", f"- {w['kinds']}: {kinds}", f"- {w['violable']}: {w['yesno'][res['violable']]}", "",
            res["text"][lang], ""]
    if res.get("otherwise"):
        out += [f"{w['otherwise']}:", ""]
        out += [f"- {o['when'][lang]} → {_link(o['label'], names, lang)}" for o in res["otherwise"]] + [""]
    contrast = e.get("contrast")
    if contrast:
        out += [f"{w['confused']}: {_link(contrast['with'], names, lang)}. {contrast['how'][lang]}", "", f"{w['pair']}:", ""]
        for c in contrast["pair"]:
            out += [f"- {c['quote']} ({c['law']} {c['article']})"]
        out.append("")
    elif e["confused_with"]:
        out += [f"{w['confused']}: " + ", ".join(_link(i, names, lang) for i in e["confused_with"]), ""]
    return out


def render(guide: dict, lang: str) -> str:
    """The whole guide in one language, as Markdown."""
    w = WORDS[lang]
    names = {e["id"]: e for e in entries(guide)}
    out = [f"# {w['title']}", "", f"[{w['other_name']}]({Path(w['other']).name})", "", f"<!-- {w['generated']} -->", ""]
    for n in guide["notes"]:
        out += [f"## {n['title'][lang]}", "", n["text"][lang], ""]
    out += [f"## {w['paths']}", ""]
    for p in guide["paths"]:
        out += [f"### {p['ending']}", ""]
        for i, s in enumerate(p["steps"], 1):
            to = _link(s["yes"], names, lang) if s["yes"] else w["none"]
            out.append(f"{i}. {s['question'][lang]} {w['yes']}: {to}")
        out.append("")
    out += [f"## {w['readings']}", ""]
    for e in guide["readings"]:
        out += entry_lines(e, names, lang)
    out += [f"## {w['labels']}", ""]
    out += [f"- [{cb['title'][lang]} (`{cb['id']}`)](#{_anchor(cb['id'])})" for cb in guide["codebooks"]] + [""]
    for cb in guide["codebooks"]:
        out += [f'<a id="{_anchor(cb["id"])}"></a>', "", f"## {cb['title'][lang]} (`{cb['id']}`)", "", cb["intro"][lang], ""]
        for e in cb["labels"]:
            out += entry_lines(e, names, lang)
    return "\n".join(out).rstrip() + "\n"


def find(guide: dict, name: str) -> list[dict]:
    """The entries a name means: the id itself, or the part after `codebook/` (several codebooks may have one)."""
    exact = [e for e in entries(guide) if e["id"] == name]
    return exact or [e for e in entries(guide) if e["id"].split("/", 1)[-1] == name]


def sync(guide: dict, table: readings.Table) -> dict:
    """The guide with the fields that repeat the reading table taken from the table again."""
    for cb in guide["codebooks"]:
        for e in cb["labels"]:
            d = derived(table, *e["id"].split("/", 1))
            e["status"] = d.pop("status")
            e["result"].update(d)
    return guide


def dump(guide: dict) -> str:
    return json.dumps(guide, ensure_ascii=False, indent=1) + "\n"


def stale(guide: dict, root: Path = ROOT) -> list[str]:
    """The documents that differ from what the guide renders to."""
    out = []
    for lang, rel in DOCS.items():
        f = root / rel
        if not f.is_file() or f.read_text(encoding="utf-8") != render(guide, lang):
            out.append(rel)
    return out
