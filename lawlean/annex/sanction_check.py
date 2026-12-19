# SPDX-License-Identifier: Apache-2.0
"""N4: sanction-standard annexes (과태료·과징금 부과기준, 행정처분기준) read from the annex files and checked.

Per annex row of a table (violation, cited provision, amounts):
- each amount in a fine or surcharge column against the statute's ceiling for the cited provision (sanction records of the
  extract_rules stage, X1.1): `over_cap`;
- each cited article against the pinned units: `broken_citation` (no live article) and `broken_paragraph` (the article
  exists, the paragraph or item does not).
Rows are review candidates. A ceiling can be set higher by another provision, an annex can follow an older or newer text, and
a decree may state its own amounts; nothing here is a verdict. Only the newest version of each law's annex list is read."""
from __future__ import annotations

import argparse
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo
from lawlean.platform import runfiles

from lawlean.official_net.article_dates import C, SEED, Scope, emit
from lawlean.official_net.common import Board, Cache, MissingData, Result
from lawlean.official_net.versions import digits

from . import citations, sanction_tables, store
from .caps import Caps

CLASSES = {
    "over_cap": ("an amount of the annex is above the statute's ceiling for the cited provision",
                 "별표의 금액이 인용한 조문의 법률상 상한을 넘음"),
    "broken_citation": ("a cited article is not a live article of the pinned corpus (missing or deleted)",
                        "인용한 조문이 고정 말뭉치에 없거나 삭제됨"),
    "broken_paragraph": ("the cited article exists, a cited paragraph or item does not",
                         "인용한 조문은 있으나 항 또는 호가 없음"),
    "within_cap": ("every amount is within the ceiling found", "모든 금액이 확인된 상한 이내"),
    "no_cap_found": ("amounts, but no sanction record gives a ceiling for the cited provision", "금액은 있으나 상한을 찾지 못함"),
    "unresolved_citation": ("the citation names an instrument that cannot be resolved", "인용 대상 법령을 특정하지 못함"),
    "no_amount": ("a row with citations and no sum of money (dispositions, warnings)", "금액 없는 행(처분 내용 등)"),
    "no_citation": ("a row with amounts and no citation", "인용 조문이 없는 금액 행"),
}
ORDER = list(CLASSES)
TITLE = re.compile(r"과태료|과징금|처분\s*기준|행정처분|부과\s*기준|가산금|제재|벌칙")
SAMPLE_PER_CLASS = 30
LISTS = {"law": ("licbyl", "관련법령ID", "관련법령일련번호", "관련법령명"),
         "admrule": ("admbyl", "관련행정규칙일련번호", "관련행정규칙일련번호", "관련행정규칙명"),
         "ordinance": ("ordinbyl", "관련자치법규일련번호", "관련자치법규일련번호", "관련자치법규명")}


def sample_per_class(rows: list[dict], n: int, key: str = "class") -> list[dict]:
    """Up to n rows of every class, seeded: the same rows give the same sample."""
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by[r[key]].append(r)
    out = []
    for k in sorted(by):
        rs = by[k]
        out += rs if len(rs) <= n else [rs[i] for i in sorted(random.Random(f"{SEED}:{k}").sample(range(len(rs)), n))]
    return out


def annex_rows(cache: Cache, board: Board, corpus: str) -> list[dict]:
    """Annex rows of one list; for laws only the newest version of each law (as annex-stats does)."""
    target, k_key, k_serial, k_title = LISTS[corpus]
    rows, latest = [], {}
    for d in cache.list_docs(target, board=board):
        if not d.get(k_key) or not d.get("별표서식파일링크") and not d.get("별표서식PDF파일링크"):
            continue
        rows.append(d)
        if corpus == "law":
            latest[str(d[k_key])] = max(latest.get(str(d[k_key]), 0), int(digits(d.get(k_serial)) or 0))
    return [d for d in rows if corpus != "law" or int(digits(d.get(k_serial)) or 0) == latest[str(d[k_key])]]


def locate(root: Path, d: dict) -> Path | None:
    return store.locate(root, d.get("별표서식파일링크")) or store.locate(root, d.get("별표서식PDF파일링크"))


def check_row(rec: dict, own: str, resolver: citations.Resolver, caps: Caps | None) -> dict:
    """The class, the resolved citations and the ceilings of one annex row."""
    cites, flags = [], []
    for c in rec["cites"]:
        law, status = resolver.resolve(own, c) if own in resolver.laws else (None, "unresolved:annex_law_not_in_corpus")
        cites.append({"cite": c.surface, "law": law, "uid": resolver.full_uid(law, c) if law else None, "status": status})
    if any(c["status"] in ("missing_article", "deleted_article") for c in cites):
        flags.append("broken_citation")
    if any(c["status"] in ("no_such_paragraph", "no_such_item") for c in cites):
        flags.append("broken_paragraph")
    over, checked = False, 0
    amounts = []
    for a in rec["amounts"]:
        item = {k: a[k] for k in ("column", "won", "surface", "numerals", "kind")}
        if caps is not None and a["kind"] in ("과태료", "과징금"):
            # a row can cite several provisions: it is over only when it is over the highest ceiling found for them
            found = [(c, f) for c in cites if c["uid"] and c["status"] == "ok" and (f := caps.lookup(c["uid"], a["kind"]))]
            if found:
                c, best = max(found, key=lambda x: x[1]["cap"])
                checked += 1
                item.update(cite_uid=c["uid"], cap=best["cap"], cap_unit=best["unit"], cap_match=best["match"],
                            cap_sentence=best["sentence"], over=a["won"] > best["cap"])
                over = over or item["over"]
        amounts.append(item)
    if over:
        flags.insert(0, "over_cap")
    resolved = [c for c in cites if not c["status"].startswith("unresolved")]
    if flags:
        cls = flags[0]
    elif amounts and checked:
        cls = "within_cap"
    elif amounts and not cites:
        cls = "no_citation"
    elif amounts and cites and not resolved:
        cls = "unresolved_citation"
    elif amounts:
        cls = "no_cap_found"
    elif cites and not resolved:
        cls = "unresolved_citation"
    else:
        cls = "no_amount"
    return {"class": cls, "flags": flags, "cites": cites, "amounts": amounts}


def sanction_check(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    laws = lawgo.laws_of(a.units)
    units = Path(a.units) / "units.jsonl"
    if not units.is_file():
        raise MissingData(f"no units.jsonl (stage 01) at {a.units}")
    root = Path(a.files) if a.files else cache.root / "files"
    if not root.is_dir():
        raise MissingData(f"no annex files directory at {root}")
    board.step("units")
    resolver = citations.Resolver(laws, units)
    caps = None
    if a.sanctions:
        p = Path(a.sanctions)
        p = runfiles.locate(p, "sanctions.jsonl") if p.is_dir() else p
        if not p or not Path(p).is_file():
            raise MissingData(f"no sanctions.jsonl at {a.sanctions}")
        board.step("sanction records")
        caps = Caps.load(p)
    board.step("licbyl")
    listed = annex_rows(cache, board, "law")
    todo = [d for d in listed if d.get("별표종류") == "별표" and TITLE.search(str(d.get("별표명", "")))
            and scope.has("L" + str(d["관련법령ID"]).zfill(6), d["관련법령ID"], d.get("관련법령명"))]
    stats, formats = Counter(), Counter()
    rows, files = [], []
    board.step("annex files", len(todo))
    for i, d in enumerate(todo):
        own = "L" + str(d["관련법령ID"]).zfill(6)
        path = locate(root, d)
        if path is None:
            stats["files.missing"] += 1
            continue
        doc, rec = store.open_doc(path)
        files.append({**rec, "law": own, "annex": d.get("별표명"), "no": d.get("별표번호")})
        formats[(doc.format, doc.status)] += 1
        stats[f"files.{doc.format}.{doc.status}"] += 1
        if doc.status != "ok":
            continue
        got = sanction_tables.analyse(doc, str(d.get("별표명", "")))
        stats["tables"] += got["tables"]
        stats["sanction_tables"] += got["sanction_tables"]
        stats["annexes_with_amounts"] += bool(got["sanction_tables"])
        for r in got["records"]:
            res = check_row(r, own, resolver, caps)
            rows.append({"law": own, "law_title": laws.get(own, {}).get("title") or d.get("관련법령명", ""),
                         "annex": d.get("별표명"), "annex_no": d.get("별표번호"), "file": rec["file"], "format": doc.format,
                         "table": r["table"], "row": r["row"], "violation": r["violation"], "cite_text": r["cite_text"],
                         "inherited_cite": r["inherited_cite"], **res})
        board.tick(i + 1, len(todo))
        board.peek(rows, {k: v for k, v in stats.items() if k.startswith("files.")})
    census = census_formats(a, cache, board, root) if a.census else []
    rows.sort(key=lambda r: (ORDER.index(r["class"]), r["law"], r["annex_no"] or "", r["table"], r["row"]))
    for r in rows:
        stats[f"rows.{r['class']}"] += 1
        stats["rows"] += 1
        stats["amounts"] += len(r["amounts"])
        stats["amounts.checked"] += sum("cap" in x for x in r["amounts"])
        stats["amounts.over_cap"] += sum(bool(x.get("over")) for x in r["amounts"])
    stats["annexes.listed"], stats["annexes.sanction_titled"] = len(listed), len(todo)
    stats["cap_records"] = caps.records if caps else 0
    by_law = Counter(r["law"] for r in rows if r["class"] in ("over_cap", "broken_citation", "broken_paragraph"))
    res = Result("annex_sanction_tables", "Sanction-standard annex tables", "처분·부과기준 별표의 표", CLASSES)
    res.step("select", "Annexes (별표) of the newest law versions with a sanction-like title", "제재성 제목의 별표 선택",
             [{"law": "L" + str(d["관련법령ID"]).zfill(6), "annex": d.get("별표명"), "no": d.get("별표번호")} for d in todo[:2000]],
             {"listed": len(listed), "selected": len(todo)})
    res.step("read", "Read the annex files (hwpx, HWP 5, text, html; PDF is not read)", "별표 파일 읽기", files,
             {"files": len(files), "missing": stats["files.missing"]})
    res.step("tables", "Violation rows: citation column, amounts per column, unit from the caption or header",
             "위반 행: 인용 조문, 열별 금액, 단위", [], {"tables": stats["tables"], "sanction_tables": stats["sanction_tables"]})
    res.step("check", "Resolve citations against the pinned units; look up ceilings in the sanction records",
             "인용 조문 해석, 법률상 상한 대조", rows)
    fmt = [{"format": f, "status": s, "files": n} for (f, s), n in sorted(formats.items())]
    emit(res, argparse.Namespace(sample=0), dest, cache, rows,
         [C("law_title", "Law", "text", "법령"), C("annex", "Annex", "text", "별표"), C("violation", "Violation", "text", "위반행위"),
          C("cite_text", "Cited", "text", "근거 조문"), C("class", "Class", "text", "분류"), C("format", "Format", "text", "형식")],
         dict(sorted(stats.items())),
         ["Annex rows come from licbyl (newest version of each law); only 별표 whose title names a fine, surcharge or disposition",
          "  standard are read. The file is located by its flSeq under files/<flSeq mod 100>/; PDF files are not read (no parser).",
          "Formats: hwpx (XML), HWP 5 (own compound-file reader, BodyText records), plain text and HTML (ordinance annexes).",
          "Violation rows come from tables with a citation column; amounts from cells that state a sum in won (Hangul numerals",
          "  included) or hold only a number under a header or caption that names the unit (단위: 만원).",
          "Ceilings: the extract_rules sanction records (`--sanctions`); a record at the cited unit or above it, else below it,",
          "  else one that sanctions the cited duty. Only a won ceiling is compared; ratios and multiples are not.",
          "Citations: 법 = the act above the annex's decree or rule, 영 = the decree; units come from the pinned corpus.",
          "A row is a review candidate: a decree may state other amounts than the statute allows, and the annex may follow",
          "  another version of the text than the pin.",
          f"Seeded sample: up to {a.sample} rows per class in sample.jsonl."],
         {"sample_per_class": a.sample}, extra={"formats": fmt, "census": census,
                                                                "sample": sample_per_class(rows, a.sample)},
         chart={"title": "Candidate rows per law", "title_ko": "법령별 후보 행 수",
                "points": [[laws.get(u, {}).get("title", u), n] for u, n in by_law.most_common(20)]},
         scope=scope)


def census_formats(a, cache: Cache, board: Board, root: Path) -> list[dict]:
    """Per list and format: how many of N seeded annex files could be read (laws, rules and ordinances)."""
    pool: list[tuple[str, str]] = []
    for corpus in LISTS:
        board.step(f"census list {LISTS[corpus][0]}")
        try:
            for d in cache.list_docs(LISTS[corpus][0], board=board):
                for link in (d.get("별표서식파일링크"), d.get("별표서식PDF파일링크")):
                    if link:
                        pool.append((corpus, link))
        except MissingData:
            continue
    picked = pool if a.census >= len(pool) else random.Random(SEED).sample(pool, a.census)
    board.step("census files", len(picked))
    stat: Counter = Counter()
    bad: dict = defaultdict(list)
    for i, (corpus, link) in enumerate(picked):
        p = store.locate(root, link)
        if p is None:
            stat[(corpus, "missing", "missing")] += 1
            continue
        doc, rec = store.open_doc(p)
        stat[(corpus, doc.format, doc.status)] += 1
        if doc.status != "ok" and len(bad[(corpus, doc.format)]) < 5:
            bad[(corpus, doc.format)].append(f"{rec['file']}: {doc.why}")
        board.tick(i + 1)
    return [{"corpus": c, "format": f, "status": s, "files": n, "examples": bad.get((c, f), [])[:3] if s != "ok" else []}
            for (c, f, s), n in sorted(stat.items())]
