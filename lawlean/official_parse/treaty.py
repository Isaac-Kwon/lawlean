# SPDX-License-Identifier: Apache-2.0
"""G1 and G2 (LAWGO_ANALYSES §2 G): treaty names quoted in the pinned statutes against the law.go.kr treaty records, and the
statutes that implement a treaty.

Inputs from the cache: `trty` (one record per treaty: `조약기본정보` with title, number and dates, and the text of the treaty),
`trtyList` (the list answers; a treaty missing from `trty` is still known by title), `lsDelegated` (law.go.kr's own links from
a statute to a treaty, `조약조문정보`). The units come from the pinned graph run. Rows are review candidates: a quoted name that
no record carries may be a domestic instrument, a shortened name or a treaty the open data does not list.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus.ids import normalize_title
from lawlean.officialcheck.job import Job, jsonl
from lawlean.platform import view

KINDS = ("협정", "조약", "협약", "의정서", "규약", "협의서", "약정", "각서", "헌장", "선언")
RE_NAME = re.compile(r"「([^」「]{3,160}?(?:" + "|".join(KINDS) + r")(?:\s*\([^)」]{1,60}\))?)」"
                     r"(?:\s*(?:의\s*)?제\s*(\d+(?:\.\d+)*)\s*조(?:\s*의\s*(\d+))?)?")
RE_TREATY_ARTICLE = re.compile(r"제\s*(\d+(?:\.\d+)*)\s*조")
RE_IMPLEMENT = re.compile(r"(이행|시행|실시|이를\s*위하여)")      # "에 따라", "적용", "규정" alone only point to the treaty, they do not implement it
RE_TITLE_IMPLEMENTS = re.compile(r"(?:협정|협약|조약|의정서)(?:[가-힣ㆍ]{0,6})?\s*의?\s*이행")     # "자유무역협정의 이행을 위한 …" in the title of the statute
SHOW = 240
MIN_PARTIAL = 8


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"\([^)]*\)", "", s)                       # 약칭 and English glosses in brackets
    return normalize_title(re.sub(r"[\"'“”‘’「」『』]", "", s))


SPELLING = (("마라케쉬", "마라케시"), ("국제연합", "유엔"), ("U.N.", "유엔"), ("행위", ""))
CONNECTORS = re.compile(r"(?:에\s*관한|에\s*대한|에\s*있어서|에\s*있어|을\s*위한|를\s*위한|에\s*따른)")
# a record that amends, implements or supplements another treaty: not the base treaty unless the quoted name says so
AMENDMENT_MARKERS = ("개정", "정정", "의정서", "부속서", "이행", "양허표", "수락", "폐지", "수정")


def variant(s: str) -> str:
    """Spelling-variant key: the folded name with known spelling variants unified and the linking phrases (에 관한, 을 위한, ...) removed."""
    f = fold(s)
    for a, b in SPELLING:
        f = f.replace(normalize_title(a), b)
    return CONNECTORS.sub("", f)


def short_names(title: str) -> list[str]:
    """The short names a record carries in its own title: the bracketed parts (`(WTO)`, `(GSTP)`) of at least two characters."""
    return [x for x in re.findall(r"\(([^)]{2,40})\)", unicodedata.normalize("NFKC", title or "")) if not re.search(r"\d{4}", x)]


def treaty_records(job: Job) -> dict[str, dict]:
    """{조약일련번호: record} from the list answers and the treaty answers of the snapshot."""
    out: dict[str, dict] = {}
    for doc in job.cached("trtyList", "read trtyList"):
        items = (doc.get("TrtySearch") or {}).get("Trty") or []
        for t in items if isinstance(items, list) else [items]:
            sid = str(t.get("조약일련번호") or "")
            if sid:
                out[sid] = {"serial": sid, "title": t.get("조약명") or "", "number": str(t.get("조약번호") or ""),
                            "effective": str(t.get("발효일자") or ""), "kind": t.get("조약구분명") or "", "articles": None}
    for doc in job.cached("trty", "read trty"):
        d = doc.get("BothTrtyService") or {}
        b = d.get("조약기본정보") or {}
        sid = str(b.get("조약일련번호") or "")
        if not sid:
            continue
        body = (d.get("조약내용") or {}).get("조약내용") or ""
        nums = set(RE_TREATY_ARTICLE.findall(body if isinstance(body, str) else ""))
        r = out.setdefault(sid, {"serial": sid, "kind": ""})
        r.update(title=b.get("조약명_한글") or r.get("title") or "", number=str(b.get("조약번호") or r.get("number") or ""),
                 effective=str(b.get("발효일자") or r.get("effective") or ""), articles=nums or None)
    return out


class Index:
    def __init__(self, records: dict[str, dict]) -> None:
        self.records = records
        self.exact: dict[str, list[str]] = defaultdict(list)
        for sid, r in records.items():
            if r.get("title"):
                self.exact[fold(r["title"])].append(sid)
        self.folded = sorted(self.exact)
        self.variants: dict[str, list[str]] = defaultdict(list)     # variant key -> serials; includes the records' short names
        for sid, r in records.items():
            if r.get("title"):
                for key in {variant(r["title"]), *(variant(x) for x in short_names(r["title"]))}:
                    if key and sid not in self.variants[key]:
                        self.variants[key].append(sid)

    def is_amendment(self, sid: str, name: str) -> bool:
        title = fold(self.records[sid].get("title", ""))
        return any(m in title and m not in fold(name) for m in AMENDMENT_MARKERS)

    def resolve(self, name: str) -> tuple[str, list[str]]:
        """(class, serials): exact title, several records of one title, spelling variant of one title (`resolved_variant`), partial (one
        title contains the other; amendment protocols are dropped unless the name says so), ambiguous, none."""
        f = fold(name)
        if f in self.exact:
            s = self.exact[f]
            return ("resolved" if len(s) == 1 else "several_records"), s
        v = variant(name)
        if v in self.variants:
            base = [s for s in self.variants[v] if not self.is_amendment(s, name)] or self.variants[v]
            return ("resolved_variant" if len(base) == 1 else "several_records"), sorted(base)
        if len(f) >= MIN_PARTIAL:
            hits = [t for t in self.folded if f in t or (len(t) >= MIN_PARTIAL and t in f)]
            hits = [t for t in hits if not all(self.is_amendment(s, name) for s in self.exact[t])]
            sids = sorted({s for t in hits for s in self.exact[t]})
            if len(hits) == 1:
                return "partial", sids
            if hits:
                return "ambiguous", sids
        return "unresolved", []


def official_links(job: Job) -> dict[tuple[str, str], int]:
    """{(law uid, treaty serial): count} of the statute-to-treaty links of lsDelegated."""
    out: Counter = Counter()
    paths = [p for p in job.snapshot_paths if p.split("/")[0] == "lsDelegated"]
    for i, rel in enumerate(paths, 1):
        job.tick("read lsDelegated", i, len(paths), rel)
        raw = (job.cache / rel).read_bytes()
        if "조약조문정보".encode() not in raw:
            continue
        import json
        m = re.match(r"L?(\d+)", Path(rel).name)
        law = "L" + m[1].zfill(6) if m else ""
        stack = [json.loads(raw)]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                t = x.get("조약조문정보")
                if isinstance(t, dict) and t.get("조약일련번호"):
                    out[(law, str(t["조약일련번호"]))] += 1
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
    return out


def scan(job: Job, only: set[str] | None, idx: Index) -> list[dict]:
    """One row per quoted treaty name in a unit: where, the name, the article quoted after it and how it resolves."""
    rows = []
    for n, u in enumerate(jsonl(job.graph / "units.jsonl"), 1):
        if n % 5000 == 0:
            job.tick("scan units", n, 0, u["uid"])
        if only is not None and u["law_uid"] not in only:
            continue
        text = u.get("text") or ""
        if "「" not in text:
            continue
        for m in RE_NAME.finditer(text):
            cls, sids = idx.resolve(m[1])
            art = m[2] or ""
            rec = idx.records[sids[0]] if len(sids) == 1 else None
            art_ok = None
            if art and rec and rec.get("articles"):
                art_ok = art in rec["articles"]
            if cls in ("resolved", "resolved_variant", "partial") and art_ok is False:
                cls2 = "article_not_in_treaty"
            else:
                cls2 = cls
            ctx = text[max(0, m.start() - 60):m.end() + 40]
            rows.append({"uid": u["uid"], "law_uid": u["law_uid"], "name": m[1], "article": art, "class": cls2,
                         "treaty_serial": sids[0] if len(sids) == 1 else "", "candidates": sids[:6],
                         "treaty_title": rec["title"] if rec else "", "treaty_number": rec["number"] if rec else "",
                         "implements": bool(RE_IMPLEMENT.search(ctx)), "context": ctx[:SHOW]})
    return rows


def prepare(job: Job) -> tuple[dict, dict, Index, dict, set[str] | None]:
    laws = job.laws()
    only = job.selected(laws)
    job.snapshot(("trty", "trtyList", "lsDelegated"), ("trty",))
    records = treaty_records(job)
    idx = Index(records)
    links = official_links(job)
    job.step("treaties", "Treaty records and official statute-treaty links", "조약 기록과 공식 법령-조약 연결",
             {"treaties": len(records), "with_text": sum(1 for r in records.values() if r.get("articles")),
              "official_links": len(links)})
    return laws, records, idx, links, only


COLS = [view.col("uid", "Unit", "unit_id", "단위"), view.col("class", "Class", "text", "분류"),
        view.col("name", "Quoted name", "text", "인용된 이름"), view.col("article", "Article", "text", "조"),
        view.col("treaty_title", "Treaty record", "text", "조약 기록"), view.col("treaty_number", "No.", "text", "조약번호"),
        view.col("context", "Context", "text", "문맥")]


def treaty_refs(job: Job) -> None:
    laws, records, idx, links, only = prepare(job)
    rows = scan(job, only, idx)
    o_all = job.table("mentions.jsonl", rows, intermediate=True)
    by = Counter(r["class"] for r in rows)
    job.step("scan", "Quoted treaty names in the units", "단위에 인용된 조약명", {"mentions": len(rows), **by}, [o_all])
    found = {(r["law_uid"], r["treaty_serial"]) for r in rows if r["treaty_serial"]}
    miss = sorted(k for k in links if k not in found and (only is None or k[0] in only))
    link_rows = [{"uid": k[0], "law_uid": k[0], "class": "official_link_not_found", "name": "", "article": "",
                  "treaty_serial": k[1], "treaty_title": (records.get(k[1]) or {}).get("title", ""),
                  "treaty_number": (records.get(k[1]) or {}).get("number", ""),
                  "context": f"law.go.kr links this statute to the treaty ({links[k]} link lines); the scan found no such name"}
                 for k in miss]
    cand = [r for r in rows if r["class"] not in ("resolved", "resolved_variant")] + link_rows
    cand.sort(key=lambda r: (r["class"], r["law_uid"], r["uid"]))
    o_rows = job.table("rows.jsonl", cand)
    job.step("candidates", "Names that do not resolve cleanly, official links the scan misses", "해석되지 않는 이름과 스캔이 놓친 공식 연결",
             {"candidates": len(cand), **Counter(r["class"] for r in cand)}, [o_rows])
    counts = {"mentions": len(rows), "laws_mentioning": len({r["law_uid"] for r in rows}),
              "distinct_names": len({fold(r["name"]) for r in rows}), "with_article": sum(1 for r in rows if r["article"]),
              "class": dict(by), "official_links": len(links), "official_links_not_found": len(link_rows),
              "treaties": len(records), "candidates": len(cand)}
    job.finish("official_treaty_refs", "Treaty names in statutes against the treaty records", "법령 속 조약명과 조약 기록 대조",
               METHOD_G1, counts, [(o_rows, "Names to review", "검토할 이름", COLS, cand)])


COLS_LINK = [view.col("law_uid", "Law", "law_id", "법령"), view.col("law_title", "Title", "text", "법령명"),
             view.col("treaty_title", "Treaty", "text", "조약"), view.col("treaty_number", "No.", "text", "조약번호"),
             view.col("evidence", "Evidence", "text", "근거"), view.col("mentions", "Mentions", "int", "인용 수"),
             view.col("first_unit", "First unit", "unit_id", "첫 단위"), view.col("context", "Context", "text", "문맥")]


def law_title(laws: dict, uid: str) -> str:
    """Title of a statute of the links; a law that the pinned corpus does not hold (or holds without a title) is named by its uid, never empty."""
    l = laws.get(uid) or {}
    return l.get("title") or l.get("title_norm") or f"{uid} (not in the pinned corpus)"


def treaty_implementation(job: Job) -> None:
    laws, records, idx, links, only = prepare(job)
    rows = scan(job, only, idx)
    o_all = job.table("mentions.jsonl", rows, intermediate=True)
    pairs: dict[tuple[str, str], dict] = {}
    for r in rows:
        if not r["treaty_serial"] or r["class"] in ("unresolved", "ambiguous"):
            continue
        p = pairs.setdefault((r["law_uid"], r["treaty_serial"]), {"mentions": 0, "implements": 0, "first_unit": r["uid"],
                                                                 "context": r["context"], "evidence": set()})
        p["mentions"] += 1
        p["evidence"].add("quoted")
        if r["implements"]:
            p["implements"] += 1
            p["evidence"].add("implementing wording")
    for (law, sid), n in links.items():
        if only is not None and law not in only:
            continue
        p = pairs.setdefault((law, sid), {"mentions": 0, "implements": 0, "first_unit": "", "context": "", "evidence": set()})
        p["evidence"].add("law.go.kr link")
    for uid, law in laws.items():                     # statute title equals a treaty title (a treaty enacted as a statute)
        if only is not None and uid not in only:
            continue
        if RE_TITLE_IMPLEMENTS.search(law.get("title") or ""):          # the statute announces in its title that it implements treaties
            for (l2, sid), p in pairs.items():
                if l2 == uid:
                    p["evidence"].add("title names implementation")
        for sid in idx.exact.get(fold(law["title"]), []):
            pairs.setdefault((uid, sid), {"mentions": 0, "implements": 0, "first_unit": "", "context": "",
                                          "evidence": set()})["evidence"].add("same title")
    table = []
    for (law, sid), p in sorted(pairs.items()):
        rec = records.get(sid) or {}
        table.append({"law_uid": law, "law_title": law_title(laws, law), "law_in_corpus": law in laws, "treaty_serial": sid,
                      "treaty_title": rec.get("title", ""), "treaty_number": rec.get("number", ""),
                      "treaty_effective": rec.get("effective", ""), "evidence": ", ".join(sorted(p["evidence"])),
                      "mentions": p["mentions"], "implementing_wording": p["implements"],
                      "class": "implements" if p["implements"] or len(p["evidence"]) > 1 else "not_classified",
                      "first_unit": p["first_unit"], "uid": p["first_unit"] or law, "context": p["context"]})
    o_links = job.table("links.jsonl", table, intermediate=True)
    by = Counter(r["class"] for r in table)
    job.step("link", "Link table statute -> treaty", "법령-조약 연결표", {"links": len(table), **by}, [o_all, o_links])
    cand = [r for r in table if r["class"] == "not_classified"]
    o_rows = job.table("rows.jsonl", cand)
    job.step("candidates", "Statutes that cite a treaty without implementing wording or an official link", "이행 표현·공식 연결 없이 조약을 인용한 법령",
             {"candidates": len(cand)}, [o_rows])
    counts = {"links": len(table), "laws": len({r["law_uid"] for r in table}), "treaties": len({r["treaty_serial"] for r in table}),
              "class": dict(by), "evidence": dict(Counter(e for r in table for e in r["evidence"].split(", ") if e)),
              "treaty_records": len(records), "candidates": len(cand)}
    job.finish("official_treaty_implementation", "Statutes that implement treaties", "조약을 이행하는 법령", METHOD_G2, counts,
               [(o_rows, "Citations to review", "검토할 인용", COLS_LINK, cand), (o_links, "All statute-treaty links", "법령-조약 연결 전체", COLS_LINK, table)])


METHOD_G1 = """# Treaty names in statutes (G1)

Every unit of the pinned graph is scanned for a name in corner brackets (「…」) that ends in 협정, 조약, 협약, 의정서, 규약,
협의서, 약정, 각서, 헌장 or 선언, optionally followed by a treaty article (`제2.11조`, `제3조`). The name is compared, with
spaces, quotes, middle dots and bracketed glosses ignored, with the titles of the treaty records of law.go.kr (`trty`, with
`trtyList` for the treaties whose text is not collected).

Records that only amend, implement or supplement a treaty (개정, 의정서, 부속서, 이행, ...) are not taken for the base treaty unless the quoted
name says so.

Classes: `resolved` (one record of this title), `several_records` (one title, several records, e.g. amended versions),
`resolved_variant` (one record after unifying spelling variants such as 마라케쉬/마라케시, the linking phrases 에 관한/을 위한 and the record's own short name),
`partial` (one title contains the other, at least 8 characters), `ambiguous` (several titles contain it), `unresolved`,
`article_not_in_treaty` (the name resolves but the text of the record has no such article number),
`official_link_not_found` (law.go.kr's own statute-to-treaty link from `lsDelegated` where this scan found no matching name).

`mentions.jsonl` lists every quoted name; `rows.jsonl` only what needs a look.

Caveats: rows are review candidates, not errors. Domestic instruments, shortened names and treaties absent from the open
data are all reported as `unresolved`. Article numbers are checked against the plain text of the record, which can lose
numbering for annexes and reservations."""

METHOD_G2 = """# Statutes that implement treaties (G2)

A link table statute -> treaty from three kinds of evidence: the treaty is quoted in a unit of the statute (G1 resolution),
law.go.kr links the statute to the treaty (`조약조문정보` of `lsDelegated`), the statute's title equals the treaty's title.
A quotation counts as `implementing wording` when words such as 이행, 시행, 실시 stand within the 60 characters
before or 40 after it.

Classes: `implements` (implementing wording or more than one kind of evidence), `not_classified` (a quotation alone, or a law.go.kr link alone; listed in
`rows.jsonl`). `not_classified` is not a finding that the statute does not implement the treaty: nothing in the title or the
wording decides it, and it must not be quoted as "mentions only". A statute whose title names the implementation of a treaty
(`…협정의 이행을 위한…`) counts as `implements` through the evidence `title names implementation` for every treaty it quotes. `links.jsonl` holds every link; `mentions.jsonl` every quoted name.

Caveats: rows are review candidates, not errors. A statute can cite a treaty to define a term or a procedure without
implementing it; the wording test is a hint, not a legal reading."""
