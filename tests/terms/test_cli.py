# SPDX-License-Identifier: Apache-2.0
"""The five commands end to end on a fixture: data dir + tiny graph run + tiny holders run, with `--out` (the tool wrapper form)."""
import json
import shutil
from pathlib import Path

from lawlean.platform import tools
from lawlean.terms import cli

from .conftest import make_data, rel, treaty_rel, write_data_dir


def run(*argv):
    return cli.main(list(argv))


def holders_dir(tmp_path) -> Path:
    h = tmp_path / "holders"
    h.mkdir()
    cols = "rank\tscore\tscope\tuid_a\tholder_a\tuid_b\tholder_b\tlow_reason\n"
    (h / "candidates.tsv").write_text(cols + "1\t1\tsame_article\tL000001.A1\t재외국민\tL000001.A2\t사람\t\n"
                                      "2\t0.5\tsame_article\tL000001.A1\t외국인\tL000001.A2\t사람\t\n"
                                      "3\t0.4\tsame_article\tL000001.A1\t국민\tL000001.A2\t법인\t\n", encoding="utf-8")
    (h / "low_priority.tsv").write_text(cols + "1\t0.3\tsame_article\tL000001.A1\t국민\tL000001.A2\t사람\tpublic\n", encoding="utf-8")
    return h


def test_build_check_apply_status_lean(tmp_path, graph_dir, capsys, monkeypatch):
    monkeypatch.setattr(cli.apply_mod, "lex_keys", lambda: {"국민": "국민", "사람": "사람", "외국인": "외국인", "재외국민": "재외국민", "법인": "법인", "누구든지": "누구든지"})
    d = write_data_dir(tmp_path / "data", make_data(extra_rels=[treaty_rel("TR-6", status="statutory")]))
    b = tmp_path / "build"
    assert run("build", "--graph", str(graph_dir), "--data", str(d), "--out", str(b), "--plain") == 0
    for f in ("terms.tsv", "relations.jsonl", "closure.jsonl", "anchors.tsv", "check.json", "terms_manifest.json"):
        assert (b / f).exists(), f
    check = json.loads((b / "check.json").read_text(encoding="utf-8"))
    assert check["ok"] and check["graph_checked"]
    man = json.loads((b / "terms_manifest.json").read_text(encoding="utf-8"))
    assert man["stage"] == "terms_build" and all(len(o["sha256"]) == 64 for o in man["outputs"]) and man["inputs"][0]["sha256"]
    rows = [json.loads(l) for l in (b / "relations.jsonl").read_text(encoding="utf-8").splitlines()]
    assert next(r for r in rows if r["id"] == "TR-6")["status"] == "inferred"                    # the policy was applied to the copy
    assert any(json.loads(l)["via"] == ["TR-4", "TR-1"] for l in (b / "closure.jsonl").read_text(encoding="utf-8").splitlines())

    c = tmp_path / "check"
    assert run("check", "--run", str(b), "--graph", str(graph_dir), "--out", str(c), "--plain") == 0
    assert json.loads((c / "check.json").read_text(encoding="utf-8"))["ok"]

    a = tmp_path / "apply"
    assert run("apply", "--run", str(b), "--holders", str(holders_dir(tmp_path)), "--out", str(a), "--plain") == 0
    cand = (a / "candidates.tsv").read_text(encoding="utf-8").splitlines()
    assert len(cand) == 4 and cand[0].split("\t")[-9:] == ["terms_a", "terms_b", "rel_outcome", "rel_status", "rel_effect", "rel_ids", "rel_why", "rel_queue", "sibling_outlier"]
    outcomes = [l.split("\t")[-7] for l in cand[1:]]
    assert outcomes == ["explained_by_relation", "explained_inferred_provisional", "no_relation"]
    assert len((a / "low_priority.tsv").read_text(encoding="utf-8").splitlines()) == 2
    wl = (a / "worklist.tsv").read_text(encoding="utf-8").splitlines()
    assert wl[0].split("\t")[0] == "kind" and "국민" in wl[1]
    ec = json.loads((a / "effect_counts.json").read_text(encoding="utf-8"))
    assert ec["dropped"] == 0 and ec["candidates_total"] == 3 and (a / "README.md").exists()

    capsys.readouterr()
    assert run("status", "--run", str(b), "--json", "--plain") == 0
    st = json.loads(capsys.readouterr().out)
    assert st["terms"] == 6 and st["relations"] == 5 and st["check"]["conflicts"] == 0 and st["open"] == []

    l = tmp_path / "lean"
    assert run("lean", "--run", str(b), "--out", str(l), "--plain") == 0
    assert (l / "lean" / "Lawlean" / "Terms" / "Gen" / "Bundles.lean").exists() and (l / "lean" / "Lawlean" / "Terms" / "Gen" / "Treaty.lean").exists()


def test_build_exits_1_on_a_conflict_and_apply_refuses_such_a_run(tmp_path, graph_dir):
    d = write_data_dir(tmp_path / "data", make_data(extra_rels=[rel("TR-X", "subset", "사람", "국민", "inferred")]))
    b = tmp_path / "build"
    assert run("build", "--graph", str(graph_dir), "--data", str(d), "--out", str(b), "--plain") == 1
    assert not json.loads((b / "check.json").read_text(encoding="utf-8"))["ok"]
    assert run("apply", "--run", str(b), "--holders", str(holders_dir(tmp_path)), "--out", str(tmp_path / "a"), "--plain") == 2
    assert run("check", "--run", str(b), "--out", str(tmp_path / "c"), "--plain") == 1


def test_missing_run_is_an_error_not_a_traceback(tmp_path, capsys):
    assert run("status", "--run", str(tmp_path / "nope"), "--plain") == 2


def test_status_without_a_run_reads_the_repository_data(capsys):
    assert run("status", "--plain") == 0
    out = capsys.readouterr().out
    assert "terms 101, relations 154" in out and "TR-0059(disputed)" in out


def test_status_lines_go_to_stderr_and_plain_silences_them(tmp_path, graph_dir, capsys):
    d = write_data_dir(tmp_path / "data", make_data())
    run("build", "--graph", str(graph_dir), "--data", str(d), "--out", str(tmp_path / "b1"))
    assert "terms build:" in capsys.readouterr().err
    run("build", "--graph", str(graph_dir), "--data", str(d), "--out", str(tmp_path / "b2"), "--plain")
    assert capsys.readouterr().err == ""


def test_the_five_commands_are_registered_as_tools_with_the_options_of_the_parser():
    names = {t.name: t for t in tools.TOOLS}
    for n, sub in (("terms-build", "build"), ("terms-check", "check"), ("terms-apply", "apply"), ("terms-lean", "lean"), ("terms-status", "status")):
        t = names[n]
        assert t.target == "module:lawlean.terms.cli" and t.sub == sub and t.group == "analysis"
        spec = tools.spec_for(t)
        assert {o["dest"] for o in spec["options"]} >= {"plain"}
    assert names["terms-build"].out_flag == "out" and names["terms-status"].out_flag is None


def test_owner_review_items_are_stable_and_complete():
    from lawlean.terms import review
    from tests.terms.conftest import make_data, rel
    d = make_data(extra_rels=[rel("TR-91", "subset", "외국인", "사람", status="inferred"),
                              rel("TR-92", "subset", "사람", "외국인", status="unknown")])
    rows = [{"rank": "1", "rel_outcome": "explained_inferred_provisional", "rel_ids": "TR-91"}]
    wl = [{"kind": "term", "term_a": "A", "term_b": "", "candidates": 2, "examples": "x"}]
    items = review.collect(d, rows, [], wl)
    ids = {i["item_id"] for i in items}
    assert {"OR-TR-91-INF", "OR-TR-92-UNK", "OR-TR-91-OUT", "OR-OPEN-term:A|", "OR-CHOICE-no_equal"} <= ids
    assert ids == {i["item_id"] for i in review.collect(d, rows, [], wl)}
    assert "OR-TR-91-INF" in review.markdown(items)
