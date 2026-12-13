# SPDX-License-Identifier: Apache-2.0
"""13_sym_run --per-law and --dump-requests on a tiny synthetic pipeline output. No network, no key."""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llm.claude import Claude  # noqa: E402
from lawlean.llmops import perlaw, recover  # noqa: E402

LAWS = ["L000001", "L000002"]
TITLES = {1: "목적", 2: "의무", 3: "정의"}


def pipeline_out(out: Path) -> None:
    (out / "parsed").mkdir(parents=True)
    (out / "laws.jsonl").write_text("".join(json.dumps(
        {"uid": u, "law_id": u[1:], "title": u, "kind": "법률"}, ensure_ascii=False) + "\n" for u in LAWS), encoding="utf-8")
    for u in LAWS:
        arts = [{"kind": "article", "num": n, "branch": 0, "label": f"제{n}조", "title": t, "children": [],
                 "text": "사업자는 기록을 보존하여야 한다."} for n, t in TITLES.items()]
        (out / "parsed" / f"{u}.json").write_text(json.dumps({"articles": arts}, ensure_ascii=False), encoding="utf-8")
    terms = [{"id": f"{u}#기록", "term": "기록", "law_uid": u, "defined_in": f"{u}.A3", "article": f"{u}.A3",
              "definition_text": f"\"기록\"이란 {u} 의 장부를 말한다."} for u in LAWS]
    (out / "terms.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in terms), encoding="utf-8")
    for f in ("edges.jsonl", "term_uses.jsonl"):
        (out / f).write_text("", encoding="utf-8")
    (out / "law_edges.csv").write_text("source,target,type\n", encoding="utf-8")
    (out / "law_nodes.csv").write_text("id,parent\n" + "".join(f"{u},\n" for u in LAWS), encoding="utf-8")


def run13(out: Path, rd: Path, *extra: str) -> list[dict]:
    env = {**os.environ, "PYTHONUTF8": "1", "LAWLEAN_BACKENDS": "", "LAWLEAN_BACKEND": "", "ANTHROPIC_API_KEY": "",
           "LAWLEAN_MODEL": ""}
    dump = rd / "requests.jsonl"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "13_sym_run.py"), "--out", str(out), "--run-dir", str(rd),
                        "--scope", "all", "--backend", "anthropic", "--dump-requests", str(dump), *extra],
                       env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    return [json.loads(x) for x in dump.open(encoding="utf-8")]


def keys(*pairs):
    return [f"L00000{a}.A{b}" for a, b in pairs]


OLD_ORDER = keys((1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3))


def test_old_plan_is_unchanged_by_default(tmp_path):
    """The plan of the already submitted batches must stay regenerable: same order, same plan.tsv bytes."""
    out = tmp_path / "out"
    pipeline_out(out)
    sym = recover.sym_run_module()
    plan = recover.make_plan(sym, sym.Store(out), out, recover.Config("t", kinds="법률"))
    assert [k for k, _, _ in plan] == OLD_ORDER
    reqs = run13(out, tmp_path / "old", "--kinds", "법률")
    assert (tmp_path / "old" / "plan.tsv").read_text(encoding="utf-8") == recover.plan_text(plan)
    assert [(r["custom_id"], r["key"]) for r in reqs] == [(f"r0_{i}", k) for i, k in enumerate(OLD_ORDER)]
    assert all(len(r["params"]["system"]) == 1 for r in reqs)         # no glossary block without --per-law


def test_per_law_order_and_glossary(tmp_path):
    out = tmp_path / "out"
    pipeline_out(out)
    reqs = run13(out, tmp_path / "new", "--per-law")
    assert [r["key"] for r in reqs] == keys((1, 3), (1, 1), (1, 2), (2, 3), (2, 1), (2, 2))
    system = [r["params"]["system"] for r in reqs]
    assert all(len(s) == 2 and s[1]["cache_control"] for s in system)
    assert system[0] == system[1] == system[2] != system[3]            # one system block set per law
    assert "L000001 의 장부" in system[0][1]["text"] and "L000002" not in system[0][1]["text"]


def test_glossary_parent_and_limit():
    store = SimpleNamespace(_load_graph=lambda: None, _terms={
        "a": {"term": "갑", "law_uid": "P", "defined_in": "P.A10", "definition_text": "d" * 50},
        "b": {"term": "을", "law_uid": "P", "defined_in": "P.A2", "definition_text": None},
        "c": {"term": "병", "law_uid": "C", "defined_in": "C.A1", "definition_text": "x"}})
    g = perlaw.law_glossary(store, "C", "P")
    assert g.index("을 [") < g.index("갑 [") < g.index("병 [")        # parent first, article order
    assert "병" not in perlaw.law_glossary(store, "C", "P", limit=80)
    assert perlaw.law_glossary(store, "Z") == ""


def test_build_params_system_blocks():
    shim = SimpleNamespace(model="m", max_tokens=1, effort=None)
    assert [b["text"] for b in Claude.build_params(shim, ("a", "", "b"), "u")["system"]] == ["a", "b"]
    assert [b["text"] for b in Claude.build_params(shim, "a", "u")["system"]] == ["a"]
