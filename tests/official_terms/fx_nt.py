# SPDX-License-Identifier: Apache-2.0
"""Hand-made caches with the field formats of real law.go.kr answers, shared by the tests of lane NT."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.platform import view  # noqa: E402


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def rows_of(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def law(uid, title, parent=None):
    return {"uid": uid, "law_id": uid[1:], "title": title, "title_norm": title.replace(" ", ""), "parent_uid": parent,
            "promulgated": "2020-01-01"}


def unit(uid, kind, title="", text="", path=None, deleted=False):
    return {"uid": uid, "law_uid": uid.split(".")[0], "kind": kind, "title": title, "text": text, "path": path,
            "deleted": deleted}


def term(law_uid, name, article, scope, path=None, item=None):
    return {"id": f"{law_uid}#{name}", "term": name, "law_uid": law_uid, "defined_in": f"{article}.I{item}" if item else article,
            "article": article, "form": "main", "scope": scope, "path": path or {}, "definition_text": f"\"{name}\"란 ..."}


def link(title, no, br="00", role="선정용어"):
    return {"id": "1", "조가지번호": br, "법령명": title, "용어구분": role, "조번호": no, "조문내용": "제x조 ..."}


def rlt(name, links):
    return {"lstrmRltJoService": {"검색결과개수": "1", "키워드": name, "target": "lstrmRltJo",
                                  "법령용어": {"id": "1", "법령용어명": name, "연계법령": links[0] if len(links) == 1 else links}}}


@pytest.fixture
def world(tmp_path):
    g, c = tmp_path / "graph", tmp_path / "cache"
    lines(g / "laws.jsonl", [law("L000001", "시험법"), law("L000002", "시험법 시행령", "L000001"), law("L000003", "무관법")])
    ch1, ch2 = {"장": "제1장"}, {"장": "제2장"}
    units = []
    for n, p in ((1, ch1), (2, ch1), (3, ch2), (4, ch2)):
        units.append(unit(f"L000001.A{n}", "article", f"제목{n}", "본문" * 100, p))
        units.append(unit(f"L000001.A{n}.I1", "item", text="항목" * 50))
    units += [unit("L000002.A1", "article", "시행령 제목", "영", {}), unit("L000003.A1", "article", "무관", "무무", {})]
    lines(g / "units.jsonl", units)
    lines(g / "terms.jsonl", [
        term("L000001", "갑갑", "L000001.A2", "law", ch1, 1), term("L000001", "을을", "L000001.A2", "division", ch1, 2),
        term("L000001", "병병", "L000001.A2", "article", ch1, 3), term("L000001", "정정", "L000001.A3", "law_after", ch2),
        term("L000003", "무무", "L000003.A1", "law")])
    put(c / "lstrmRltJo" / "a.json", rlt("갑갑", [link("시험법", "0004"), link("시험법 시행령", "0001"), link("없는법", "0001")]))
    put(c / "lstrmRltJo" / "b.json", rlt("을을", [link("시험법", "0004"), link("시험법", "0001")]))
    put(c / "lstrmRltJo" / "c.json", rlt("병병", [link("시험법", "0003"), link("시험법", "0002")]))
    put(c / "lstrmRltJo" / "d.json", rlt("정정", [link("시험법", "0001"), link("시험법", "0004")]))
    put(c / "lstrmRltJo" / "e.json", {"Law": "일치하는 법령용어-조문 연계 정보가 없습니다."})
    put(c / "lstrmRltJo" / "f.json", rlt("모르는말", [link("시험법", "0001")]))
    put(c / "lstrmRltJo" / "g.json", rlt("무무", [link("시험법", "0002")]))
    return tmp_path


def analyse(world, name, *extra):
    dest = world / "out" / name
    code = script(f"official_terms_{name}").main(["--units", str(world / "graph"), *([] if name == "parallel" else ["--graph", str(world / "graph")]),
                                                  "--cache", str(world / "cache"), "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file() and (dest / "steps").is_dir()
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["snapshot_sha256"] and (dest / "snapshot.jsonl").is_file()
    return rows_of(dest / "rows.jsonl"), summary, dest


def jo(no, title, text, br="00"):
    return {"joNo": no, "joYn": "Y", "joCts": text, "joTtl": title, "chapNo": "0", "No": str(int(no)), "joBrNo": br}


def english(c, lsid, mst, anc, jos, title="TEST ACT"):
    lines_ = {"법령ID": lsid, "법령일련번호": str(mst), "공포일자": anc, "법령명영문": title}
    put(c / "elawList" / "all.json", {"LawSearch": {"law": [*(json.loads((c / "elawList" / "all.json").read_text(encoding="utf-8"))
                                                           ["LawSearch"]["law"] if (c / "elawList" / "all.json").exists() else []), lines_]}})
    put(c / "elaw" / f"{mst}.json", {"Law": {"InfSection": {"lsNmEng": title, "ancYd": anc, "lsId": lsid},
                                              "JoSection": {"Jo": jos}}})


@pytest.fixture
def eworld(world):
    c = world / "cache"
    english(c, "000001", 11, "20190101", [
        {**jo("0000", "", "CHAPTER I General"), "joYn": "N"},
        jo("0001", "Purpose", "Article 1 (Purpose) " + "x" * 600),
        jo("0002", "Definitions", "Article 2 (Definitions) The terms used in this Act are defined as follows: 1. The term \"Alpha\" means a; "
           "2. The term \"Beta\" means b; (2) 1. The term \"Gamma\" means c."),
        jo("0003", "null", "Article 3 Deleted.<by Act No. 1, Jan. 1, 2019>"),
        jo("0004", "Odd", "Article 9 (Odd) short"),
        jo("0007", "Missing", "Article 7 (Missing) " + "y" * 700)])
    english(c, "000002", 12, "20200101", [
        jo("0001", "Purpose", "Article 1 (Purpose) " + "z" * 80),
        jo("0002", "Definitions", "Article 2 (Definitions) The terms are: 1. The term \"Alphas\" means a; 2. The term \"The Beta\" means b;")])
    return world


