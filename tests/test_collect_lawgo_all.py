# SPDX-License-Identifier: Apache-2.0
"""scripts/collect_lawgo_all.py against a fake fetcher: no network, no real key."""
import io
import json
import re
import sys
import urllib.error
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import collect_lawgo_all as col  # noqa: E402
import lawgo_dashboard as dash  # noqa: E402
from lawgo_catalog import STAGES, specs  # noqa: E402
from lawlean.platform import dashkit  # noqa: E402

KEY = "secretkey123"


def fake(calls, fail=()):
    """A tiny API: 150 laws over two pages, one delegation to an admin rule and an ordinance."""
    def get(url):
        calls.append(url)
        if "flDownload" in url:
            return b"%PDF-1.4 x"
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        t = q["target"]
        if t in fail:
            return json.dumps({"result": "refused", "msg": f"not approved OC={q['OC']}"}).encode()
        if q.get("type") == "HTML":
            return b"<html>ok</html>"
        if "lawSearch" in url:
            page = int(q.get("page", 1))
            if t == "law":
                rows = [{"법령일련번호": str(1000 + i), "법령ID": str(i), "법령구분명": "법률" if i < 3 else "대통령령"}
                        for i in range((page - 1) * 100, min(150, page * 100))]
                return json.dumps({"LawSearch": {"totalCnt": "150", "law": rows}}, ensure_ascii=False).encode()
            rows = {"admrul": [{"행정규칙일련번호": "2100000000001", "행정규칙명": "가 고시"}],
                    "admbyl": [{"별표일련번호": "5", "관련행정규칙일련번호": "2100000000001",
                                "별표서식파일링크": "/LSW/flDownload.do?flSeq=77"}]}.get(t, [])
            return json.dumps({"S": {"totalCnt": str(len(rows)), "x": rows, "link": f"/a?OC={q['OC']}"}},
                              ensure_ascii=False).encode()
        if t == "lsDelegated":
            return json.dumps({"d": {"위임행정규칙일련번호": "2100000000001", "위임자치법규일련번호": ["900", "901"]}},
                              ensure_ascii=False).encode()
        return json.dumps({"body": {"id": q.get("ID") or q.get("MST") or q.get("query")}}).encode()
    return get


def run(tmp_path, targets, calls, fail=(), **kw):
    everything = specs()
    catalog = {s.name: s for s in everything}
    store = col.Store(tmp_path / "cache", tmp_path)
    c = col.Collector(store, col.select(targets, everything), catalog, KEY, fake(calls, fail), workers=4, gap=0,
                      retries=0, **kw)
    c.run(["--targets", targets])
    return c, store


def test_pages_delegated_bodies_files_resume_and_key(tmp_path):
    calls = []
    targets = "lsDelegated,admrulDelegated,ordinDelegated,files"
    c, store = run(tmp_path, targets, calls)
    assert c.reason == "finished" and c.failed == 0
    root = store.root
    assert (root / "lawList" / "all-p2.json").is_file()
    assert len(list((root / "lsDelegated").glob("*.json"))) == 150
    assert (root / "lsDelegated" / "L000007-1007.json").is_file()      # the names lawgo.py uses
    assert (root / "admrul" / "01" / "2100000000001.json").is_file()
    assert (root / "ordin" / "01" / "901.json").is_file()
    assert (root / "files" / "77" / "77.pdf").is_file()
    assert all(KEY not in p.read_text(encoding="utf-8", errors="replace") for p in root.rglob("*") if p.is_file())
    man = json.loads((root / "_manifests" / "lsDelegated.json").read_text(encoding="utf-8"))
    assert man["last_run"]["saved"] == 150 and man["first_request"]
    again = []
    c2, _ = run(tmp_path, targets, again)
    assert again == [] and c2.asked == 0


def test_refused_target_is_dropped_and_others_continue(tmp_path):
    calls = []
    c, store = run(tmp_path, "lsStmd,lsRlt", calls, fail=("lsStmd",))
    assert c.reason == "finished"
    s = c.stats["lsStmd"]
    assert col.TARGET_GUARD <= s["failed"] < 150 and s["dropped"] > 0
    assert c.stats["lsRlt"]["saved"] == 150
    text = (store.root / "_manifests" / "lsStmd.json").read_text(encoding="utf-8")
    assert "refused" in text and KEY not in text


def test_limit_stops_and_next_run_continues(tmp_path):
    calls = []
    c, _ = run(tmp_path, "lsDelegated", calls, limit=20)
    assert c.asked == 20 and "limit" in c.reason
    c2, store = run(tmp_path, "lsDelegated", calls)
    assert len(list((store.root / "lsDelegated").glob("*.json"))) == 150 and c2.failed == 0


def test_priority_structure_before_texts():
    by = {s.name: s.stage for s in specs()}
    assert max(by[n] for n in ("lsDelegated", "lsStmd", "thdCmpDeleg", "lnkLsOrdJo")) < by["law"]
    assert len(by) == len(specs())
    for s in specs():
        assert not s.source or s.source in by
        assert not s.source or by[s.source] <= s.stage


def test_screen_and_probe(tmp_path, capsys):
    calls = []
    c, store = run(tmp_path, "lsDelegated", calls)
    assert len(col.screen(c, 100, 30)) == 30
    everything = specs()
    catalog = {s.name: s for s in everything}
    probed = []
    out = col.probe(col.Store(tmp_path / "p", tmp_path), everything, catalog, KEY, fake(probed), gap=0)
    assert len(out) == len(everything) and len(probed) <= len(everything)
    assert KEY not in capsys.readouterr().out


@pytest.mark.parametrize("names", ["nope"])
def test_unknown_target(names):
    with pytest.raises(SystemExit):
        col.select(names, specs())


# ── layouts as the live answers have them (values are made up) ───────────────────────────────────────

def spec(name):
    return next(s for s in specs() if s.name == name)


def put(store, name, doc, stem="all"):
    col.write_bytes(store.path(spec(name), stem, ".json"), json.dumps(doc, ensure_ascii=False).encode())


def jobs(store, name):
    return col.jobs_of(spec(name), store, {s.name: s for s in specs()})


def answer(job, doc):
    return col.request(job, KEY, lambda url: json.dumps(doc, ensure_ascii=False).encode())


@pytest.mark.parametrize("doc,pages", [
    ({"lstrmAISearch": {"검색결과개수": "250", "법령용어": [{"id": str(i)} for i in range(100)]}}, 3),
    ({"LawSearch": {"totalCnt": "2719", "law": [{"id": str(i)} for i in range(2719)]}}, 1),   # display ignored
    ({"LawSearch": {"totalCnt": "150", "law": [{"id": str(i)} for i in range(100)]}}, 2),
])
def test_page_count(doc, pages):
    first = col.list_job(spec("lawList"), "", {})
    assert len(col.later_pages(first, json.dumps(doc, ensure_ascii=False))) == pages - 1


def test_bodies_are_asked_with_the_fields_of_the_list_rows(tmp_path):
    store = col.Store(tmp_path, tmp_path)
    put(store, "elawList", {"LawSearch": {"law": [{"법령일련번호": "7", "법령명영문": "SAMPLE ACT"}]}})
    put(store, "lstrmList", {"LsTrmSearch": {"lstrm": [{"법령용어명": "가", "법령용어ID": "11,12"}]}})
    put(store, "lstrmAI", {"lstrmAISearch": {"법령용어": [
        {"법령용어명": "나", "용어간관계링크": "/DRF/lawService.do?OC=&target=lstrmRlt&type=XML&MST=99"}]}})
    assert jobs(store, "elaw")[0].params["MST"] == "7"
    assert jobs(store, "lstrm")[0].params["trmSeqs"] == "11,12"
    assert jobs(store, "lstrmRlt")[0].params["MST"] == "99"
    assert jobs(store, "lstrmRltJo")[0].params["query"] == "나"


def test_english_body_is_not_a_refusal_and_no_match_is_an_answer():
    job = col.body_job(spec("elaw"), ("7",))
    assert answer(job, {"Law": {"JoSection": {"Jo": []}}})[1] == ".json"
    none = {"Law": "일치하는 법령이 없습니다."}
    assert answer(job, none)[1] == ".json"                       # an answer, cached; the ledger says no_match
    assert answer(col.term_job(spec("lstrm"), "11,12"), none)[1] == ".json"
    assert answer(col.law_job(spec("lsRlt"), {"uid": "L1", "law_id": "1", "mst": "2"}), none)[1] == ".json"


def test_attachment_links_keep_path_and_gubun():
    row = {"별표서식파일링크": "/LSW/flDownload.do?gubun=ELIS&flSeq=5&flNm=\"x\"",
           "별표첨부파일명": "http://www.law.go.kr/flDownload.do?gubun=ELIS&flSeq=6&flNm=y",
           "첨부파일링크": ["http://law.go.kr/flDownload.do?flSeq=5"], "별표명": "x"}
    assert list(col.file_links(row)) == [
        ("ELIS-5", "https://www.law.go.kr/LSW/flDownload.do?gubun=ELIS&flSeq=5"),
        ("ELIS-6", "https://www.law.go.kr/flDownload.do?gubun=ELIS&flSeq=6"),
        ("5", "https://www.law.go.kr/flDownload.do?flSeq=5")]


def test_months_and_names_only(tmp_path):
    import datetime as dt
    m = col.jobs_of(spec("lsJoHstInf"), col.Store(tmp_path, tmp_path), {}, dt.date(2000, 3, 15))
    assert [(j.params["fromRegDt"], j.params["toRegDt"]) for j in m] == [("20000201", "20000229"),
                                                                         ("20000101", "20000131")]
    assert [s.name for s in col.select("elawList", specs())] == ["elawList"]
    assert spec("elawList").stage == 1


# ── dashboard ────────────────────────────────────────────────────────────────────────────────────────

SGR = re.compile(r"\x1b\[[0-9;?]*m")


def test_every_stage_is_described():
    assert {s.stage for s in specs()} <= set(STAGES)


def test_cause_keys():
    assert col.cause_key(col.Fail("network", "HTTPError: HTTP Error 429: Too Many", True)) == "http-429"
    assert col.cause_key(col.Fail("network", "HTTPError: HTTP Error 503: x", True)) == "http-5xx"
    assert col.cause_key(col.Fail("network", "URLError: <urlopen error timed out>", True)) == "timeout"
    assert col.cause_key(col.Fail("network", "ConnectionResetError: reset", True)) == "connection"
    assert col.cause_key(col.Fail("refused", "인증키 검증에 실패")) == "refused-key"
    assert col.cause_key(col.Fail("quota", "x")) == "quota"


def test_dashboard_at_every_size_without_the_key(tmp_path):
    calls = []
    base = fake(calls, fail=("lsStmd",))
    n = [0]

    def get(url):
        n[0] += 1
        if n[0] % 17 == 0:
            raise urllib.error.HTTPError(url.replace(KEY, "K"), 429, "Too Many Requests", {}, None)
        if n[0] % 23 == 0:
            raise TimeoutError(f"timed out {url}")
        return base(url)

    everything = specs()
    store = col.Store(tmp_path / "cache", tmp_path)
    c = col.Collector(store, col.select("lsStmd,lsRlt,lsDelegated", everything), {s.name: s for s in everything},
                      KEY, get, workers=4, gap=0, retries=1)
    col.BACKOFF, saved_backoff = (0.0,), col.BACKOFF
    try:
        c.disk = dashkit.DiskScan(store.root)
        c.run(["x"])
        c.disk.poke((c.bytes_run, c.ok))
        c.disk.thread.join(10)
    finally:
        col.BACKOFF = saved_backoff
    c.log("한글 메시지 " + "가" * 80)
    snap = col.snapshot(c)
    assert snap["causes"] and {"http-429", "timeout", "refused"} <= set(snap["net"]["causes"])
    assert snap["disk"]["bytes"] and snap["all"]["saved"] == c.ok
    for glyphs in dashkit.GLYPHS:
        for help_on in (False, True):
            ui = {**dash.default_ui(), "glyphs": glyphs, "help": help_on}
            for cols, rows in ((80, 24), (120, 40), (200, 60), (60, 16), (40, 10)):
                lines = col.screen(c, cols, rows, ui)
                assert len(lines) == rows
                assert all(dashkit.dw(SGR.sub("", x)) == cols - 1 for x in lines), (glyphs, cols, rows)
                assert not any(KEY in x for x in lines)
    big = "\n".join(SGR.sub("", x) for x in col.screen(c, 200, 60, dash.default_ui()))
    for word in ("lsStmd", "dropped", "refused", "http-429", "latency", "projected", "free", "workers", "stages"):
        assert word in big, word


def test_skip_key_needs_two_presses(tmp_path):
    everything = specs()
    store = col.Store(tmp_path / "cache", tmp_path)
    c = col.Collector(store, col.select("lsStmd,lsRlt", everything), {s.name: s for s in everything}, KEY,
                      fake([]), workers=2, gap=0, retries=0)
    board = dash.LawgoDashboard("ascii", False, console=dashkit.Console(io.StringIO()))
    board.ui["sel_name"] = "lsRlt"
    board.handle_key("s", c)
    assert not c.skipped
    board.handle_key("s", c)
    assert c.skipped == {"lsRlt"}
    c.run(["x"])
    assert c.stats["lsRlt"]["skipped"] == 150 and c.stats["lsRlt"]["saved"] == 0
    assert c.stats["lsStmd"]["saved"] == 150
    man = json.loads((store.root / "_manifests" / "lsStmd.json").read_text(encoding="utf-8"))
    assert man["last_run"]["skipped"] == 0
    board.handle_key("+", c)
    board.handle_key("]", c)
    assert c.n_workers == 3 and c.gap == 0.05


def test_no_match_is_cached_and_never_trips_a_guard(tmp_path):
    """admrulOldAndNew and lstrm answered "no match" for thousands of ids and were dropped for it."""
    none = json.dumps({"Law": "일치하는 법령이 없습니다."}, ensure_ascii=False).encode()
    store = col.Store(tmp_path / "cache", tmp_path)
    rows = [{"법령일련번호": str(i), "법령명영문": f"A{i}"} for i in range(300)]
    put(store, "elawList", {"LawSearch": {"law": rows}})

    def get(url):
        return none if "target=elaw&" in url or "target=elaw" in url.split("?")[1].split("&") else fake([])(url)

    everything = specs()
    store = col.Store(tmp_path / "cache", tmp_path)
    c = col.Collector(store, col.select("elaw", everything), {s.name: s for s in everything}, KEY, get, workers=4,
                      gap=0, retries=0)
    c.run(["x"])
    s = c.stats["elaw"]
    assert c.reason == "finished" and s["saved"] == 300 and s["nomatch"] == 300
    assert s["failed"] == 0 and s["dropped"] == 0 and c.failed == 0 and c.row == 0
    assert any("first 100 answers are all 'no match'" in line for line in c.logs)        # a warning only
    assert len(store.stems("elaw")) == 300 and not col.dropped(s)


# ── LG1: the failure ledger, retry options, a drop clears the queue once, frames keep their rate ─────

from lawlean.llmops import lawgo_ledger as ledger_mod  # noqa: E402

NONE = json.dumps({"Law": "일치하는 법령이 없습니다."}, ensure_ascii=False).encode()
OK = json.dumps({"Law": {"JoSection": {"Jo": []}}}).encode()


def elaw_cache(tmp_path, n):
    store = col.Store(tmp_path / "cache", tmp_path)
    rows = [{"법령일련번호": str(i), "법령명영문": f"A{i}"} for i in range(n)]
    put(store, "elawList", {"LawSearch": {"law": rows}})
    return col.Store(tmp_path / "cache", tmp_path)


def elaw_run(tmp_path, n, get, console=None, **kw):
    everything = specs()
    store = elaw_cache(tmp_path, n)
    kw = {"workers": 4, "gap": 0, "retries": 0, **kw}
    c = col.Collector(store, col.select("elaw", everything), {s.name: s for s in everything}, KEY, get, **kw)
    c.run(["x"], console)
    return c, store


def rows_of(store):
    return ledger_mod.ledger(store.root, "elaw")


def test_ledger_has_every_status_and_sorted_plain_text(tmp_path):
    def get(url):
        i = int(re.search(r"MST=(\d+)", url)[1])
        return {0: OK, 1: NONE, 2: b"{}"}[i % 3]
    c, store = elaw_run(tmp_path, 9, get)
    rows = rows_of(store)
    assert {r["status"] for r in rows.values()} == {"answered", "no_match", "failed"}
    assert rows["0"]["status"] == "answered" and rows["1"]["status"] == "no_match"
    assert rows["2"] == {"item": "2", "status": "failed", "cause": "empty", "attempts": 1, "failures": 1,
                         "first": rows["2"]["first"], "last": rows["2"]["first"]}
    text = (store.root / "_ledger" / "elaw.jsonl").read_text(encoding="utf-8")
    items = [json.loads(x)["item"] for x in text.splitlines()]
    assert items == sorted(items) and KEY not in text and "http" not in text and "\\" not in text
    state = lambda item: ledger_mod.item_state(store.root, "elaw", item)        # noqa: E731
    assert [state("0"), state("1"), state("2"), state("999")] == ["answered", "no_match", "failed", "not_requested"]


def test_permanent_failures_are_known_and_retry_options_bring_them_back(tmp_path):
    seen = []
    c, store = elaw_run(tmp_path, 300, lambda url: seen.append(url) or b"{}")           # empty: permanent
    assert c.asked == 300 and c.stats["elaw"]["failed"] == 300
    again = []
    c2, _ = elaw_run(tmp_path, 300, lambda url: again.append(url) or OK)
    assert again == [] and c2.stats["elaw"]["known"] == 300 and c2.stats["elaw"]["total"] == 0
    assert any("300 known failures, not retried" in x for x in c2.logs)
    other = []
    c3, store = elaw_run(tmp_path, 300, lambda url: other.append(url) or OK, retry_failed=frozenset({"refused"}))
    assert other == [] and c3.stats["elaw"]["known"] == 300                              # another cause: still known
    c4, store = elaw_run(tmp_path, 300, lambda url: other.append(url) or OK, retry_failed=frozenset({"empty"}))
    assert len(other) == 300 and c4.stats["elaw"]["known"] == 0
    r = rows_of(store)["5"]
    assert r["status"] == "answered" and r["attempts"] == 2 and r["failures"] == 1 and r["first"]   # history kept
    assert ledger_mod.item_state(store.root, "elaw", "5") == "answered"


def test_retry_all_and_older_than(tmp_path):
    c, store = elaw_run(tmp_path, 20, lambda url: b"{}")
    path = store.root / "_ledger" / "elaw.jsonl"
    old = [dict(json.loads(x), last="2020-01-01") if i < 5 else json.loads(x)
           for i, x in enumerate(path.read_text(encoding="utf-8").splitlines())]
    path.write_text("\n".join(json.dumps(x) for x in old) + "\n", encoding="utf-8")
    got = []
    elaw_run(tmp_path, 20, lambda url: got.append(url) or OK, retry_older=30)
    assert len(got) == 5                                                                 # only the old ones
    got.clear()
    elaw_run(tmp_path, 20, lambda url: got.append(url) or OK, retry_failed=col.retry_set([]))
    assert len(got) == 15
    assert col.retry_set(None) == frozenset() and col.retry_set(["all"]) == {"*"}
    assert col.retry_set(["no-match", "empty"]) == {"no_match", "empty"}


def test_network_failures_are_retried_and_no_match_only_when_asked(tmp_path):
    def down(url):
        raise urllib.error.HTTPError(url.replace(KEY, "K"), 404, "Not Found", {}, None)
    c, store = elaw_run(tmp_path, 50, down)
    failed = {k for k, r in rows_of(store).items()}
    assert failed and {r["cause"] for r in rows_of(store).values()} == {"http-4xx"}
    got = []
    c2, _ = elaw_run(tmp_path, 50, lambda url: got.append(url) or NONE)                 # a later run asks again
    assert len(got) == 50 and c2.stats["elaw"]["known"] == 0
    assert {r["status"] for r in rows_of(store).values()} == {"no_match"}
    assert all(r["attempts"] == 2 and r["failures"] == 1 for k, r in rows_of(store).items() if k in failed)
    got.clear()
    elaw_run(tmp_path, 50, lambda url: got.append(url) or OK)
    assert got == []                                                                     # no_match is not asked again
    elaw_run(tmp_path, 50, lambda url: got.append(url) or OK, retry_failed=frozenset({"no_match"}))
    assert len(got) == 50 and {r["status"] for r in rows_of(store).values()} == {"answered"}


def test_cache_without_a_ledger_is_backfilled_with_unknown_gaps(tmp_path):
    store = elaw_cache(tmp_path, 4)
    spec_ = spec("elaw")
    col.write_bytes(store.path(spec_, "0", ".json"), OK)
    col.write_bytes(store.path(spec_, "1", ".json"), NONE)
    man = store.root / "_manifests"
    man.mkdir(parents=True, exist_ok=True)
    (man / "elaw.json").write_text(json.dumps({"failures": [{"item": "2", "cause": "refused", "message": "m"}]}),
                                   encoding="utf-8")
    got = []
    c, store = elaw_run(tmp_path, 4, lambda url: got.append(url) or OK)
    rows = rows_of(store)
    assert rows["0"]["status"] == "answered" and rows["0"]["attempts"] == 0 and rows["0"]["first"] == ""
    assert rows["1"]["status"] == "no_match"
    assert len(got) == 0 + 1 and rows["3"]["attempts"] == 1                             # "2" is a known failure
    assert rows["2"]["status"] == "failed" and rows["2"]["cause"] == "refused" and rows["2"]["attempts"] == 0


def test_a_drop_clears_the_queue_in_one_pass_and_workers_never_see_it(tmp_path):
    popped = []

    class Watch(col.collections.deque):
        def popleft(self):
            job = super().popleft()
            popped.append(job.stem)
            return job
    everything = specs()
    store = elaw_cache(tmp_path, 5000)
    c = col.Collector(store, col.select("elaw", everything), {s.name: s for s in everything}, KEY, lambda u: b"x",
                      workers=1, gap=0, retries=0)
    c.queue = Watch()
    c.build_stage(c.chosen[-1].stage)
    s = c.stats["elaw"]
    assert len(c.queue) == 5000 and s["dropped"] == 0
    n = c.purge("elaw", "dropped")
    assert n == 5000 and not c.queue and s["dropped"] == 5000 and popped == []
    c.add([col.body_job(spec("elaw"), ("90000",))])                                     # a late job: counted at once
    assert not c.queue and c.purge("elaw", "dropped") == 0


def test_failures_are_logged_as_summaries_and_in_full_to_the_file(tmp_path):
    c, store = elaw_run(tmp_path, 500, lambda url: b"{}")
    lines = [x for x in c.logs if " fail elaw" in x]
    assert 1 <= len(lines) <= 5 and any("×" in x for x in lines)
    logs = list((store.root / "_manifests").glob("run-*.log"))
    assert len(logs) == 1
    detail = logs[0].read_text(encoding="utf-8").splitlines()
    assert len(detail) == 500 and detail[0].split("\t")[1:2] == ["elaw"] and KEY not in "\n".join(detail)


class FrameConsole:
    ui = dash.default_ui()

    def __init__(self):
        self.t = []

    def enter(self):
        pass

    leave = enter

    def keys(self):
        return []

    def handle_key(self, k, c):
        pass

    def size(self):
        return 120, 40

    def draw(self, lines):
        self.t.append(__import__("time").monotonic())


@pytest.mark.parametrize("answer,dropped_expected", [(b"{}", False), (json.dumps({"result": "x", "msg": "y"}).encode(),
                                                                       True)])
def test_twenty_thousand_failures_do_not_freeze_the_screen(tmp_path, answer, dropped_expected):
    """20,000 items that fail at once (the restart after a bad run). Nothing here depends on the clock: the run
    must end (a frozen screen means workers that never let the main loop through), the screen is drawn at the
    start and at the end, every item is accounted for, and the log stays one line per cause."""
    con = FrameConsole()
    c, store = elaw_run(tmp_path, 20000, lambda url: answer, console=con, workers=32)
    assert len(con.t) >= 2
    s = c.stats["elaw"]
    assert s["failed"] + s["dropped"] == 20000
    if dropped_expected:                  # a target that never answers is dropped after a few failures in a row
        assert s["dropped"] > 0 and s["failed"] < 20000
    else:
        assert s["dropped"] == 0
    assert len([x for x in c.logs if " fail elaw" in x]) < 50


def test_skipped_items_are_not_failures_in_the_ledger(tmp_path):
    everything = specs()
    store = col.Store(tmp_path / "cache", tmp_path)
    c = col.Collector(store, col.select("lsStmd,lsRlt", everything), {s.name: s for s in everything}, KEY,
                      fake([]), workers=2, gap=0, retries=0)
    c.skipped.add("lsRlt")                                   # the dashboard's s key
    c.run(["x"])
    assert c.stats["lsRlt"]["skipped"] == 150
    assert ledger_mod.ledger(store.root, "lsRlt") == {}
    assert ledger_mod.item_state(store.root, "lsRlt", "L000001-1001") == "not_requested"
    assert len(ledger_mod.ledger(store.root, "lsStmd")) == 150
    c2, _ = run(tmp_path, "lsRlt", [])                       # next run: they come back, none known as failed
    assert c2.stats["lsRlt"]["saved"] == 150 and c2.stats["lsRlt"]["known"] == 0
