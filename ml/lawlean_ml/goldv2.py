# SPDX-License-Identifier: Apache-2.0
"""gold v2 (PLAN_ML §4 G2, M5.5): selection, drafting requests and a review sheet.

    python -m lawlean_ml goldv2 --corpus <law corpus at the pin> --admrule <admrule-kr> --ordinance <ordinance-kr>
                                --to <out/runs> [--pool 3000]

Writes selection.jsonl, holdout_laws.jsonl (every law used by gold; never trained on), requests.jsonl (the sym/v1
prompt of each article, for whatever drafting model is chosen) and review.tsv. Drafts are not produced here: a
draft is stored as `gold_status: silver` and only a person's review changes it.

One article per law; laws of the 81-article gold set are left out. Within a law kind the hard features take turns,
rarest first, so each is covered.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from . import runs
from .bridge import Store, article_slots, ir_schema, make_uid, repo, sym_trial
from .triage import features, rule_category

QUOTAS = {"statute": 100, "decree": 70, "rule": 50, "admrule": 40, "ordinance": 40}
# hard features in turn order (rarest first); "other" = none of them
TURNS = ("deeming", "mutatis", "delegation", "sanction", "proviso", "items", "definition", "other")
SEED = "gold-v2"
SPLIT_GOLD = "eval"


def order(key: str) -> str:
    return hashlib.sha256(f"{SEED}:{key}".encode()).hexdigest()


def law_kind(kind: str) -> str:
    if kind in ("법률", "헌법"):
        return "statute"
    return "decree" if kind == "대통령령" else "rule"


def has(c: dict, turn: str) -> bool:
    f = c["features"]
    flags = {"deeming": f["deeming"], "mutatis": f["mutatis"], "delegation": f["delegation"],
             "sanction": f["sanction_sentences"], "proviso": f["provisos"], "items": f["items"],
             "definition": f["definition"]}
    return not any(flags.values()) if turn == "other" else bool(flags[turn])


def select(candidates: list[dict], quotas: dict[str, int] = QUOTAS) -> list[dict]:
    """Deterministic: round-robin over TURNS within each law kind, hash order, at most one article per law."""
    out, used = [], set()
    for kind, quota in quotas.items():
        queues = {t: iter(sorted((c for c in candidates if c["law_kind"] == kind and has(c, t)),
                                 key=lambda c: order(c["key"]))) for t in TURNS}
        got = 0
        while got < quota and queues:
            for t in list(queues):
                if got == quota:
                    break
                c = next((c for c in queues[t] if c["law"] not in used), None)
                if c is None:
                    del queues[t]
                    continue
                used.add(c["law"])
                out.append(dict(c, turn=t))
                got += 1
    return out


def candidate(kind: str, law: str, base: str, key: str, art: dict) -> dict | None:
    if art.get("deleted") or not article_slots(base, art):
        return None
    f = features(base, art)
    return {"key": key, "law": law, "law_kind": kind, "category": rule_category(f, art), "features": f,
            "title": art.get("title") or ""}


def law_candidates(corpus: Path, skip: set[str], say) -> list[dict]:
    store = Store(corpus)
    out = []
    for i, law in enumerate(sorted(store.laws), 1):
        meta = store.laws[law]
        if law in skip or meta.get("corpus", "law") != "law":
            continue
        try:
            arts = list(store.articles(law))
        except (FileNotFoundError, json.JSONDecodeError):
            continue
        for key, art in arts:
            c = candidate(law_kind(meta.get("kind") or ""), law, store.base(law), key, art)
            if c:
                out.append(c)
        if i % 1000 == 0:
            say(f"{i} laws, {len(out):,} candidate articles")
    return out


def ext_candidates(corpus: str, repo_dir: Path, pool: int, say) -> tuple[list[dict], dict[str, tuple[dict, dict]]]:
    """A hash-ordered sample of `pool` documents of admrule-kr / ordinance-kr → candidates, documents."""
    from lawlean.corpus.corpora import ADAPTERS  # needs pyyaml
    files = sorted(repo_dir.rglob("본문.md"), key=lambda f: order(f.relative_to(repo_dir).as_posix()))
    say(f"{corpus}: {len(files):,} documents, sampling {min(pool, len(files)):,}")
    out, docs = [], {}
    for f in files[:pool]:
        for info, doc in ADAPTERS[corpus](f.parent):
            uid = info["uid"]
            info["file"] = f.relative_to(repo_dir).as_posix()
            if uid in docs:
                continue
            docs[uid] = (info, doc)
            for art in doc.get("articles") or []:
                key = make_uid(uid, [("article", art["num"], art["branch"])])
                c = candidate(corpus, uid, uid, key, art)
                if c:
                    out.append(c)
    return out, docs


def ext_store(run: Path, docs: dict[str, tuple[dict, dict]], chosen: list[dict]) -> Path:
    """A minimal corpus directory of the chosen admrule / ordinance documents, readable by lawlean's Store."""
    d = run / "ext_corpus"
    (d / "parsed").mkdir(parents=True)
    rows: dict[str, list[dict]] = defaultdict(list)
    for law in sorted({c["law"] for c in chosen}):
        info, doc = docs[law]
        rows[info["corpus"]].append(info)
        (d / "parsed" / f"{law}.json").write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
    runs.write_jsonl(d / "laws.jsonl", [])          # lawlean's Store reads these documents from docs_{corpus}.jsonl
    for corpus, items in rows.items():
        runs.write_jsonl(d / f"docs_{corpus}.jsonl", items)
    return d


def requests(corpus: Path, chosen: list[dict]):
    """→ (system prompt, one request per article): the sym/v1 prompt with an empty law lexicon."""
    trial = sym_trial()
    sym_run = _sym_run()
    store = Store(corpus)
    store.filter = {c["law"] for c in chosen}
    prompts = repo() / "prompts"
    system = (prompts / "system_base.md").read_text(encoding="utf-8")
    tmpl = (prompts / "task_sym.md").read_text(encoding="utf-8")
    from lawlean.corpus import slots as slots_mod
    arts: dict[str, dict] = {}
    for c in chosen:
        law = c["law"]
        if law not in arts:
            arts[law] = dict(store.articles(law))
        art = arts[law][c["key"]]
        packet = store.article_packet(law, c["key"], art) + "\n" + \
            slots_mod.render(article_slots(store.base(law), art)) + \
            "\n[규칙 분해 힌트 — 술어마다 한 절. 규칙판정이 붙은 슬롯은 skip 으로]\n" + sym_run.hints(art)[0]
        yield system, {"key": c["key"], "user": tmpl.replace("{lexicon}", trial.lexicon_text([]))
                       .replace("{packet}", packet)}


_SYM_RUN: list = []


def _sym_run():
    if not _SYM_RUN:
        import importlib.util
        spec = importlib.util.spec_from_file_location("lawlean_sym_run", repo() / "scripts" / "13_sym_run.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _SYM_RUN.append(m)
    return _SYM_RUN[0]


def review_sheet(chosen: list[dict]) -> str:
    cols = ["key", "law_kind", "category", "turn", "title", "gold_status", "reviewer", "verdict", "notes"]
    lines = ["\t".join(cols)]
    for c in chosen:
        lines.append("\t".join([c["key"], c["law_kind"], c["category"], c["turn"],
                                c["title"].replace("\t", " "), "undrafted", "", "", ""]))
    return "\n".join(lines) + "\n"


def main(a) -> None:
    import sys
    import time
    t0 = time.time()

    def say(*x):
        print(f"[{time.time() - t0:6.0f}s]", *x, file=sys.stderr, flush=True)

    gold_keys = {r["key"] for r in runs.read_jsonl(repo() / "gold" / "ir.jsonl")}
    gold_keys |= {r["key"] for r in runs.read_jsonl(repo() / "gold" / "classify.jsonl")}
    gold_laws = {k.split(".")[0] for k in gold_keys}
    cands = law_candidates(a.corpus, gold_laws, say)
    docs: dict[str, dict] = {}
    for corpus, path in (("admrule", a.admrule), ("ordinance", a.ordinance)):
        found, d = ext_candidates(corpus, path, a.pool, say)
        cands += [c for c in found if c["law"] not in gold_laws]
        docs[corpus] = d
    chosen = select(cands)

    run = runs.new_run(a.to, "ml_goldv2")
    ext = [c for c in chosen if c["law_kind"] in docs]
    ext_dir = ext_store(run, {**docs["admrule"], **docs["ordinance"]}, ext)
    runs.write_jsonl(run / "selection.jsonl",
                     [dict(c, split=SPLIT_GOLD, gold_status="undrafted") for c in chosen])
    held = sorted({c["law"] for c in chosen} | gold_laws)
    runs.write_jsonl(run / "holdout_laws.jsonl", [{"law": u} for u in held])
    system, rows = "", []
    for corpus, part in ((a.corpus, [c for c in chosen if c["law_kind"] not in docs]), (ext_dir, ext)):
        for system, row in requests(corpus, part):
            rows.append(row)
    runs.write_jsonl(run / "requests.jsonl", rows)
    (run / "system.md").write_text(system, encoding="utf-8")
    (run / "review.tsv").write_text(review_sheet(chosen), encoding="utf-8")
    summary = {"selected": len(chosen), "held_out_laws": len(held), "requests": len(rows),
               "candidates": dict(Counter(c["law_kind"] for c in cands)),
               "by_kind": dict(Counter(c["law_kind"] for c in chosen)),
               "by_category": dict(Counter(c["category"] for c in chosen)),
               "with_feature": {t: sum(has(c, t) for c in chosen) for t in TURNS},
               "request_chars": sum(len(r["user"]) for r in rows)}
    (run / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    runs.write_manifest(run, "ml_goldv2", [
        runs.input_ref(a.corpus / "laws.jsonl", "pinned law corpus laws"),
        runs.input_ref(repo() / "gold" / "ir.jsonl", "gold 81 (excluded laws)"),
    ], {"quotas": QUOTAS, "turns": TURNS, "seed": SEED, "pool": a.pool,
        "pins": {"legalize-kr": "430ea6e8", "admrule-kr": "4ef02f33", "ordinance-kr": "dfb6c48b"}},
        {"sym": ir_schema()})
    print(json.dumps({"run": run.name, **summary}, ensure_ascii=False))
