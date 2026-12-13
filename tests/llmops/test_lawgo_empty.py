# SPDX-License-Identifier: Apache-2.0
"""Laws the API has nothing for: a "일치하는 … 없습니다" answer is a result, {} is a miss that must not stop the
run, and what failed last time is asked last. Hand-made responses, no network."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lawlean.llmops import lawgo, lawgo_net  # noqa: E402
from test_lawgo_net import KEY, LAWS, answer, units  # noqa: E402

NONE = {"Law": "일치하는 관련법령 정보가 없습니다. 법령명을 확인하여 주십시오."}
MANY = [{"uid": f"L{n:06d}", "law_id": f"{n:06d}", "mst": 100 + n, "title": f"법 {n}", "kind": "법률"}
        for n in range(1, 16)]


def client(tmp_path, doc_of, asked=None):
    def get(url):
        if asked is not None:
            asked.append(url)
        return json.dumps(doc_of(url), ensure_ascii=False)
    return lawgo.Client(KEY, tmp_path / "cache", get=get, gap=0, sleep=lambda s: None)


def jobs(targets, laws=MANY):
    return lawgo.plan({x["uid"]: x for x in laws}, list(targets))


def collect(c, todo, **kw):
    return lawgo.collect(c, todo, say=lambda s: None, **kw)


def test_no_match_is_cached_as_a_result(tmp_path):
    got = collect(client(tmp_path, lambda u: NONE), jobs(["lsRlt"]))
    assert got["failed"] == 0 and got["fetched"] == len(MANY) and not got["stopped"]
    again = collect(client(tmp_path, lambda u: NONE), jobs(["lsRlt"]))
    assert again["fetched"] == 0 and again["cached"] == len(MANY)


@pytest.mark.parametrize("workers", [1, 4])
def test_empty_answers_are_not_cached_and_do_not_stop_the_run(tmp_path, workers):
    got = collect(client(tmp_path, lambda u: {}), jobs(["lsStmd"]), workers=workers)
    assert got["failed"] == got["empty"] == len(MANY) and not got["stopped"]
    assert not list((tmp_path / "cache").glob("lsStmd/*.json"))


def test_real_refusals_still_stop_the_run(tmp_path):
    got = collect(client(tmp_path, lambda u: {"result": "fail", "msg": "key"}), jobs(["lsStmd"]))
    assert got["failed"] == lawgo.MAX_FAILURES and got["empty"] == 0 and "in a row" in got["stopped"]


def test_what_failed_last_time_is_asked_last(tmp_path):
    bad = lambda u: {} if "MST=101&" in u + "&" or "MST=102&" in u + "&" else NONE  # noqa: E731
    collect(client(tmp_path, bad), jobs(["lsStmd"], MANY[:5]))
    for path in (tmp_path / "cache" / "lsStmd").glob("*.json"):
        path.unlink()
    asked = []
    collect(client(tmp_path, bad, asked), jobs(["lsStmd"], MANY[:5]))
    assert [u.split("MST=")[1].split("&")[0] for u in asked] == ["103", "104", "105", "101", "102"]
    # a run that stops before reaching them still remembers them
    for path in (tmp_path / "cache" / "lsStmd").glob("*.json"):
        path.unlink()
    collect(client(tmp_path, bad), jobs(["lsStmd"], MANY[:5]), limit=1)
    asked.clear()
    collect(client(tmp_path, bad, asked), jobs(["lsStmd"], MANY[:5]))
    assert [u.split("MST=")[1].split("&")[0] for u in asked][-2:] == ["101", "102"]


def test_the_command_succeeds_when_only_empty_answers_are_left(tmp_path, capsys):
    doc_of = lambda u: {} if "lsStmd" in u else answer(u)  # noqa: E731
    argv = ["collect", "--units", str(units(tmp_path)), "--cache", str(tmp_path / "cache"), "--gap", "0"]
    assert lawgo.main(argv, client=client(tmp_path, doc_of)) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["empty"] == len(LAWS)


def test_build_and_reconcile_read_cached_no_match_answers(tmp_path):
    graph = units(tmp_path)
    todo = jobs(lawgo.COLLECT, LAWS)
    assert collect(client(tmp_path, lambda u: NONE), todo)["failed"] == 0
    network = lawgo_net.build(tmp_path / "cache", tmp_path / "runs")
    assert (network / "edges.jsonl").read_text(encoding="utf-8") == ""
    report = lawgo_net.reconcile(network, graph, graph, tmp_path / "runs") / "report.md"
    assert "graph only" in report.read_text(encoding="utf-8")
