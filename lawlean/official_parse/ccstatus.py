# SPDX-License-Identifier: Apache-2.0
"""XK3: Constitutional Court status of articles from the `조문참고자료` notes of the law.go.kr `law` answers.

Field shape (documented, not copied): `법령 / 기본정보 / 법령ID` and `법령 / 조문 / 조문단위[]` with `조문번호`,
`조문가지번호`, `조문시행일자` and `조문참고자료`, a string holding one or several notes, each in square brackets. A note is
one of

  typed        `[단순위헌, 2019헌가25, 2020.4.23 ... ]`: the operative decision (kind, case number, decision date, and for a
               헌법불합치 often the deadline: `2010.6.30을 시한으로 ... 계속 적용`)
  amendment    `[... 헌법재판소에서 위헌 결정된 이 조(제2항)를 개정함]` or the looser `[헌법불합치된 이 조를 전문개정함]`: the
               legislature acted on a decision (`legislative_action` 개정/삭제/전문개정)
  related      `[헌법재판소의 헌법불합치 결정과 관련하여 제12조의2를 신설함]`: kind `other`

Every other note (`[전문개정 ...]`, `[본조신설 ...]`) is not a court note and is ignored. Rows (one per note) carry the keys
of 03d `cc_decisions.jsonl` (`target`, `kind`, `decided`, `case_no`, `deadline`, `legislative_action`, `action_date`,
`part`, `raw`, `source`) plus `law_uid`, `article`, `result` (the Korean word) and `effective` (조문시행일자). Review
candidates: the wording of a note can differ from these patterns, and a note says what the Court or legislature did, not
what the text means now.

  parse_notes   notes of one 조문참고자료 string
  law_rows      rows of one `law` answer
  to_decision   a row as a cc_decisions record
  read_rows     rows of a cc_status.jsonl
  cc_status     the stage (lawlean-cli analysis cc-status)
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from lawlean.corpus.ids import make_uid
from lawlean.officialcheck.job import Job, jsonl
from lawlean.platform import view

KIND = {"단순위헌": "unconstitutional", "위헌": "unconstitutional", "헌법불합치": "nonconforming",
        "한정위헌": "limited_unconstitutional", "한정합헌": "limited_constitutional"}
KINDS = (*dict.fromkeys(KIND.values()), "other")
RESULT = r"단순\s*위헌|위헌|헌법\s*불합치|한정\s*위헌|한정\s*합헌"
DATE = r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})"
CASE = re.compile(r"\d{4}\s*헌\s*[가-힣]{1,2}\s*\d+")
RE_DATE = re.compile(DATE)
RE_TYPED = re.compile(rf"^\s*({RESULT})\s*,\s*(?P<body>.*)$", re.S)
RE_DEADLINE = re.compile(rf"{DATE}\.?\s*(?:을|를)?\s*(?:시한으로|시한|한도로|까지)")
RE_AMEND = re.compile(rf"(?:(?P<y>\d{{4}})\.\s*(?P<m>\d{{1,2}})\.\s*(?P<d>\d{{1,2}})\.?\s*)?(?:헌법재판소에서\s*)?(?P<res>{RESULT})\s*(?:결정\s*)?(?:된|한)\s*"
                      r"(?P<part>[^\]]{0,120}?)\s*(?:을|를)?\s*(?P<act>전문개정|개정|삭제)\s*함")
RE_RELATED = re.compile(rf"헌법재판소의\s*(?P<res>{RESULT})\s*결정과\s*관련하여\s*(?P<part>[^\]]{{0,120}}?)\s*(?:을|를)?\s*(?P<act>신설|개정|삭제)\s*함")
RE_ACT_DATE = re.compile(rf"{DATE}\.?\s*(?:법률\s*제\d+호\s*)?[^\]]{{0,30}}?에\s*의하여")


def iso(m) -> str:
    return f"{int(m[0]):04d}-{int(m[1]):02d}-{int(m[2]):02d}"


def squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def segments(text: str) -> list[str]:
    """Contents of the top-level `[ ... ]` segments of a string (nested brackets stay inside)."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(text or ""):
        if ch == "[":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == "]" and depth:
            depth -= 1
            if depth == 0:
                out.append(text[start:i])
    return out


def parse_note(seg: str) -> dict | None:
    """One note segment (without brackets) as a record, or None when it is not a Constitutional Court note."""
    m = RE_TYPED.match(seg)
    if m:
        body = m["body"]
        d = RE_DATE.search(body)
        cases = [squash(c) for c in CASE.findall(body[:d.start()] if d else body)]
        dl = RE_DEADLINE.search(body[d.end():] if d else body)
        return {"note_type": "typed", "result": squash(m[1]), "kind": KIND[squash(m[1])],
                "case_no": cases[0] if cases else None, "cases": cases, "decided": iso(d.groups()) if d else None,
                "deadline": iso(dl.groups()) if dl else None, "part": "", "legislative_action": None, "action_date": None}
    m = RE_AMEND.search(seg)
    if m:
        act = RE_ACT_DATE.search(seg)
        return {"note_type": "amendment", "result": squash(m["res"]), "kind": KIND[squash(m["res"])], "case_no": None, "cases": [],
                "decided": iso((m["y"], m["m"], m["d"])) if m["y"] else None, "deadline": None, "part": m["part"].strip(),
                "legislative_action": m["act"],
                "action_date": iso(act.groups()) if act and act.start() < m.start() else None}
    m = RE_RELATED.search(seg)
    if m:
        return {"note_type": "related", "result": squash(m["res"]), "kind": "other", "case_no": None, "cases": [], "decided": None,
                "deadline": None, "part": m["part"].strip(), "legislative_action": m["act"], "action_date": None}
    return None


def parse_notes(text: str) -> list[dict]:
    """The Court notes of one `조문참고자료` string, in order."""
    out = []
    for seg in segments(text):
        n = parse_note(seg)
        if n:
            n["raw"] = f"[{seg}]"[:300]
            out.append(n)
    return out


def digits(s) -> str:
    return re.sub(r"\D", "", str(s or ""))


def law_rows(body: dict) -> list[dict]:
    """Rows of one `law` answer: one per court note of an article (조문여부 `조문`; 부칙 notes are not read)."""
    law = body.get("법령", body) or {}
    info = law.get("기본정보") or {}
    law_id = str(info.get("법령ID") or "").strip()
    arts = (law.get("조문") or {}).get("조문단위") or []
    if isinstance(arts, dict):
        arts = [arts]
    rows = []
    for a in arts:
        if not isinstance(a, dict) or str(a.get("조문여부", "조문")) != "조문":
            continue
        ref = a.get("조문참고자료")
        text = ref if isinstance(ref, str) else " ".join(map(str, ref)) if isinstance(ref, list) else ""
        if not law_id or "헌법" not in text and "위헌" not in text and "불합치" not in text:
            continue
        n, b = int(digits(a.get("조문번호")) or 0), int(digits(a.get("조문가지번호")) or 0)
        if not n:
            continue
        uid = make_uid(law_id, [("article", n, b)])
        eff = digits(a.get("조문시행일자"))[:8]
        for note in parse_notes(text):
            rows.append({"target": uid, "law_uid": uid.split(".")[0], "article": f"제{n}조" + (f"의{b}" if b else ""),
                         "law_title": str(info.get("법령명_한글") or ""), "effective": f"{eff[:4]}-{eff[4:6]}-{eff[6:]}" if len(eff) == 8 else "",
                         "source": "lawgo_note", **note})
    return rows


def to_decision(row: dict) -> dict:
    """A cc_status row as a record of 03d cc_decisions.jsonl (the keys `defects.x3_kind` and the Lean side read)."""
    keys = ("target", "kind", "decided", "case_no", "deadline", "part", "legislative_action", "action_date", "raw")
    return {**{k: row.get(k) for k in keys}, "source": "lawgo_note", "result": row.get("result"), "note_type": row.get("note_type")}


def read_rows(path: Path) -> list[dict]:
    return list(jsonl(Path(path))) if path and Path(path).is_file() else []


COLS = [view.col("target", "Article", "unit_id", "조문"), view.col("law_title", "Law", "text", "법령"),
        view.col("kind", "Kind", "text", "종류"), view.col("result", "Result", "text", "결정"),
        view.col("case_no", "Case", "text", "사건"), view.col("decided", "Decided", "text", "선고일"),
        view.col("deadline", "Deadline", "text", "시한"), view.col("legislative_action", "Legislative action", "text", "입법 조치"),
        view.col("raw", "Note", "text", "참고자료")]


def cc_status(job: Job) -> None:
    laws = job.laws()
    only = job.selected(laws)
    job.snapshot(("law",), ("law",))
    pinned = {d["law_id"]: u for u, d in laws.items() if d.get("law_id") and (only is None or u in only)}
    rows, outside, bodies = [], 0, 0
    seen: set = set()
    for body in job.cached("law", "read law"):
        bodies += 1
        for r in law_rows(body):
            lid = r["law_uid"][1:].lstrip("0")
            key = next((k for k in pinned if k.lstrip("0") == lid), None)
            if key is None:
                outside += 1
                continue
            ident = (r["target"], r["raw"])
            if ident not in seen:
                seen.add(ident)
                rows.append(r)
    rows.sort(key=lambda r: (r["target"], r["decided"] or "", r["raw"]))
    job.step("read", "Read the notes of the law answers", "법령 답변의 조문참고자료 읽기",
             {"law_answers": bodies, "notes_outside_pinned_laws": outside})
    o_all = job.table("cc_status.jsonl", rows)
    by = Counter(r["kind"] for r in rows)
    job.step("notes", "Court notes per article", "조문별 헌재 표시",
             {"notes": len(rows), "articles": len({r["target"] for r in rows}), **by}, [o_all])
    job.table("cc_decisions.jsonl", [to_decision(r) for r in rows], intermediate=True)
    counts = {"law_answers": bodies, "notes": len(rows), "articles": len({r["target"] for r in rows}),
              "laws": len({r["law_uid"] for r in rows}), "kind": dict(by), "note_type": dict(Counter(r["note_type"] for r in rows)),
              "with_deadline": sum(1 for r in rows if r["deadline"]), "notes_outside_pinned_laws": outside,
              "candidates": len(rows)}
    job.finish("official_cc_status", "Constitutional Court notes on articles", "조문의 헌법재판소 결정 표시", METHOD_XK3, counts,
               [(o_all, "Court notes", "헌재 표시", COLS, rows)])


METHOD_XK3 = """# Constitutional Court notes on articles (XK3)

The notes sit in the `조문참고자료` field of the law.go.kr `law` answers (not in the article text). A field holds one or several
notes in square brackets. Three kinds are read: the operative decision (`단순위헌`, `헌법불합치`, `한정위헌`, `한정합헌` with case
number, decision date, and a deadline when the note quotes one), the legislature's amendment or deletion of a provision held
unconstitutional (`legislative_action`), and a note that relates a new article to a nonconformity decision (kind `other`).
Other notes (`전문개정`, `본조신설` ...) are ignored; 부칙 articles are not read.

`cc_status.jsonl` has one row per note; `cc_decisions.jsonl` is the same set in the record shape of stage 03d, which takes
it with `--cc-status`. Defect X3 and the Lean header read it from there.

Caveats: rows are review candidates. A note's wording can differ from the patterns read here; a note records what the Court
or legislature did and not how the provision reads now; the cache holds the collected snapshot, which may differ per law
from the pinned edition."""
