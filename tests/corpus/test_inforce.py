# SPDX-License-Identifier: Apache-2.0
"""F7.1/F7.2: version choice at a date, zero-article classes, eflaw JSON -> legalize-kr markdown."""
import json
import sys
from pathlib import Path

import pytest

from lawlean.corpus import inforce

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))


def row(mst, ef, pub="20200101", code="연혁"):
    return {"mst": str(mst), "ef": ef, "promulgated": pub, "no": "1", "code": code, "amend": "", "title": "T"}


def test_latest_effective_not_after_date():
    s = inforce.select_versions([row(1, "20200101"), row(2, "20261208"), row(3, "20261210"), row(4, "20271021")], "20261209")
    assert (s["status"], s["mst"], s["ef"], s["next_ef"]) == ("in_force", "2", "20261208", "20261210")


def test_effective_on_the_date_counts_as_in_force():
    assert inforce.select_versions([row(1, "20261209"), row(2, "20270101")], "20261209")["mst"] == "1"


def test_all_later_is_not_yet_and_empty_is_no_versions():
    s = inforce.select_versions([row(1, "20261210")], "20261209")
    assert (s["status"], s["first_ef"]) == ("not_yet", "20261210")
    assert inforce.select_versions([], "20261209")["status"] == "no_versions"


def test_several_effective_dates_in_one_version():
    s = inforce.select_versions([row(5, "20260101"), row(5, "20261201"), row(5, "20270601"), row(4, "20250101")], "20261209")
    assert (s["mst"], s["ef"], s["multi_ef"]) == ("5", "20261201", ["20260101", "20261201", "20270601"])


def test_same_day_tie_goes_to_later_promulgation():
    s = inforce.select_versions([row(7, "20260101", "20251201"), row(8, "20260101", "20251215")], "20261209")
    assert s["mst"] == "8" and s["same_day_msts"] == ["7", "8"]


def test_zero_classes():
    stub = "---\n제목: A\n---\n\n# A\n\n「A」을 폐지한다.\n\n## 부칙\n\n제1조(시행일) 이 법은 공포 후 1년이 지난 날부터 시행한다.\n"
    assert inforce.zero_class(stub)[0] == "repeal_stub"
    stub2 = "---\n제목: A\n---\n\n# A\n\n## 부칙\n\n제2조(다른 법률의 폐지) 「A」를 폐지한다.\n"
    assert inforce.zero_class(stub2)[0] == "repeal_stub"
    tables = "---\n제목: A\n첨부파일:\n- 별표번호: '0001'\n---\n\n# A\n"
    assert inforce.zero_class(tables)[0] == "table_only"
    assert inforce.zero_class("---\n제목: A\n---\n\n# A\n\n이 규정은 적용한다.\n") == ("other", "plain_text")
    assert inforce.zero_class("---\n제목: A\n---\n\n# A\n") == ("other", "empty")


def test_plan_lists_late_and_zero_article_laws():
    laws = [{"uid": "L1", "law_id": "000001", "mst": 10, "title": "late", "kind": "법률", "effective": "2027-01-01",
             "n_articles": 3, "file": "kr\\late\\법률.md"},
            {"uid": "L2", "law_id": "000002", "mst": 20, "title": "fine", "kind": "법률", "effective": "2020-01-01",
             "n_articles": 3, "file": "kr\\fine\\법률.md"},
            {"uid": "L3", "law_id": "000003", "mst": 30, "title": "zero", "kind": "법률", "effective": "2020-01-01",
             "n_articles": 0, "file": "kr\\zero\\법률.md"}]
    vers = {"000001": [row(9, "20200101"), row(10, "20270101")], "000003": [row(30, "20200101")]}
    got = {r["uid"]: r for r in inforce.plan(laws, vers, "20261209", lambda law: "---\n---\n# z\n\n본문\n")}
    assert set(got) == {"L1", "L3"}
    assert got["L1"]["mst"] == "9" and got["L1"]["need_overlay"] and got["L1"]["file"] == "kr/late/법률.md"
    assert got["L3"]["pinned_is_in_force"] and not got["L3"]["need_overlay"]
    assert got["L3"]["zero_class"] == "other"


RESPONSE = {"법령": {
    "기본정보": {"법령명_한글": "시험법", "법령ID": "000123", "공포번호": "100", "공포일자": "20260101", "시행일자": "20260601",
              "소관부처": {"content": "법무부", "소관부처코드": "1270000"},
              "법종구분": {"content": "법률", "법종구분코드": "A0002"}},
    "조문": {"조문단위": [
        {"조문번호": "1", "조문여부": "전문", "조문내용": "            제1장 총칙 <개정 2010.1.1>", "조문제목": ""},
        {"조문번호": "1", "조문여부": "조문", "조문제목": "목적", "조문내용": "제1조(목적) 이 법은 시험을 위한 것이다."},
        {"조문번호": "2", "조문가지번호": "2", "조문여부": "조문", "조문제목": "정의", "조문내용": "제2조의2(정의)",
         "항": [{"항번호": "①", "항내용": "① 용어의 뜻은 다음과 같다.",
                "호": [{"호번호": "1.", "호내용": "1. 가", "목": [{"목번호": "가.", "목내용": "가. 나"}]},
                      {"호번호": "2.", "호내용": "2. 다"}]},
               {"항번호": "②", "항내용": "② 그 밖의 것은 대통령령으로 정한다."}]}]},
    "부칙": {"부칙단위": [{"부칙내용": [["부칙 <제100호,2026.1.1>", "제1조(시행일) 이 법은 공포한 날부터 시행한다.", "  ① 둘"]]}]},
    "별표": {"별표단위": [{"별표번호": "0001", "별표가지번호": "00", "별표구분": "별표", "별표제목": "수수료",
                      "별표서식파일링크": "/LSW/flDownload.do?flSeq=1", "별표서식PDF파일링크": "/LSW/flDownload.do?flSeq=2"}]},
}}

EXPECTED = """---
제목: 시험법
법령MST: 77
법령ID: '000123'
법령구분: 법률
법령구분코드: ''
소관부처:
- 법무부
공포일자: 2026-01-01
공포번호: '100'
시행일자: 2026-06-01
법령분야: ''
상태: 시행
출처: https://www.law.go.kr/법령/시험법
첨부파일:
- 별표번호: '0001'
  별표가지번호: '00'
  별표구분: 별표
  제목: 수수료
  파일링크: https://www.law.go.kr/LSW/flDownload.do?flSeq=1
  PDF링크: https://www.law.go.kr/LSW/flDownload.do?flSeq=2
---

# 시험법

## 제1장 총칙 <개정 2010.1.1>

##### 제1조 (목적)

이 법은 시험을 위한 것이다.

##### 제2조의2 (정의)

**①** 용어의 뜻은 다음과 같다.

  1\\. 가
    가\\. 나
  2\\. 다

**②** 그 밖의 것은 대통령령으로 정한다.

## 부칙

부칙 <제100호,2026.1.1>


제1조(시행일) 이 법은 공포한 날부터 시행한다.


① 둘

"""


def test_convert_layout():
    assert inforce.convert(RESPONSE, 77) == EXPECTED


def test_convert_without_articles_or_tables():
    r = {"법령": {"기본정보": {**RESPONSE["법령"]["기본정보"]}, "조문": {"조문단위": []}}}
    out = inforce.convert(r, 5)
    assert "첨부파일: []" in out and out.rstrip().endswith("# 시험법")


def test_heading_levels():
    mk = lambda t: inforce.convert_article({"조문번호": "1", "조문여부": "전문", "조문내용": t})[0]
    assert mk("제1편 총칙") == "# 제1편 총칙" and mk("제2장 가") == "## 제2장 가"
    assert mk("제3절 나") == "### 제3절 나" and mk("제4관 다") == "#### 제4관 다"
    assert mk("「환자안전법」을 폐지한다.") == "「환자안전법」을 폐지한다."


def test_against_pinned_files_when_the_corpus_is_present():
    """Where the cached eflaw answer and the pinned file describe the same version, the conversion matches."""
    from lawlean.quality.runio import workspace
    ws = workspace()
    laws_run = ws / "out/runs/20261213-005300-analyses-s6a1/laws.jsonl"
    cache = ws / "data/collection/lawgo-api/eflaw"
    if not (laws_run.is_file() and cache.is_dir()):
        pytest.skip("workspace data not present")
    import re
    laws = {l["mst"]: l for l in map(json.loads, laws_run.read_text(encoding="utf-8").splitlines())}
    norm = lambda s: re.sub(r"\s+", "", re.sub(r"flSeq=\d+", "", s))
    same = total = 0
    for f in sorted(cache.glob("*.json")):
        mst, ef = f.stem.split("-")
        law = laws.get(int(mst))
        if not law or law["effective"].replace("-", "") != ef:
            continue
        pinned = (ws / "data/legalize-kr" / law["file"].replace("\\", "/")).read_text(encoding="utf-8")
        total += 1
        same += norm(inforce.convert(json.loads(f.read_text(encoding="utf-8")), mst)) == norm(pinned)
    assert total > 100 and same / total > 0.75


def _script(tmp_path, monkeypatch):
    import importlib.util
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("inforce_script", root / "scripts" / "02e_inforce.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("LAWLEAN_SECRETS_FILE", str(tmp_path / "secrets.json"))   # never the user's real key
    monkeypatch.delenv("LAWGO_OC", raising=False)
    monkeypatch.setattr(mod, "OVERLAY", tmp_path / "overlay")
    monkeypatch.setattr(mod, "CACHE", tmp_path / "cache")
    run = tmp_path / "listrun"
    run.mkdir()
    rec = {"uid": "L000123", "law_id": "000123", "title": "시험법", "file": "kr/시험법/법률.md", "pinned_mst": "99",
           "pinned_effective": "20270101", "mst": "77", "ef": "20260601", "need_overlay": True, "multi_ef": []}
    (run / "inforce.jsonl").write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
    return mod, run, root


def test_fetch_converts_and_never_stores_the_key(tmp_path, monkeypatch):
    mod, run, root = _script(tmp_path, monkeypatch)
    import collect_lawgo_all as collector
    urls = []

    def fake_get(url, timeout=0):
        urls.append(url)
        return json.dumps(RESPONSE, ensure_ascii=False).encode("utf-8")

    monkeypatch.setattr(collector, "http_get", fake_get)
    monkeypatch.setenv("LAWGO_OC", "secretkey123")
    mod.main(["fetch", "--list-run", str(run), "--gap", "0", "--plain"])
    assert urls and "target=eflaw" in urls[0] and "MST=77" in urls[0] and "efYd=20260601" in urls[0]
    mod.main(["convert", "--list-run", str(run)])
    out = tmp_path / "overlay"
    assert (out / "kr/시험법/법률.md").read_text(encoding="utf-8").startswith("---\n제목: 시험법")
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["items"][0]["mst"] == "77" and m["api_target"] == "eflaw" and m["license"]
    assert all("secretkey123" not in p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file())


def test_dry_run_sends_nothing(tmp_path, monkeypatch, capsys):
    mod, run, root = _script(tmp_path, monkeypatch)
    import collect_lawgo_all as collector
    monkeypatch.setattr(collector, "http_get", lambda *a, **k: pytest.fail("network used"))
    mod.main(["fetch", "--list-run", str(run), "--gap", "0"])
    assert "Needs user: LAWGO_OC" in capsys.readouterr().out
    assert (tmp_path / "overlay" / "requests.jsonl").is_file()


def test_fetch_reads_the_key_of_the_secrets_file(tmp_path, monkeypatch):
    mod, run, root = _script(tmp_path, monkeypatch)
    import collect_lawgo_all as collector
    urls = []
    monkeypatch.setattr(collector, "http_get",
                        lambda url, timeout=0: urls.append(url) or json.dumps(RESPONSE, ensure_ascii=False).encode("utf-8"))
    (tmp_path / "secrets.json").write_text(json.dumps({"LAWGO_OC": "filekey456"}), encoding="utf-8")
    mod.main(["fetch", "--list-run", str(run), "--gap", "0", "--summary", str(tmp_path / "s.json")])
    assert "OC=filekey456" in urls[0]
    assert json.loads((tmp_path / "s.json").read_text(encoding="utf-8"))["saved"] == 1
    assert all("filekey456" not in p.read_text(encoding="utf-8") for p in tmp_path.rglob("*")
               if p.is_file() and p.name != "secrets.json")


def test_latest_list_run_takes_script_and_stage_runs(tmp_path, monkeypatch):
    mod, run, root = _script(tmp_path, monkeypatch)
    for name, done in (("20260101-000000-inforce-list-aaaa", True), ("20260201-000000-inforce_list-bbbb", True),
                       ("20260301-000000-inforce_list-cccc", False)):
        (tmp_path / "runs" / name).mkdir(parents=True)
        if done:
            (tmp_path / "runs" / name / "inforce.jsonl").write_text("", encoding="utf-8")
    assert mod.latest_list_run(tmp_path / "runs").name.endswith("bbbb")


def test_stale_pin_is_listed_and_current_pin_is_not():
    laws = [{"uid": "L1", "law_id": "000001", "mst": 9, "title": "stale", "kind": "법률", "effective": "2020-01-01",
             "n_articles": 3, "file": "kr/s/법률.md"},
            {"uid": "L2", "law_id": "000002", "mst": 20, "title": "ok", "kind": "법률", "effective": "2020-01-01",
             "n_articles": 3, "file": "kr/o/법률.md"}]
    vers = {"000001": [row(9, "20200101"), row(10, "20250101")], "000002": [row(20, "20200101"), row(21, "20270101")]}
    got = {r["uid"]: r for r in inforce.plan(laws, vers, "20261209")}
    assert set(got) == {"L1"}
    assert got["L1"]["reason"] == ["stale_pin"] and got["L1"]["mst"] == "10" and got["L1"]["need_overlay"]
