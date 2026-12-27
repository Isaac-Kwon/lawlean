# SPDX-License-Identifier: Apache-2.0
"""Eval harness v2: one command scores a predictions file.

    python -m lawlean_ml score <predictions.jsonl> --name NAME --lawlean-out <dir> --to <out/runs>
                               [--task sym|ir|classify] [--articles uids.txt] [--lean-dir <lawlean>/lean]
    python -m lawlean_ml baselines --lawlean-out <dir> --to <out/runs>
    python -m lawlean_ml leaderboard --runs <out/runs> --to <leaderboard.md>

Predictions: one JSON line per article, {"article": uid, "answer": {...} | null, "out_tok"?, "latency_s"?}
(the stored baselines' {"key", "result"} is read too). Every article of the article set counts; a missing answer
counts against the rates. The set is --articles, else the gold articles of the task.

sym   validation rate, coverage gate, defect findings per code, Lean compile rate (with --lean-dir), gold
      slot / norm-kind / class / name scores, grounding findings (lawlean Q2), output tokens, latency
ir    lawlean's gold metrics for the ir task, and per-slot accuracies over all gold slots
classify  category accuracy and per-label F1
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import runs
from .bridge import Store, article_slots, ir_schema, make_uid, repo, validate, require_unsplit
from .triage import CHECKS, triage

from lawlean.lean.symir import SymError, to_lean  # noqa: E402  (bridge puts lawlean on sys.path)
from lawlean.llm.categories import CATEGORIES, convert_v1  # noqa: E402
from lawlean.llm.irfmt import expand  # noqa: E402
from lawlean.quality import evalmetrics  # noqa: E402

KINDS_SKIP = {"delegation", "sanction", "deeming", "definition", "mutatis"}


def read_predictions(path: Path) -> dict[str, dict]:
    out = {}
    for r in runs.read_jsonl(path):
        key = r.get("article") or r.get("key")
        out[key] = {"answer": r["answer"] if "answer" in r else r.get("result"),
                    "out_tok": r.get("out_tok"), "latency_s": r.get("latency_s")}
    return out


def gold_rows(task: str) -> dict[str, dict]:
    return {r["key"]: r["gold"] for r in runs.read_jsonl(repo() / "gold" / f"{task}.jsonl") if r.get("labeled")}


class Articles:
    def __init__(self, out: Path) -> None:
        self.store = Store(out)
        self._cache: dict[str, dict] = {}

    def get(self, uid: str) -> tuple[str, dict] | None:
        law = uid.split(".")[0]
        if law not in self.store.laws:
            return None
        if law not in self._cache:
            try:
                self._cache[law] = dict(self.store.articles(law))
            except (FileNotFoundError, json.JSONDecodeError):
                self._cache[law] = {}
        art = self._cache[law].get(uid)
        return (self.store.base(law), art) if art else None


def quantiles(xs: list[float]) -> dict | None:
    if not xs:
        return None
    s = sorted(xs)
    return {"n": len(s), "mean": round(sum(s) / len(s), 2), "p50": s[len(s) // 2], "p90": s[int(0.9 * (len(s) - 1))]}


def _rate(k: int, n: int) -> float | None:
    return round(k / n, 4) if n else None


# ---------------------------------------------------------------- sym

def _sym13():
    spec = importlib.util.spec_from_file_location("lawlean_sym_run", repo() / "scripts" / "13_sym_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sym_gold(preds: dict, keys: list[str]) -> dict:
    """lawlean's gold scores of the sym run (13_sym_run.gold_scores), plus soft name F1 and missing articles."""
    gold = gold_rows("ir")
    rows = [{"key": k, "answer": preds[k]["answer"]} for k in keys
            if k in gold and isinstance((preds.get(k) or {}).get("answer"), dict)]
    s = _sym13().gold_scores(gold, rows)
    f1 = defaultdict(list)
    for r in rows:
        gn = (gold[r["key"]].get("ir") or {}).get("norms") or []
        require_unsplit(r["answer"], r["key"])
        an = {n.get("slot"): n for n in r["answer"].get("norms") or [] if isinstance(n, dict) and not n.get("skip")}
        for axis, field in (("target", "tgt"), ("object", "obj")):
            names = {slot: {axis: n.get(field) or []} for slot, n in an.items()}
            f1[f"{field}_f1_soft"].append(evalmetrics._soft_f1([g for g in gn if g.get("slot") in an], names, axis))
    s.update({k: round(sum(v) / len(v), 4) for k, v in f1.items() if v})
    s["gold_articles"] = sum(k in gold for k in keys)
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()}


def lean_compile(docs: dict[str, dict], lean_dir: Path, jobs: int = 8, timeout: int = 300) -> dict:
    """Each article's doc → Lean (lawlean's emitter, autofix) → `lean` against the built library of lean_dir
    (only read). → {uid: "ok" | "emit" | "fail" | "timeout"}."""
    spec = importlib.util.spec_from_file_location("lawlean_sym_lean_batch", repo() / "scripts" / "dev" / "sym_lean_batch.py")
    batch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(batch)
    lean, env = batch.lean_env(lean_dir)
    status = {}
    with tempfile.TemporaryDirectory() as tmp:
        files = {}
        for i, (uid, doc) in enumerate(sorted(docs.items())):
            try:
                text, _ = to_lean(doc, allow_dangling=True, autofix=True)
            except (SymError, KeyError, TypeError, ValueError, AttributeError, RecursionError):
                status[uid] = "emit"
                continue
            f = Path(tmp) / f"F{i}.lean"
            f.write_text(text, encoding="utf-8")
            files[uid] = f
        with ThreadPoolExecutor(jobs) as pool:
            for uid, r in zip(files, pool.map(lambda f: batch.compile_one(lean, env, f, timeout), files.values())):
                status[uid] = r["status"]
    return status


def grounding(preds: dict, keys: list[str], lawlean_out: Path) -> dict:
    """lawlean's grounding check: words of an answer found neither in the article's sources nor in the law."""
    try:
        import kiwipiepy  # noqa: F401
    except ImportError:
        return {"available": False, "why": "kiwipiepy not installed"}
    from lawlean.quality import grounding as g
    have = [k for k in keys if isinstance((preds.get(k) or {}).get("answer"), dict)]
    corpus = g.Corpus(lawlean_out, set(have))
    shared = g.base_vocab()
    law_cache = {law: g.Sources(t + shared) for law, t in corpus.law.items()}
    c: Counter = Counter()
    for k in have:
        law = law_cache.get(k.split(".")[0])
        if not law:
            continue
        found = g.check(preds[k]["answer"], g.Sources(corpus.article[k] + shared), law)
        c["articles"] += 1
        c["with_findings"] += bool(found)
        for f in found:
            c[f["where"]] += 1
    return {"available": True, "articles": c["articles"], "with_findings": c["with_findings"],
            "not_in_law": c["not_in_law"], "elsewhere_in_law": c["elsewhere_in_law"]}


def score_sym(preds: dict, keys: list[str], lawlean_out: Path, lean_dir: Path | None, jobs: int = 8,
              defects: bool = True) -> dict:
    arts = Articles(lawlean_out)
    c: Counter = Counter()
    checks = {n: Counter() for n in CHECKS}
    docs, group_docs, lean_docs = {}, defaultdict(list), {}
    for k in keys:
        found = arts.get(k)
        answer = (preds.get(k) or {}).get("answer")
        c["articles"] += 1
        c["no_article"] += found is None
        if not found or not isinstance(answer, dict):
            continue
        c["answered"] += 1
        law_id, art = found
        gate = triage(law_id, art, answer)
        c["gate_" + gate["gate"]] += 1
        for n in CHECKS:
            checks[n][gate["checks"][n]["status"]] += 1
        uid = make_uid(law_id, [("article", art["num"], art["branch"])])
        doc, errors = validate(answer, uid, article_slots(law_id, art), law_id)
        if not errors:
            c["valid"] += 1
            d = {"key": k, "vocab": doc["_new_vocab"], "norms": doc["_norms"], "sanctions": doc["sanctions"],
                 "deemings": doc["deemings"]}
            group_docs[k.split(".")[0]].append(d)
            lean_docs[k] = {"law": k.split(".")[0], "name": "prediction",
                            **{f: d[f] for f in ("vocab", "norms", "sanctions", "deemings")}}
    n = c["articles"]
    out = {"n_articles": n, "no_article": c["no_article"], "answered": _rate(c["answered"], n),
           "valid": _rate(c["valid"], n),
           "gate": {g: _rate(c["gate_" + g], n) for g in ("pass", "deferred", "fail")},
           "gate_fail_by_check": {name: v["fail"] for name, v in checks.items()}}
    if defects:
        from .gate_run import run_defects
        by_article, codes, broken = run_defects(lawlean_out, group_docs, lambda *a: None)
        out["defects"] = {"articles_with_sym_findings": len(by_article),
                          "findings": {k: v for k, v in sorted(codes.items()) if _sym_code(k)},
                          "groups_failed": len(broken)}
    if lean_dir:
        status = lean_compile(lean_docs, lean_dir, jobs)
        st = Counter(status.values())
        out["lean"] = {"compile_ok": _rate(st["ok"], n), "of_valid": _rate(st["ok"], c["valid"]), **st}
    out["gold"] = sym_gold(preds, keys)
    out["grounding"] = grounding(preds, keys, lawlean_out)
    return out


def _sym_code(code: str) -> bool:
    from lawlean.lean import defects
    return defects.CATALOGUE[code][0] == "sym"


# ---------------------------------------------------------------- ir and classify

def score_ir(preds: dict, keys: list[str], lawlean_out: Path) -> dict:
    """lawlean's gold metrics (article means), and accuracies over all gold slots."""
    arts, gold = Articles(lawlean_out), gold_rows("ir")
    per_article, slots_c = [], Counter()
    keys = [k for k in keys if k in gold]
    answered = 0
    for k in keys:
        answer = (preds.get(k) or {}).get("answer")
        found = arts.get(k)
        full = {}
        if isinstance(answer, dict) and found:
            answered += 1
            full = expand(k, answer, article_slots(*found))
        per_article.append(evalmetrics.score_gold("ir", gold[k], full, k))
        got = {n.get("slot"): n for n in full.get("norms") or [] if isinstance(n, dict)}
        for g in (gold[k].get("ir") or {}).get("norms") or []:
            r = got.get(g.get("slot")) or {}
            for axis in ("kind", "role", "addressee_class", "object_class", "target_class"):
                if g.get(axis):
                    slots_c[axis + "_n"] += 1
                    slots_c[axis] += r.get(axis) == g[axis]
    means = defaultdict(list)
    for m in per_article:
        for name, v in m.items():
            means[name].append(v)
    return {"n_articles": len(keys), "answered": _rate(answered, len(keys)),
            "per_slot": {a: _rate(slots_c[a], slots_c[a + "_n"])
                         for a in ("kind", "role", "addressee_class", "object_class", "target_class")
                         if slots_c[a + "_n"]},
            "n_slots": slots_c["kind_n"],
            "article_mean": {name: round(sum(v) / len(v), 4) for name, v in sorted(means.items())}}


def score_classify(preds: dict, keys: list[str]) -> dict:
    gold = gold_rows("classify")
    keys = [k for k in keys if k in gold]
    converted = 0
    pairs = []
    for k in keys:
        cat = ((preds.get(k) or {}).get("answer") or {}).get("category")
        if cat and cat not in CATEGORIES:     # an answer in the older category set
            cat, converted = convert_v1(cat), converted + 1
        pairs.append((gold[k]["category"], cat))
    labels = sorted({g for g, _ in pairs})
    per = {}
    for lab in labels:
        tp = sum(g == lab and p == lab for g, p in pairs)
        fp = sum(g != lab and p == lab for g, p in pairs)
        fn = sum(g == lab and p != lab for g, p in pairs)
        per[lab] = {"f1": round(2 * tp / (2 * tp + fp + fn), 4) if tp else 0.0, "support": tp + fn}
    return {"n_articles": len(keys), "category_acc": _rate(sum(g == p for g, p in pairs), len(keys)),
            "converted_from_v1": converted,
            "macro_f1": round(sum(v["f1"] for v in per.values()) / len(per), 4) if per else None, "per_label": per}


def score(predictions: Path, task: str, lawlean_out: Path, lean_dir: Path | None = None,
          articles: list[str] | None = None, jobs: int = 8) -> dict:
    preds = read_predictions(predictions)
    keys = articles or sorted(gold_rows("classify" if task == "classify" else "ir"))
    if task == "sym":
        out = score_sym(preds, keys, lawlean_out, lean_dir, jobs)
    elif task == "ir":
        out = score_ir(preds, keys, lawlean_out)
    else:
        out = score_classify(preds, keys)
    out["out_tok"] = quantiles([p["out_tok"] for k in keys if (p := preds.get(k)) and p.get("out_tok")])
    out["latency_s"] = quantiles([p["latency_s"] for k in keys if (p := preds.get(k)) and p.get("latency_s")])
    return out


def write_score(to: Path, name: str, task: str, predictions: Path, result: dict, article_set: str) -> Path:
    run = runs.new_run(to, "ml_score")
    (run / "scores.json").write_text(json.dumps(
        {"name": name, "task": task, "article_set": article_set, "sym": ir_schema() if task == "sym" else None,
         "scores": result}, ensure_ascii=False, indent=1), encoding="utf-8")
    runs.write_manifest(run, "ml_score", [runs.input_ref(predictions, "predictions")], {"name": name, "task": task})
    return run


# ---------------------------------------------------------------- baselines and leaderboard

# baseline directories made with the current gold labels and slot segmentation (gold/README.md); the others were
# made with older prompts, gold and slots: their scores are not comparable with the numbers published for them
CURRENT_BASELINES = ("haiku", "sonnet", "haiku_prompt_9b6b56b", "sonnet_prompt_9b6b56b")


def baselines(lawlean_out: Path, to: Path, say=print) -> list[Path]:
    out = []
    for d in sorted((repo() / "gold" / "baselines").iterdir()):
        for task in ("ir", "classify"):
            f = d / f"{task}.jsonl"
            if f.is_file():
                label = "gold, v1 categories mapped" if task == "classify" else \
                    "gold" if d.name in CURRENT_BASELINES else "gold, older prompt"
                out.append(write_score(to, d.name, task, f, score(f, task, lawlean_out), label))
                say(f"scored {d.name} {task}")
    return out


def _fmt(v) -> str:
    return "-" if v is None else f"{v:.3f}" if isinstance(v, float) else str(v)


def _table(title: str, cols: list[tuple[str, str]], rows: list[dict]) -> list[str]:
    def get(s, path):
        for part in path.split("."):
            s = (s or {}).get(part)
        return s
    out = [f"## {title}", "", "| name | set | " + " | ".join(c for c, _ in cols) + " |",
           "|---|---|" + "---:|" * len(cols)]
    out += [f"| {r['name']} | {r['article_set']} | " + " | ".join(_fmt(get(r["scores"], p)) for _, p in cols) + " |"
            for r in rows]
    return out + [""]


def leaderboard(runs_dir: Path) -> str:
    """Latest score per (name, task, article set) of every ml_score run."""
    latest = {}
    for d in sorted(runs_dir.glob("*-ml_score-*")):
        r = json.loads((d / "scores.json").read_text(encoding="utf-8"))
        latest[(r["task"], r["name"], r["article_set"])] = dict(r, run=d.name)
    by = defaultdict(list)
    for (task, *_), r in sorted(latest.items()):
        by[task].append(r)
    out = ["# Leaderboard", "", "Gold: lawlean gold (81 articles, machine-labelled, not reviewed by a person). "
           "Findings are review candidates, not errors.", "",
           "sym rates (answered, valid, gate, lean ok) are over every article of the set, so an unanswered article counts "
           "against them; the gold columns cover answered articles only. In rows marked as an older prompt, 0.000 can "
           "mean the prompt did not ask for that field.", ""]
    if by["sym"]:
        out += _table("sym", [("n", "n_articles"), ("answered", "answered"), ("valid", "valid"),
                              ("gate pass", "gate.pass"), ("gate fail", "gate.fail"), ("lean ok", "lean.compile_ok"),
                              ("slots aligned", "gold.slots_aligned"), ("norm kind", "gold.norm_kind"),
                              ("skip kind", "gold.skip_kind"), ("tgt class", "gold.tgt_class"),
                              ("obj class", "gold.obj_class"), ("obj F1", "gold.obj_f1_soft"),
                              ("ungrounded not in law", "grounding.not_in_law"), ("out tok p50", "out_tok.p50"),
                              ("latency p50 s", "latency_s.p50")], by["sym"])
    if by["ir"]:
        out += _table("ir (compact ir task)",
                      [("n", "n_articles"), ("slot kind", "per_slot.kind"), ("role", "per_slot.role"),
                       ("addressee class", "per_slot.addressee_class"), ("object class", "per_slot.object_class"),
                       ("target class", "per_slot.target_class"), ("category", "article_mean.category_acc"),
                       ("ref F1", "article_mean.ref_f1")], by["ir"])
    if by["classify"]:
        out += _table("classify", [("n", "n_articles"), ("accuracy", "category_acc"), ("macro F1", "macro_f1")],
                      by["classify"])
    out += ["## Runs", ""] + [f"- {r['name']} ({r['task']}): {r['run']}" for rs in by.values() for r in rs]
    return "\n".join(out) + "\n"
