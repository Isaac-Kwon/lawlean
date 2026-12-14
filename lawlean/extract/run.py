# SPDX-License-Identifier: Apache-2.0
"""The extraction run: rule records over the pinned graph run, admin-rule delegation edges, the sanction
comparison with model answers, rule-filled answer copies and the coverage gate before and after. See
scripts/extract_rules.py."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import runfiles
from lawlean.platform import runs

from . import compare, delegation, fill, gosi, mutatis, sanction, templates
from .units import Article, Laws

LABELS = Path(__file__).resolve().parent / "labels"
SAMPLE = 25
# sample round per type: raised after a rule was changed because of what its sample showed
ROUND = {t: ":2" for t in ("mutatis", "deeming_official", "list_heads", "delegations", "admrule_edges",
                           "sanction_differences")}
TYPES = ("sanctions", "mutatis", "deeming_official", "list_heads", "provisos", "delegations")
_STATE: dict = {}


def jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def write_jsonl(path: Path, rows) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def records_of(art: Article, live: list, penal: str) -> dict[str, list[dict]]:
    return {"sanctions": sanction.extract(art, live), "mutatis": mutatis.extract(art, live),
            "deeming_official": templates.deeming_official(art, penal), "list_heads": templates.list_heads(art),
            "provisos": templates.provisos(art), "delegations": delegation.extract(art)}


def law_articles(laws: Laws, parsed: Path, law_uid: str):
    """(Article, live article numbers, tree) of one law."""
    path = parsed / f"{law_uid}.json"
    if not path.exists():
        return
    doc = json.loads(path.read_text(encoding="utf-8"))
    live = [(a["num"], a["branch"]) for a in doc["articles"] if not a.get("deleted")]
    for a in doc["articles"]:
        if not a.get("deleted"):
            yield Article(laws, law_uid, a), live, a


def penal_uid(rows: list[dict]) -> str:
    return next((r["uid"] for r in rows if r["title"] == "형법"), "L001692")


# ---------- workers ----------

def init_extract(graph: str) -> None:
    rows = list(jsonl(Path(graph) / "laws.jsonl"))
    _STATE.update(laws=Laws(rows), parsed=Path(graph) / "parsed", penal=penal_uid(rows))


def extract_chunk(uids: list[str]) -> dict[str, list[dict]]:
    out: dict[str, list] = {t: [] for t in TYPES}
    for uid in uids:
        for art, live, _ in law_articles(_STATE["laws"], _STATE["parsed"], uid):
            for t, rows in records_of(art, live, _STATE["penal"]).items():
                out[t] += rows
    return out


def admrule_heads(paths: list[str]) -> list[dict]:
    return [gosi.head_of(Path(p)) for p in paths]


def init_edges(index: dict, units: str) -> None:
    _STATE.update(index=index, arts=gosi.article_texts(Path(units)))


def edge_chunk(paths: list[str]) -> list[dict]:
    return [e for p in paths for e in gosi.edges(Path(p), _STATE["index"], _STATE["arts"])]


def init_fill(corpus: str, ml: str, repo: str) -> None:
    os.environ["LAWLEAN_REPO"] = repo
    sys.dont_write_bytecode = True
    sys.path.insert(0, ml)
    from lawlean_ml import gate_run, triage
    from lawlean_ml.bridge import Store
    rows = list(jsonl(Path(corpus) / "laws.jsonl"))
    _STATE.update(triage=triage, gate=gate_run, store=Store(Path(corpus)), laws=Laws(rows),
                  parsed=Path(corpus) / "parsed", penal=penal_uid(rows))


def fill_group(accepted: list[str], rows: list[tuple]) -> list[dict]:
    """rows: (key, law, bcid, answer, failing checks) of one law group."""
    gate, triage, store = _STATE["gate"], _STATE["triage"], _STATE["store"]
    lex = gate.lexicon_of([json.loads(x) for x in accepted])
    cache: dict[str, dict] = {}
    out = []
    for key, law, bcid, answer, failing in rows:
        if law not in cache:
            cache[law] = {art.uid: (art, live, tree) for art, live, tree in
                          law_articles(_STATE["laws"], _STATE["parsed"], law)}
        hit = cache[law].get(key)
        if hit is None:
            out.append({"key": key, "law": law, "bcid": bcid, "problem": "article not found"})
            continue
        art, live, tree = hit
        rec = records_of(art, live, _STATE["penal"])
        rec = {"sanctions": rec["sanctions"], "delegation": rec["delegations"], "deeming": rec["deeming_official"],
               "mutatis": rec["mutatis"]}
        filled, added = fill.fill(answer, rec, failing)
        before = triage.triage(store.base(law), tree, answer, lex)
        after = triage.triage(store.base(law), tree, filled, lex) if any(added.values()) else before
        row = {"key": key, "law": law, "bcid": bcid, "failing": sorted(failing), "added": added,
               "before": before["gate"], "after": after["gate"],
               "checks_before": {n: c["status"] for n, c in before["checks"].items()},
               "checks_after": {n: c["status"] for n, c in after["checks"].items()},
               "detail_after": {n: c["detail"][:3] for n, c in after["checks"].items()
                                if n in failing and c["status"] == "fail"}}
        if any(added.values()):
            row.update(by="rule", rule=fill.RULE, unit=key, answer=filled)
        out.append(row)
    return out


# ---------- precision ----------

def sample_key(kind: str, r: dict) -> str:
    judged = {k: r.get(k) for k in JUDGED[kind]}
    digest = hashlib.sha1(json.dumps(judged, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:8]
    return f"{r['unit']}:{digest}"


JUDGED = {
    "sanctions": ("sorts", "amounts", "breach"),
    "mutatis": ("targets",),
    "mutatis_substitutions": ("substitutions",),
    "deeming_official": ("who", "scope_uids", "all_penal"),
    "list_heads": ("connective",),
    "provisos": ("condition",),
    "delegations": ("instrument", "what"),
    "admrule_edges": ("dst_law", "title"),
    "sanction_differences": ("difference", "rule_value", "model_value"),
}


def sample(kind: str, rows: list[dict], seed: int, n: int = SAMPLE) -> list[dict]:
    pool = [r for r in rows if r.get("status", "decided") == "decided"]
    if kind == "mutatis_substitutions":
        pool = [r for r in pool if r["substitutions"]]
    # the n smallest hashes: a change of the rule replaces only the sampled rows whose output changed or left
    def rank(r):
        return hashlib.sha1(f"{seed}:{kind}{ROUND.get(kind, '')}:{sample_key(kind, r)}".encode()).hexdigest()

    return [{"key": sample_key(kind, r), **r} for r in sorted(pool, key=rank)[:n]]


def precision(kind: str, rows: list[dict]) -> dict:
    path = LABELS / f"{kind}.jsonl"
    labels = {x["key"]: x for x in jsonl(path)} if path.exists() else {}
    judged = [labels[r["key"]]["correct"] for r in rows if r["key"] in labels and labels[r["key"]]["correct"] is not None]
    return {"sampled": len(rows), "labelled": len(judged), "correct": sum(judged),
            "precision": round(sum(judged) / len(judged), 3) if judged else None}


# ---------- phases ----------

def chunks(xs: list, n: int) -> list:
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def run(a, view) -> Path:
    to = a.to or a.out / runs.new_run_id("extract_rules")
    to.mkdir(parents=True, exist_ok=True)
    (to / "samples").mkdir(exist_ok=True)
    started = runs.now()
    counts: dict = {}
    samples: dict[str, list] = {}

    view.phase("rule records from the pinned graph")
    laws = list(jsonl(a.graph / "laws.jsonl"))
    uids = sorted((r["uid"] for r in laws), key=lambda u: u)
    tasks = [(f"{c[0]} … {c[-1]}", (c,)) for c in chunks(uids, 60)]
    parts = view.map(extract_chunk, tasks, initializer=init_extract, initargs=(str(a.graph),))
    records = {t: [r for p in parts for r in p[t]] for t in TYPES}
    for t, rows in records.items():
        write_jsonl(to / f"{t}.jsonl", rows)
        counts[t] = {"records": len(rows), "status": dict(Counter(r["status"] for r in rows)),
                     "why_undecided": dict(Counter(r["why"] for r in rows if r["status"] != "decided").most_common(12))}
        samples[t] = sample(t, [r for r in rows if r.get("type") != "sanction_joint"], a.seed)
        view.log(f"{t}: {len(rows):,}")
    samples["mutatis_substitutions"] = sample("mutatis_substitutions", records["mutatis"], a.seed)
    counts["sanctions"].update(
        by_category=dict(Counter(r.get("category") or "-" for r in records["sanctions"])),
        with_prison=sum(any(x["kind"] == "term" for x in r.get("amounts") or []) for r in records["sanctions"]),
        with_won=sum(any(x["kind"] == "won" for x in r.get("amounts") or []) for r in records["sanctions"]),
        breach_decided=sum(r.get("breach", {}).get("status") == "decided" for r in records["sanctions"]))
    counts["mutatis"]["substitution_pairs"] = sum(len(r["substitutions"]) for r in records["mutatis"])
    counts["list_heads"]["connective"] = dict(Counter(r["connective"] or "-" for r in records["list_heads"]))

    view.phase("admin-rule files")
    files = [str(p) for p in sorted(a.admrule.rglob("본문.md"))]
    got = view.map(admrule_heads, [(f"admrule {i}", (c,)) for i, c in enumerate(chunks(files, 500))])
    index = gosi.admrule_index([h for part in got for h in part])
    view.phase("admin-rule delegation edges")
    cached = [str(p) for p in sorted((a.cache / "lsDelegated").glob("*.json"))]
    got = view.map(edge_chunk, [(f"lsDelegated {i}", (c,)) for i, c in enumerate(chunks(cached, 100))],
                   initializer=init_edges, initargs=(index, str(a.graph / "units.jsonl")))
    edges = [e for part in got for e in part]
    write_jsonl(to / gosi.EDGES_FILE, edges)
    text_src = {e["src"].split(".")[0] + "." + e["src"].split(".")[1] for e in jsonl(a.graph / "edges.jsonl")
                if e["kind"] == "delegation" and "." in e["src"] and e.get("to") == "고시"}
    here = {".".join(e["src"].split(".")[:2]) for e in edges}
    counts["admrule_edges"] = {
        "edges": len(edges), "status": dict(Counter(e["status"] for e in edges)),
        "why_undecided": dict(Counter(e["why"] for e in edges if e["status"] != "decided")),
        "resolved_by": dict(Counter(e["resolved_by"] or "-" for e in edges)),
        "src_level": dict(Counter(e["src_level"] for e in edges)),
        "target_kind": dict(Counter(e["target_kind"] or "-" for e in edges).most_common(8)),
        "articles": len(here), "articles_without_text_고시_edge": len(here - text_src)}
    samples["admrule_edges"] = sample("admrule_edges", edges, a.seed)

    view.phase("sanction records against the model's")
    gate_rows = {r["key"]: r for r in jsonl(a.gate / "articles.jsonl")}
    by_article: dict[str, list] = defaultdict(list)
    for r in records["sanctions"]:
        if r["type"] == "sanction":
            by_article[r["article"]].append(r)
    diffs, compared, fill_rows = [], Counter(), defaultdict(list)
    for row in jsonl(a.gate / "best.jsonl"):
        meta = gate_rows[row["key"]]
        answer = row["answer"] or {}
        if row["key"] in by_article and not meta["pin_excluded"] and not meta["mapping_suspect"]:
            found = compare.compare(by_article[row["key"]], answer)
            compared.update(articles=1, records=len(by_article[row["key"]]),
                            records_differing=len({f["unit"] for f in found}))
            diffs += found
        failing = {n for n, s in meta["checks"].items() if s == "fail"}
        if failing and failing <= set(fill.FILLABLE):
            fill_rows[meta["group"]].append((row["key"], meta["law"], row["bcid"], answer, failing))
    write_jsonl(to / "sanction_differences.jsonl", diffs)
    counts["sanction_compare"] = {**compared, "differences": dict(Counter(d["difference"] for d in diffs))}
    samples["sanction_differences"] = sample("sanction_differences", diffs, a.seed)

    view.phase("rule-filled copies and the gate")
    accepted: dict[str, list] = defaultdict(list)
    parent = {r["uid"]: r.get("parent_uid") for r in jsonl(a.corpus / "laws.jsonl")}
    with (a.answers / "sym_run" / a.name / "answers.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if '"part": {' in line:
                law = json.loads(line)["law"]
                if (parent.get(law) or law) in fill_rows:
                    accepted[parent.get(law) or law].append(line)
    tasks = [(g, (accepted.get(g, []), fill_rows[g])) for g in sorted(fill_rows, key=lambda g: (-len(fill_rows[g]), g))]
    got = view.map(fill_group, tasks, initializer=init_fill, initargs=(str(a.corpus), str(a.ml), str(a.repo)))
    results = sorted((r for part in got for r in part), key=lambda r: r["key"])
    write_jsonl(to / "filled.jsonl", (r for r in results if "answer" in r))
    write_jsonl(to / "gate_rows.jsonl", ({k: v for k, v in r.items() if k != "answer"} for r in results))
    counts["gate_change"] = gate_change(results, gate_rows)

    for kind, rows in samples.items():
        write_jsonl(to / "samples" / f"{kind}.jsonl", rows)
    counts["precision"] = {kind: precision(kind, rows) for kind, rows in samples.items()}
    (to / "counts.json").write_text(json.dumps(counts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (to / "report.md").write_text(report(counts), encoding="utf-8")
    manifest(to, a, started)
    return to


def gate_change(results: list[dict], gate_rows: dict) -> dict:
    ok = [r for r in results if "before" in r]
    total = Counter(r["gate"] for r in gate_rows.values())
    after = Counter(total)
    for r in ok:
        after[r["before"]] -= 1
        after[r["after"]] += 1
    checks = {}
    for n in fill.FILLABLE:
        failed = [r for r in ok if r["checks_before"][n] == "fail"]
        checks[n] = {"failed": len(failed),
                     "now": dict(Counter(r["checks_after"][n] for r in failed))}
    return {"articles": len(gate_rows), "eligible": len(results), "not_found": len(results) - len(ok),
            "with_additions": sum(any(r["added"].values()) for r in ok),
            "before_differs_from_gate_run": sum(r["before"] != gate_rows[r["key"]]["gate"] for r in ok),
            "eligible_transitions": dict(Counter(f"{r['before']}->{r['after']}" for r in ok)),
            "new_failures_in_other_checks": sum(any(r["checks_after"][n] == "fail" and r["checks_before"][n] != "fail"
                                                    for n in r["checks_after"]) for r in ok),
            "gate_all_before": dict(total), "gate_all_after": dict(+after), "checks": checks}


def report(counts: dict) -> str:
    out = ["# Rule extraction (records made by rule; findings are review candidates, not errors)", ""]
    for name, value in counts.items():
        if name == "precision":
            continue
        out += [f"## {name}", "", "```json", json.dumps(value, ensure_ascii=False, indent=1), "```", ""]
    out += ["## precision on seeded samples", "", "| type | sampled | labelled | correct | precision |",
            "|---|---:|---:|---:|---:|"]
    out += [f"| {k} | {v['sampled']} | {v['labelled']} | {v['correct']} | {v['precision']} |"
            for k, v in counts["precision"].items()]
    return "\n".join(out) + "\n"


def manifest(to: Path, a, started: str) -> None:
    def ref(path: Path, run_id: str | None = None) -> dict:
        source = runfiles.real(path)                      # a view records the producing run's file
        if source != path:
            path, run_id = source, run_id and (runfiles.run_id_of(source) or run_id)
        try:
            shown = path.resolve().relative_to(a.workspace.resolve()).as_posix()
        except ValueError:
            shown = path.name
        return {"file": shown, "sha256": runs.sha256_file(path), **({"run_id": run_id} if run_id else {})}

    inputs = [ref(a.graph / f, a.graph.name) for f in ("laws.jsonl", "units.jsonl", "edges.jsonl")]
    inputs += [ref(a.gate / f, a.gate.name) for f in ("articles.jsonl", "best.jsonl")]
    inputs += [ref(a.answers / "sym_run" / a.name / "answers.jsonl", a.answers.name), ref(a.corpus / "laws.jsonl")]
    h = hashlib.sha256()
    for p in sorted((a.cache / "lsDelegated").glob("*.json")):
        h.update(f"{p.name} {runs.sha256_file(p)}\n".encode())
    inputs.append({"file": "data/collection/lawgo-api/lsDelegated/", "sha256": h.hexdigest()})

    def commit(repo: Path) -> str:
        import subprocess
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    outputs = [{"file": p.relative_to(to).as_posix(), "sha256": runs.sha256_file(p)}
               for p in sorted(to.rglob("*")) if p.is_file() and p.name != "manifest.json"]
    (to / "manifest.json").write_text(json.dumps({
        "schema": "lawlean.run/v1", "run_id": to.name, "stage": "extract_rules", "stage_id": "tool_analysis_extract_rules",
        "status": "ok", "created": started,
        "updated": runs.now(), "code_commit": commit(a.repo), "model": "",
        "params": {"command": "python scripts/extract_rules.py " + " ".join(a.argv), "seed": a.seed,
                   "profile": a.profile, "workers": a.workers, "sample": SAMPLE, "ml_commit": commit(a.ml),
                   "admrule_commit": commit(a.admrule)},
        "inputs": inputs, "outputs": outputs}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
