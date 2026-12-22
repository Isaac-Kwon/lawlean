# SPDX-License-Identifier: Apache-2.0
"""Paper-style data-and-usage record built from run manifests (`lawlean-cli runs record`).

Reads lawlean.run/v1 manifests (and, when present, lawlean.collection/v1 manifests) and reports what data went
into which run, which models and prompts were used, what was made by hand or by an agent, and what is missing.
Only whitelisted fields are copied: host, command, env, endpoint and parameter values never appear, and absolute
paths in free text are masked.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from . import runs

SCHEMA = "lawlean.record/v1"
_ABS = re.compile(r"(?:[A-Za-z]:[\\/][^\s\"']*|(?:/home|/Users|/root|/mnt|~)[/\\][^\s\"']*)")


def scrub(text) -> str:
    return _ABS.sub("<path>", str(text))


def _pointers(out: Path) -> dict[str, str]:
    found = {}
    cur = out / "current"
    if cur.is_dir():
        for p in sorted(cur.glob("*.txt")):
            found[p.stem] = p.read_text(encoding="utf-8").strip()
        for p in sorted(cur.glob("*/*.txt")):
            found[f"{p.parent.name}/{p.stem}"] = p.read_text(encoding="utf-8").strip()
    return found


def _collections(data_dir: Path | None) -> list[dict]:
    found = []
    base = data_dir / "collection" if data_dir else None
    if base and base.is_dir():
        for p in sorted(base.glob("*/manifest.json")):
            try:
                m = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(m, dict) or m.get("schema") != "lawlean.collection/v1":
                continue
            items = m.get("items") or []
            found.append({"name": m.get("name"), "version": m.get("version"), "license": m.get("license"),
                          "visibility": m.get("visibility"), "source": scrub(m["source"]) if m.get("source") else None,
                          "corpus_pins": m.get("corpus_pins") or [],
                          "items": len(items), "item_origins": dict(Counter(i.get("origin", "unrecorded") for i in items)),
                          "manifest_sha256": runs.sha256_file(p)})
    return found


def build(runs_dir: Path, data_dir: Path | None = None, stage: str | None = None, adopted_only: bool = False) -> dict:
    runs_dir = Path(runs_dir)
    out = runs_dir.parent
    pointers = _pointers(out)
    adopted = set(pointers.values())
    manifest_dirs = [d for d in sorted(runs_dir.iterdir()) if d.is_dir()] if runs_dir.is_dir() else []
    loaded: dict[str, runs.Run] = {}
    gaps: list[dict] = []
    for d in manifest_dirs:
        r = runs.read(d / "manifest.json", out.parent)
        if r is None:
            gaps.append({"kind": "no_manifest" if not (d / "manifest.json").is_file() else "unreadable_manifest",
                         "run": d.name})
        else:
            loaded[r.id] = r
    every = sorted(loaded.values(), key=lambda r: (r.m["created_at"], r.id))
    chosen = [r for r in every if (not stage or r.stage == stage) and (not adopted_only or r.id in adopted)]
    ids = {r.id for r in chosen}

    pin_map: dict[tuple, set] = {}
    lock_hashes: set[str] = set()
    externals: dict[tuple, set] = {}
    coll_inputs: dict[tuple, set] = {}
    models: dict[tuple, dict] = {}
    entries = []
    handmade = []
    for r in chosen:
        m = r.m
        corpus = m.get("corpus") or {}
        for p in corpus.get("pins") or []:
            pin_map.setdefault((p["name"], p["commit"]), set()).add(r.id)
        if corpus.get("lock_sha256"):
            lock_hashes.add(corpus["lock_sha256"])
        elif m.get("origin") == "executed":
            gaps.append({"kind": "no_corpus_lock_hash", "run": r.id})
        for e in m.get("external") or []:
            key = (e.get("kind"), e.get("id"), e.get("version"), e.get("license"), e.get("source"))
            externals.setdefault(key, set()).add(r.id)
        inputs = []
        for i in m.get("inputs") or []:
            row = {k: i[k] for k in ("type", "run_id", "file", "artifact", "name", "sha256", "manifest_sha256", "commit")
                   if k in i}
            inputs.append(row)
            if i.get("type") == "collection":
                coll_inputs.setdefault((i.get("name"), i.get("manifest_sha256"), i.get("commit")), set()).add(r.id)
            if not (i.get("sha256") or i.get("manifest_sha256")):
                gaps.append({"kind": "input_without_hash", "run": r.id, "input": scrub(i.get("file") or i.get("name") or "?")})
            if i.get("type") == "run" and i.get("run_id") not in loaded:
                gaps.append({"kind": "input_run_missing", "run": r.id, "input": i.get("run_id")})
        model = m.get("model")
        model_row = None
        if model:
            files = [{"path": scrub(f["path"]), "sha256": f["sha256"]} for f in model.get("prompt_files") or []]
            model_row = {"backend": model.get("backend"), "name": model.get("name"), "prompt_files": files,
                         "usage": model.get("usage") or {}}
            if not files:
                gaps.append({"kind": "model_without_prompt_hash", "run": r.id})
            mk = (model.get("backend"), model.get("name"))
            agg = models.setdefault(mk, {"backend": mk[0], "name": mk[1], "runs": [], "prompt_hashes": set(),
                                         "requests": 0, "cost_usd": 0.0})
            agg["runs"].append(r.id)
            agg["prompt_hashes"].update(f["sha256"] for f in files)
            agg["requests"] += (model.get("usage") or {}).get("requests", 0)
            agg["cost_usd"] += (model.get("usage") or {}).get("cost_usd", 0.0)
        code = m.get("code")
        if m.get("origin") == "executed" and not code:
            gaps.append({"kind": "no_code_commit", "run": r.id})
        elif code and code.get("dirty"):
            gaps.append({"kind": "code_dirty", "run": r.id})
        for o in m.get("outputs") or []:
            if not o.get("sha256"):
                gaps.append({"kind": "output_without_hash", "run": r.id, "output": scrub(o.get("path"))})
        note = scrub(m["note"]) if m.get("note") else None
        entry = {"run_id": r.id, "stage": r.stage, "stage_version": m["stage"].get("version"), "origin": m["origin"],
                 "status": m["status"], "created_at": m["created_at"], "adopted": r.id in adopted,
                 "pulled": bool(m.get("pulled")), "code": ({"commit": code["commit"], "dirty": code["dirty"]} if code else None),
                 "param_keys": sorted((m.get("params") or {}).keys()), "inputs": inputs,
                 "parent_runs": m.get("parent_runs") or [], "base_run": m.get("base_run"), "model": model_row,
                 "outputs": [{"path": scrub(o["path"]), "artifact": o["artifact"], "sha256": o.get("sha256"),
                              "bytes": o.get("bytes")} for o in m.get("outputs") or []],
                 "counts": m.get("counts"), "note": note}
        entries.append(entry)
        if m["origin"] == "imported" or m.get("pulled") or (not model and m["origin"] != "executed"):
            handmade.append({"run_id": r.id, "stage": r.stage, "reason": "imported" if m["origin"] == "imported" else "pulled",
                             "note": note})

    superseded = []
    by_stage: dict[str, list[runs.Run]] = {}
    for r in every:
        by_stage.setdefault(r.stage, []).append(r)
    for r in chosen:
        cur = pointers.get(r.stage)
        newer_base = [x.id for x in every if x.m.get("base_run") == r.id]
        if (cur and cur != r.id and r.id not in adopted) or newer_base:
            superseded.append({"run_id": r.id, "stage": r.stage, "current": cur, "rebased_by": newer_base})
    for r in every:
        for pr in r.m.get("parent_runs") or []:
            if pr not in loaded and (r.id in ids):
                gaps.append({"kind": "parent_run_missing", "run": r.id, "parent": pr})

    doc = {
        "schema": SCHEMA,
        "filters": {"stage": stage, "adopted_only": adopted_only},
        "summary": {"runs": len(entries), "runs_in_directory": len(every), "stages": len({e["stage"] for e in entries}),
                    "by_status": dict(Counter(e["status"] for e in entries)),
                    "by_origin": dict(Counter(e["origin"] for e in entries))},
        "corpora": [{"name": n, "commit": c, "runs": sorted(rs)} for (n, c), rs in sorted(pin_map.items())],
        "corpus_lock_sha256": sorted(lock_hashes),
        "collections": _collections(data_dir),
        "collection_inputs": [{"name": n, "manifest_sha256": h, "commit": c, "runs": sorted(rs)}
                              for (n, h, c), rs in sorted(coll_inputs.items(), key=lambda kv: str(kv[0]))],
        "external_collections": [{"kind": k, "id": i, "version": v, "license": lic, "source": scrub(s) if s else None,
                                  "runs": sorted(rs)}
                                 for (k, i, v, lic, s), rs in sorted(externals.items(), key=lambda kv: str(kv[0]))],
        "models": [{**a, "prompt_hashes": sorted(a["prompt_hashes"]), "cost_usd": round(a["cost_usd"], 6)}
                   for _, a in sorted(models.items(), key=lambda kv: str(kv[0]))],
        "runs": entries,
        "hand_or_agent_made": handmade,
        "superseded": superseded,
        "gaps": gaps,
    }
    return doc


def _cell(v) -> str:
    return str(v).replace("|", "\\|").replace("\n", " ")


def to_markdown(doc: dict) -> str:
    s = doc["summary"]
    L = ["# Data and usage record", "",
         f"Schema `{doc['schema']}`. {s['runs']} runs ({s['runs_in_directory']} in the directory), {s['stages']} stages.",
         f"Status: {json.dumps(s['by_status'])}. Origin: {json.dumps(s['by_origin'])}.", ""]
    L += ["## 1. Corpora and pins", ""]
    if doc["corpora"]:
        L += ["| corpus | commit | runs |", "|---|---|---|"]
        L += [f"| {c['name']} | `{c['commit'][:12]}` | {len(c['runs'])} |" for c in doc["corpora"]]
    else:
        L.append("No corpus pins recorded.")
    if doc["corpus_lock_sha256"]:
        L += ["", "Corpus lock hashes: " + ", ".join(f"`{h[:12]}`" for h in doc["corpus_lock_sha256"])]
    L += ["", "## 2. Collections and external data", ""]
    if doc["collections"]:
        L += ["| collection | version | licence | source | items | item origins |", "|---|---|---|---|---|---|"]
        L += [f"| {_cell(c['name'])} | {_cell(c['version'])} | {_cell(c['license'])} | {_cell(c['source'] or '')} | "
              f"{c['items']} | {_cell(json.dumps(c['item_origins']))} |" for c in doc["collections"]]
        L.append("")
    if doc["collection_inputs"]:
        L += ["Collections used as run input:", ""]
        L += [f"- {c['name']} (manifest `{(c['manifest_sha256'] or '')[:12]}`): {len(c['runs'])} runs" for c in doc["collection_inputs"]]
        L.append("")
    if doc["external_collections"]:
        L += ["| kind | id | version | licence | source | runs |", "|---|---|---|---|---|---|"]
        L += [f"| {_cell(e['kind'])} | {_cell(e['id'])} | {_cell(e['version'] or 'not recorded')} | "
              f"{_cell(e['license'] or 'not recorded')} | {_cell(e['source'] or 'not recorded')} | {len(e['runs'])} |"
              for e in doc["external_collections"]]
    elif not doc["collections"] and not doc["collection_inputs"]:
        L.append("None recorded.")
    L += ["", "## 3. Runs and input lineage", ""]
    L += ["| run | stage | origin | status | current | inputs | outputs |", "|---|---|---|---|---|---|---|"]
    for e in doc["runs"]:
        L.append(f"| `{e['run_id']}` | {e['stage']} v{e['stage_version']} | {e['origin']} | {e['status']} | "
                 f"{'yes' if e['adopted'] else ''} | {len(e['inputs'])} | {len(e['outputs'])} |")
    L.append("")
    for e in doc["runs"]:
        srcs = [i.get("run_id") or i.get("name") or i.get("file") for i in e["inputs"]]
        if srcs or e["parent_runs"]:
            L.append(f"- `{e['run_id']}` reads: " + ", ".join(f"`{x}`" for x in dict.fromkeys(srcs + e["parent_runs"])))
    L += ["", "## 4. Models and prompts", ""]
    if doc["models"]:
        L += ["| backend | model | runs | requests | cost (USD) | prompt hashes |", "|---|---|---|---|---|---|"]
        L += [f"| {_cell(m['backend'])} | {_cell(m['name'])} | {len(m['runs'])} | {m['requests']} | {m['cost_usd']} | "
              + ", ".join(f"`{h[:12]}`" for h in m["prompt_hashes"]) + " |" for m in doc["models"]]
    else:
        L.append("No model runs.")
    L += ["", "## 5. Hand- or agent-made outputs", ""]
    L += [f"- `{h['run_id']}` ({h['stage']}): {h['reason']}" + (f"; {h['note']}" if h["note"] else "") for h in doc["hand_or_agent_made"]] \
        or ["None recorded."]
    L += ["", "## 6. Superseded runs", ""]
    L += [f"- `{x['run_id']}` ({x['stage']}): current is `{x['current']}`" + (f"; rebased by {', '.join(x['rebased_by'])}" if x["rebased_by"] else "")
          for x in doc["superseded"]] or ["None."]
    L += ["", "## 7. Gaps", ""]
    if doc["gaps"]:
        for k, n in sorted(Counter(g["kind"] for g in doc["gaps"]).items()):
            L.append(f"- {k}: {n}")
        L.append("")
        L += [f"- {g['kind']}: `{g.get('run')}`" + "".join(f" {k}={v}" for k, v in g.items() if k not in ("kind", "run")) for g in doc["gaps"]]
    else:
        L.append("None.")
    return "\n".join(L) + "\n"


def write(doc: dict, out: Path) -> list[Path]:
    """Write <out>/record.json and <out>/record.md (``out`` is a directory)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    j, m = out / "record.json", out / "record.md"
    j.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    m.write_text(to_markdown(doc), encoding="utf-8")
    return [j, m]
