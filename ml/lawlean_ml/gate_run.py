# SPDX-License-Identifier: Apache-2.0
"""Coverage gate v2 and defect checks over every mapped answer of a recovery run.

    python -m lawlean_ml gate --run <recovery run> --lawlean-out <batch corpus> --pin-laws <pinned laws.jsonl>
                              --to <out/runs> [--jobs N] [--laws L1,L2]

Reads <run>/sym_run/<name>/answers.jsonl and <run>/mismatches.tsv. Writes a new run directory:
  answers.jsonl    one row per mapped answer: the status of every check
  articles.jsonl   one row per article: its best answer, features, defect codes (input of triage groups)
  best.jsonl       the best answer of every article (input of dataset building)
  summary.json, report.md
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import runs
from .bridge import Store, ir_schema, make_uid, repo, validate, article_slots, require_unsplit
from .triage import CHECKS, features, rule_category, triage

from lawlean.lean import defects  # noqa: E402  (bridge puts lawlean on sys.path)
from lawlean.corpus.parents import load_laws  # noqa: E402

PIN_DATE = "2026-12-09"
_RANK = {"pass": 0, "deferred": 1, "fail": 2}
_NAME = re.compile(r"([0-9A-Za-z_가-힣ㆍ·]+)\(")
_STORE: list = [None]


_LETTERED = re.compile(r'"slot": ?"N\d+[a-z]"')


def read_answers(run: Path, name: str, parent_of, laws: set | None):
    """→ (group → [raw lines of recovered rows], group → [raw lines of accepted rows])."""
    mapped, accepted = defaultdict(list), defaultdict(list)
    key_law = re.compile(r'"law": "([^"]+)"')
    with (run / "sym_run" / name / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            m = key_law.search(ln, 0, 300)
            law = m.group(1) if m else json.loads(ln)["law"]
            if laws and law not in laws:
                continue
            if _LETTERED.search(ln):
                require_unsplit(json.loads(ln).get("answer"), str(run / "sym_run" / name))
            g = parent_of.get(law) or law
            # accepted rows carry "part"; recovered rows carry "recovered"
            if '"part": {' in ln:
                accepted[g].append(ln)
            elif '"recovered": "' in ln:
                mapped[g].append(ln)
    return mapped, accepted


def mapping_suspects(run: Path) -> set[tuple[str, str]]:
    """(batch, custom_id) whose article came from the index alone and disagrees with the answer."""
    out = set()
    with (run / "mismatches.tsv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            if r["mismatch"] and r["how"] == "index":
                out.add((r["batch"], r["custom_id"]))
    return out


def pin_excluded(batch_laws: Path, pin_laws: Path) -> set[str]:
    """Laws whose batch source differs from the pinned corpus (other MST, or absent from the pin)."""
    def mst(p):
        return {r["uid"]: r.get("mst") for r in runs.read_jsonl(p)}
    batch, pin = mst(batch_laws), mst(pin_laws)
    return {u for u, m in batch.items() if pin.get(u) != m}


def _init(out: str) -> None:
    _STORE[0] = Store(Path(out))


def lexicon_of(accepted_rows: list[dict]) -> dict:
    names, srcs = set(), set()
    for r in accepted_rows:
        for v in r["part"].get("vocab") or []:
            if v.get("kind") == "delegated":
                names.add(v["name"])
                srcs.add(".".join(str(v.get("src") or r["key"]).split(".")[:2]))
    return {"delegated": names, "delegated_src": srcs}


def group_job(job):
    """One law group: gate every answer, keep the best per article."""
    group, mapped, accepted = job
    store = _STORE[0]
    acc = [json.loads(ln) for ln in accepted]
    lex = lexicon_of(acc)
    ok_keys = {r["key"] for r in acc}
    arts: dict[str, dict] = {}
    rows, best = [], {}
    for ln in mapped:
        r = json.loads(ln)
        key, law, answer = r["key"], r["law"], r.get("answer")
        if law not in arts:
            try:
                arts[law] = dict(store.articles(law))
            except (FileNotFoundError, KeyError):
                arts[law] = {}
        art = arts[law].get(key)
        row = {"key": key, "law": law, "bcid": r.get("bcid"), "recovered": r.get("recovered"),
               "out_tok": r.get("out_tok"), "model": r.get("model")}
        if art is None or not isinstance(answer, dict):
            rows.append(dict(row, gate="fail", checks={}, problem="no article" if art is None else "no answer"))
            continue
        try:
            g = triage(store.base(law), art, answer, lex)
        except Exception as e:  # noqa: BLE001 — one odd answer never stops the run
            rows.append(dict(row, gate="fail", checks={}, problem=f"{type(e).__name__}: {str(e)[:120]}"))
            continue
        row.update(gate=g["gate"], axes_missing=g["axes_missing"], checks={n: c["status"] for n, c in g["checks"].items()},
                   detail={n: c["detail"][:3] for n, c in g["checks"].items() if c["status"] == "fail"})
        rows.append(row)
        rank = (_RANK[g["gate"]], sum(c["status"] == "fail" for c in g["checks"].values()),
                -int(str(r.get("bcid") or "0:").split(":")[0] or 0))
        if key not in best or rank < best[key][0]:
            best[key] = (rank, row, answer)
    articles = []
    for key, (_, row, answer) in best.items():
        law = row["law"]
        art = arts[law][key]
        f = features(store.base(law), art)
        rec = {"key": key, "law": law, "group": group, "bcid": row["bcid"], "gate": row["gate"],
               "checks": row["checks"], "axes_missing": row.get("axes_missing", 0), "features": f, "category": rule_category(f, art),
               "n_answers": sum(x["key"] == key for x in rows), "recorded_accept": key in ok_keys,
               "out_tok": row["out_tok"]}
        doc = None
        if row["checks"].get("valid") == "ok":
            d, errors = validate(answer, make_uid(store.base(law), [("article", art["num"], art["branch"])]),
                                 article_slots(store.base(law), art), store.base(law))
            if not errors:
                doc = {"key": key, "vocab": d["_new_vocab"], "norms": d["_norms"],
                       "sanctions": d["sanctions"], "deemings": d["deemings"]}
        articles.append((rec, doc, answer))
    return group, rows, articles


def base_vocab() -> list[dict]:
    out = []
    p = repo() / "vocab" / "base_terms.resolved.jsonl"
    if p.exists():
        for r in runs.read_jsonl(p):
            out.append({"name": r["name"], "arity": 1 if r.get("sig") == "P" else 2, "kind": "prim",
                        "src": r.get("src") or ""})
    pipa = repo() / "sym" / "examples" / "L011357.sym.json"
    if pipa.exists():
        out += json.loads(pipa.read_text(encoding="utf-8"))["vocab"]
    return out


def group_doc(group: str, docs: list[dict], base: dict[str, dict]) -> tuple[dict, dict[str, set]]:
    """One sym doc of the group's valid best answers, and symbol → articles that write it."""
    doc = {"law": group, "vocab": [], "norms": [], "sanctions": [], "deemings": []}
    users: dict[str, set] = defaultdict(set)
    seen = set()
    for d in sorted(docs, key=lambda d: d["key"]):
        for v in d["vocab"]:
            if v["name"] not in seen:
                seen.add(v["name"])
                doc["vocab"].append(v)
        for k in ("norms", "sanctions", "deemings"):
            doc[k] += d[k]
        for name in _NAME.findall(json.dumps([d["norms"], d["sanctions"], d["deemings"], d["vocab"]],
                                             ensure_ascii=False)):
            users[name].add(d["key"])
    for name in users:
        if name not in seen and name in base:
            seen.add(name)
            doc["vocab"].append(base[name])
    return doc, users


def attribute(finding: dict, group: str, users: dict[str, set], vocab_src: dict[str, str], known: set) -> set[str]:
    """Articles a finding belongs to."""
    at = finding["at"]
    uid = ".".join(at.split(".")[:2])
    if uid in known:
        return {uid}
    if at in users:
        return users[at] & known
    src = vocab_src.get(at)
    return {".".join(src.split(".")[:2])} & known if src else set()


def run_defects(lawlean_out: Path, docs_by_group: dict[str, list], say) -> tuple[dict, Counter, list]:
    """→ (article → [codes], code counts, findings). All catalogue codes; graph codes do not depend on answers."""
    graph = defects.load_graph(lawlean_out, say)
    base = {}
    for v in base_vocab():
        base.setdefault(v["name"], v)
    syms, meta = {}, {}
    findings = []
    subs = defaultdict(set)
    for law, m in graph.laws.items():
        subs[m.get("parent_uid") or law].add(law)
    broken = []
    for group, docs in sorted(docs_by_group.items()):
        doc, users = group_doc(group, docs, base)
        try:
            sym = defects.sym_facts(doc, graph)
            members = sorted({group} | subs.get(group, set()))
            found = defects.check_facts(defects.law_facts(group, members, graph, sym, PIN_DATE))
        except Exception as e:  # noqa: BLE001
            broken.append(f"{group}: {type(e).__name__}: {str(e)[:100]}")
            continue
        syms[group] = sym
        findings += found
        meta[group] = (users, {v["name"]: v.get("src") or "" for v in doc["vocab"]}, {d["key"] for d in docs})
    covered = {law for g in meta for law in {g} | subs.get(g, set())}
    findings += defects.corpus_checks(graph, syms, PIN_DATE, covered)
    by_article: dict[str, set] = defaultdict(set)
    for f in findings:
        g = f["law"] if f["law"] in meta else (graph.laws.get(f["law"], {}).get("parent_uid") or f["law"])
        if g in meta and defects.CATALOGUE[f["code"]][0] == "sym":
            for uid in attribute(f, g, *meta[g]):
                by_article[uid].add(f["code"])
    if broken:
        say(f"  defect check failed for {len(broken)} groups: {broken[:3]}")
    return by_article, Counter(f["code"] for f in findings), broken


def summarize(rows: list[dict], articles: list[dict], kinds: dict[str, str]) -> dict:
    def table(items):
        out: dict = {}
        for r in items:
            for bucket in (kinds.get(r["law"], "?"), "ALL"):
                t = out.setdefault(bucket, {"n": 0, "gate": Counter(), "checks": {c: Counter() for c in CHECKS}})
                t["n"] += 1
                t["gate"][r["gate"]] += 1
                for c in CHECKS:
                    t["checks"][c][r["checks"].get(c, "unchecked")] += 1
        return out
    return {"per_answer": table(rows), "per_article": table(articles)}


def report(summary: dict, codes: Counter, extra: dict) -> str:
    out = ["# Coverage gate v2 and defects (review candidates, not errors)", "",
           f"- answers {extra['answers']:,}; articles {extra['articles']:,}; mapping-suspect answers "
           f"{extra['mapping_suspect']:,}; articles of laws that differ from the pin {extra['pin_excluded_articles']:,}"
           f" ({extra['pin_excluded_laws']} laws)", ""]
    for unit, tab in summary.items():
        for kind, t in sorted(tab.items(), key=lambda kv: (kv[0] == "ALL", kv[0])):
            gate = ", ".join(f"{g} {t['gate'][g]:,} ({100 * t['gate'][g] / t['n']:.1f}%)"
                             for g in ("pass", "deferred", "fail"))
            out += [f"## {unit.replace('_', ' ')} — {kind} (n = {t['n']:,})", "", f"Gate: {gate}", "",
                    "| check | ok | fail | deferred | n/a | fail % of applicable |", "|---|---:|---:|---:|---:|---:|"]
            for c in CHECKS:
                k = t["checks"][c]
                app = k["ok"] + k["fail"] + k["deferred"]
                out.append(f"| {c} | {k['ok']:,} | {k['fail']:,} | {k['deferred']:,} | {k['n/a']:,} | "
                           f"{100 * k['fail'] / app:.1f} |" if app else f"| {c} | 0 | 0 | 0 | {k['n/a']:,} | - |")
            out.append("")
    out += ["## Defect codes (best valid answer per article, law groups assembled)", "",
            "| code | layer | defect | findings |", "|---|---|---|---:|"]
    out += [f"| {c} | {v[0]} | {v[3]} | {codes.get(c, 0):,} |" for c, v in defects.CATALOGUE.items()]
    return "\n".join(out) + "\n"


def main(a) -> None:
    t0 = time.time()

    def say(*x):
        print(f"[{time.time() - t0:6.0f}s]", *x, file=sys.stderr, flush=True)

    out = a.lawlean_out
    laws_rows = load_laws(out / "laws.jsonl")
    kinds = {r["uid"]: r.get("kind") or "?" for r in laws_rows}
    parent = {r["uid"]: r.get("parent_uid") for r in laws_rows}
    mapped, accepted = read_answers(a.run, a.name, parent, set(a.laws.split(",")) if a.laws else None)
    say(f"{sum(map(len, mapped.values())):,} mapped answers in {len(mapped):,} law groups")
    suspects = mapping_suspects(a.run)
    excluded = pin_excluded(out / "laws.jsonl", a.pin_laws)
    jobs = sorted(((g, mapped[g], accepted.get(g, [])) for g in mapped), key=lambda j: -len(j[1]))
    rows, articles, docs, best = [], [], defaultdict(list), []
    with ProcessPoolExecutor(a.jobs or None, initializer=_init, initargs=(str(out),)) as pool:
        for i, (group, grows, garts) in enumerate(pool.map(group_job, jobs, chunksize=1), 1):
            rows += grows
            for rec, doc, answer in garts:
                articles.append(rec)
                best.append({"key": rec["key"], "bcid": rec["bcid"], "answer": answer})
                if doc:
                    docs[group].append(doc)
            if i % 300 == 0:
                say(f"{i}/{len(jobs)} groups, {len(rows):,} answers")
    rows.sort(key=lambda r: (r["key"], r["bcid"] or ""))
    articles.sort(key=lambda r: r["key"])
    best.sort(key=lambda r: r["key"])
    say("defect checks")
    by_article, codes, broken = run_defects(out, docs, say)
    n_suspect = 0
    suspect_cids = {c for _, c in suspects}
    for r in rows:
        r["mapping_suspect"] = r["recovered"] == "index" and str(r["bcid"]).split(":", 1)[-1] in suspect_cids
        n_suspect += r["mapping_suspect"]
    by_bcid = {r["bcid"]: r for r in rows}
    for r in articles:
        r["defects"] = sorted(by_article.get(r["key"], ()))
        r["law_kind"] = kinds.get(r["law"], "?")
        r["pin_excluded"] = r["law"] in excluded
        r["mapping_suspect"] = bool(by_bcid.get(r["bcid"], {}).get("mapping_suspect"))

    run = runs.new_run(a.to, "ml_gate")
    runs.write_jsonl(run / "answers.jsonl", rows)
    runs.write_jsonl(run / "articles.jsonl", articles)
    runs.write_jsonl(run / "best.jsonl", best)
    extra = {"answers": len(rows), "articles": len(articles), "mapping_suspect": n_suspect,
             "pin_excluded_laws": len(excluded), "pin_excluded_articles": sum(r["pin_excluded"] for r in articles),
             "defect_groups_failed": broken, "seconds": round(time.time() - t0)}
    summary = summarize(rows, articles, kinds)
    (run / "summary.json").write_text(json.dumps({**extra, **summary, "defects": codes}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    (run / "report.md").write_text(report(summary, codes, extra), encoding="utf-8")
    runs.write_manifest(run, "ml_gate", [
        runs.input_ref(a.run / "sym_run" / a.name / "answers.jsonl", "sym answers", a.run.name),
        runs.input_ref(a.run / "manifest.json", "recovery run manifest", a.run.name),
        runs.input_ref(out / "laws.jsonl", "batch corpus laws"),
        runs.input_ref(a.pin_laws, "pinned corpus laws"),
    ], {"laws": a.laws or None, "name": a.name}, {"sym": ir_schema()})
    say(f"→ {run.name}")
    print(json.dumps({"run": run.name, **{k: v for k, v in extra.items() if k != "defect_groups_failed"}}))
