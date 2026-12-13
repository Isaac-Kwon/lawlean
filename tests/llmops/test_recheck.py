# SPDX-License-Identifier: Apache-2.0
"""13_sym_run --recheck in parallel by law group equals the in-process run. Synthetic pipeline output, no key."""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import recheck, recover  # noqa: E402

PARENT = {"L000001": "", "L000002": "L000001", "L000003": "", "L000004": ""}    # 3 groups; 000002 shares 000001's
ARTS = 4


def pipeline_out(out: Path) -> None:
    (out / "parsed").mkdir(parents=True)
    with (out / "laws.jsonl").open("w", encoding="utf-8") as fh:
        for u in PARENT:
            fh.write(json.dumps({"uid": u, "law_id": u[1:], "title": u, "kind": "법률"}, ensure_ascii=False) + "\n")
    for u in PARENT:
        arts = [{"kind": "article", "num": n, "branch": 0, "label": f"제{n}조", "title": "", "children": [],
                 "text": "사업자는 기록을 보존하여야 한다."} for n in range(1, ARTS + 1)]
        (out / "parsed" / f"{u}.json").write_text(json.dumps({"articles": arts}, ensure_ascii=False), encoding="utf-8")


def answer(group: str, declare: bool) -> dict:
    """declare=False uses the group's predicate without declaring it: valid only after an article that did."""
    name = "보존_" + group
    norm = {"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "사업자(x)", "cond": "⊤",
            "act": f"∃ e. {name}(e, x) ∧ 행위자(e,x)", "tgt": "기록", "tgt_class": "record", "obj": "기록",
            "obj_class": "record"}
    vocab = [{"name": "사업자", "arity": 1, "kind": "prim"}, {"name": name, "arity": 2, "kind": "prim"}]
    return {"vocab": vocab if declare else [], "norms": [norm], "sanctions": [], "deemings": []}


def failed_answers(path: Path) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for n in range(1, ARTS + 1):                    # laws interleaved, as a plan would
            for law in PARENT:
                group = PARENT[law] or law
                key = f"{law}.A{n}"
                ans = answer(group, declare=n == 2)     # article 1 fails: nothing declared yet in the group
                if law == "L000002" and n == 3:
                    ans["norms"] = []                   # stays failed
                fh.write(json.dumps({"key": key, "law": law, "group": "law", "try": 1, "ok": False,
                                     "errors": ["x"], "answer": ans, "final": True}, ensure_ascii=False) + "\n")


def once(tmp_path: Path, name: str, out: Path, workers: int):
    sym = recover.sym_run_module()
    ans = tmp_path / f"{name}.jsonl"
    failed_answers(ans)
    n_before = sum(1 for _ in ans.open(encoding="utf-8"))
    state = defaultdict(lambda: {"vocab": [], "norms": [], "sanctions": [], "deemings": [], "laws": set()})
    counts = recheck.run(sym, sym.Store(out), state, lambda law: PARENT[law] or law, [], ans,
                         workers=workers, min_parallel=0, say=lambda m: None)
    by_group = defaultdict(list)
    for row in [json.loads(x) for x in ans.open(encoding="utf-8")][n_before:]:
        by_group[PARENT[row["law"]] or row["law"]].append(row)
    return counts, dict(by_group), {g: {f: s[f] for f in recheck.FIELDS} for g, s in state.items()}


def test_parallel_equals_sequential(tmp_path):
    out = tmp_path / "out"
    pipeline_out(out)
    seq = once(tmp_path, "seq", out, 1)
    par = once(tmp_path, "par", out, 3)
    assert par == seq
    counts, rows, _ = seq
    assert len(counts) == 2 and counts[0] == 16 and 0 < counts[1] < 16
    # order matters: the second article declares the predicate only when the first one did not add it already
    names = [[v["name"] for v in r["part"]["vocab"]] for r in rows["L000003"]]
    assert "보존_L000003" in [n for row in names for n in row]
    assert sum(row.count("보존_L000003") for row in names) == 1
