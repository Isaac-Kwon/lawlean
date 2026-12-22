# SPDX-License-Identifier: Apache-2.0
import importlib.util
import json
from pathlib import Path

from lawlean.nh import notes_free, notes_schema as ns, review

ROOT = Path(__file__).resolve().parents[2]

LEAN = '''
namespace T
structure Polity where
  art12_1 : Prop
  art12_3 : Prop
def Art12_3Strict (P : Polity) : Prop := True
namespace Reading
def Art12_3Lax (P : Polity) : Prop := True
theorem art12_3_strict_implies_chosen (h : Art12_3Strict P) : P.art12_3 := sorry
end Reading
def helper : Nat := 1
end T
'''

GOOD = '''# NOTES

Status: free text before the first article.

## 제12조

### Reading
- ①: Arrest needs a statute. Lean: `Polity.art12_1`
- ③: Warrant on request. Lean: `Polity.art12_3`, `Art12_3Strict`

### Assumptions
- none

### Alternatives
- Strict reading of the warrant. Lean: `Reading.Art12_3Lax`. Theorem: `Reading.art12_3_strict_implies_chosen`.
- Reading without Lean. Theorem: none.

### Open questions
- Is the request compulsory?

### Precedent hooks
- 헌재 1992. 12. 24. 92헌가8 - unverified
- 2013헌다1 - source: read in the annotated edition

### Review candidates
- ③ and 16 differ in the proviso.

## 제16조

### Reading
- Dwelling warrant. Lean: `Art12_3Strict`
### Assumptions
- none
### Alternatives
- none
### Open questions
- none
### Precedent hooks
- none
### Review candidates
- none
'''

UNITS = [
    {"unit_id": "L1.A12", "kind": "article", "label": "제12조", "label_ko": "제12조", "text": "", "children": ["L1.A12.P1", "L1.A12.P3"]},
    {"unit_id": "L1.A12.P1", "kind": "paragraph", "label": "①", "label_ko": "제1항", "text": "누구든지 법률에 의하지 아니하고는 체포되지 아니한다.", "children": []},
    {"unit_id": "L1.A12.P3", "kind": "paragraph", "label": "③", "label_ko": "제3항", "text": "체포에는 영장을 제시하여야 한다.", "children": []},
    {"unit_id": "L1.A16", "kind": "article", "label": "제16조", "label_ko": "제16조", "text": "모든 국민은 주거의 자유를 침해받지 아니한다.", "children": []},
    {"unit_id": "L1.A17", "kind": "article", "label": "제17조", "label_ko": "제17조", "text": "모든 국민은 사생활의 비밀과 자유를 침해받지 아니한다.", "children": []},
]


def index():
    return ns.LeanIndex.from_texts({"T.lean": LEAN})


def codes(issues):
    return {i["code"] for i in issues}


def write_units(tmp_path):
    p = tmp_path / "units.jsonl"
    p.write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in UNITS), encoding="utf-8")
    return p


# ---------------------------------------------------------------- schema

def test_schema_valid_file_has_no_errors():
    doc = ns.parse(GOOD, "NOTES.md")
    assert [s.key for s in doc.sections] == ["A12", "A16"]
    assert ns.looks_like_schema(GOOD)
    issues = ns.validate(doc, index(), ["A12", "A16"])
    assert [i for i in issues if i["severity"] == "error"] == []
    sec = doc.sections[0]
    assert [s.canon for s in sec.subs] == list(ns.SUBSECTIONS)
    assert sec.sub("Reading").items[0].paras == [1]
    assert sec.sub("Assumptions").none and sec.sub("Assumptions").items == []
    alt = ns.alt_fields(sec.sub("Alternatives").items[0].text)
    assert alt["lean"] == ["Reading.Art12_3Lax"] and alt["theorems"] == ["Reading.art12_3_strict_implies_chosen"]
    assert ns.alt_fields(sec.sub("Alternatives").items[1].text)["theorem_none"]
    assert [ns.hook_fields(i.text)["status"] for i in sec.sub("Precedent hooks").items] == ["unverified", "sourced"]


def test_missing_article_is_reported():
    doc = ns.parse(GOOD, "NOTES.md")
    issues = ns.validate(doc, index(), ["A12", "A16", "A17"])
    miss = [i for i in issues if i["code"] == "missing_article"]
    assert [i["article"] for i in miss] == ["A17"]
    # a section in another file of the run counts
    assert not [i for i in ns.validate(doc, index(), ["A12", "A16", "A17"], {"A17"}) if i["code"] == "missing_article"]


def test_wrong_order_missing_and_empty_subsection():
    bad = GOOD.replace("### Assumptions\n- none\n\n### Alternatives", "### Alternatives").replace(
        "### Open questions\n- Is the request compulsory?\n", "### Open questions\n")
    doc = ns.parse(bad.replace("### Review candidates\n- ③ and 16 differ in the proviso.\n", ""), "NOTES.md")
    c = codes(ns.validate(doc, index()))
    assert {"missing_subsection", "empty_subsection"} <= c
    # Assumptions moved behind Alternatives
    swapped = GOOD.replace("### Assumptions\n- none\n\n", "", 1).replace("### Open questions", "### Assumptions\n- none\n\n### Open questions", 1)
    c2 = codes(ns.validate(ns.parse(swapped, "NOTES.md"), index()))
    assert "wrong_order" in c2


def test_unknown_and_duplicate_subsection():
    txt = GOOD.replace("### Assumptions", "### Notes", 1)
    c = codes(ns.validate(ns.parse(txt, "NOTES.md"), index()))
    assert {"unknown_subsection", "missing_subsection"} <= c


def test_dangling_lean_name_and_theorem():
    txt = GOOD.replace("`Polity.art12_3`", "`Polity.art99_9`").replace(
        "`Reading.art12_3_strict_implies_chosen`", "`Reading.no_such_theorem`")
    issues = ns.validate(ns.parse(txt, "NOTES.md"), index())
    dangling = [i for i in issues if i["code"] in ("dangling_name", "dangling_theorem")]
    assert {i["code"] for i in dangling} == {"dangling_name", "dangling_theorem"}
    assert all(i["line"] > 0 for i in dangling)
    # a name that exists but is not a theorem
    txt2 = GOOD.replace("`Reading.art12_3_strict_implies_chosen`", "`Reading.Art12_3Lax`")
    assert "not_a_theorem" in codes(ns.validate(ns.parse(txt2, "NOTES.md"), index()))


def test_name_matching_on_components():
    ix = index()
    assert ix.find("Reading.Art12_3Lax") and ix.find("T.Reading.Art12_3Lax") and ix.find("Polity.art12_1")
    assert not ix.find("ading.Art12_3Lax") and not ix.find("Art12_3")


def test_free_form_is_not_schema():
    assert not ns.looks_like_schema("# NOTES\n\n## 2. Readings chosen\n\n| Art. | R | A |\n")


# ---------------------------------------------------------------- best effort

FREE = '''# NOTES - free form

## Status
- Check passes. 12 fields for Arts. 1-39.

## 2. Readings chosen, article by article

| Art. | Reading chosen | Alternatives not chosen |
|---|---|---|
| 12① | Statute needed (`Polity.art12_1`). | none of note |
| 12③ 단서 | Warrant on request. | `Reading.Art12_3Lax` (implies the chosen field; 헌재 1992. 12. 24. 92헌가8 - unverified). |
| 16 | Dwelling warrant. | — |

## 4. Open questions

1. Does 12③ allow a later request?
2. Nothing here names an article at all.

## 5. Points worth a second look

- **16 / 12③.** The proviso differs between the two.
- A remark with no reference.

## 7. Case numbers

Every case number is cited from memory and unverified: 2013헌다1.
'''


def test_best_effort_maps_items_to_articles():
    known = {"A12", "A16", "A17"}
    items = notes_free.parse(FREE, "NOTES.md", index(), known)
    by_cat = {}
    for it in items:
        by_cat.setdefault(it.category, []).append(it)
    assert [x.keys for x in by_cat["reading"]] == [["A12"], ["A12"], ["A16"]]
    assert by_cat["reading"][0].paras["A12"] == [1]
    alt = [x for x in items if x.role == "alternative"]
    assert alt[1].keys == ["A12"] and alt[1].lean == ["Reading.Art12_3Lax"]
    oq = by_cat["open_questions"]
    assert oq[0].keys == ["A12"] and oq[0].paras["A12"] == [3] and oq[1].keys == []
    rc = by_cat["review_candidates"]
    assert set(rc[0].keys) == {"A16", "A12"}
    assert rc[1].keys == []
    assert by_cat["general"][0].heading == "Status"
    assert by_cat["precedent_hooks"][0].keys == []


def test_refs_forms():
    f = notes_free.refs
    assert f("제12조제3항") == {"A12": [3]}
    assert f("see 29①/②") == {"A29": [1, 2]}
    assert f("Art. 11(2)") == {"A11": [2]}
    assert f("105 / 106", bare=True) == {"A105": [], "A106": []}
    assert f("Arts. 1-39 are covered") == {}
    assert f("부칙 4① 단서") == {"B4": [1]}
    assert f("12 months", bare=False) == {}
    assert f("11① 2문", bare=True) == {"A11": [1]}


# ---------------------------------------------------------------- generator

RELS = [{"kind": "implies_chosen", "theorem": "T.Reading.art12_3_strict_implies_chosen", "from": "Art12_3Strict", "to": "art12_3 (chosen)",
         "file": "T.lean", "line": 11, "from_units": ["A12.P3"], "to_units": ["A12.P3"], "statement": "(h : ...) : ..."},
        {"kind": "equivalent", "theorem": "T.other", "from": "x", "to": "y", "file": "T.lean", "line": 20,
         "from_units": ["A16"], "to_units": ["A16"], "statement": ""}]


def rows(tmp_path):
    return review.load_rows(write_units(tmp_path))


def test_generator_joins_relations_and_provenance(tmp_path):
    r = rows(tmp_path)
    doc = ns.parse(GOOD, "NOTES.md")
    cov_rows = [{"unit_id": "L1.A12.P1", "status": "covered", "text_score": 1.0, "evidence": []},
                {"unit_id": "L1.A12.P3", "status": "missing", "text_score": 0.0, "evidence": []},
                {"unit_id": "L1.A16", "status": "covered", "text_score": 1.0, "evidence": []}]
    recs, stats = review.build(r, [doc], [], cov_rows, RELS)
    by = {x["key"]: x for x in recs}
    a12 = by["A12"]
    assert a12["provenance"] == "schema" and by["A17"]["provenance"] == "none"
    assert a12["coverage"]["status"] == "partial"
    alt = a12["alternatives"][0]
    assert [x["theorem"] for x in alt["relations"]] == ["T.Reading.art12_3_strict_implies_chosen"]
    assert [x["kind"] for x in a12["relations"]] == ["implies_chosen"]
    assert [h["status"] for h in a12["precedent_hooks"]] == ["unverified", "sourced"]
    assert a12["reading"][1]["paras"] == [3]
    assert [u["label"] for u in a12["units"]] == ["①", "③"]
    assert stats["articles_with_notes"] == 2 and stats["by_provenance"]["none"] == 1
    sheet = review.render_sheet(recs, stats)
    assert "> ① 누구든지 법률에 의하지 아니하고는 체포되지 아니한다." in sheet
    assert "relation: implies_chosen" in sheet and "## 제17조" in sheet


def test_generator_best_effort_records(tmp_path):
    r = rows(tmp_path)
    free = [("NOTES.md", notes_free.parse(FREE, "NOTES.md", index(), {"A12", "A16", "A17"}))]
    recs, stats = review.build(r, [], free, [], RELS)
    by = {x["key"]: x for x in recs}
    assert by["A12"]["provenance"] == "best_effort" and by["A17"]["provenance"] == "none"
    assert all(i["provenance"] == "best_effort" for k in ("reading", "alternatives") for i in by["A12"][k])
    assert any("92헌가8" in h["text"] and h["status"] == "unverified" for h in by["A12"]["precedent_hooks"])
    gen = recs[-1]
    assert gen["kind"] == "general" and any(u["reason"] == "no_article_reference" for u in gen["items"])
    assert 0 < stats["free_form_unmatched_share"] < 1
    assert by["A12"]["alternatives"][0]["relations"] == []
    assert by["A12"]["alternatives"][1]["lean"] == ["Reading.Art12_3Lax"]


def test_check_notes_over_files(tmp_path):
    (tmp_path / "NOTES_A.md").write_text(GOOD, encoding="utf-8")
    (tmp_path / "NOTES_B.md").write_text(FREE, encoding="utf-8")
    files = review.find_notes(tmp_path)
    res = review.check_notes(files, index(), ["A12", "A16", "A17"])
    assert res["summary"]["schema_files"] == 1
    assert {"not_schema", "missing_article"} <= codes(res["issues"])
    assert review.issues_tsv(res["issues"]).startswith("severity\tcode")


# ---------------------------------------------------------------- script

def load_script():
    spec = importlib.util.spec_from_file_location("codes_free", ROOT / "scripts" / "codes_free.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_notes_check_and_review(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "T.lean").write_text(LEAN, encoding="utf-8")
    (run / "NOTES.md").write_text(GOOD, encoding="utf-8")
    units = write_units(tmp_path)
    cf = load_script()
    out1, out2 = tmp_path / "o1", tmp_path / "o2"
    assert cf.main(["notes-check", "--run", str(run), "--units", str(units), "--out", str(out1), "--strict"]) == 1
    chk = json.loads((out1 / "notes_check.json").read_text(encoding="utf-8"))
    assert chk["summary"]["errors"] == 1 and "missing_article" in {i["code"] for i in chk["issues"]}
    assert (out1 / "notes_issues.tsv").read_text(encoding="utf-8").count("\n") == 3
    assert (out1 / "manifest.json").is_file()
    assert cf.main(["review", "--run", str(run), "--units", str(units), "--out", str(out2)]) == 0
    recs = [json.loads(x) for x in (out2 / "review.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [x["key"] for x in recs[:3]] == ["A12", "A16", "A17"]
    assert (out2 / "review_sheet.md").is_file()
    man = json.loads((out2 / "manifest.json").read_text(encoding="utf-8"))
    assert any(i["file"].endswith("NOTES.md") for i in man["inputs"])
