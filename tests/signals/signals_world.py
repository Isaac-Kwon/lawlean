# SPDX-License-Identifier: Apache-2.0
"""An invented graph, signal runs and outside evidence in the formats of the real stage outputs."""
import json
import random
from pathlib import Path

import interp_fixtures as fx

N_LAWS, N_ART = 30, 12


def tsv(path: Path, cols, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\t".join(cols) + "\n" + "".join("\t".join(str(r.get(c, "")) for c in cols) + "\n" for r in rows),
                    encoding="utf-8")


def world(root: Path, seed: int = 4) -> dict:
    """30 laws x 12 articles. Complexity and the interpretation count rise together; blanket delegations do not."""
    r = random.Random(seed)
    laws, units, cx, scope, dev, flagged, ia, il, own = [], [], [], [], [], [], [], {}, []
    arts = []
    for i in range(1, N_LAWS + 1):
        uid = f"L{i:06d}"
        laws.append({**fx.law(uid, f"시험법{i}"), "effective": "2099-01-01" if i == N_LAWS else "2020-01-01",
                     "ministries": ["갑부"]})
        for j in range(1, N_ART + 1):
            a = f"{uid}.A{j}"
            units.append({"uid": a, "law_uid": uid, "kind": "article", "text": f"제{j}조 본문"})
            score = r.random()
            cx.append({"uid": a, "article": a, "law_uid": uid, "deleted": 0, "force": "in_force", "score": round(score, 5)})
            count = int(score * 10 + r.random() * 3)
            if count:
                ia.append({"uid": a, "class": "few", "count": count, "level": "article", "law_uid": uid})
            il[uid] = il.get(uid, 0) + count
            arts.append(a)
            if r.random() < 0.2:
                scope.append({"article": a, "class": "blanket" if r.random() < 0.5 else "stated"})
            if r.random() < 0.1:
                dev.append({"uid": a + ".P1", "law": uid})
            if r.random() < 0.05:
                flagged.append({"src": a + ".P1", "dst": "x", "flag": "target_missing:article"})
                flagged.append({"src": a + ".P2", "dst": "y", "flag": "anaphor_article"})
        own.append({"law": uid, "n": r.randint(0, 3)})
    out = {"arts": arts, "laws": laws}
    g = root / "graph"
    fx.lines(g / "laws.jsonl", laws)
    fx.lines(g / "units.jsonl", units + [{"uid": f"L000001.A99", "law_uid": "L000001", "kind": "article", "text": "삭제 <2020. 1. 1.>"}])
    fx.lines(g / "edges.jsonl", [])
    runs = root / "out" / "runs"
    c = runs / "run-cx" / "tool"
    tsv(c / "article_metrics.complexity.tsv", ["uid", "article", "law_uid", "deleted", "force", "score"], cx)
    d = runs / "run-ds" / "tool"
    tsv(d / "delegations.scope.tsv", ["article", "class"], scope)
    b = runs / "run-bp" / "tool"
    tsv(b / "deviants.tsv", ["uid", "law"], dev)
    tsv(b / "yangbeol_deviants.tsv", ["article", "law"], [])
    v = runs / "run-vr" / "tool"
    fx.lines(v / "same_flagged.jsonl", flagged)
    t = runs / "run-tc" / "tool"
    fx.lines(t / "rows.jsonl", [{"term": "용어", "class": "differs_across_families", "law_uid": "L000001"}])
    fx.lines(t / "definitions.jsonl", [{"term": "용어", "law_uid": f"L{i:06d}", "law": "x", "definition": "d", "borrowed": False}
                                       for i in (1, 2, 3)] + [{"term": "다른", "law_uid": "L000009", "law": "x", "definition": "d", "borrowed": False}])
    e = runs / "run-ix" / "tool"
    fx.lines(e / "rows.jsonl", ia)
    fx.lines(e / "laws.jsonl", [{"uid": k, "title": "x", "count": v} for k, v in il.items()])
    ev = runs / "run-ev" / "tool"
    fx.lines(ev / "rows.jsonl", [{"uid": "L000001", "article": "제3조", "class": "substantive"},
                                 {"uid": "L000001", "article": "제4조의2", "class": "wording"},
                                 {"uid": "L000002", "article": "제1조", "class": "substantive"}])
    cache = root / "cache"
    versions = []
    for row in own:
        uid = row["law"]
        versions.append(fx.version(uid[1:], "시험", "20100101", "제정", serial=str(100 + int(uid[1:]))))
        for k in range(row["n"]):
            versions.append(fx.version(uid[1:], "시험", f"202{3 + k % 3}0615", "일부개정", serial=str(200 + k)))
        versions.append(fx.version(uid[1:], "시험", "20240101", "타법개정", serial="300"))
    fx.answer(cache, "eflawList/all.json", {"LawSearch": {"law": versions}})
    out.update(graph=g, cache=cache, runs=runs, root=root)
    return out
