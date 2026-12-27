# SPDX-License-Identifier: Apache-2.0
"""The annex_calc stage: the typed annex tables as lookups, and a file of queries answered from them.

With `--queries` every query gets a value, a range, one answer per outcome of its open conditions, or a
refusal with its reason (calc_answers.jsonl). Without, the
stage reports for every annex how many of its typed cells the converter can state."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, MissingData, Result
from lawlean.platform import atomicio

from . import calc, calc_forms, calc_passage, calc_rules, calc_valid
from .calc import Refuse
from .build import TABLES_FILE, TEXT_FILE, locate_input, read_records, unused
from .ceilings_run import CEILINGS_FILE
from .rules_run import RULES_FILE

ANSWERS_FILE = "calc_answers.jsonl"
CLASSES = {"value": ("answered with one value", "값 하나로 답함"), "range": ("answered with a range", "범위로 답함"),
           "conditional": ("answered for each outcome of an open condition", "열린 조건의 경우별로 답함"),
           "passage": ("answered with the words of the annex, nothing read from them", "별표의 글을 그대로 답함(값으로 읽지 않음)"),
           "refused": ("refused, with the reason", "거절(이유 기록)"),
           "all_cells": ("every typed cell can be stated", "타입 붙은 칸을 모두 진술 가능"),
           "some_cells": ("some typed cells can be stated", "일부 칸만 진술 가능"),
           "no_cells": ("no typed cell can be stated", "진술할 수 있는 칸 없음")}


def read_queries(path: Path) -> list[dict]:
    """A JSON array, or one JSON object per line."""
    if not Path(path).is_file():
        raise MissingData(f"no queries file at {path}")
    text = Path(path).read_text(encoding="utf-8").strip()
    try:
        got = json.loads(text) if text.startswith("[") else [json.loads(x) for x in text.splitlines() if x.strip()]
    except ValueError as e:
        raise MissingData(f"{path} is not JSON: {e}") from None
    if any(not isinstance(q, dict) or "annex" not in q for q in got):
        raise MissingData(f"{path}: every query is an object with an \"annex\"")
    return got


def records_of(path: Path, wanted: set) -> dict:
    """{annex id: record} of a jsonl file, only the wanted ids."""
    return {r["id"]: r for r in read_records(path) if r["id"] in wanted}


def ceiling_rows(path: Path, wanted: set) -> dict:
    """{annex id: {(ref, kind): row}} of an annex_ceilings.jsonl, only the wanted annexes."""
    out: dict = {}
    for r in read_records(path):
        if r["annex"] in wanted:
            out.setdefault(r["annex"], {})[(r["ref"], r["kind"])] = r
    return out


MOST_PARTS = 8


def safe_answer(query: dict, record: dict | None, rule_record: dict | None, rules_given: bool,
                ceilings: dict | None = None, text: dict | None = None) -> dict:
    """`calc_rules.answer`; a query or a record of an unexpected shape refuses that query and not the run.

    `also`: further results asked over the same annex and facts, each a query of its own (lookup, unit, compute, and
    `facts` where they differ) answered or refused on its own, listed under `also` of the answer."""
    if "also" in query:
        parts = query["also"]
        first = {k: v for k, v in query.items() if k != "also"}
        got = safe_answer(first, record, rule_record, rules_given, ceilings, text)
        shared = {k: first[k] for k in ("annex", "facts", "as_of") if k in first}
        if not isinstance(parts, list) or not parts or len(parts) > MOST_PARTS \
                or not all(isinstance(p, dict) and not {"id", "annex", "also"} & set(p) for p in parts):
            parts = [None]
        got["also"] = [safe_answer({**shared, "id": f"{query.get('id')}#{n}", **p}, record, rule_record, rules_given,
                                   ceilings, text) if p is not None else
                       _refused({"id": f"{query.get('id')}#{n}", "annex": query.get("annex")},
                                f"\"also\" is a list of 1 to {MOST_PARTS} queries without id, annex or also of their own")
                       for n, p in enumerate(parts, 2)]
        _not_added(got, [first, *(p or {} for p in parts)], record, rule_record)
        return got
    def run(q: dict) -> dict:
        return calc_rules.answer(q, record, rule_record, rules_given, ceilings, text)

    try:
        for form in (calc_forms.by_ground, calc_forms.application_order):
            try:
                got = form(query, rule_record, run)
            except Refuse as e:
                return _refused(query, str(e))
            if got is not None:
                return got
        got = calc_passage.apply(run(query), query, record)
        # a passage is made of a refusal, which was not held against `as_of` or the periods
        return calc_valid.apply(query, record, got) if got["status"] == "passage" else got
    except Exception as e:      # noqa: BLE001
        return _refused(query, f"converter error {type(e).__name__}: {e}"[:200])


def _not_added(got: dict, queries: list, record: dict | None, rule_record: dict | None) -> None:
    """Fines of different rows asked side by side: nothing is added, and whether they are due together is said."""
    if "과태료" not in str((record or {}).get("title")):
        return
    fines = [(a, q) for a, q in zip([got, *got["also"]], queries)
             if a["status"] in ("value", "range", "conditional") and q.get("unit", queries[0].get("unit")) == "원"
             and "compute" not in q]
    if len({str(q.get("row", queries[0].get("row"))) for _, q in fines}) < 2:
        return
    sentences = [r.get("source", "") for r in (rule_record or {}).get("rules", [])
                 if r["kind"] in ("sum_of_several", "heaviest")
                 and not r.get("scope", "").startswith("one violation")]
    said = (f"the annex says of several violations: \"{sentences[0][:200]}\"" if sentences else
            "the annex does not say whether they are added: the general Act (질서위반행위규제법 제13조) decides")
    note = f"the amounts of the rows are each given and no sum is made; {said}"
    for a, _ in fines:
        a["doubts"] = list(dict.fromkeys([*a["doubts"], note]))
        a["review_candidate"] = True


def _refused(query: dict, reason: str) -> dict:
    return {"id": query.get("id"), "annex": query.get("annex"), "status": "refused", "value": None, "unit": None,
            "review_candidate": False, "reason": reason, "applied": [], "open_caps": [], "unread_rules": 0,
            "doubts": [], "cases": [], "not_material": [], "needs_ceiling": None, "ruled_out": [], "disposition": None,
            "ceilings": [], "checked_ceilings": [], "otherwise": None, "unadjusted": [], "open_above": False,
            "constants": [], "sources": [], "formula_from_text": False, "open_grounds": [], "unread": [],
            "established": None}


ESTABLISHED = {"looked_up": "looked up in a cell", "computed": "computed by the query's expression",
               "query_text": "a text the query wrote, chosen by it"}
PARTS = {"one of": "one of these; which is not said", "all": "all of these apply",
         "not stated": "whether all apply is not stated", "span": "a span of grades; which is not said"}


def _said(got: dict) -> str | None:
    """A value with what goes with it: the other side of a power, or that nothing was adjusted."""
    value = got["value"]
    if got.get("not_settled"):
        return "not settled by the annex"
    if got.get("not_read"):
        return "not read (the query does not state the case)"
    if parts := got.get("parts"):
        value = f"{value} ({PARTS[parts['relation']]})"
    if got.get("at_most"):
        value = f"at most {value}"
    if got.get("otherwise"):
        value = f"may be reduced to {got.get('disposition') or ''} {value}; otherwise {got['otherwise']}"
    return value


def _grounds(got: dict) -> str:
    """The sentences left open, quoted."""
    return "".join(f" (open, {g['why']}: \"{g['source']}\")" for g in got.get("open_grounds") or [])


def _maximum(got: dict) -> str | None:
    """The ceilings of an answer and the maxima of the Act it was checked against; None: nothing to say."""
    said = {"act": "cut to the Act's maximum", "looked_up": "ceiling read", "facts": "ceiling given"}
    out = [(said[c["source"]], c) for c in got.get("ceilings") or []]
    out += [("within the Act's maximum", c) for c in got.get("checked_ceilings") or []]
    return "; ".join(f"{words} {c['value']}{c['unit']} ({c['ref']})"
                     + (f" from {c['cut_from']}{c['unit']} of the annex" if c.get("cut_from") else "")
                     + (f": \"{c['sentence']}\"" if c.get("sentence") else "") for words, c in out) or None


def _unread(got: dict) -> str | None:
    """The sentences not read in full that can bear on the answer; None: none."""
    return "; ".join(f"{u['topic']}: \"{u['text']}\"" for u in got.get("unread") or []) or None


def _shown(got: dict) -> str | None:
    """The answer in one cell of the table: a conditional one lists its outcomes."""
    if got["status"] == "passage":
        return " / ".join(_quoted(p) for p in got["passages"])
    if got["status"] != "conditional":
        value = f"{_said(got)} (formula taken from the text)" if got.get("formula_from_text") else _said(got)
        value = f"{value} (unadjusted standard)" if got.get("unadjusted") else value
        return None if value is None else value + _grounds(got)
    return " | ".join(" or ".join(", ".join(f"{a['id']}={'yes' if a['holds'] else 'no'}" for a in path)
                                  for path in (c["assume"], *c.get("or_assume", [])))
                      + f": {_said(c)} {c['unit'] or ''}" for c in got["cases"]) + _grounds(got)


def _quoted(p: dict) -> str:
    """A passage with its place, its items and the notes that name it."""
    place = p["place"]
    where = " > ".join([*place.get("item", []), *place.get("row", []), *place.get("column", [])])
    out = (f"[{where}] " if where else "") + f"\"{p['text']}\""
    out += "".join(f" + \"{x}\"" for x in p["items"])
    if p["items_below"] > len(p["items"]):
        out += f" ({p['items_below']} items below)"
    return out + "".join(f" (note: \"{x}\")" for x in p["notes"])


def _taken(got: dict) -> str | None:
    """Where the numbers of a computed answer, and of its further results, were taken from."""
    said = []
    for a in (got, *(got.get("also") or [])):
        for s in a.get("sources") or []:
            where = " > ".join(x[:60] for x in s.get("row") or [])
            where += " / " + " / ".join(s.get("column") or []) if s.get("column") else ""
            said.append(f"{s['name']}: \"{s['text'][:200]}\"" + (f" ({where})" if where else ""))
    return "; ".join(dict.fromkeys(said)) or None


def coverage(record: dict) -> Counter:
    """Typed value cells of an annex and how many the converter can state (positions of merged cells counted once)."""
    n: Counter = Counter()
    for tb in record.get("tables", []):
        for c in tb.get("cells", []):
            v = c.get("value")
            if c.get("role") != "value" or not v:
                continue
            t = v["type"]
            if t == "suspension":
                ok = calc.span(v.get("period"), "개월") is not None
            elif t in calc.WORDS or t in calc.COMPUTED:
                ok = True
            else:
                ok = t in calc.PLAIN and calc.cell_value(v, v.get("unit") or "num") is not None
            n["cells"] += 1
            n["stated"] += ok
            n[f"refused.{t}"] += not ok
    return n


def in_force(tables: dict, units) -> None:
    """Puts on every annex record the 시행일자 of its instrument, as `laws.jsonl` of the enumerate run states it (from
    the front matter of the pinned file), where the record and the law are of one version (MST)."""
    laws = Path(units or "") / "laws.jsonl"
    if not units or not laws.is_file():
        return
    wanted = {r["law_uid"] for r in tables.values()}
    for x in read_records(laws):
        if x["uid"] not in wanted or not x.get("effective"):
            continue
        for r in tables.values():
            if r["law_uid"] == x["uid"] and str(r.get("mst")) == str(x.get("mst")):
                r["in_force"] = {"date": x["effective"],
                                 "source": f"{laws.parent.name}/laws.jsonl effective (시행일자 of "
                                           f"{str(x.get('file', '')).replace(chr(92), '/')})"}


def annex_calc(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, ANSWERS_FILE)
    scope = Scope(a.laws)
    source = locate_input(a, TABLES_FILE, a.tables)
    a.extra_inputs = [Path(source).as_posix()]
    rule_path = None
    if a.rules:
        # a pipeline step names its own work directory; the optional input is then simply not in it
        optional = Path(a.rules) == Path(a.units) and not (Path(a.rules) / RULES_FILE).is_file()
        if not optional:
            rule_path = locate_input(a, RULES_FILE, a.rules)
            a.extra_inputs.append(Path(rule_path).as_posix())
    ceiling_path = None
    if a.ceilings:
        optional = Path(a.ceilings) == Path(a.units) and not (Path(a.ceilings) / CEILINGS_FILE).is_file()
        if not optional:
            ceiling_path = locate_input(a, CEILINGS_FILE, a.ceilings)
            a.extra_inputs.append(Path(ceiling_path).as_posix())
    text_path = None
    if a.text:
        optional = Path(a.text) == Path(a.units) and not (Path(a.text) / TEXT_FILE).is_file()
        if not optional:
            text_path = locate_input(a, TEXT_FILE, a.text)
            a.extra_inputs.append(Path(text_path).as_posix())
    queries = read_queries(a.queries) if a.queries else None
    if queries is not None:
        a.extra_inputs.append(Path(a.queries).as_posix())
    stats: Counter = Counter()
    rows: list[dict] = []
    answers: list[dict] = []
    if queries is None:
        board.step("annexes")
        for i, r in enumerate(read_records(source)):
            if not scope.has(r["law_uid"], r["law_uid"][1:], r["law"]):
                continue
            n = coverage(r)
            if not n["cells"]:
                continue
            cls = "all_cells" if n["stated"] == n["cells"] else "some_cells" if n["stated"] else "no_cells"
            rows.append({"class": cls, "id": r["id"], "law": r["law"], "title": r["title"], "cells": n["cells"],
                         "stated": n["stated"]})
            stats.update({k: v for k, v in n.items() if v})
            board.tick(i + 1)
    else:
        board.step("annexes")
        wanted = {q["annex"] for q in queries}
        tables = records_of(source, wanted)
        in_force(tables, a.units)
        given = rule_path is not None
        rule_records = records_of(rule_path, wanted) if given else {}
        looked = ceiling_rows(ceiling_path, wanted) if ceiling_path else None
        texts = records_of(text_path, wanted) if text_path else {}
        board.step("queries", len(queries))
        for i, q in enumerate(queries):
            r = tables.get(q["annex"])
            if r is not None and not scope.has(r["law_uid"], r["law_uid"][1:], r["law"]):
                continue
            got = safe_answer(q, r, rule_records.get(q["annex"]), given,
                              None if looked is None else looked.get(q["annex"], {}), texts.get(q["annex"]))
            got["law"], got["title"] = (r or {}).get("law"), (r or {}).get("title")
            answers.append(got)
            shown = _shown(got)
            for more in got.get("also") or []:
                shown = f"{shown or 'refused'}; also {(_shown(more) + ' ' + (more['unit'] or '')) if more['status'] != 'refused' else 'refused: ' + more['reason']}"
            rows.append({"class": got["status"], "id": got["id"], "annex": got["annex"], "law": got["law"],
                         "title": got["title"], "answer": shown, "unit": got["unit"], "reason": got["reason"],
                         "established": ESTABLISHED.get(got.get("established")),
                         "taken_from": _taken(got), "maximum": _maximum(got), "unread": _unread(got), "review_candidate": got["review_candidate"]})
            stats["queries"] += 1
            stats["queries.review_candidate"] += got["review_candidate"]
            stats["queries.checked_ceilings"] += bool(got.get("checked_ceilings"))
            board.tick(i + 1, len(queries))
    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / ANSWERS_FILE, answers)
    res = Result("annex_calc", "Annex table lookups and calculations", "별표 표의 조회와 계산", CLASSES, a, scope)
    res.step("convert", "Turn typed cells into lookups and answer the queries", "타입 붙은 칸을 조회표로 바꾸고 질의에 답함", [],
             dict(Counter(r["class"] for r in rows)))
    columns = ([C("id", "Query", "text", "질의"), C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"),
                C("class", "Status", "text", "상태"), C("answer", "Answer", "text", "답"), C("unit", "Unit", "text", "단위"),
                C("established", "What the calculator established", "text", "계산기가 확인한 것"),
                C("taken_from", "Numbers taken from", "text", "수를 가져온 곳"),
                C("maximum", "Maximum", "text", "상한"),
                C("unread", "Unread sentences that may bear", "text", "영향을 줄 수 있는 읽지 못한 문장"), C("reason", "Reason", "text", "이유")] if queries is not None else
               [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("class", "Class", "text", "분류"),
                C("cells", "Cells", "int", "칸"), C("stated", "Stated", "int", "진술 가능")])
    emit(res, a, dest, cache, rows, columns, {k: v for k, v in sorted(stats.items()) if v},
         ["A query is answered by the rows of the annex that its words and numbers fit; two values that fit refuse.",
          f"Maxima of the Act: {stats['queries.checked_ceilings']} answers lie within a maximum that was read "
          f"(`checked_ceilings`), {sum(any(c['source'] == 'act' for c in x.get('ceilings') or []) for x in answers)} "
          "were cut to one (`ceilings`). The column `Maximum` of the rows gives the provision and the sentence; an "
          "answer with nothing there was not checked against a maximum.",
          "An unknown value type or unit refuses. Nothing is estimated and no model is called.",
          "General rules are applied only as annex_rules records state them; one that is needed and not read, or only "
          "partly read, refuses the query and is named.",
          "An answer that involves discretion is marked review_candidate. Answers are review candidates, not decisions."],
         {"inputs": a.extra_inputs, "general_rules": "given" if rule_path else "not given",
          "ceilings": "given" if ceiling_path else "not given",
          "annex_text": "given" if text_path else "not given"}, scope=scope)
