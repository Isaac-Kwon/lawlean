# SPDX-License-Identifier: Apache-2.0
"""LG0 adoption of the survey stages: each family runs on the tiny pipeline-shaped input and writes a valid view.json
(steps, outputs, tables with Korean and English column labels) and a peek within the caps of the progress protocol."""
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.platform import progress, view
from lawlean.survey import common, viewspec

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("survey_cli", ROOT / "scripts" / "survey.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

FAMILIES = {            # subcommand -> stage id, extra arguments are made by `extra`
    "network": "survey_network", "complexity": "survey_complexity", "abbrev": "survey_abbrev", "style": "survey_style",
    "boilerplate": "survey_boilerplate", "bodies": "survey_bodies", "delegation-scope": "survey_delegation_scope",
    "procedure-periods": "survey_procedure_periods", "penalty": "survey_penalty"}


def _wr(path: Path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


@pytest.fixture(scope="module")
def inputs(tiny, tmp_path_factory):
    """The tiny graph run plus the rule records of the extract_rules run and the legal-checks run (made by the stage).
    The workspace is the tiny one (its data/legalize-kr holds the law files); the corpus pins are not checked."""
    from lawlean.quality import runio
    mp = pytest.MonkeyPatch()
    mp.setattr(runio, "workspace", lambda: tiny["ws"])
    mp.setattr(runio, "pins", lambda data, names=(), lock=None: {n: {"pin": "0" * 40, "head": "0" * 40, "head_matches_pin": True} for n in names})
    yield from _inputs(tiny, tmp_path_factory)
    mp.undo()


def _inputs(tiny, tmp_path_factory):
    A = tiny["A"]
    units = [json.loads(x) for x in (tiny["graph"] / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    laws = [json.loads(x) for x in (tiny["graph"] / "laws.jsonl").read_text(encoding="utf-8").splitlines()]
    for lw in laws:                                   # the article counts of a real laws.jsonl
        arts = [u for u in units if u["law_uid"] == lw["uid"] and u["kind"] == "article"]
        lw.update(n_articles=len(arts), n_deleted_articles=sum(bool(u["deleted"]) for u in arts), ministries=lw.get("ministries") or ["법무부"])
    _wr(tiny["graph"] / "laws.jsonl", laws)
    (tiny["graph"] / "law_edges.csv").write_text("source,target,type,weight\n" + f"{tiny['C']},{A},ref,1\n", encoding="utf-8")
    rules = tiny["extract"]
    _wr(rules / "delegations.jsonl", [
        {"type": "delegation", "law": A, "article": f"{A}.A3", "unit": f"{A}.A3.P1", "instrument": "대통령령", "what": "방법ㆍ절차 (대통령령으로 정하는 바)",
         "sentence": "갑은 대통령령으로 정하는 바에 따라 신고하여야 한다.", "status": "decided", "why": None},
        {"type": "delegation", "law": A, "article": f"{A}.A3", "unit": f"{A}.A3.P2", "instrument": "고시", "what": "사항",
         "sentence": "신고 방법은 고시로 정한다.", "status": "decided", "why": None}])
    _wr(rules / "sanctions.jsonl", [
        {"type": "sanction", "law": A, "article": f"{A}.A3", "unit": f"{A}.A3.P{i}", "head_sentence": "3년 이하의 징역 또는 3천만원 이하의 벌금에 처한다.",
         "category": "형벌", "amounts": [{"kind": "won", "won": 30000000}, {"kind": "term", "months": 36}], "condition": "제3조를 위반한 자",
         "breach": {"status": "decided", "refs": [{"uid": f"{A}.A3.P1"}]}, "status": "decided"} for i in (1, 2)])
    legal = tmp_path_factory.mktemp("legal") / "run"
    assert cli.main(["legal-checks", "--graph", str(tiny["graph"]), "--out", str(legal)]) == 0
    yield {"graph": tiny["graph"], "rules": rules, "legal": legal}


def args(cmd, inputs, out):
    a = [cmd, "--graph", str(inputs["graph"]), "--out", str(out)]
    if cmd in ("delegation-scope", "penalty"):
        a += ["--rules", str(inputs["rules"])]
    if cmd == "procedure-periods":
        a += ["--legal", str(inputs["legal"])]
    return a


@pytest.fixture
def peeks(tmp_path, monkeypatch):
    """Every progress call counts as ten seconds later; the peeks written are collected with the file they left."""
    clock = [1000.0]

    def now():
        clock[0] += progress.PEEK_EVERY + 1
        return clock[0]
    monkeypatch.setenv(progress.ENV, str(tmp_path / "channel"))
    monkeypatch.setattr(progress, "_now", now)
    monkeypatch.setattr(progress, "_peeked", 0.0)
    monkeypatch.setattr(common, "PROGRESS_EVERY", 1)
    seen = []
    real = progress.peek

    def spy(*a, **k):
        ok = real(*a, **k)
        if ok:
            seen.append((tmp_path / "channel" / progress.PEEK).read_bytes())
        return ok
    monkeypatch.setattr(progress, "peek", spy)
    return seen


@pytest.mark.parametrize("cmd", sorted(FAMILIES))
def test_family_writes_a_valid_view_and_a_capped_peek(cmd, inputs, tmp_path, peeks):
    out = tmp_path / "out"
    assert cli.main(args(cmd, inputs, out)) == 0
    doc = view.load(out)
    assert doc is not None and view.validate(doc) == [] and doc["stage"] == FAMILIES[cmd]
    assert doc["title_ko"] and {lab["id"] for lab in doc["labels"]} >= {"review_candidates", "rule_based"}
    ids = [s["id"] for s in doc["steps"]]
    assert ids[-1] == "write" and len(ids) >= 2                                  # the phases that ran, then the write step
    assert all(s["status"] == "done" for s in doc["steps"]) and all(s["title_ko"] for s in doc["steps"])
    by = {o["id"]: o for o in doc["outputs"]}
    assert all(o["step"] in ids for o in doc["outputs"]) and any(o.get("intermediate") for o in doc["outputs"])
    tables = [v for v in doc["views"] if v["kind"] == "table"]
    assert tables and any(v["kind"] == "counts" for v in doc["views"])
    for t in tables:                                                              # every column has both labels
        assert by[t["source"]]["path"].endswith(".tsv")
        for c in t["columns"]:
            assert c["title"] and c.get("title_ko"), (t["id"], c["key"])
        assert t["title_ko"]
    for v in doc["views"]:
        assert "error" not in json.dumps(v.get("labels", [])) and "error" not in v["title"].lower().replace("errors", "")
    assert any("not errors" in lab["text"] for lab in doc["labels"] if lab["id"] == "review_candidates")
    # the peek: rows of recent items, within every cap of the protocol
    assert peeks, "the stage sent no peek"
    for raw in peeks:
        p = json.loads(raw)
        assert len(raw) <= progress.PEEK_BYTES and len(p["rows"]) <= progress.PEEK_ROWS and len(p["columns"]) <= progress.PEEK_COLS
        assert p["columns"] == ["#", "item"] and p["counts"].get("done", 0) >= 0
        assert all(len(r[1]) <= progress.PEEK_CELL for r in p["rows"])


def test_peek_stays_capped_with_long_items_and_many_rows(tmp_path, peeks):
    ctx = common.Ctx(tmp_path, None, None, 1, None)
    for n in range(1, 200):
        ctx.progress("units", n, 1000, item="L000001.A1" + "가" * 400, counts={f"c{i}": i for i in range(40)})
    p = json.loads(peeks[-1])
    assert len(peeks[-1]) <= progress.PEEK_BYTES and len(p["rows"]) <= progress.PEEK_ROWS and len(p["counts"]) <= progress.PEEK_COLS
    assert ctx.phases["units"]["done"] == 199


def test_penalty_marks_the_ratio_derived_outputs_as_held(inputs, tmp_path):
    out = tmp_path / "out"
    assert cli.main(args("penalty", inputs, out)) == 0
    doc = view.load(out)
    labels = {lab["id"]: lab for lab in doc["labels"]}
    assert labels["held"]["text"] == "held, waits on review" and labels["held"]["kind"] == "provisional" and labels["held"]["text_ko"]
    held_files = {o["id"] for o in doc["outputs"] if ".provisional." in o["path"]}
    assert held_files
    for v in doc["views"]:
        if v["kind"] == "table" and v["source"] in held_files:
            assert "held" in v["labels"] and v["title"].startswith("[held]") and "rows" not in v     # no preview of held data
        elif v["kind"] == "table":
            assert "held" not in v.get("labels", [])
    assert "held" in next(v for v in doc["views"] if v["id"] == "counts_held")["labels"]
    held_keys = {i["key"] for i in next(v for v in doc["views"] if v["id"] == "counts_held")["items"]}
    assert held_keys == set(viewspec.SPECS["survey_penalty"].held_counts)
    assert not held_keys & {i["key"] for i in next(v for v in doc["views"] if v["id"] == "counts")["items"]}
    assert "held" in next(v for v in doc["views"] if v["kind"] == "text")["labels"]
    # the view only describes: the files and their names are what the run wrote
    assert all((out / o["path"]).is_file() for o in doc["outputs"])


def test_unknown_stage_keeps_the_generic_view(tmp_path):
    (tmp_path / "x.tsv").write_text("a\tb\n1\t2\n", encoding="utf-8")
    viewspec.build(tmp_path, "survey_unknown", "Unknown", {"n": 1}, {}, None, {})
    assert view.validate(view.load(tmp_path)) == []


def test_id_columns_follow_the_values_and_unknown_keys_still_get_a_label():
    assert viewspec.column("uid", values=["L000001.A1", "L000001.A2.P1"])["type"] == "unit_id"
    assert viewspec.column("uid", values=["L000001", "L000002"])["type"] == "law_id"
    assert viewspec.column("law", values=["갑법"])["type"] == "text"
    assert viewspec.column("law_uid")["type"] == "law_id" and viewspec.column("article")["type"] == "unit_id"
    c = viewspec.column("n_S03")
    assert c["title_ko"] == "규칙 S03 적중" and c["type"] == "int"
    assert viewspec.column("year", {"year": ("Year", "연도", "text")})["title_ko"] == "연도"
