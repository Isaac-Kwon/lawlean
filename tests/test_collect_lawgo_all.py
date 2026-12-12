"""scripts/collect_lawgo_all.py against a fake fetcher: no network, no real key."""
import json
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import collect_lawgo_all as col  # noqa: E402
from lawgo_catalog import specs  # noqa: E402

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
    assert len(col.screen(c, 100, 30)) == 29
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
