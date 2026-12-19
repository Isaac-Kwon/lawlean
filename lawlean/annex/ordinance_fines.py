# SPDX-License-Identifier: Apache-2.0
"""N5a: fines in ordinances above the ceiling of 지방자치법 제34조 (1,000만원), in the text and in the annexes.

Text: the sentences of 조례 articles (units_ordinance.jsonl) that state an amount of won in a fine clause. The amount reader
takes Hangul numerals too (이천만원, 천만원, 1천만원), which a plain digit match misses. Annexes: the amounts in the fine
columns of the annex tables of those ordinances (the same table reader as N4).
The ceiling is a statute rule for 조례; a statute can authorise more for a named matter, so a row is a review candidate."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, MissingData, Result
from lawlean.official_net.versions import digits

from . import amounts, sanction_check, sanction_tables, store

CAP = 10_000_000
CLASSES = {
    "text_over_cap": ("a fine clause of the ordinance text states an amount above the ceiling",
                      "조례 본문의 과태료 조항이 상한을 넘는 금액을 정함"),
    "annex_over_cap": ("an annex table of the ordinance has a fine amount above the ceiling",
                       "조례 별표의 과태료 금액이 상한을 넘음"),
    "annex_text_over_cap": ("a paragraph of an annex (no table) names a fine amount above the ceiling",
                            "별표 문단(표 아님)의 과태료 금액이 상한을 넘음"),
}
AFTER = re.compile(r"^\s*(?:이하|이내|미만|초과|이상|까지)?[\s의]*(?:범위\s*(?:안|내)에서\s*)?(?:과태료|과징금)")
BEFORE = re.compile(r"과태료(?:는|를|의\s*금액은|의\s*금액|가|를\s*부과하는\s*경우)?[^.;。]{0,25}$")
SAMPLE_PER_CLASS = sanction_check.SAMPLE_PER_CLASS
ORDINANCE_KINDS = ("조례",)


FUNDS = re.compile(r"기금|재원|수입|세입|적립|예산|운용|귀속")           # a sentence about where fine money goes, not about a fine
STATUTE = re.compile(r"「[^」]+」|(?<![가-힣])(?:법|영|령)\s*제\s*\d+\s*조|법률|특별법|시행령")


def clause_amounts(text: str, unit_text: str = "") -> list[dict]:
    """Amounts of won tied to a fine in `text`: followed by "이하의 과태료" or preceded by "과태료 ... "."""
    if FUNDS.search(text):
        return []
    out = []
    for m in amounts.parse_won(text):
        after = AFTER.match(text[m.end:m.end + 40])
        before = BEFORE.search(text[max(0, m.start - 60):m.start])
        if before and not after and (FUNDS.search(unit_text) or ":" in text[max(0, m.start - 8):m.start]):
            continue            # "과태료 : 3억원" in a fund article lists income, it does not set a fine
        if after or before:
            out.append({"won": m.won, "surface": m.surface, "numerals": m.numerals, "bound": m.bound,
                        "tie": "after" if after else "before"})
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.다])\s+(?=[가-힣(])", text) if s.strip()]


def read_docs(path: Path) -> dict[str, dict]:
    out = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            out[d["uid"]] = d
    return out


def ordinance_fines(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    docs_path, units_path = Path(a.units) / "docs_ordinance.jsonl", Path(a.units) / "units_ordinance.jsonl"
    for p in (docs_path, units_path):
        if not p.is_file():
            raise MissingData(f"no {p.name} (stage 01b ordinance) at {a.units}")
    cap = a.cap
    board.step("docs_ordinance")
    docs = read_docs(docs_path)
    kinds = Counter(d.get("kind") or "(none)" for d in docs.values())
    ords = {u: d for u, d in docs.items() if d.get("kind") in ORDINANCE_KINDS}
    stats, rows = Counter(), []
    stats["ordinances.pinned"], stats["ordinances.조례"] = len(docs), len(ords)
    with_fines: set[str] = set()
    amount_kinds: Counter = Counter()
    board.step("units_ordinance")
    with units_path.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh):
            if n % 100000 == 0:
                board.tick(n)
            if "과태료" not in line:
                continue
            u = json.loads(line)
            uid = str(u.get("uid", ""))
            law = uid.split(".")[0]
            text = u.get("text") or ""
            if u.get("deleted") or law not in ords or "과태료" not in text:
                continue
            d = ords[law]
            if not scope.has(law, d.get("title"), d.get("issuer")):
                continue
            with_fines.add(law)
            stats["clauses.with_fine_word"] += 1
            for s in sentences(text):
                for x in clause_amounts(s, text):
                    stats["clauses.with_amount"] += 1
                    amount_kinds[x["numerals"]] += 1
                    if x["won"] > cap:
                        rows.append({"class": "text_over_cap", "ordinance": law, "title": d.get("title"), "issuer": d.get("issuer"),
                                     "region": d.get("region"), "unit": uid, "won": x["won"], "surface": x["surface"],
                                     "numerals": x["numerals"], "bound": x["bound"], "tie": x["tie"], "text": s[:400],
                                     "statute_cited": bool(STATUTE.search(s)),
                                     "source": "text", "over_by": x["won"] - cap})
    stats["ordinances.with_fine_clause"] = len(with_fines)
    stats["ordinances.with_over_cap_text"] = len({r["ordinance"] for r in rows})
    for k, v in amount_kinds.items():
        stats[f"amounts.{k}"] = v
    # annexes
    board.step("ordinbyl")
    root = Path(a.files) if a.files else cache.root / "files"
    key = {(str(d.get("issuer") or ""), d.get("title")): u for u, d in ords.items()}
    listed = []
    try:
        listed = sanction_check.annex_rows(cache, board, "ordinance")
    except MissingData:
        stats["annexes.list_missing"] = 1
    newest: dict[tuple, int] = {}
    for d in listed:
        k = (str(d.get("지자체기관명") or ""), d.get("관련자치법규명"))
        newest[k] = max(newest.get(k, 0), int(digits(d.get("자치법규시행일자")) or 0))
    todo = [d for d in listed if (k := (str(d.get("지자체기관명") or ""), d.get("관련자치법규명"))) in key
            and int(digits(d.get("자치법규시행일자")) or 0) == newest[k]
            and (key[k] in with_fines or "과태료" in str(d.get("별표명", "")))]
    stats["annexes.listed"], stats["annexes.of_fine_ordinances"] = len(listed), len(todo)
    formats: Counter = Counter()
    files = []
    board.step("annex files", len(todo))
    if root.is_dir():
        for i, d in enumerate(todo):
            path = store.locate(root, d.get("별표서식파일링크")) or store.locate(root, d.get("별표서식PDF파일링크"))
            if path is None:
                stats["files.missing"] += 1
                continue
            doc, rec = store.open_doc(path)
            k = (str(d.get("지자체기관명") or ""), d.get("관련자치법규명"))
            uid = key[k]
            title = f'{d.get("관련자치법규명")} {d.get("별표명", "")}'
            files.append({**rec, "ordinance": uid, "annex": d.get("별표명")})
            formats[(doc.format, doc.status)] += 1
            stats[f"files.{doc.format}.{doc.status}"] += 1
            if doc.status != "ok":
                continue
            fine_doc = "과태료" in " ".join(b["text"] if b["t"] == "p" else " ".join(b["rows"][0]) for b in doc.blocks[:6]) \
                or "과태료" in str(d.get("별표명", ""))
            got = sanction_tables.analyse(doc, str(d.get("별표명", "")))
            for r in got["records"]:
                for x in r["amounts"]:
                    stats["annex.amounts"] += 1
                    if x["won"] > cap and x["kind"] == "과태료":
                        rows.append({"class": "annex_over_cap", "ordinance": uid, "title": ords[uid].get("title"),
                                     "issuer": ords[uid].get("issuer"), "region": ords[uid].get("region"),
                                     "annex": d.get("별표명"), "file": rec["file"], "won": x["won"], "surface": x["surface"],
                                     "numerals": x["numerals"], "bound": x["bound"], "column": x["column"],
                                     "text": r["violation"][:300], "statute_cited": bool(STATUTE.search(r["violation"])), "source": "annex_table", "over_by": x["won"] - cap})
            if not got["records"] and fine_doc:
                for b in doc.blocks:
                    if b["t"] == "p" and "과태료" in b["text"]:
                        for x in clause_amounts(b["text"]):
                            stats["annex.text_amounts"] += 1
                            if x["won"] > cap:
                                rows.append({"class": "annex_text_over_cap", "ordinance": uid, "title": ords[uid].get("title"),
                                             "issuer": ords[uid].get("issuer"), "region": ords[uid].get("region"),
                                             "annex": d.get("별표명"), "file": rec["file"], "won": x["won"],
                                             "surface": x["surface"], "numerals": x["numerals"], "bound": x["bound"],
                                             "text": b["text"][:400], "statute_cited": bool(STATUTE.search(b["text"])), "source": "annex_text", "over_by": x["won"] - cap})
            board.tick(i + 1, len(todo))
            board.peek(rows, {"rows": len(rows)})
    else:
        stats["files.directory_missing"] = 1
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], -r["won"], r["ordinance"]))
    for r in rows:
        stats["rows.statute_cited"] += r["statute_cited"]
        stats[f"rows.{r['class']}"] += 1
        stats[f"rows.numerals.{r['numerals']}"] += 1
    by_issuer = Counter(r["issuer"] or "" for r in rows)
    res = Result("annex_ordinance_fines", "Ordinance fines above the 1,000만원 ceiling", "조례 과태료의 상한(1,000만원) 초과", CLASSES)
    res.step("ordinances", "Pinned ordinances of kind 조례 (docs_ordinance)", "고정된 조례", [{"kind": k, "docs": n} for k, n in kinds.most_common()],
             {"pinned": len(docs), "조례": len(ords)})
    res.step("text", "Fine clauses with an amount in won (Hangul numerals included)", "금액이 있는 과태료 조항", [],
             {"ordinances_with_fine_clause": len(with_fines), "amount_kinds": dict(amount_kinds)})
    res.step("annexes", "Annex files of those ordinances, read as tables and paragraphs", "해당 조례의 별표 파일", files,
             {"files": len(files), "selected": len(todo)})
    res.step("compare", f"Amounts above {cap:,} won", f"{cap:,}원 초과 금액", rows)
    fmt = [{"format": f, "status": s, "files": n} for (f, s), n in sorted(formats.items())]
    emit(res, argparse.Namespace(sample=0), dest, cache, rows,
         [C("title", "Ordinance", "text", "자치법규"), C("issuer", "Issuer", "text", "지자체"), C("class", "Class", "text", "분류"),
          C("won", "Amount (won)", "int", "금액(원)"), C("surface", "As written", "text", "표기"),
          C("numerals", "Numerals", "text", "숫자 표기"), C("text", "Text", "text", "내용")],
         dict(sorted(stats.items())),
         [f"Ceiling: {cap:,} won (지방자치법 제34조: 조례로 정하는 과태료). Only ordinances of kind 조례 are read (rules, 훈령, 고시 are not).",
          "Text: every sentence of a pinned 조례 article with 과태료 and an amount of won tied to it (\"N원 이하의 과태료\" or",
          "  \"과태료 ... N원\"). The amount reader takes Arabic digits, unit words (1천만원), and Hangul numerals (이천만원, 천만원).",
          "Annexes: ordinbyl rows of the newest version of each ordinance (matched by issuer and title) that has a fine clause or a",
          "  fine title; hwpx, HWP 5, text and html are read, PDF and HWP 3 are not. Fine columns of tables, and paragraphs of",
          "  documents without a table, are read for amounts over the ceiling.",
          "Sentences about fund sources (기금, 재원, 수입 ...) are skipped. `statute_cited` marks rows whose text names a statute (the amount",
          "  may be the statute's own, quoted in the ordinance). A statute may authorise a higher fine for a named matter, and the",
          "  annex may belong to another version than the pin; so every row is a review candidate.",
          f"Seeded sample: up to {a.sample} rows per class in sample.jsonl."],
         {"cap_won": cap, "sample_per_class": a.sample}, extra={"formats": fmt, "sample": sanction_check.sample_per_class(rows, a.sample)},
         chart={"title": "Rows per issuer", "title_ko": "지자체별 행 수", "points": [[k, n] for k, n in by_issuer.most_common(20)]},
         scope=scope)
