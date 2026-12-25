# SPDX-License-Identifier: Apache-2.0
"""RE5: draft lint. Parsing-only checks on pasted draft text; local, no network, nothing leaves the machine.

The draft is read with the lawlean markdown parser (``lawlean.corpus.parse``). Lines are first brought into the corpus
layout: a line that begins ``제N조(제목)`` becomes an article heading, a line that begins ``1.`` an item and one that begins
``가.`` a sub-item. The checks reuse the code of the parsing-only analyses and the pinned rule tables:

  PA2 complexity    sentence length, nesting depth, 다만, parenthesis depth, 「」 per sentence of an article, against the 95th
                    percentile of the live articles of a PA2 run read at run time (``load_limits``; the run id is in the output)
  PA3 style         ``vocab/style_rules.tsv``; the rules S01-S07 are ``practice (unverified)`` and are labelled so
  PA4 abbreviation  ``lawlean.survey.abbrev.analyse_law`` on the draft as one law
  PA7 delegation    ``lawlean.extract.delegation`` + ``vocab/delegation_scope_rules.tsv``: blanket and partial delegations
  citations         every citation is resolved with the graph's reference reader; targets that do not exist in the pinned
                    corpus (or in the draft) or that are deleted there, and law names that match no law

Findings are review candidates, never errors: legal discretion and interpretation may make them valid.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from lawlean.corpus import parse
from lawlean.corpus.ids import label_ko, make_uid, normalize_title
from lawlean.extract import delegation
from lawlean.graph.refs import Ctx, declared_scopes, iter_refs
from lawlean.graph.repair import repair
from lawlean.survey import abbrev, complexity, delegscope, style

RULE = "reader_lint/1"
VOCAB = Path(__file__).resolve().parents[2] / "vocab"
RULE_FILES = ("style_rules.tsv", "delegation_scope_rules.tsv")
DRAFT = "DRAFT"                      # law id of the draft; its units are DRAFT.A1.P1 ...
WORDING = "review candidate"
LIMIT_METRICS = ("max_sentence_len", "max_depth", "dampi", "paren_depth", "quote_per_sentence")
PERCENTILE = 95
METRICS_FILE = "article_metrics.complexity.tsv"
COMPLEXITY_LABEL = {"max_sentence_len": "longest sentence (characters)", "max_depth": "nesting depth (조 1, 항 2, 호 3, 목 4)",
                    "dampi": "다만 count", "paren_depth": "parenthesis depth", "quote_per_sentence": "「」 pairs per sentence"}
RE_ART = re.compile(r"^(제\d+조(?:의\d+)?)\s*(\(.*?\))")
RE_ITEM = re.compile(r"^(\d+(?:의\d+)?)\.\s")
RE_SUB = re.compile(r"^([가-하])\.\s")


def default_complexity_run(ws: Path | None = None) -> Path:
    """The newest succeeded survey_complexity run that is not marked as superseded."""
    from lawlean.quality import runio
    root = (ws or runio.workspace()) / "out" / "runs"
    found = [*root.glob("*-survey_complexity-*"), *root.glob("*-tool_analysis_survey_complexity-*")]
    for d in sorted(found, reverse=True):
        try:
            m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("status") == "succeeded" and "SUPERSEDED" not in (m.get("note") or "") and metrics_file(d).exists():
            return d
    raise SystemExit("no usable survey_complexity run in out/runs; give --complexity-run")


def metrics_file(run: Path) -> Path:
    """The article metrics of a PA2 run: in the run directory, or in ``tool/`` when the run was made by the daemon or CLI."""
    top = run / METRICS_FILE
    return top if top.exists() else run / "tool" / METRICS_FILE


def load_limits(run: Path) -> dict:
    """95th percentile of each metric over the live articles of a PA2 run, with where it came from."""
    import csv
    import numpy as np
    with metrics_file(run).open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh, delimiter="\t") if r["deleted"] == "0"]
    lim = {k: float(np.percentile([float(r[k]) for r in rows], PERCENTILE)) for k in LIMIT_METRICS}
    return {"limits": {k: (int(v) if v == int(v) else round(v, 4)) for k, v in lim.items()}, "run": run.name,
            "percentile": PERCENTILE, "articles": len(rows)}


def to_corpus_layout(src: str) -> str:
    out = []
    for ln in src.replace("\r\n", "\n").split("\n"):
        s = ln.strip()
        if RE_ART.match(s) and not s.startswith("#"):
            m = RE_ART.match(s)
            out.append(f"##### {m.group(1)} {m.group(2)}")
            rest = s[m.end():].strip()
            if rest:
                out.append(rest)
        elif s.startswith("#"):
            out.append(s)
        elif RE_ITEM.match(s) and not ln.startswith(" "):
            out.append("  " + s.replace(".", "\\.", 1))
        elif RE_SUB.match(s) and not ln.startswith(" "):
            out.append("    " + s.replace(".", "\\.", 1))
        else:
            out.append(ln)
    return "\n".join(out)


def flatten(doc: dict) -> list[dict]:
    """Live and deleted units of the draft, in order: uid, kind, text, label, article uid, article title."""
    units: list[dict] = []

    def rec(node: dict, parts: list, art_uid: str, title: str, art_label: str) -> None:
        parts = parts + [(node["kind"], node["num"], node["branch"])]
        uid = make_uid(DRAFT, parts)
        lab = art_label if node["kind"] == "article" else art_label + "".join(
            label_ko(k, n, b) for k, n, b in parts[1:])
        units.append({"uid": uid, "kind": node["kind"], "text": node.get("text") or "", "label": lab, "article": art_uid,
                      "_title": title, "deleted": bool(node.get("deleted")), "para": node["num"] if node["kind"] == "paragraph" else None})
        for c in node.get("children") or []:
            rec(c, parts, art_uid, title, art_label)

    for a in doc["articles"]:
        au = make_uid(DRAFT, [("article", a["num"], a["branch"])])
        rec(a, [], au, a.get("title") or "", label_ko("article", a["num"], a["branch"]))
    return units


class Env:
    """The pinned corpus as far as the lint needs it: law names and the units of the cited laws."""

    def __init__(self, graph: Path) -> None:
        self.graph = graph
        self.rows: dict[str, dict] = {}
        self.names: dict[str, str] = {}
        rows = [json.loads(ln) for ln in (graph / "laws.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        for r in sorted(rows, key=lambda x: (x.get("status") == "시행", x.get("n_articles") or 0)):
            self.names[r["title_norm"]] = r["law_id"]
        self.by_id = {r["law_id"]: r for r in rows}
        self._units: dict[str, dict[str, bool]] = {}

    def law_id(self, name: str) -> str | None:
        return self.names.get(normalize_title(name))

    def units_of(self, law_uid: str) -> dict[str, bool]:
        """uid -> deleted, of one law, from the parsed law of the graph run."""
        m = self._units.get(law_uid)
        if m is None:
            m = self._units[law_uid] = {}
            f = self.graph / "parsed" / f"{law_uid}.json"
            if f.exists():
                doc = json.loads(f.read_text(encoding="utf-8"))
                lid = law_uid[1:]

                def rec(node: dict, parts: list, dead: bool) -> None:
                    parts = parts + [(node["kind"], node["num"], node["branch"])]
                    dead = dead or bool(node.get("deleted"))
                    m[make_uid(lid, parts)] = dead
                    for c in node.get("children") or []:
                        rec(c, parts, dead)

                for a in doc["articles"]:
                    rec(a, [], False)
        return m

    def exists(self, uid: str) -> bool:
        return uid in self.units_of(uid.split(".")[0])

    def deleted(self, uid: str) -> bool:
        return self.units_of(uid.split(".")[0]).get(uid, False)


def finding(check: str, rid: str, u: dict, message: str, evidence: str = "", **extra) -> dict:
    return {"check": check, "rule": rid, "unit": u["uid"], "label": u["label"], "message": message, "evidence": evidence[:200],
            "status": WORDING, **extra}


# ── checks ───────────────────────────────────────────────────────────────────────────────────────────────
def check_complexity(units: list[dict], source: dict) -> list[dict]:
    out = []
    arts: dict[str, list[dict]] = {}
    for u in units:
        if not u["deleted"] and u["text"]:
            arts.setdefault(u["article"], []).append(u)
    for au, us in arts.items():
        acc = complexity.new_acc()
        for u in us:
            complexity.fold(acc, {"uid": u["uid"], "text": u["text"]})
        ns = acc["n_sentences"]
        m = {"max_sentence_len": acc["max_sentence_len"], "max_depth": acc["max_depth"], "dampi": acc["dampi"],
             "paren_depth": acc["paren_depth"], "quote_per_sentence": round(acc["quotes"] / ns, 4) if ns else 0}
        for k, limit in source["limits"].items():
            if m[k] > limit:
                out.append(finding("PA2", k, us[0], f"{COMPLEXITY_LABEL[k]} is {m[k]}, above the {limit} that {source['percentile']}% of the live articles stay within (limits of run {source['run']})",
                                   value=m[k], limit=limit, limits_run=source["run"], scope="article"))
    return out


def check_style(units: list[dict], rules: list[dict]) -> list[dict]:
    out = []
    mixed = [r for r in rules if r["kind"] == "mixed"]
    for u in units:
        if u["deleted"] or not u["text"]:
            continue
        s = style.scrub(u["text"])
        for r in rules:
            if r["kind"] != "match":
                continue
            m = r["re"].search(s)
            if m:
                n = len(r["re"].findall(s))
                out.append(finding("PA3", r["id"], u, f"{r['label']}: suggestion {r['suggestion']} ({n}x)", s[max(0, m.start() - 20):m.end() + 20],
                                   basis=r["basis"], basis_label=("practice (unverified)" if r["basis"].startswith("practice") else r["basis"])))
    arts: dict[str, list[tuple[str, str]]] = {}
    for u in units:
        if not u["deleted"] and u["text"]:
            arts.setdefault(u["article"], []).append((u["uid"], u["text"]))
    by_uid = {u["uid"]: u for u in units}
    for au, ts in arts.items():
        for r in mixed:
            hit = style.mixed_hits(r["pattern"], r["pattern_b"], ts, r)
            if hit:
                out.append(finding("PA3", r["id"], by_uid[hit[0]], f"{r['label']}: suggestion {r['suggestion']}", f"A:{hit[0]} B:{hit[1]}",
                                   basis=r["basis"], basis_label=("practice (unverified)" if r["basis"].startswith("practice") else r["basis"])))
    return out


def check_abbrev(units: list[dict]) -> list[dict]:
    live = [{"uid": u["uid"], "text": u["text"], "kind": u["kind"], "_title": u["_title"]} for u in units if not u["deleted"] and u["text"].strip()]
    by_uid = {u["uid"]: u for u in units}
    out = []
    for it in abbrev.analyse_law({"uid": DRAFT}, live):
        msg = {"used_before_defined": "used before its abbreviation is declared", "before_definition_article": "used before a definition article (usual drafting)",
               "full_after_defined": "the full name is used again after the abbreviation is declared",
               "abbr_never_used": "the abbreviation is declared and never used", "term_never_used": "the defined term is never used"}[it["kind"]]
        out.append(finding("PA4", it["kind"], by_uid[it["uid"]], f"`{it['term']}`: {msg}", it["evidence"], term=it["term"]))
    return out


class _Art:
    def __init__(self, uid: str, units: list[dict]) -> None:
        self.uid, self.law, self._u = uid, DRAFT, units

    def live(self):
        return [type("U", (), {"uid": u["uid"], "text": u["text"]}) for u in self._u if not u["deleted"] and u["text"] and not u["text"].startswith("삭제")]


def check_delegation(units: list[dict], kind: str) -> list[dict]:
    rules = delegscope.load_rules()
    arts: dict[str, list[dict]] = {}
    for u in units:
        arts.setdefault(u["article"], []).append(u)
    by_uid = {u["uid"]: u for u in units}
    out = []
    for au, us in arts.items():
        title = us[0]["_title"]
        for d in delegation.extract(_Art(au, us)):
            cls, rid, sub = delegscope.classify(d["what"], d["status"], rules, d.get("why"), d["unit"] + " " + d["sentence"])
            if cls not in ("blanket", "partial"):
                continue
            penal = bool(delegscope.PENAL.search(d["sentence"]) or delegscope.PENAL.search(title))
            duty = bool(delegscope.DUTY.search(d["sentence"]) or delegscope.DUTY.search(title))
            cand = cls == "blanket" and kind == "법률" and (penal or duty)
            msg = f"delegation to {d['instrument']} is {cls} ({d['what']})"
            if cand:
                msg += "; a blanket delegation next to penalties or duties: the specificity of the delegation (헌법 제75조) is for the reader to weigh"
            out.append(finding("PA7", rid, by_uid[d["unit"]], msg, d["sentence"], scope_class=cls, instrument=d["instrument"], strong=cand))
    return out


def check_citations(units: list[dict], env: Env, kind: str, parent: str | None) -> list[dict]:
    out = []
    draft_uids = {u["uid"] for u in units}
    live_articles = []
    for u in units:
        if u["kind"] == "article" and not u["deleted"]:
            m = re.match(r"^제(\d+)조(?:의(\d+))?$", u["label"])
            live_articles.append((int(m.group(1)), int(m.group(2) or 0)))
    pid = env.law_id(parent) if parent else None
    prow = env.by_id.get(pid or "") or {}
    root = (env.by_id.get((prow.get("law_uid_root") or "")[1:]) or {}).get("law_id") or pid
    aliases: dict[str, str] = {}
    for u in units:
        if u["deleted"] or not u["text"]:
            continue
        if "이하" in u["text"]:
            for short, full, _ in declared_scopes(u["text"]):
                k = env.law_id(full)
                if k:
                    aliases.setdefault(short, k)
        am = re.match(r"^제(\d+)조(?:의(\d+))?", u["label"])
        art = (int(am.group(1)), int(am.group(2) or 0))
        ctx = Ctx(aliases=dict(aliases), articles=live_articles, law_id=DRAFT, parent_law_id=pid, root_law_id=root, article=art,
                  paragraph=u["para"], item=None, is_rule=kind == "부령", lookup=env.law_id)
        for r in iter_refs(u["text"], ctx, env.law_id):
            if r.kind != "ref":
                continue
            if r.law_name and not r.law_id:
                out.append(finding("citation", "unknown_law", u, f"the cited law `{r.law_name}` matches no law of the pinned corpus", r.surface))
                continue
            if not r.law_id or not r.parts:
                continue
            lid, parts = r.law_id, r.parts
            internal = lid == DRAFT
            have = (lambda x: x in draft_uids) if internal else env.exists
            dead = (lambda x: False) if internal else env.deleted
            if not internal:
                lid, parts, _, _ = repair(lid, parts, r.alts, have, dead)
            tgt = make_uid(lid, parts)
            if not have(tgt):
                out.append(finding("citation", "missing_target", u, f"`{r.surface}` points to a unit that does not exist"
                                   + (" in the draft" if internal else " in the pinned corpus"), r.surface, target=tgt))
            elif dead(tgt):
                out.append(finding("citation", "deleted_target", u, f"`{r.surface}` points to a deleted unit of the pinned corpus", r.surface, target=tgt))
    return out


def lint_text(src: str, env: Env, limits: dict, kind: str = "법률", parent: str | None = None) -> list[dict]:
    doc = parse.parse_text(to_corpus_layout(src))
    units = flatten(doc)
    found = (check_complexity(units, limits) + check_style(units, style.load_rules()) + check_abbrev(units)
             + check_delegation(units, kind) + check_citations(units, env, kind, parent))
    order = {u["uid"]: i for i, u in enumerate(units)}
    found.sort(key=lambda f: (order.get(f["unit"], 0), f["check"], f["rule"], f["message"]))
    return found


def report_md(file: str, found: list[dict], limits: dict | None = None) -> str:
    out = [f"# Draft lint of {file}", "",
           f"All findings are {WORDING}s: legal discretion and interpretation may make them valid. Style rules marked "
           "`practice (unverified)` follow drafting practice whose guidance source has not been verified."]
    if limits:
        out.append(f"Complexity limits: {limits['percentile']}th percentile of the live articles of run {limits['run']}: "
                   + ", ".join(f"{k} {v}" for k, v in limits["limits"].items()) + ".")
    out.append("")
    if not found:
        out.append("No findings.")
    for f in found:
        tag = f" [{f['basis_label']}]" if f.get("basis_label") else ""
        out.append(f"- {f['label']} ({f['check']} {f['rule']}){tag}: {f['message']}" + (f" -- `{f['evidence']}`" if f["evidence"] else ""))
    return "\n".join(out) + "\n"


def run(cfg: dict, path_of, params: dict, progress) -> dict:
    files = cfg["files"]
    progress({"phase": "reading", "done": 0, "total": len(files)})
    env = Env(cfg["graph"])
    limits = load_limits(cfg["complexity_run"])
    docs, md, by = {}, [], Counter()
    for i, f in enumerate(files):
        progress({"phase": "checking", "done": i, "total": len(files)})
        found = lint_text(f.read_text(encoding="utf-8"), env, limits, cfg["kind"], cfg.get("parent"))
        docs[f.name] = found
        md.append(report_md(f.name, found, limits if i == 0 else None))
        by.update(x["check"] for x in found)
    progress({"phase": "writing", "done": len(files), "total": len(files)})
    path_of("lint.json").write_text(json.dumps({"rule": RULE, "wording": WORDING, "complexity_limits": limits, "files": docs},
                                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    path_of("lint.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    progress({"phase": "done", "done": 1, "total": 1})
    return {"counts": {"files": len(files), "findings": sum(by.values()), **dict(sorted(by.items()))}, "outputs": ["lint.json", "lint.md"]}
