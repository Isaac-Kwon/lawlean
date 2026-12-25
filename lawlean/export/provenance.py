# SPDX-License-Identifier: Apache-2.0
"""Where every exported record came from (export.md "Provenance and lineage").

Shared facts are written once, in provenance.json: the activities (corpus, parser, model request, checks, Lean
generator, …) and, per kind of record, the ordered chain of activities that produced it. What differs per article
goes into laws/<law>/lineage.jsonl, per edge into the `api` field of refs_out, per Lean declaration into
lean/index.json. A step that the input runs do not record is written as null, never filled with a default.
Rule-made records of an extract_rules run are written separately (rules.jsonl), next to the model's."""
from __future__ import annotations

import json
import subprocess
from collections import defaultdict
from pathlib import Path

from lawlean.export.serial import ExportError, json_line, uid_key

SCHEMA = "lawlean.provenance/v1"
# Roles of the optional runs that only describe or check other records: role -> files that identify it.
CHECK_ROLES = {
    "gate": ("gate_precision.json", "answers.jsonl"),
    "verify": ("cross_pairs.jsonl", "delegation_edges.jsonl", "same_flagged.jsonl"),
    "network": ("covered.json", "edges.jsonl"),
    "rules": ("sanctions.jsonl", "sanction_differences.jsonl"),
    "compile": ("gen.json", "results.jsonl"),
    "grounding": ("grounding.jsonl",),
    "citations": ("missing_in_sym.jsonl",),
}
ANALYSIS_SCRIPTS = {
    "03_analyses": ("broken_ref", "delegation_gap", "unanchored_subordinate", "unsanctioned_duty", "sanction"),
    "03c_open_texture": ("open_texture",),
    "03d_legal_checks": ("mutatis", "deeming", "presumption", "period", "cc_decision", "transitional",
                         "ultra_vires", "term_conflict"),
    "03e_temporal": ("drift",),
    "03g_implicit_terms": ("candidate_definition",),
    "06_conflicts": ("conflict",),
}
HAND_LEXICON = Path("sym") / "examples" / "L011357.sym.json"
BASE_LEXICON = Path("vocab") / "base_terms.resolved.jsonl"


def _lines(path: Path):
    if path.is_file():
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def manifest_of(path: Path) -> dict:
    """The manifest of a run directory, or of the run that holds it (sym_run/<name> inside a recovery run)."""
    for d in (path, *path.parents[:2]):
        if (d / "manifest.json").is_file():
            return _json(d / "manifest.json")
    return {}


def code_commit(path: Path) -> str | None:
    m = manifest_of(path)
    return m.get("code_commit") or (m.get("code") or {}).get("commit") or None


def authored(root: Path, rel: str) -> dict:
    """Who wrote a repository file that is not the output of a run, as far as git records it: the commits that
    touched it and the models their co-author trailers name. Personal names are not read."""
    out = subprocess.run(
        ["git", "log", "--format=%h%x09%(trailers:key=Co-Authored-By,valueonly,separator=%x2C)", "--", rel],
        cwd=root, capture_output=True, text=True, encoding="utf-8").stdout
    commits, models = [], set()
    for line in out.splitlines():
        commit, _, trailers = line.partition("\t")
        commits.append(commit)
        models.update(t.split("<")[0].strip() for t in trailers.split(",") if t.strip().startswith("Claude "))
    return {"file": rel, "commits": commits, "model": sorted(models) or None,
            "model_source": "git co-author trailer" if models else None}


def law_of(uid: str) -> str:
    return uid.partition(".")[0]


def art_of(uid: str) -> str:
    return ".".join(uid.split(".")[:2])


def _art_no(uid: str) -> str:
    """L000001.A9_3.P1 -> "9_3", the article number form of the API tables."""
    parts = uid.split(".")
    return parts[1][1:] if len(parts) > 1 and parts[1][:1] == "A" else ""


# ---------------------------------------------------------------- sym: from the batch answer to the record
class SymLineage:
    """For every article of a recovered batch run: the model answer behind the accepted record and how it got
    there. An accepted row written by --recheck has no model, batch or token fields; they are those of the last
    answered row of the article, which is the row the recheck read."""

    def __init__(self, path: Path, laws: set[str], gate: Path | None, log) -> None:
        self.art: dict[str, dict] = {}
        answers = path / "answers.jsonl"
        if not answers.is_file():
            return
        log("reading model answers (lineage)")
        rows: dict[tuple, dict] = {}
        if gate:            # one row per answer, sorted by article
            for g in _lines(gate / "answers.jsonl"):
                if law_of(g["key"]) in laws:
                    rows[g["key"], g.get("bcid"), g.get("out_tok")] = g
        matched = asked = 0
        gate_art = {}
        for r in _lines(answers):
            key, wanted = r.get("key"), law_of(r.get("key") or "") in laws
            llm = r.get("try") != "recheck"
            if not wanted or r.get("empty"):
                continue
            a = self.art.setdefault(key, {"tries": 0})
            if llm:
                if r.get("answer") is None:
                    a.setdefault("request_errors", []).extend(str(e)[:200] for e in r.get("errors") or [])
                    continue
                a["tries"] += 1
                answer = r["answer"] if isinstance(r["answer"], dict) else {}
                g = rows.get((key, r.get("bcid"), r.get("out_tok")))
                asked += 1
                matched += g is not None
                a.update(bcid=r.get("bcid"), model=r.get("model") or "", out_tok=r.get("out_tok"),
                         mapped=r.get("recovered"), first_ok=bool(r.get("ok")),
                         declared=sorted({str(v.get("name")) for v in answer.get("vocab") or []
                                          if isinstance(v, dict) and v.get("name")}),
                         gate={"checks": g["checks"], "detail": g.get("detail") or {},
                               "result": g["gate"], "mapping_suspect": bool(g.get("mapping_suspect"))} if g else None)
                if r.get("ok"):
                    a["accepted_by"] = "validator"
            elif r.get("ok"):
                part = r.get("part") or {}
                declared = {v.get("name") for v in part.get("vocab") or []}
                a["accepted_by"] = "recheck"
                a["vocab_dropped"] = sorted(set(a.get("declared") or []) - declared)
                a["code_skipped"] = sorted(str(n.get("slot")) for n in (r.get("answer") or {}).get("norms") or []
                                           if isinstance(n, dict) and n.get("_autoskip"))
        if gate and matched * 10 < asked * 9:
            raise ExportError(f"the gate run was not made from these answers ({matched} of {asked} found)")
        if gate:
            gate_art = {x["key"]: x for x in _lines(gate / "articles.jsonl") if law_of(x["key"]) in laws}
        for key, a in self.art.items():
            a.pop("declared", None)
            if key in gate_art:
                a["answers"] = gate_art[key].get("n_answers")
        self._batches(path, log)

    def used_models(self) -> list[str]:
        return sorted({a["model"] for a in self.art.values() if a.get("model")})

    def _batches(self, path: Path, log) -> None:
        """Which message batch each answer came from, with its token counts and stop reason."""
        raw = sorted((path / "batches").glob("*.jsonl"))
        if not raw:
            return
        log("reading message batch results (lineage)")
        parent = path.parents[1] / "batches.json"
        created = {b["id"]: b.get("created_at") for b in json.loads(parent.read_text(encoding="utf-8"))} \
            if parent.is_file() else {}
        found: dict[tuple, list] = defaultdict(list)
        for p in raw:
            for r in _lines(p):
                msg = (r.get("result") or {}).get("message") or {}
                u = msg.get("usage") or {}
                inp = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                  "cache_creation_input_tokens"))
                found[r.get("custom_id"), u.get("output_tokens")].append(
                    (p.stem, msg.get("stop_reason"), inp or None, msg.get("id")))
        for a in self.art.values():
            if not a.get("bcid"):
                continue
            rnd, _, cid = a.pop("bcid").partition(":")
            a["round"], a["custom_id"] = int(rnd), cid
            hits = found.get((cid, a.get("out_tok")), [])
            if len(hits) == 1:
                batch, stop, inp, msg_id = hits[0]
                a.update(batch=batch, stop=stop, in_tok=inp, message=msg_id, submitted=created.get(batch))
            else:       # the same custom_id and size in two batches: which one is not recorded
                a.update(batch=None, stop=None, in_tok=None, message=None, submitted=None)


def hand_names(root: Path) -> set[str]:
    return {v["name"] for v in _json(root / HAND_LEXICON).get("vocab") or []}


def base_vocab(root: Path) -> dict[str, str]:
    return {r["name"]: r.get("gloss") or r.get("surface", "") for r in _lines(root / BASE_LEXICON)}


def vocab_origin(v: dict, base: dict[str, str], declared_by_answer: bool) -> str:
    """"model" (a model answer declared it), "base_vocab" (the shared word list) or "" (not recorded)."""
    if v["name"] in base and v.get("gloss") == base[v["name"]]:
        return "base_vocab"
    return "model" if declared_by_answer else ""


# ---------------------------------------------------------------- law.go.kr API
class Api:
    """What the law.go.kr API says about an edge. Edges it does not speak about get no value ("not checked")."""

    def __init__(self, verify: Path | None, network: Path | None, laws: set[str], log) -> None:
        self.cross: dict[tuple, str] = {}
        self.same: dict[tuple, str] = {}
        self.deleg: dict[tuple, str] = {}
        self.both: set[tuple] = set()           # article citations law.go.kr has too
        self.only: dict[str, list] = defaultdict(list)      # article -> citations the API has and the graph has not
        if verify or network:
            log("reading law.go.kr checks")
        if verify:
            for r in _lines(verify / "cross_pairs.jsonl"):
                src_law, art, dst_law, dst_art = r["key"]
                if src_law not in laws:
                    continue
                if r["status"] == "graph_only":
                    self.cross[src_law, art, dst_law, dst_art] = f"graph_only:{r['cls']}"
                else:
                    self.only[f"{src_law}.A{art}"].append([dst_law, dst_art, r["cls"]])
            for r in _lines(verify / "same_flagged.jsonl"):
                if law_of(r["src"]) in laws:
                    self.same[r["src"], r.get("dst")] = f"flag:{r['flag']}"
            for r in _lines(verify / "delegation_edges.jsonl"):
                if law_of(r["src"]) in laws:
                    self.deleg[r["src"], r["n"]] = r["status"]
        if network:
            for r in _lines(network / "edges.jsonl"):
                if r.get("type") == "citation" and r.get("src") in laws and r.get("src_article") and r.get("dst_article"):
                    self.both.add((r["src"], str(r["src_article"]), r["dst"], str(r["dst_article"])))
        self.n_deleg: dict[str, int] = defaultdict(int)

    def edge(self, e: dict, start: int | None) -> str | None:
        src, dst = e["src"], e.get("dst")
        if e["kind"] == "delegation":
            n = self.n_deleg[src]
            self.n_deleg[src] = n + 1
            return self.deleg.get((src, n))
        if e["kind"] != "ref" or not dst:
            return None
        dst_law = law_of(dst)
        if dst_law == law_of(src):
            return self.same.get((src, dst))
        no, to = _art_no(src), _art_no(dst)
        if (law_of(src), no, dst_law, to) in self.cross:
            return self.cross[law_of(src), no, dst_law, to]
        if (law_of(src), no, dst_law, to) in self.both:
            return "confirmed"
        return None


# ---------------------------------------------------------------- per-article checks and rule-made records
def _by_law(path: Path | None, name: str, laws: set[str], key: str) -> dict[str, list]:
    out: dict[str, list] = defaultdict(list)
    if path:
        for r in _lines(path / name):
            if law_of(str(r.get(key) or "")) in laws:
                out[law_of(r[key])].append(r)
    return out


class Checks:
    def __init__(self, roles: dict, laws: set[str], log) -> None:
        def path(role):
            return roles[role].path if role in roles else None
        if "grounding" in roles or "citations" in roles:
            log("reading grounding and citation checks")
        self.grounding: dict[str, list] = defaultdict(list)
        for rows in _by_law(path("grounding"), "grounding.jsonl", laws, "key").values():
            for r in rows:
                if r.get("status") == "accepted":
                    self.grounding[r["key"]].append([r.get("slot"), r.get("field"), r.get("term"), r.get("where")])
        self.citations: dict[str, dict] = defaultdict(lambda: {"missing_in_sym": [], "only_in_sym": []})
        for name in ("missing_in_sym", "only_in_sym"):
            for rows in _by_law(path("citations"), f"{name}.jsonl", laws, "a").values():
                for r in rows:
                    self.citations[r["a"]][name].append([r.get("b"), r.get("category")])
        self.compile = {r["group"]: {"status": r.get("status"), "errors": len(r.get("errors") or [])}
                        for r in (_lines(path("compile") / "results.jsonl") if "compile" in roles else [])}
        self.filled: dict[str, list] = defaultdict(list)
        for rows in _by_law(path("rules"), "filled.jsonl", laws, "key").values():
            for r in rows:
                self.filled[r["key"]].append({"rule": r.get("rule"), "added": r.get("added"),
                                              "before": r.get("before"), "after": r.get("after")})
        self.applied = set(roles)

    def article(self, key: str) -> dict:
        out: dict = {}
        if "grounding" in self.applied:
            out["grounding"] = sorted(self.grounding.get(key, []), key=json.dumps)
        if "citations" in self.applied:
            c = self.citations.get(key) or {"missing_in_sym": [], "only_in_sym": []}
            out["citations"] = {k: sorted(v, key=json.dumps) for k, v in c.items()}
        if self.filled.get(key):
            out["rule_fill"] = self.filled[key]
        return out


def _span(text: str, part) -> list[int] | None:
    at = text.find(part) if part and isinstance(part, str) else -1
    return [at, at + len(part)] if at >= 0 else None


class Rules:
    """Rule-made records, without statute text: sentences and phrases become [start, end) of the unit text."""

    FILES = ("sanctions", "mutatis", "deeming_official", "delegations", "edges_lawgo_admrule", "sanction_differences")

    def __init__(self, path: Path | None, laws: set[str], log) -> None:
        self.rows: dict[str, list] = defaultdict(list)
        if not path:
            return
        log("reading rule-made records")
        for name in self.FILES:
            for r in _lines(path / f"{name}.jsonl"):
                law = law_of(str(r.get("unit") or r.get("src") or ""))
                if law in laws:
                    self.rows[law].append(r)

    def records(self, law: str, texts: dict[str, str]) -> list[str]:
        out = set()
        for r in self.rows.get(law, []):
            unit = r.get("unit") or r.get("src")
            text = texts.get(unit, "")
            rec = {"type": r["type"], "rule": r.get("rule"), "unit": unit}
            for k in ("status", "why", "instrument", "mandatory", "sorts", "category", "partial", "all_penal",
                      "scope_uids", "head", "difference", "rule_value", "model_value", "title", "serial", "dst_law",
                      "resolved_by", "source", "target_kind"):
                if r.get(k) not in (None, "", []):
                    rec[k] = r[k]
            if r.get("amounts"):
                rec["amounts"] = [{k: v for k, v in a.items() if k != "surface"} for a in r["amounts"]]
            if r.get("breach"):
                rec["breach"] = {k: r["breach"][k] for k in ("status", "why") if r["breach"].get(k)}
                refs = [t.get("uid") for t in r["breach"].get("refs") or [] if isinstance(t, dict) and t.get("uid")]
                if refs:
                    rec["breach"]["refs"] = refs
            if r.get("targets"):
                rec["targets"] = [t.get("uid") or t.get("law") for t in r["targets"]]
            if r.get("substitutions"):
                pairs = [[_span(text, a), _span(text, b)] for a, b in
                         (s if isinstance(s, list) else (s.get("from"), s.get("to")) for s in r["substitutions"])]
                rec["substitutions"] = [p for p in pairs if all(p)]
            span = _span(text, r.get("sentence") or r.get("head_sentence"))
            if span:
                rec["span"] = span
            for k in ("who", "as", "scope", "condition"):
                part = _span(text, r.get(k))
                if part:
                    rec[f"{k}_span"] = part
            out.add(json_line(rec))
        return sorted(out, key=lambda line: (uid_key(json.loads(line)["unit"] or ""), json.loads(line)["type"], line))


# ---------------------------------------------------------------- provenance.json
def _sym_prompts(run_dir: Path) -> list[str]:
    """The prompt files of a sym run; a run made with label hints keeps their state file and sends their fragment too."""
    from lawlean.llmops import labelhints

    names = ["prompts/system_base.md", "prompts/task_sym.md"]
    if (run_dir / labelhints.STATE).is_file():
        names.append(f"prompts/{labelhints.FRAGMENT}")
    return names


def _activity(method: str, name: str, run=None, **extra) -> dict:
    rec = {"method": method, "name": name, "run_id": run.run_id if run else None,
           "code_commit": code_commit(run.path) if run else None}
    rec.update(extra)
    return rec


def document(roles: dict, lineage: SymLineage | None, used_sym: bool, exporter_commit: str, pin: dict,
             has_lean: bool, root: Path | None = None) -> dict:
    enum, graph, sym = roles["enumerate"], roles["graph"], roles.get("sym") if used_sym else None
    acts = {
        "corpus": {"method": "source", "name": pin["name"], "run_id": None, "code_commit": pin["commit"],
                   "tag": pin["tag"], "repo": pin["repo"]},
        "parse": _activity("rule", "lawlean.corpus.parse (scripts/01_enumerate.py)", enum),
        "graph": _activity("rule", "lawlean.graph.refs (scripts/02_build_graph.py)", graph),
        "export": {"method": "rule", "name": "lawlean.export", "run_id": None, "code_commit": exporter_commit},
    }
    if "clauses" in roles:
        acts["clauses"] = _activity("rule", "lawlean.nlp clause split (scripts/q1_clauses.py)", roles["clauses"])
    if "analysis" in roles:
        for script in ANALYSIS_SCRIPTS:
            acts[f"analysis:{script}"] = _activity("rule", f"scripts/{script}.py", roles["analysis"])
    if "verify" in roles:
        acts["api_refs"] = _activity("api", "law.go.kr open API, compared by lawlean.verify", roles["verify"])
    if "network" in roles:
        acts["api_network"] = _activity("api", "law.go.kr open API citation network (lawgo network)", roles["network"])
    if sym:
        models = lineage.used_models() if lineage else []
        human = not (sym.path / "answers.jsonl").is_file()
        acts["align"] = {"method": "rule", "name": "lawlean.export.align (words of the symbols in the unit text)",
                         "run_id": None, "code_commit": exporter_commit}
        acts["slots"] = {"method": "rule", "name": "lawlean.corpus.slots (clause slots)", "run_id": None,
                         "code_commit": exporter_commit}
        if human:
            acts["sym_document"] = _activity("unknown", "sym document files (*.sym.json); author not recorded", sym)
        else:
            acts["sym_model"] = _activity(
                "model", "symbolic IR request (scripts/13_sym_run.py, Anthropic Message Batches)", sym,
                model=models, prompt_files=_sym_prompts(sym.path), prompt_hash=None,
                params={"max_tokens": None, "temperature": None, "effort": None, "thinking": None})
            acts["sym_model"]["code_commit"] = None     # the commit that sent the requests is not in the run
            if manifest_of(sym.path).get("stage") == "batch-recover":
                acts["sym_recovery"] = _activity("rule", "lawlean.llmops.recover (answers re-assigned to articles)",
                                                 sym)
            acts["sym_check"] = _activity(
                "rule", "validator and recheck (scripts/sym_trial.py, lawlean.llmops.recheck; autofix parser)", sym)
        if "gate" in roles:
            acts["gate"] = _activity("rule", "mechanical coverage gate (lawlean-ml)", roles["gate"])
        if "grounding" in roles:
            acts["grounding"] = _activity("rule", "term grounding check (lawlean.quality.q2ground)", roles["grounding"])
        if "citations" in roles:
            acts["citations"] = _activity("rule", "citation coverage check (lawlean.quality.q2cite)",
                                          roles["citations"])
    if has_lean:
        acts["lean"] = {"method": "rule", "name": "lawlean.leangen.emit (autofix; numbers as values: lawlean.lean.quantity)", "run_id": None,
                        "code_commit": exporter_commit}
        acts["lean_compile"] = _activity("rule", "lake build of the sym run's Lean", roles["compile"],
                                         scope="group file of the sym run, not the exported file") \
            if "compile" in roles else {"method": "rule", "name": "Lean compile of the exported files",
                                        "run_id": None, "code_commit": None, "scope": "not run"}
    if "rules" in roles:
        acts["rules"] = _activity("rule", "lawlean.extract (scripts/extract_rules.py)", roles["rules"])
    if sym and root:
        for name, rel, label in (("base_vocab", BASE_LEXICON, "shared base word list (vocab/base_terms.txt)"),
                                 ("hand_lexicon", HAND_LEXICON, "example sym document written in the repository")):
            who = authored(root, rel.as_posix())
            acts[name] = {"method": "model" if who["model"] else "unknown", "name": label, "run_id": None,
                          "code_commit": who["commits"][0] if who["commits"] else None, **who}
    sym_chain = ["corpus", "parse", "slots", "sym_document", "sym_model", "sym_recovery", "sym_check", "gate",
                 "grounding", "citations", "rules", "export"]
    chains = {
        "unit": ["corpus", "parse", "export"],
        "ref": ["corpus", "parse", "graph", "api_refs", "api_network", "export"],
        "delegation": ["corpus", "parse", "graph", "api_refs", "rules", "export"],
        "term": ["corpus", "parse", "graph", "export"],
        "clause": ["corpus", "parse", "clauses", "export"],
        "sym": sym_chain,
        "lean": sym_chain[:-1] + ["lean", "lean_compile", "export"],
        "rule": ["corpus", "parse", "graph", "rules", "export"],
        "align": ["corpus", "parse", "slots", "align", "export"],
        "vocab:base_vocab": ["base_vocab", "export"],
        "vocab:hand_lexicon": ["hand_lexicon", "export"],
    }
    for script, kinds in ANALYSIS_SCRIPTS.items():
        for kind in kinds:
            chains[f"analysis:{kind}"] = ["corpus", "parse", "graph", f"analysis:{script}", "export"]
    # A step the input runs do not provide stays in its chain (a reader shows it as not recorded); only the
    # alternatives that cannot apply to this data set are removed.
    skip = set()
    if sym:
        skip |= {"sym_model", "sym_recovery", "sym_check"} if "sym_document" in acts else {"sym_document"}
        if "sym_model" in acts and "sym_recovery" not in acts:
            skip.add("sym_recovery")
    return {"schema": SCHEMA, "activities": acts,
            "chains": {k: [a for a in v if a not in skip] for k, v in chains.items()}}
