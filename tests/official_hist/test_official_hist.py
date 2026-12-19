# SPDX-License-Identifier: Apache-2.0
"""Lane NH analyses (N1 N2 N7 B7) on hand-made caches with the field formats of real law.go.kr answers."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.cli import schema  # noqa: E402
from lawlean.official_hist import constitutional, registry  # noqa: E402
from lawlean.platform import view  # noqa: E402

IDS = list(registry.ITEMS)


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def rows_of(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def ver(n, mst, eff, kind="일부개정", code="현행", prom=None, name=None, kindname="법률"):
    return {"법령ID": f"00000{n}", "법령일련번호": str(mst), "시행일자": eff, "공포일자": prom or eff, "제개정구분명": kind,
            "현행연혁코드": code, "법령명한글": name or f"시험법{n}", "소관부처명": "갑부", "법령구분명": kindname,
            "공포번호": str(1000 + mst)}


def art(no, text, branch=None, paras=None):
    a = {"조문번호": str(no), "조문여부": "조문", "조문내용": text}
    if branch:
        a["조문가지번호"] = str(branch)
    if paras:
        a["항"] = [{"항번호": c, "항내용": t} for c, t in paras]
    return a


def body(eff, prom, arts, reason="", text=""):
    return {"법령": {"기본정보": {"공포일자": prom, "시행일자": eff, "공포번호": prom}, "조문": {"조문단위": arts},
                   "제개정이유": {"제개정이유내용": [[reason]]}, "개정문": {"개정문내용": [[text]]}}}


def link(serial, title, kind, article, target, position, para=""):
    return {"위임정보": {"위임법령제목": title, "위임법령일련번호": str(serial), "위임구분": kind,
                      "위임법령조문정보": {"라인텍스트": "대통령령", "위임법령조문번호": str(target), "조항호목": position,
                                    "링크텍스트": "대통령령", "위임법령조문제목": "x"}},
            "조정보": {"조문번호": str(article), "조문제목": "위임"}}


REASON = ("[일부개정] ◇ 개정이유 헌법재판소가 헌법불합치 결정(2018. 5. 31. 선고, 2016헌마123)을 함에 따라 "
          "2019. 12. 31.까지 개선입법을 하여야 하므로 이를 반영함. 위헌의 소지가 있는 규정은 정비함.")
NOTE = "[위헌법률조항] 제5조는 헌법재판소의 위헌결정(2030. 1. 2.)으로 효력상실"
PENAL3, PENAL3_UP = ("제3조(벌칙) 이 법을 위반한 자는 3년 이하의 징역 또는 1천만원 이하의 벌금에 처한다.",
                    "제3조(벌칙) 이 법을 위반한 자는 5년 이하의 징역 또는 3천만원 이하의 벌금에 처한다.")
DELEG2 = "제2조(위임) 필요한 사항은 대통령령으로 정한다."
DELEG2B = "제2조(위임) 필요한 사항은 대통령령으로 정하는 바에 따른다."
DELEG4 = "제4조(세부) 세부 기준은 부령으로 정한다."


@pytest.fixture
def world(tmp_path):
    c = tmp_path / "cache"
    put(c / "eflawList" / "all.json", {"law": [
        ver(1, 11, "20100101", "제정", "연혁", "20091201"), ver(1, 12, "20100301", "일부개정", "연혁", "20100201"),
        ver(1, 13, "20150101", "일부개정", "현행", "20190601"), ver(1, 14, "20270101", "타법개정", "시행예정", "20261201"),
        ver(2, 21, "20100101", "제정", "연혁", "20091201", "시험법1 시행령", "대통령령"),
        ver(2, 22, "20150601", "일부개정", "연혁", "20150501", "시험법1 시행령", "대통령령"),
        ver(2, 23, "20160401", "일부개정", "현행", "20160301", "시험법1 시행령", "대통령령")]})
    # statute: enactment with a delegation (art 2) and a penalty (art 3)
    put(c / "eflaw" / "11-20100101.json", body("20100101", "20091201", [
        art(1, "제1조(목적) 이 법은 시험을 목적으로 한다."), art(2, DELEG2), art(3, PENAL3)]))
    put(c / "eflaw" / "12-20100301.json", body("20100301", "20100201", [
        art(1, "제1조(목적) 이 법은 시험을 목적으로 하는 법이다."), art(2, DELEG2), art(3, PENAL3_UP)], REASON, NOTE))
    put(c / "eflaw" / "13-20150101.json", body("20150101", "20190601", [
        art(1, "제1조(목적) 이 법은 시험을 목적으로 하는 법이다."), art(2, DELEG2B), art(3, PENAL3_UP), art(4, DELEG4)],
        REASON, NOTE))
    put(c / "eflaw" / "14-20270101.json", body("20270101", "20261201", [art(1, "제1조(목적) 먼 훗날")]))
    # decree: article 5 from the start, changed in 2015, article 7 only in 2016
    put(c / "eflaw" / "21-20100101.json", body("20100101", "20091201", [art(5, "제5조(시행) 첫 문장이다.")]))
    put(c / "eflaw" / "22-20150601.json", body("20150601", "20150501", [art(5, "제5조(시행) 바뀐 문장이다.")]))
    put(c / "eflaw" / "23-20160401.json", body("20160401", "20160301", [art(5, "제5조(시행) 바뀐 문장이다."),
                                                                    art(7, "제7조(세부) 세부 기준이다.")]))
    put(c / "lsDelegated" / "L000001-13.json", {"lsDelegated": {"법령": {"법령명": "시험법1", "위임조문정보": [
        link(23, "시험법1 시행령", "시행령", 2, 5, "제2조"),
        link(23, "시험법1 시행령", "시행령", 4, 7, "제4조"),
        link(23, "시험법1 시행령", "시행령", 4, 9, "제4조"),
        link(99, "세부 고시", "위임행정규칙", 4, "", "제4조")]}}})
    return tmp_path


def analyse(world, name, *extra):
    dest = world / "out" / name
    code = script(f"official_hist_{name}").main(["--units", str(world), "--cache", str(world / "cache"), "--dest", str(dest),
                                                  "--plain", "--workers", "1", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file() and (dest / "snapshot.jsonl").is_file()
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


# ── N1 ───────────────────────────────────────────────────────────────────────────────────────────────

def test_events_of_words():
    assert constitutional.events_of("위헌의 소지가 있어 정비함.") == []
    ev = constitutional.events_of("한정위헌 결정(헌법재판소 2012. 3. 4. 선고 2011헌바5)과 99헌가18 등", "20130101")
    assert ev[0]["kind"] == "limited_unconstitutional" and ev[0]["cases"] == ["1999헌가18", "2011헌바5"]
    assert ev[0]["decision_date"] == "20120304"


def test_constitutional(world, isolated_config):
    rows, summary, dest = analyse(world, "constitutional")
    by = {(r["mst"], r["class"]): r for r in rows}
    # version 12 was promulgated in 2010 but its text names a decision of 2018: law.go.kr's note, not a citation
    assert by[("12", "later_note")]["lag_days"] is None and ("12", "nonconforming") not in by
    r = by[("13", "nonconforming")]
    assert r["cases"] == ["2016헌마123"] and r["decision_date"] == "20180531" and r["deadline"] == "20191231"
    assert r["lag_days"] == 366 and r["lag_bin"] == "1-2 years" and r["deadline_met"] is True
    assert r["year"] == "2019" and "개선입법" in r["text"]
    assert summary["counts"]["distinct_cases"] == 1 and summary["sample_per_class"] == 30
    assert summary["counts"]["events_with_deadline"] == 1 and summary["counts"]["deadline_met"] == 1
    assert rows_of(dest / "sample.jsonl") and rows_of(dest / "per_year.jsonl") == [{"year": "2019", "events": 1}]
    assert summary["counts"]["later_notes"] == 3


def test_constitutional_sample_per_class(world, isolated_config):
    _, summary, dest = analyse(world, "constitutional", "--sample", "1")
    sample = rows_of(dest / "sample.jsonl")
    assert len(sample) == len({r["class"] for r in sample}) and summary["sample_per_class"] == 1


# ── N2 ───────────────────────────────────────────────────────────────────────────────────────────────

def test_delegation_lag(world, isolated_config):
    rows, summary, dest = analyse(world, "delegation_lag", "--date", "20261209")
    by = {(r["article"], r["event"], r["delegate_article"], r["statute_effective"]): r for r in rows}
    assert by[("2", "added", "5", "20100101")]["class"] == "implemented_in_time"
    late = by[("4", "added", "7", "20150101")]
    assert late["class"] == "implemented_late" and late["lag_days"] == 456 and late["delegate_effective"] == "20160401"
    assert by[("4", "added", "9", "20150101")]["class"] == "open"
    assert by[("2", "changed", "5", "20150101")]["class"] == "changed_followed"
    assert any(r["class"] == "to_admin_rule" and r["delegate"] == "세부 고시" for r in rows)
    assert summary["counts"]["added_open"] == 1 and rows_of(dest / "open_delegations.jsonl")
    assert rows_of(dest / "per_ministry.jsonl")[0]["ministry"] == "갑부"


# ── N7 ───────────────────────────────────────────────────────────────────────────────────────────────

def test_history_stats(world, isolated_config):
    rows, summary, dest = analyse(world, "stats", "--date", "20261209")
    quick = [r for r in rows if r["class"].startswith("quick_fix")]
    assert [(r["uid"], r["baseline"], r["class"], r["days_to_first_fix"]) for r in quick if r["uid"] == "L000001"] == [
        ("L000001", "20100101", "quick_fix_90d", 59)]
    pen = {(r["article"], r["field"]): (r["old"], r["new"], r["class"]) for r in rows if r["class"].startswith("penalty")}
    assert pen[("3", "fine_won")] == (10_000_000, 30_000_000, "penalty_raised")
    assert pen[("3", "prison_months")] == (36, 60, "penalty_raised")
    assert summary["counts"]["versions_pending"] == 1 and summary["counts"]["versions_analysed"] == 6
    per_version = rows_of(dest / "complexity_per_version.jsonl")
    assert len(per_version) == 6 and all(r["articles"] >= 1 for r in per_version)
    curves = {(r["kind"], r["group"]): r for r in rows_of(dest / "survival.jsonl")}
    assert curves[("wording", "all")]["spells"] > 0 and ("article", "법률") in curves
    assert rows_of(dest / "complexity_by_year.jsonl") and rows_of(dest / "penalty_stock.jsonl")
    assert any(c["chart"] == "line" for c in view.load(dest)["views"] if c["kind"] == "chart")


def test_workers_give_the_same_rows(world, isolated_config):
    one, _, _ = analyse(world, "constitutional")
    dest = world / "out" / "two"
    code = script("official_hist_constitutional").main(["--units", str(world), "--cache", str(world / "cache"), "--dest", str(dest),
                                                         "--plain", "--workers", "2"])
    assert code == 0 and rows_of(dest / "rows.jsonl") == one


def test_laws_filter(world, isolated_config):
    rows, _, _ = analyse(world, "stats", "--laws", "시험법1 시행령")
    assert {r["uid"] for r in rows} <= {"L000002"}


# ── B7 ───────────────────────────────────────────────────────────────────────────────────────────────

def md(title, mst, date, arts):
    head = f"---\n제목: {title}\n법령MST: {mst}\n법령ID: '000009'\n법령구분: 법률\n공포일자: {date}\n시행일자: {date}\n---\n\n# {title}\n\n"
    return head + "".join(f"##### 제{n}조 ({t})\n\n{text}\n\n" for n, t, text in arts)


def commit(repo, rel, text, date, subject):
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{date}T12:00:00", "GIT_COMMITTER_DATE": f"{date}T12:00:00"}
    subprocess.run(["git", "-C", str(repo), "add", rel], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "-m", subject],
                   check=True, env=env)


def pair(no, old, new):
    return [{"content": f"제{no}조({old[0]}) {old[1]}", "no": str(no)}, {"content": f"제{no}조({new[0]}) {new[1]}", "no": str(no)}]


def oldnew(mst, old_mst, law_id, title, date, pairs):
    return {"OldAndNewService": {
        "신조문목록": {"조문": [{"content": p[1]["content"], "no": p[1]["no"]} for p in pairs]},
        "구조문목록": {"조문": [{"content": p[0]["content"], "no": p[0]["no"]} for p in pairs]},
        "구조문_기본정보": {"법령ID": law_id, "법령일련번호": str(old_mst), "법령명": title},
        "신조문_기본정보": {"법령ID": law_id, "법령일련번호": str(mst), "법령명": title, "법종구분": "법률",
                       "제개정구분명": "일부개정", "공포일자": date.replace("-", ""), "시행일자": date.replace("-", "")}}}


@pytest.fixture
def git_world(tmp_path):
    repo = tmp_path / "data" / "legalize-kr"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    for title, base in (("시험법9", 90), ("시험법8", 80)):
        commit(repo, f"kr/{title}/법률.md", md(title, base + 1, "2020-01-10", [(1, "목적", "처음 문장."), (2, "정의", "둘째 문장.")]),
               "2020-01-10", f"법률: {title} (제정)")
        commit(repo, f"kr/{title}/법률.md", md(title, base + 2, "2021-02-03", [(1, "목적", "처음 문장."), (2, "정의", "둘째 문장이 바뀐다."),
                                                                        (3, "신설", "새 문장.")]),
               "2021-02-03", f"법률: {title} (일부개정)")
    c = tmp_path / "cache"
    agree = [pair(2, ("정의", "둘째 문장."), ("정의", "둘째 문장이 바뀐다.")), [{"content": "", "no": "3"}, {"content": "제3조(신설) 새 문장.", "no": "3"}]]
    extra = [*agree, pair(1, ("목적", "처음 문장."), ("목적", "처음 문장이 달라진다."))]
    put(c / "oldAndNew" / "92.json", oldnew(92, 91, "000009", "시험법9", "2021-02-03", agree))
    put(c / "oldAndNew" / "82.json", oldnew(82, 81, "000008", "시험법8", "2021-02-03", extra))
    put(c / "oldAndNew" / "72.json", oldnew(72, 71, "000007", "없는법", "2021-02-03", agree))
    return tmp_path


def test_oldnew_agreement(git_world, isolated_config):
    dest = git_world / "out" / "oldnew"
    code = script("official_hist_oldnew").main(["--units", str(git_world), "--cache", str(git_world / "cache"), "--dest", str(dest),
                                                 "--legalize", str(git_world / "data" / "legalize-kr"), "--plain", "--workers", "1"])
    assert code == 0
    rows = rows_of(dest / "rows.jsonl")
    by = {r["title"]: r for r in rows}
    assert by["시험법9"]["class"] == "agree" and by["시험법9"]["old_mst_match"] is True and by["시험법9"]["jaccard"] == 1.0
    assert by["시험법8"]["class"] == "official_more" and by["시험법8"]["official_changed"] == 3 and by["시험법8"]["ours_changed"] == 2
    assert by["없는법"]["class"] == "not_in_pin"
    dis = rows_of(dest / "article_disagreements.jsonl")
    assert [(d["title"], d["article"], d["side"]) for d in dis] == [("시험법8", "1", "official_only")]
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts"]["compared"] == 2 and summary["counts"]["agree_pct"] == 50.0 and rows_of(dest / "sample.jsonl")
    assert not view.validate(view.load(dest))


def test_shallow_clone_is_refused(git_world, isolated_config, tmp_path):
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", (git_world / "data" / "legalize-kr").as_uri(), str(shallow)], check=True)
    code = script("official_hist_oldnew").main(["--units", str(git_world), "--cache", str(git_world / "cache"),
                                                 "--dest", str(tmp_path / "o"), "--legalize", str(shallow), "--plain", "--workers", "1"])
    assert code == 2


# ── registry ─────────────────────────────────────────────────────────────────────────────────────────

def test_commands_registered():
    steps = schema.PIPELINES["official"][1]
    for sid in IDS:
        group, name = registry.STAGE_COMMANDS[sid]
        cmd = schema.find(group, name)
        assert cmd.summary_ko and cmd.description_ko and sid in steps
        assert {"sample", "workers"} <= {o.name for o in cmd.options}
