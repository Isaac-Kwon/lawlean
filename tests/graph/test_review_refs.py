# SPDX-License-Identifier: Apache-2.0
"""Reference extraction, citation spans, overrides and skeleton equality (code review findings)."""
import csv
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lawlean.corpus.ids import normalize_title  # noqa: E402
from lawlean.export import textref  # noqa: E402
from lawlean.graph.refs import Ctx, iter_refs  # noqa: E402
from lawlean.lean import propfm  # noqa: E402

NAMES = {"갑법": "A", "갑법시행령": "AD", "갑법시행규칙": "AR", "을규정": "B", "형법": "C"}


def refs(text, ctx=None):
    ctx = ctx or Ctx("SELF", "PARENT", "ROOT", (10, 0), 2)
    return [(r.law_id, r.parts) for r in iter_refs(text, ctx, lambda n: NAMES.get(normalize_title(n)))
            if r.kind == "ref"]


def A(n):
    return ("article", n, 0)


def test_same_decree_after_external_citation():
    assert refs("「갑법 시행령」 제3조 및 같은 영 제5조") == [("AD", [A(3)]), ("AD", [A(5)])]
    assert refs("「을 규정」 제3조 및 「형법」 제1조와 같은 영 제5조")[-1] == ("B", [A(5)])
    assert refs("「갑법 시행규칙」 제3조 및 같은 규칙 제5조")[-1] == ("AR", [A(5)])


def test_same_decree_follows_the_parent_word_in_a_rule():
    ctx = Ctx("SELF", "DECREE", "ACT", (10, 0), 2, is_rule=True)
    assert refs("영 제3조 및 같은 영 제5조", ctx) == [("DECREE", [A(3)]), ("DECREE", [A(5)])]


def test_same_decree_without_antecedent_is_unresolved():
    assert refs("같은 영 제5조") == [(None, [A(5)])]


def test_dong_beop():
    assert refs("「형법」 제3조 및 동법 제5조")[-1] == ("C", [A(5)])
    assert refs("「갑법 시행령」 제3조 및 동령 제5조")[-1] == ("AD", [A(5)])
    assert refs("공동법 제5조")[-1] != ("C", [A(5)])


def test_beomnyul_wording():
    assert refs("이 법률 제5조 및 제7조") == [("SELF", [A(5)]), ("SELF", [A(7)])]
    assert refs("「형법」 제3조 및 같은 법률 제5조")[-1] == ("C", [A(5)])
    assert refs("법률 제20427호") == []
    assert refs("이 법률 제20427호") == []


def test_span_of_surface_inside_an_earlier_one():
    text = "제3조제1항에 따른 신고와 제1항에 따른"
    edges = [{"kind": "ref", "surface": "제3조제1항"}, {"kind": "ref", "surface": "제1항"}]
    second = text.rindex("제1항")
    assert textref.spans(text, edges) == [[0, 6], [second, second + 3]]


def test_span_uses_the_recorded_start():
    text = "별지 제1호서식과 제1호"
    second = text.rindex("제1호")
    assert textref.spans(text, [{"kind": "ref", "surface": "제1호", "start": second}]) == [[second, second + 3]]


def test_name_skeletons_keep_equality_and_inequality_apart():
    a = propfm.Atoms()
    eq, ne = (propfm.skel(propfm.parse(s), a, names=True) for s in ("x = y", "x ≠ y"))
    assert eq != ne and not propfm.sat(("and", eq, ne))
    q, nq = (propfm.skel(propfm.parse(s), a, names=True) for s in ("∀ x. x = y", "∀ x. x ≠ y"))
    assert q != nq


def test_explicit_override_is_read_from_unit_text(tmp_path):
    spec = importlib.util.spec_from_file_location("conflicts06", ROOT / "scripts" / "06_conflicts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def jsonl(name, rows):
        (tmp_path / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    laws = [{"uid": u, "title": u, "kind": "법률", "promulgated": "2020-01-01"} for u in ("L1", "L2")]
    jsonl("laws.jsonl", laws)
    jsonl("units.jsonl", [
        {"uid": "L1.A1", "text": "제2조 및 「을법」 제3조에도 불구하고 신고한다."},
        {"uid": "L1.A2", "text": "신고한다."},
        {"uid": "L1.A4", "text": "제5조에 따른 사람은 그 사정에도 불구하고 신고한다."},
    ])
    jsonl("edges.jsonl", [
        {"src": "L1.A1", "kind": "ref", "surface": "제2조", "dst": "L1.A2"},
        {"src": "L1.A1", "kind": "ref", "surface": "「을법」 제3조", "dst": "L2.A3"},
        {"src": "L1.A4", "kind": "ref", "surface": "제5조", "dst": "L2.A5"},
    ])
    (tmp_path / "legal").mkdir()
    with (tmp_path / "legal" / "term_scope_conflicts.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["a", "b", "term", "relation", "a_def", "b_def"])
        for a, b in (("L1.A1", "L2.A3"), ("L1.A1", "L1.A2"), ("L1.A4", "L2.A5")):
            w.writerow([a, b, "t", "cites", "x", "y"])
    mod.collect(SimpleNamespace(out=tmp_path))
    rows = [json.loads(l) for l in (tmp_path / "conflicts" / "candidates.jsonl").open(encoding="utf-8")]
    got = {(r["a"], r["b"]): (r["rule_resolution"], r["rule_winner"]) for r in rows}
    assert got[("L1.A1", "L2.A3")] == ("explicit", "L1.A1")
    assert got[("L1.A1", "L1.A2")] == ("explicit", "L1.A1")
    assert got[("L1.A4", "L2.A5")][0] != "explicit"
