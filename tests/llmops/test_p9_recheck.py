# SPDX-License-Identifier: Apache-2.0
"""The sym/p9 check as a whole with a fake client: first run, recheck, interruption, joint cap, sheets and count."""
import csv
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsheet as SH
from lawlean.llmops import second_ask

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = load("irb_fixtures", Path(__file__).with_name("test_irbatch.py"))
S = load("ir_batch_recheck_test", ROOT / "scripts" / "ir_batch.py")
TEXT = "신고하여야 한다. 다만, 긴급한 경우는 제외한다."
KEYS = [f"L000001.A{i}" for i in range(1, 7)]


def build(keys):
    return {k: dict(T.built(k), text=TEXT, packet=f"조문 {k}\n[규범 슬롯]\n  N1", slots=[{"slot": "N1", "unit": k, "hint": "obligation"}])
            for k in keys}


def changed(slot="N1", quote="긴급한 경우는 제외한다", cond="갑(x) ∧ ¬긴급(x)"):
    norm = dict(T.good()["norms"][0], cond=cond)
    return {"findings": [{"slot": slot, "type": "proviso", "quote": quote, "what": "단서"}], "norms": [norm],
            "vocab": [{"name": "긴급", "arity": 1, "kind": "prim"}]}


class Mock(T.Mock):
    """First requests answered as the fixtures do; a recheck request by `again[key]`, one entry per send."""

    def __init__(self, plan=None, again=None, interrupt=False):
        super().__init__(plan)
        self.again, self.interrupt = again or {}, interrupt

    def status(self, bid):
        if self.interrupt:
            self.interrupt = False
            raise KeyboardInterrupt
        return super().status(bid)

    def download(self, bid, path):
        if "[첫 답]" not in self.batches[bid][0][1]["messages"][0]["content"]:
            return super().download(bid, path)
        lines = []
        for cid, params in self.batches[bid]:
            key = params["messages"][0]["content"].split("조문 ")[1].split()[0]
            todo = self.again.get(key) or []
            got = todo.pop(0) if todo else {"findings": []}
            msg = {"model": params["model"], "stop_reason": "end_turn",
                   "content": [{"type": "text", "text": json.dumps(got, ensure_ascii=False)}],
                   "usage": {"input_tokens": 1000, "cache_read_input_tokens": 6000, "output_tokens": 500}}
            lines.append({"custom_id": cid, "result": {"type": "succeeded", "message": msg}})
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
        return Path(path)


def new(out, name, keys, **over):
    cfg = dict(T.CFG, canary_requests=2, part_requests=4, prompt_version="sym/p9", joint_runs=["first", "again"],
               graph="none", **over)
    (out / name).mkdir(parents=True)
    IB.init(out / name, cfg, ROOT / "prompts", [(k, "L000001", 1) for k in keys], [])
    return IB.Run(out / name, ROOT / "prompts")


def go(run, client, builder, cap=5.0):
    return run.drive(1, builder, T.trial, cap, client=client, approved=True, say=lambda m: None)


def whole(tmp_path, monkeypatch, again, keys=KEYS, interrupt=False):
    first = new(tmp_path, "first", KEYS, fresh_resends=1)
    mock = Mock({KEYS[0]: ["bad", "bad", "good"]}, again, interrupt)
    if interrupt:                                        # stopped while a batch is processed, then the same command
        with pytest.raises(KeyboardInterrupt):
            go(first, mock, build)
        first = IB.Run(tmp_path / "first", ROOT / "prompts")
    assert go(first, mock, build) == "done"
    second = new(tmp_path, "again", keys, recheck_of="first", recheck_prompt="task_sym_recheck_v1.md")
    monkeypatch.setattr(S, "Builder", lambda *a: SimpleNamespace(sym=SimpleNamespace(trial=T.trial)))
    builder = S.builder_of(second)
    assert go(second, mock, builder) == "done"
    return first, second, mock


def test_the_whole_way(tmp_path, monkeypatch):
    again = {KEYS[1]: [changed()],                                            # taken over
             KEYS[2]: [changed(quote="없는 말"), changed(quote="없는 말")],      # bad quote twice: dropped, nothing taken
             KEYS[3]: [{"findings": [], "norms": [dict(T.good()["norms"][0], cond="딴(x)")]}],   # no finding: ignored
             KEYS[4]: [changed(cond="없는술어(x) ∧"), changed(cond="없는술어(x) ∧")]}             # fails twice
    first, second, mock = whole(tmp_path, monkeypatch, again, interrupt=True)
    assert [r["phase"] for r in first.progress()[KEYS[0]]["rows"]] == ["first", "repair", "fresh"]
    last = {k: s["rows"][-1] for k, s in second.progress().items()}
    sent = [p["messages"][0]["content"] for _, p in mock.sent if "[첫 답]" in p["messages"][0]["content"]]
    assert len(sent) == 8 and all("조문 " in s for s in sent)                  # six, and two repairs
    assert last[KEYS[1]]["changed"] == ["N1"] and "긴급" in last[KEYS[1]]["answer"]["norms"][0]["cond"]
    assert first.progress()[KEYS[1]]["rows"][-1]["answer"]["norms"][0]["cond"] == "갑(x)"       # both kept
    assert last[KEYS[2]]["status"] == "accepted" and last[KEYS[2]]["changed"] == [] and last[KEYS[2]]["dropped"]
    assert last[KEYS[3]]["ignored_changes"] == ["norm N1"] and last[KEYS[3]]["changed"] == []
    assert last[KEYS[4]]["status"] == "rejected" and "answer" not in last[KEYS[4]] and last[KEYS[4]]["raw"]
    q = second.quality()["tranche1"]
    assert q["recheck_failed_first_answer_stands"] == 1 and q["recheck_changed_articles"] == 1
    assert q["finding_proviso"] == 1 and q["findings_dropped"] == 1 and q["changes_ignored"] == 2          # one without a finding, one with a bad quote

    # both versions on three sheets: one version per reader and article, the changed slot read twice
    sheets, sealed = SH.paired_sheets(first, second, KEYS, "s", shared=2)
    seen = {}
    for who, k, version, n, role in sealed["cells"]:
        assert seen.setdefault((who, k), version) == version
    assert sealed["differing"] == {KEYS[1]: ["N1"]} and sealed["recheck_not_used"] == [KEYS[4]]
    assert len({v for (w, k), v in seen.items() if k == KEYS[1]}) == 2
    filled = {}
    for who, got in sheets.items():
        rows = list(csv.DictReader(io.StringIO(got["verdicts"]), delimiter="\t"))
        assert "recheck" not in got["sheet"].lower()
        for r in rows:
            wrong = r["key"] == KEYS[1] and seen[(who, r["key"])] == "F"      # the first version lacks the proviso
            r.update(kind="right", who="right", verdict="small_gap" if wrong else "complete",
                     condition="lost" if wrong else "kept", severity="severe" if wrong else "",
                     origin="model" if wrong else "")
        p = tmp_path / f"verdicts_{who}.tsv"
        p.write_text("\n".join(["\t".join(SH.FULL_COLUMNS), *("\t".join(r[c] or "" for c in SH.FULL_COLUMNS) for r in rows)])
                     + "\n", encoding="utf-8")
        filled[who] = SH.verdicts(p, sealed["expected"][who])
    got = SH.paired_counts(sealed, filled)
    assert got["F"]["rows"] == got["R"]["rows"] == 6
    assert (got["F"]["faulty_rows"], got["R"]["faulty_rows"]) == (1, 0)
    assert got["paired"]["fixed"] == 1 and got["paired"]["harmed"] == 0 and got["paired"]["faulty_change"] < 0
    assert got["F"]["faulty_rows_by_origin"] == {"model": 1}


def test_the_joint_cap_counts_the_other_run(tmp_path, monkeypatch):
    first, second, mock = whole(tmp_path, monkeypatch, {})
    assert second.other_spent() == pytest.approx(first.spent()) and first.other_spent() == pytest.approx(second.spent())
    with pytest.raises(IB.Stop, match="the other run") as e:
        second.check_cap(first.spent() + second.spent() - 1e-9)
    assert e.value.code == IB.EXIT_CAP
    with pytest.raises(IB.Stop, match="one of"):
        new(tmp_path, "third", KEYS)


def test_a_recheck_of_an_unfinished_run_is_refused(tmp_path, monkeypatch):
    new(tmp_path, "first", KEYS)
    second = new(tmp_path, "again", KEYS[:2], recheck_of="first", recheck_prompt="task_sym_recheck_v1.md")
    monkeypatch.setattr(S, "Builder", lambda *a: SimpleNamespace(sym=SimpleNamespace(trial=T.trial)))
    with pytest.raises(IB.Stop, match="not finished"):
        S.builder_of(second)


def test_only_listed_slots_and_new_names_are_taken():
    req = {"slots": [{"slot": "N1"}, {"slot": "N2"}], "text": TEXT, "first": {
        "norms": [{"slot": "N1", "cond": "a"}, {"slot": "N2", "cond": "b"}], "sanctions": [{"id": "A1", "x": 1}],
        "vocab": [{"name": "갑", "def": "old"}]}}
    raw = {"findings": [{"slot": "N1", "type": "limit", "quote": "긴급한  경우는", "what": ""}],
           "norms": [{"slot": "N1", "cond": "새(x)"}, {"slot": "N2", "cond": "c"}],
           "sanctions": [{"id": "A2", "slot": "N1", "x": 2}, {"id": "A1", "slot": "N2", "x": 3}],
           "vocab": [{"name": "새", "def": "n"}, {"name": "갑", "def": "new"}]}
    errors, row = second_ask.judge(lambda m: [], raw, req, False)
    got = row["answer"]
    assert errors == [] and row["changed"] == ["N1"] and row["ignored_changes"] == ["norm N2", "sanction A1"]
    assert [n["cond"] for n in got["norms"]] == ["새(x)", "b"]
    assert got["sanctions"] == [{"id": "A1", "x": 1}, {"id": "A2", "x": 2}]
    assert got["vocab"] == [{"name": "갑", "def": "old"}, {"name": "새", "def": "n"}]
    assert second_ask.judge(lambda m: [], {"findings": []}, req, False)[1]["answer"] == req["first"]


def test_the_tracked_p9_entries_are_the_approved_scope():
    entries = json.loads((ROOT / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))
    lists = {}
    for name, tsv, n in (("sym/p9-check", "ir_p9_check.tsv", 1000), ("sym/p9-recheck", "ir_p9_recheck.tsv", 200)):
        entry = entries[name]
        rows = [ln.split("\t") for ln in (ROOT / "configs" / tsv).read_text(encoding="utf-8").splitlines()[1:]]
        lists[name] = {r[0]: r[2] for r in rows}
        assert len(lists[name]) == entry["max_articles"] == n and entry["max_usd"] == 5
        assert IB.articles_sha256(lists[name]) == entry["articles_sha256"]
        assert IB.bodies_sha256(lists[name]) == entry["bodies_sha256"]
    assert lists["sym/p9-recheck"].items() <= lists["sym/p9-check"].items()
    assert entries["sym/p9-check"]["joint_runs"] == entries["sym/p9-recheck"]["joint_runs"]
