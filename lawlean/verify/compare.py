# SPDX-License-Identifier: Apache-2.0
"""Two graph runs side by side: what the newer one adds, drops or resolves differently, with seeded samples of each
kind of change for hand checking. Every changed edge is a review candidate, not an error of either run.

Edges are matched by place: a reference by (unit, offset, surface); a delegation, 준용 or attachment by (unit, kind,
surface, n-th such surface in the unit), as older graphs write no offset for them. Hand labels in
lawlean/verify/labels/compare.jsonl ({"set": "compare", "key": <row key>, "verdict": "new_right" | "old_right" |
"both_wrong" | "unclear", "note": …}) are matched to the rows and give the precision table."""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo
from lawlean.verify import core

N_SAMPLE = 20
LABELS = Path(__file__).resolve().parent / "labels" / "compare.jsonl"


def _key(e: dict, n: int) -> tuple:
    if e["kind"] == "ref":
        return ("ref", e["src"], e["start"], e["surface"])
    return (e["kind"], e["src"], e.get("via", ""), e["surface"], n)


def _value(e: dict) -> tuple:
    if e["kind"] == "ref":
        return (e.get("dst"),)
    if e["kind"] == "delegation":
        return (e.get("dst_law"), tuple(e.get("candidates") or ()))
    if e["kind"] == "mutatis":
        return (tuple(e.get("targets") or ()),)
    return (e.get("dst_law"),)


def index(graph: Path, track=lambda xs, d: xs) -> dict[tuple, dict]:
    out, seen = {}, Counter()
    for e in track(lawgo.jsonl(Path(graph) / "edges.jsonl"), f"edges of {Path(graph).name}"):
        base = (e["kind"], e["src"], e.get("via", ""), e["surface"])
        k = _key(e, seen[base])
        seen[base] += 1
        out[k] = e
    return out


def parents(graph: Path) -> dict[str, tuple[str, str]]:
    """law -> (parent, how) from law_nodes.csv (how: title | lawgo; older runs: title)."""
    import csv
    with (Path(graph) / "law_nodes.csv").open(encoding="utf-8") as fh:
        return {r["id"]: (r.get("parent") or "", r.get("parent_by") or ("title" if r.get("parent") else ""))
                for r in csv.DictReader(fh)}


def change_class(kind: str, old: dict | None, new: dict | None, laws_changed: set, amended: set) -> str:
    e = new or old
    law = core.law_of(e["src"])
    if kind == "amends":
        return "amends"
    if old is None:
        if kind == "delegation" and e.get("via") == "delegation_notice":
            return "delegation added: notice form"
        why = "law's parent changed" if law in laws_changed else "other"
        return f"{kind} added: {why}"
    if new is None:
        why = "amending act" if law in amended else "law's parent changed" if law in laws_changed else "other"
        return f"{kind} removed: {why}"
    if kind == "delegation":
        if not old.get("dst_law") and new.get("dst_law"):
            return "delegation target set: " + ("law.go.kr" if new.get("target_by") == "lawgo" else
                                                "title link" if law in laws_changed else "newest of a title")
        if old.get("dst_law") and not new.get("dst_law"):
            return "delegation target lost"
        if old.get("dst_law") != new.get("dst_law"):
            return "delegation target changed"
        return "delegation candidates changed"
    if kind == "mutatis":
        return "mutatis targets joined"
    why = "law's parent changed" if law in laws_changed else "other"
    return f"{kind} target changed: {why}"


def compare(old_graph: Path, new_graph: Path, seed: int = 0, track=lambda xs, d: xs) -> dict:
    old, new = index(old_graph, track), index(new_graph, track)
    po, pn = parents(old_graph), parents(new_graph)
    moved = {u for u in pn if pn[u][0] != po.get(u, ("", ""))[0]}
    # a statute whose parent changed: its own "법 제N조", its subordinates' references, and the delegations of the
    # parents it left or joined
    laws_changed = moved | {u for u, (p, _) in pn.items() if p in moved} | \
        {x for u in moved for x in (pn[u][0], po.get(u, ("", ""))[0]) if x}
    amended = {core.law_of(e["src"]) for e in new.values() if e["kind"] == "amends"}
    counts = {"old": Counter(e["kind"] for e in old.values()), "new": Counter(e["kind"] for e in new.values())}
    rows, classes = [], Counter()
    for k in sorted(set(old) | set(new), key=str):
        a, b = old.get(k), new.get(k)
        if a is not None and b is not None and _value(a) == _value(b):
            continue
        kind = (b or a)["kind"]
        if kind == "attachment":
            continue
        cls = change_class(kind, a, b, laws_changed, amended)
        classes[cls] += 1
        e = b or a
        row = {"key": "|".join(map(str, k)), "class": cls, "src": e["src"], "surface": e["surface"],
               "old": _value(a) if a else None, "new": _value(b) if b else None}
        if b is not None:
            for f in ("target_by", "target_level", "to", "issuer", "via"):
                if b.get(f):
                    row[f] = b[f]
        rows.append(row)
    pools = defaultdict(list)
    for r in rows:
        pools[r["class"]].append(r)
    picked = [r for c in sorted(pools) for r in random.Random(f"{seed}|{c}").sample(pools[c], min(N_SAMPLE, len(pools[c])))]
    parent_changes = Counter((po.get(u, ("", ""))[1] or "none", pn[u][1] or "none") for u in pn
                             if pn[u][0] != po.get(u, ("", ""))[0])
    return {"counts": counts, "classes": classes, "rows": rows, "picked": picked,
            "parents": {f"{a}->{b}": n for (a, b), n in sorted(parent_changes.items())}}


def attach_text(picked: list[dict], units_jsonl: Path) -> None:
    """Give each sampled row the text around its surface (a reference by its offset, others by first match)."""
    want = {r["src"] for r in picked}
    texts = {u["uid"]: u.get("text") or "" for u in lawgo.jsonl(units_jsonl) if u["uid"] in want}
    for r in picked:
        text = texts.get(r["src"], "")
        start = int(r["key"].split("|")[2]) if r["key"].startswith("ref|") else max(text.find(r["surface"]), 0)
        r["text"] = core.snippet(text, start, start + len(r["surface"]), 120) if text else ""


def read_labels(path: Path = LABELS) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {r["key"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if r.get("key")}


def report(res: dict, old: str, new: str, labels: dict) -> list[str]:
    out = [f"# Graph {new} against {old}", "",
           "Every changed edge is a review candidate, not an error of either run. Labels: hand-checked seeded "
           f"samples ({N_SAMPLE} per class), verdict new_right / old_right / both_wrong / unclear.", "",
           "## Edges by kind", "", "| kind | old | new | change |", "|---|---:|---:|---:|"]
    kinds = sorted(set(res["counts"]["old"]) | set(res["counts"]["new"]))
    for k in kinds:
        a, b = res["counts"]["old"][k], res["counts"]["new"][k]
        out.append(f"| {k} | {a} | {b} | {b - a:+d} |")
    out += ["", "## Parent links that changed", "", "| old -> new | laws |", "|---|---:|"]
    out += [f"| {k} | {n} |" for k, n in res["parents"].items()]
    out += ["", "## Changed edges by class", "",
            "| class | edges | labelled | new right | old right | both wrong | unclear |", "|---|---:|---:|---:|---:|---:|---:|"]
    by = defaultdict(Counter)
    for r in res["rows"]:
        lab = labels.get(r["key"])
        if lab:
            by[r["class"]][lab["verdict"]] += 1
    for c, n in res["classes"].most_common():
        v = by[c]
        m = sum(v.values())
        out.append(f"| {c} | {n} | {m} | {v['new_right']} | {v['old_right']} | {v['both_wrong']} | {v['unclear']} |")
    return out
