# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
from interp_run import analyse, rows


def test_bodies_against_ministries(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("bodies", tmp_path, g, c)
    by = {(r["body"], r["ministry"], r["class"]): r for r in rows(dest)}
    assert by[("법제처", "", "moleg")]["interpretations"] >= 3
    assert ("보건복지부", "식품의약품안전처", "other_ministry") in by            # 식품위생법 answered by 복지부
    assert ("식품의약품안전처", "식품의약품안전처", "own_ministry") in by
    assert ("고용노동부", "고용노동부", "own_ministry") in by
    bodies = {r["body"]: r for r in rows(dest, "by_body.jsonl")}
    assert bodies["보건복지부"]["other_ministry"] >= 1 and bodies["보건복지부"]["other_share"] > 0


def test_bodies_reuse_the_index_and_current_run(tmp_path):
    from types import SimpleNamespace
    from lawlean.interp import index
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, idx = analyse("index", tmp_path / "a", g, c)
    job, dest = analyse("bodies", tmp_path / "b", g, c, index=str(idx))
    assert any(r["class"] == "own_ministry" for r in rows(dest))
    runs = tmp_path / "out" / "runs"
    (runs / "r1" / "tool").mkdir(parents=True)
    (runs / "r1" / "tool" / "cites.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "out" / "current").mkdir()
    (tmp_path / "out" / "current" / "official_interp_index.txt").write_text("r1\n", encoding="utf-8")
    a = SimpleNamespace(index=None, fields=None, runs=runs)
    assert index.use_index(a) and a.index.endswith("r1")
    b = SimpleNamespace(index=None, fields="안건명", runs=runs)
    assert not index.use_index(b)
