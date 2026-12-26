# SPDX-License-Identifier: Apache-2.0
"""The annex_ceilings stage: the statutory maximum behind every "…에 따른 과태료의 상한" of the annex general rules.

It reads an annex_rules run (which rules name an article), an annex_tables run (the legal basis column of the rows) and
stage 01 (laws and units of the pinned corpus). One row per annex, reference and kind of penalty, resolved or refused
with its reason (annex_ceilings.jsonl). No model is called."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, MissingData, Result
from lawlean.platform import atomicio

from . import ceilings
from .build import TABLES_FILE, locate_input, read_records, unused
from .rules_run import RULES_FILE

CEILINGS_FILE = "annex_ceilings.jsonl"
CLASSES = {"resolved": ("one amount or period, with its sentence", "금액·기간 하나와 근거 문장"),
           "formula": ("a maximum relative to another amount, kept as a formula", "다른 금액에 비례하는 상한(식)"),
           "per_provision": ("several maxima; the row's legal basis has to pick one", "상한이 여럿이라 행의 근거 조문으로 정함"),
           "refused": ("not resolved, with the reason", "확정하지 않음(이유 기록)")}


def ceiling_refs(path: Path):
    """(annex_rules record, rule, reference) of every rule with a ceiling named by article."""
    for r in read_records(path):
        for rule in r.get("rules", []):
            limit, params = rule.get("limit"), rule.get("params", {})
            if limit and limit.get("kind") == "statutory_maximum":
                yield r, rule, limit["ref"]
            elif not limit and rule.get("kind") in ("cap", "aggravation") and params.get("ref"):
                yield r, rule, params["ref"]


def build_rows(st: ceilings.Statutes, found: list[tuple], tables: dict) -> list[dict]:
    """One row per (annex, reference, kind). `tables`: {annex id: annex_tables record}."""
    rows: dict = {}
    for r, rule, ref in found:
        base = {"annex": r["id"], "law_uid": r["law_uid"], "law": r.get("law"), "title": r.get("title")}
        try:
            kinds = ceilings.kinds_of(rule.get("params", {}).get("object"), rule.get("source", ""),
                                      r.get("title_class", ""))
        except ceilings.Unresolved as e:
            rows.setdefault((r["id"], ref, ""), {
                **base, "ref": ref, "kind": "", "status": "refused", "reason": str(e), "reason_code": e.code,
                "value": None, "unit": None, "formula": None, "uid": [], "sentence": None, "candidates": [],
                "act": [], "doubts": [], "basis": {}, "source": rule.get("source", ""), "rules": 1})
            continue
        for kind in kinds:
            row = rows.get((r["id"], ref, kind))
            if row is None:
                got = ceilings.look_up(st, r["law_uid"], ref, kind)
                if ceilings.split_between_cases(rule.get("source", ""), ref):
                    got.update(status="refused", reason=ceilings.REASONS["split_ceiling"], reason_code="split_ceiling",
                               value=None, unit=None, formula=None, sentence=None)
                basis = {}
                if got["status"] == "per_provision":
                    for tb in tables.get(r["id"], {}).get("tables", []):
                        for cell in ceilings.basis_cells(tb):
                            uids = ceilings.basis_uids(st, r["law_uid"], cell["literal"])
                            if uids:
                                basis[ceilings.text_key(cell["literal"])] = uids
                rows[(r["id"], ref, kind)] = {**base, **got, "basis": basis, "source": rule.get("source", ""),
                                              "rules": 1}
            else:
                row["rules"] += 1
    return list(rows.values())


def load_statutes(units_dir: Path, found: list[tuple], board: Board | None = None) -> ceilings.Statutes:
    """The laws of stage 01, with the units of the annex laws, the laws filed beside them and the laws they name."""
    laws_path, units_path = Path(units_dir) / "laws.jsonl", Path(units_dir) / "units.jsonl"
    if not laws_path.is_file() or not units_path.is_file():
        raise MissingData(f"no laws.jsonl and units.jsonl in {units_dir}")
    st = ceilings.Statutes({r["uid"]: r for r in read_records(laws_path)})
    own = {r["law_uid"] for r, _, _ in found}
    wanted = set(own)
    for uid in own:
        law = st.laws.get(uid, {})
        wanted |= set(st.by_dir.get(law.get("dir") or uid, []))
        wanted |= {law.get("parent_uid"), law.get("law_uid_root")}
    for _, _, ref in found:
        for name in ceilings.quoted_names(ref):
            wanted |= set(st.by_title.get(name, []))
    st.load_units(units_path, wanted - {None})
    named = {x for uid in own for word in ("법", "영") for name in st.declared(uid, word)
             for x in st.by_title.get(name, [])}
    st.load_units(units_path, named)
    return st


def annex_ceilings(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, CEILINGS_FILE)
    scope = Scope(a.laws)
    rule_path = locate_input(a, RULES_FILE, a.rules)
    table_path = locate_input(a, TABLES_FILE, a.tables)
    a.extra_inputs = [Path(rule_path).as_posix(), Path(table_path).as_posix(),
                      (Path(a.units) / "units.jsonl").as_posix()]
    board.step("references")
    found = [x for x in ceiling_refs(rule_path) if scope.has(x[0]["law_uid"], x[0]["law_uid"][1:], x[0].get("law"))]
    board.step("statutes")
    st = load_statutes(a.units, found, board)
    wanted = {r["id"] for r, _, _ in found}
    tables = {r["id"]: r for r in read_records(table_path) if r["id"] in wanted}
    board.step("ceilings", len(found))
    out = build_rows(st, found, tables)
    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / CEILINGS_FILE, out)
    res = Result("annex_ceilings", "Statutory maxima named by the annexes", "별표가 조문으로만 가리키는 법정 상한", CLASSES,
                 a, scope)
    res.step("resolve", "Resolve each reference and read the maximum from the article", "인용을 해소하고 조문에서 상한을 읽음",
             [], dict(Counter(r["status"] for r in out)))
    rows = [{"class": r["status"], "annex": r["annex"], "law": r["law"], "title": r["title"], "ref": r["ref"],
             "kind": r["kind"], "value": r["value"] if r["value"] is not None else
             (f"{r['formula']['factor']} × {r['formula']['of'] or '?'}" if r["formula"] else None), "unit": r["unit"],
             "reason": r["reason"], "sentence": r["sentence"]} for r in out]
    stats = Counter(f"reason.{r['reason_code']}" for r in out if r["reason_code"])
    stats.update({"rows": len(out), "references": len(found), "annexes": len(wanted),
                  "rows.with_date_doubt": sum(bool(r["doubts"]) for r in out),
                  "rows.per_provision_with_basis": sum(bool(r["basis"]) for r in out)})
    columns = [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("ref", "Reference", "text", "인용"),
               C("kind", "Penalty", "text", "종류"), C("class", "Status", "text", "상태"), C("value", "Maximum", "text", "상한"),
               C("unit", "Unit", "text", "단위"), C("reason", "Reason", "text", "이유"),
               C("sentence", "Sentence", "text", "근거 문장")]
    emit(res, a, dest, cache, rows, columns, dict(sorted(stats.items())),
         ["법 is the Act filed with the decree or rule in the corpus, which has to agree with what the decree declares.",
          "A maximum is read only by fixed patterns from the named provisions; a sentence on the same penalty with a "
          "number that no pattern reads refuses the reference.",
          "Several maxima are listed and none is taken; annex_calc takes one only by the legal basis the annex row names.",
          "A maximum relative to turnover or another amount is kept as a formula. Versions of different dates are a doubt.",
          "Values are review candidates, to be checked against the quoted sentence."],
         {"inputs": a.extra_inputs}, scope=scope)
