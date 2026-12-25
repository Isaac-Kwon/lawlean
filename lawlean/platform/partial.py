# SPDX-License-Identifier: Apache-2.0
"""LLM stages as per-law jobs: scope, partial reruns on a base run, merging, counts and model record (run.md §3.4).

The scripts are not changed. A scoped run gets only the work of its scope; records outside the scope are copied
from the base run into the work directory first, where the script treats them as finished:

* 13_sym_run: answers of the base run outside the scope, plus a plan file of those and the scoped articles
* 14_sym_axes: the answers filtered to the scope, the base run's axes outside it
* 04_llm_batch: the base run's rows outside the scope; --law / --articles restrict the calls

A merge is a run that combines scoped runs (for example one job per law) onto an optional base without new
requests. A scope is a union: an article is inside if its law is listed or it is listed itself.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lawlean.llm.store import Store

from . import atomicio, runs, stages
from .config import repo_root

SCOPED = ("04_llm_batch", "13_sym_run", "14_sym_axes")
MERGE_NOTE = "merge: "
ANSWERS = {"04_llm_batch": "llm_answers", "13_sym_run": "sym_answers", "14_sym_axes": "sym_axes"}


class ScopeError(Exception):
    pass


def law_of(key: str) -> str:
    return key.split(".")[0]


def in_scope(scope: dict | None, key: str) -> bool:
    scope = scope or {}
    return law_of(key) in scope.get("laws", ()) or key in scope.get("articles", ())


# ---------- at submit time ----------

def resolve_scope(laws_file: Path, laws: list[str], articles: list[str]) -> dict:
    """{"laws": [...], "articles": [...]} from law uids or titles and article ids (`L….A15`, or `A15` with one law)."""
    known, titles = set(), {}
    with laws_file.open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            known.add(d["uid"])
            for t in (d.get("title"), d.get("title_norm"), d.get("dir")):
                if t:
                    titles.setdefault(re.sub(r"\s", "", t), d["uid"])

    def uid(x: str) -> str:
        found = x if x in known else titles.get(re.sub(r"\s", "", x))
        if not found:
            raise ScopeError(f"law not in the input enumeration: {x}")
        return found

    law_uids = list(dict.fromkeys(uid(x) for x in laws))
    full = []
    for a in articles:
        if re.fullmatch(r"A\d+(_\d+)?", a):
            if len(law_uids) != 1:
                raise ScopeError(f"article {a} needs exactly one law, or give it as L….{a}")
            full.append(f"{law_uids[0]}.{a}")
        elif re.fullmatch(r"L\d+\.A\d+(_\d+)?", a):
            uid(law_of(a))
            full.append(a)
        else:
            raise ScopeError(f"not an article id: {a}")
    # --law next to article ids only says which law they belong to
    whole = [x for x in law_uids if not any(law_of(a) == x for a in full)]
    out = {}
    if whole:
        out["laws"] = whole
    if full:
        out["articles"] = list(dict.fromkeys(full))
    return out


def union(scopes: list[dict]) -> dict:
    out = {}
    for key in ("laws", "articles"):
        values = list(dict.fromkeys(x for s in scopes for x in s.get(key, ())))
        if values:
            out[key] = values
    return out


def check_earlier(store: runs.Store, stage: stages.Stage, run_id: str, pins: dict, what: str) -> runs.Run:
    run = store.get(run_id)
    if run.stage != stage.id:
        raise ScopeError(f"{what} {run.id} is a {run.stage} run, not {stage.id}")
    why = store.adoption_problem(run, pins)
    if why:
        raise ScopeError(f"{what} {run.id} is not usable: {why}")
    return run


def merged_ids(run: runs.Run) -> list[str]:
    note = run.m.get("note") or ""
    return note[len(MERGE_NOTE):].split(",") if note.startswith(MERGE_NOTE) else []


# ---------- in the work directory ----------

def rows_of(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass                      # a line cut off by an interrupted write
    return out


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)          # it may be a hard link to another run's file
    atomicio.write_bytes(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))


def combine(base: runs.Run | None, parts: list[runs.Run], scope: dict, rel: str) -> list[dict]:
    """Base rows outside `scope`, then each merged run's rows inside its own scope."""
    out = [r for r in rows_of(base.root / rel) if not in_scope(scope, r["key"])] if base else []
    for part in parts:
        out += [r for r in rows_of(part.root / rel) if in_scope(part.m.get("scope"), r["key"])]
    return out


def _llm_files(runs_: list[runs.Run | None], task: str) -> list[str]:
    names = {f"llm/{task}/{p.name}" for r in runs_ if r for p in (r.root / "llm" / task).glob("*.jsonl")}
    return sorted(names)


def seed(store: runs.Store, run: runs.Run, work: Path) -> None:
    """Put the carried-over records into the work directory, once per run."""
    marker = work / ".seeded"
    scope = run.m.get("scope")
    if not scope or marker.is_file() or run.stage not in SCOPED:
        return
    base = store.get(run.m["base_run"]) if run.m.get("base_run") else None
    parts = [store.get(i) for i in merged_ids(run)]
    sym = work / stages.SYM
    if run.stage == "13_sym_run":
        rows = combine(base, parts, scope, "answers.jsonl")
        write_rows(sym / "answers.jsonl", rows)
        _sym_plan(work, rows, {} if parts else scope)
    elif run.stage == "14_sym_axes":
        write_rows(sym / "answers_axes.jsonl", combine(base, parts, scope, "answers_axes.jsonl"))
        write_rows(sym / "answers.jsonl", [r for r in rows_of(sym / "answers.jsonl") if in_scope(scope, r["key"])])
    else:
        task = run.m["params"]["task"]
        for rel in _llm_files([base, *parts], task):
            write_rows(work / rel, combine(base, parts, scope, rel))
    marker.write_text("", encoding="utf-8")


def _sym_plan(work: Path, seeded: list[dict], scope: dict) -> None:
    """Finished articles (kept as they are) and the articles of the scope, grouped as 13_sym_run groups them."""
    import csv
    parent = {}
    with (work / "law_nodes.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            parent[r["id"]] = r.get("parent") or ""
    finished = list(dict.fromkeys(r["key"] for r in seeded if r.get("final")))
    store = Store(work)
    wanted: list[str] = []
    for law in scope.get("laws", ()):
        wanted += [uid for uid, art in store.articles(law) if not art["deleted"]]
    for key in scope.get("articles", ()):
        arts = dict(store.articles(law_of(key)))
        if key not in arts or arts[key]["deleted"]:
            raise ScopeError(f"no such article: {key}")
        wanted.append(key)
    lines = ["article\tlaw\tgroup"]
    for key in dict.fromkeys(finished + wanted):
        law = law_of(key)
        lines.append(f"{key}\t{law}\t{parent.get(law) or law}")
    atomicio.write_bytes(work / "scope_plan.tsv", ("\n".join(lines) + "\n").encode("utf-8"))


def argv(run: runs.Run, work: Path, args: list[str]) -> list[str]:
    """Script arguments that express the scope."""
    scope, out = run.m.get("scope"), list(args)
    if run.stage == "13_sym_run" and scope:
        out += ["--plan-file", str(work / "scope_plan.tsv")]
        if merged_ids(run) and "--sync" not in out:
            out.append("--sync")
    elif run.stage == "04_llm_batch":
        if not scope:
            if run.m["params"]["task"] != "conflict":
                out.append("--all")
        else:
            laws, articles = scope.get("laws", []), scope.get("articles", [])
            owners = list(dict.fromkeys(map(law_of, articles)))
            if articles and (laws or len(owners) > 1):
                raise ScopeError("04_llm_batch takes articles of one law per run; submit one job per law")
            for law in laws or owners:
                out += ["--law", law]
            if articles:
                out += ["--articles", ",".join(a.split(".", 1)[1] for a in articles)]
    return out


def needs_script(run: runs.Run) -> bool:
    """A merge of 04 or 14 runs is only file work (their scripts would retry failed records)."""
    return not (merged_ids(run) and run.stage in ("04_llm_batch", "14_sym_axes"))


def finish_axes(run: runs.Run, work: Path, full_answers: Path) -> None:
    """14 saw only the scoped answers: rebuild answers_with_axes.jsonl over all of them."""
    sym = work / stages.SYM
    axes = {(r["key"], n.get("slot")): n for r in rows_of(sym / "answers_axes.jsonl") for n in r.get("norms", [])}
    rows = rows_of(full_answers)
    for r in rows:
        if r.get("ok"):
            for n in r["answer"].get("norms", []):
                b = axes.get((r["key"], n.get("slot"))) if isinstance(n, dict) else None
                if b:
                    for f in ("tgt", "tgt_class", "obj", "obj_class"):
                        n.setdefault(f, b.get(f))
    write_rows(sym / "answers_with_axes.jsonl", rows)
    if not (sym / "answers_axes.jsonl").is_file():
        write_rows(sym / "answers_axes.jsonl", [])


# ---------- record ----------

def progress(stage_id: str, params: dict, work: Path) -> dict | None:
    """done/total of an LLM run from its work files."""
    sym = work / stages.SYM
    if stage_id == "13_sym_run":
        plan = sym / "plan.tsv"
        if not plan.is_file():
            return None
        total = max(0, plan.read_bytes().count(b"\n") - 1)
        final = {r["key"]: bool(r.get("ok")) for r in rows_of(sym / "answers.jsonl") if r.get("final")}
        return {"done": len(final), "total": total, "failed": sum(not v for v in final.values()), "unit": "article"}
    if stage_id == "14_sym_axes":
        return {"done": len(rows_of(sym / "answers_axes.jsonl")), "total": None, "unit": "article"}
    if stage_id == "04_llm_batch":
        rows = [r for p in (work / "llm" / params["task"]).glob("*.jsonl") for r in rows_of(p)]
        return {"done": len(rows), "total": None, "failed": sum(not r.get("ok") for r in rows), "unit": "article"}
    return None


def counts(run: runs.Run, work: Path) -> dict | None:
    sym = work / stages.SYM
    if run.stage == "13_sym_run":
        rows = [r for r in rows_of(sym / "answers.jsonl") if r.get("final")]
    elif run.stage == "14_sym_axes":
        rows = [dict(r, ok=True) for r in rows_of(sym / "answers_axes.jsonl")]
    elif run.stage == "04_llm_batch":
        rows = [r for p in (work / "llm" / run.m["params"]["task"]).glob("*.jsonl") for r in rows_of(p)]
    else:
        return None
    ok: dict[str, bool] = {}
    for r in rows:
        ok[r["key"]] = ok.get(r["key"], False) or bool(r.get("ok"))
    good = sum(ok.values())
    return {"unit": "article", "total": len(ok), "ok": good, "failed": len(ok) - good}


def model_record(run: runs.Run, work: Path, env: dict) -> dict | None:
    """The manifest `model` of an LLM run: backend, model, prompt file hashes, usage."""
    params = run.m["params"]
    if run.stage == "13_sym_run":
        log, names = work / stages.SYM / "runlog" / "sym_summary.json", ["system_base.md", "task_sym.md"]
        if params.get("candidates"):
            names.append("task_sym_candidates.md")
        if params.get("label_hints"):
            names.append("task_sym_labels.md")
    elif run.stage == "14_sym_axes":
        log, names = work / stages.SYM / "runlog" / "sym_axes_summary.json", ["system_base.md"]
    elif run.stage == "04_llm_batch":
        task = params["task"]
        log = work / "llm" / "runlog" / f"{task}_summary.json"
        names = ["system_base.md", f"task_{task}.md", f"schemas/{task}.json"]
    else:
        return None
    try:
        total = json.loads(log.read_text(encoding="utf-8"))["total"]
    except (OSError, ValueError, KeyError):
        total = {}
    backend = params.get("backend") or ("pool" if env.get("LAWLEAN_BACKENDS")
                                        else (env.get("LAWLEAN_BACKEND") or "ollama").lower())
    name = params.get("model") or "+".join(m for m in total.get("models", []) if m) or env.get("LAWLEAN_MODEL")
    files = [repo_root() / "prompts" / n for n in names]
    out = {"backend": backend, "name": name or "unknown",
           "settings": {k: v for k, v in params.items() if k not in ("backend", "model")},
           "prompt_files": [{"path": f"lawlean/prompts/{n}", "sha256": runs.sha256_file(f)}
                            for n, f in zip(names, files) if f.is_file()]}
    if total:
        out["usage"] = {k: total.get(k) or 0 for k in
                        ("requests", "prompt_tokens", "cached_prompt_tokens", "output_tokens", "cost_usd")}
    return out
