#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Writes fixtures/export/analyses: the law map (MP2), the network family (PA1), the reader files (RD1), the court status rows and clause flags (RV5b) and the tax chain view (TX6/TX8).

Nothing in the output is written by hand: a tiny input (a graph of 17 invented laws, a defect list, a few reader
records, one court note and three unit flags (re/status), network metrics derived from the graph) is run through the lawmap stage and the analyses exporter of
lawlean, and what the exporter writes is the fixture. Re-run it when the export format changes:

    PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 py app/data/scripts/make-analyses-fixtures.py [--src <lawlean checkout>]

--src is the checkout whose `lawlean/lawmap` and `lawlean/export/analyses.py` are used (default: this one). The
checkout must be committed: the manifest records its commit. Laws L011357 and L011468 are the two of the main
fixtures; the others are invented ("시험 법령").
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "fixtures" / "export"
PIN = "430ea6e88c58155121b8e0ea48b900a0a425aac3"
TODAY = "2026-12-09"

# uid, title, kind, ministry, parent, n_articles
LAWS = [
    ("L011357", "개인정보 보호법", "법률", "개인정보보호위원회", None, 600),
    ("L011468", "개인정보 보호법 시행령", "대통령령", "개인정보보호위원회", "L011357", 300),
    ("L900001", "시험 법령 01", "법률", "개인정보보호위원회", None, 150),
    ("L900002", "시험 법령 01 시행령", "대통령령", "개인정보보호위원회", "L900001", 3),
    ("L900003", "시험 법령 02", "법률", "개인정보보호위원회", None, 2),
    ("L900010", "시험 법령 03", "법률", "법무부", None, 2400),
    ("L900011", "시험 법령 03 시행령", "대통령령", "법무부", "L900010", 600),
    ("L900012", "시험 법령 04", "법률", "법무부", None, 300),
    ("L900013", "시험 법령 05", "법률", "법무부", None, 3),
    ("L900014", "시험 법령 06", "법률", "법무부", None, 3),
    ("L900020", "시험 법령 07", "법률", "교육부", None, 900),
    ("L900021", "시험 법령 07 시행령", "대통령령", "교육부", "L900020", 120),
    ("L900022", "시험 법령 08", "법률", "교육부", None, 3),
    ("L900023", "시험 법령 09", "법률", "교육부", None, 2),
    ("L900030", "시험 법령 10", "법률", "국토교통부", None, 1800),
    ("L900031", "시험 법령 11", "법률", "국토교통부", None, 3),
    ("L900032", "시험 법령 10 시행규칙", "국토교통부령", "국토교통부", "L900030", 40),
]
# citing law -> cited laws (a cross-law reference each, to an article that exists in the cited law)
REFS = {
    "L011357": ["L900010", "L900020"], "L011468": ["L900010", "L900012"], "L900001": ["L011357", "L900010"],
    "L900002": ["L011357"], "L900003": ["L011357", "L900010"], "L900010": ["L900020"], "L900011": ["L900010", "L011357"],
    "L900012": ["L900010", "L900030"], "L900013": ["L900010"], "L900014": ["L900010", "L900012"],
    "L900020": ["L900010", "L900030"], "L900021": ["L900020", "L900010"], "L900022": ["L900020"], "L900023": ["L011357"],
    "L900030": ["L900010"], "L900031": ["L900030", "L900010"], "L900032": ["L900030"],
}
DELEGATIONS = {"L011357": "L011468", "L900010": "L900011", "L900020": "L900021", "L900030": "L900032", "L900001": "L900002"}
DEFECTS = [("L011357", "N1"), ("L011357", "N1"), ("L011357", "T5"), ("L900010", "N8"), ("L900012", "T6"),
           ("L900020", "N1"), ("L900031", "N1"), ("L900013", "T5")]
NETWORK_COLS = ["uid", "title", "kind", "ministry", "domain", "force", "in_degree", "out_degree", "pagerank", "kcore",
                "betweenness", "community", "community_size", "community_domain", "community_share", "burden_laws",
                "burden_articles", "burden_depth", "burden_d1", "burden_d2", "burden_d3", "burden_weighted",
                "own_domain_in_community", "mismatch"]


def jl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def run_dir(out_root: Path, stage: str, n: int) -> Path:
    d = out_root / "runs" / f"20261213-{n:06d}-{stage}-{n:04x}"
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps({"status": "succeeded", "corpus": {"pins": [{"commit": PIN}]}}), encoding="utf-8")
    return d


def make_inputs(out_root: Path) -> dict[str, Path]:
    graph = run_dir(out_root, "graph", 1)
    jl(graph / "laws.jsonl", [
        {"uid": u, "law_id": u[1:], "mst": 1, "title": t, "kind": k, "ministries": [m], "effective": "2020-01-01",
         "parent_uid": p, "n_articles": n, "n_deleted_articles": 0, "file": f"kr/{u}/{k}.md"}
        for u, t, k, m, p, n in LAWS])
    edges = []
    for src, dsts in REFS.items():
        edges += [{"src": f"{src}.A1", "kind": "ref", "via": "ext", "dst": f"{d}.A2"} for d in dsts]
    edges += [{"src": f"{s}.A3.P1", "kind": "delegation", "via": "delegation", "dst_law": d} for s, d in DELEGATIONS.items()]
    edges.append({"src": "L011357.A15.P2", "kind": "ref", "via": "internal", "dst": "L011357.A15.P1.I1"})
    jl(graph / "edges.jsonl", edges)
    for name in ("edges_lawgo_admrule.jsonl", "edges_lawgo_ordinance.jsonl"):   # the exporter reads titles from these; none here
        jl(graph / name, [])
    (graph / "law_edges.csv").write_text("source,target,type,weight\n" + "".join(
        f"{s},{d},ref,1\n" for s, ds in REFS.items() for d in ds) + "".join(
        f"{u},{p},subordinate_of,1\n" for u, _, _, _, p, _ in LAWS if p), encoding="utf-8")
    checks = run_dir(out_root, "17_check", 2)
    jl(checks / "check" / "defects.jsonl", [{"law": law, "code": code} for law, code in DEFECTS])
    return {"graph": graph, "checks": checks}


def code_state(src: Path) -> tuple[str, bool]:
    """The commit of the lawlean source the stage and the exporter ran from, and whether tracked files differ from it.
    The fixtures' own directory is left out, so regenerating them does not make the source look dirty."""
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(src), *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        return git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--untracked-files=no", "--", ".", ":(exclude)app/data/fixtures"))
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit(f"error: {src} is not a git checkout, so the code commit of the fixtures cannot be recorded")


def lawmap_run(out_root: Path, runs: dict[str, Path], src: Path) -> None:
    from lawlean.lawmap import domains as dm, stage
    cfg = {"graph": runs["graph"], "checks": runs["checks"], "lawgo_cache": None, "today": TODAY, "table": dm.load_table()}
    commit, dirty = code_state(src)
    ctx = {"corpus_commit": PIN, "code_commit": commit, "input_runs": {"graph": runs["graph"].name}}
    res = stage.run(cfg, ctx, lambda s: None)
    res["doc"]["run"]["code_dirty"] = dirty
    d = run_dir(out_root, "lawmap", 3)
    (d / "lawmap.json").write_text(json.dumps(res["doc"], ensure_ascii=False), encoding="utf-8")
    return res["doc"]


def network_run(out_root: Path, doc: dict) -> None:
    """Burden of each law: laws reachable by following ref, deleg and basis edges, by distance (PA1 definition)."""
    out: dict[str, set[str]] = {n["uid"]: set() for n in doc["nodes"]}
    for s, d, *_ in doc["edges"]:
        out[s].add(d)
    arts = {n["uid"]: n["n_articles"] for n in doc["nodes"]}
    rows = []
    for n in doc["nodes"]:
        seen, dist, q = {n["uid"]}, {}, deque([(n["uid"], 0)])
        while q:
            u, k = q.popleft()
            for v in sorted(out[u]):
                if v not in seen:
                    seen.add(v)
                    dist[v] = k + 1
                    q.append((v, k + 1))
        ds = [sum(1 for x in dist.values() if x == k) for k in (1, 2, 3)]
        w = sum(0.5 ** (x - 1) for x in dist.values())
        rows.append([n["uid"], n["title"], n["kind"], "", n["domain"], "in_force" if n["in_force"] else "not_yet",
                     n["in_degree"], len(out[n["uid"]]), "0", 1, "0", 0, len(doc["nodes"]), n["domain"], "1",
                     len(dist), sum(arts[v] for v in dist), max(dist.values(), default=0), *ds, round(w, 3), 1, 0])
    d = run_dir(out_root, "survey_network", 4)
    tsv = lambda cols, rs: "\t".join(cols) + "\n" + "".join("\t".join(str(c) for c in r) + "\n" for r in rs)
    (d / "law_metrics.network.tsv").write_text(tsv(NETWORK_COLS, rows), encoding="utf-8")
    for name, cols in (("communities.tsv", ["community", "size", "domain", "domain_laws", "in_force", "not_yet", "top_laws"]),
                       ("community_mismatch.tsv", ["uid", "article", "title", "ministry", "domain", "force", "community",
                                                    "community_size", "community_domain", "community_share",
                                                    "own_domain_in_community"]),
                       ("top_laws.tsv", ["metric", "rank", "uid", "article", "title", "value", "ministry", "domain", "force"]),
                       ("top_articles.tsv", ["metric", "rank", "uid", "article", "title", "law", "law_uid", "force",
                                             "value", "citing_laws"])):
        (d / name).write_text(tsv(cols, []), encoding="utf-8")
    (d / "counts.json").write_text(json.dumps({"laws": len(rows)}), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps({"seed": 1}), encoding="utf-8")


def bodies_run(out_root: Path) -> None:
    """A tiny registry of bodies in the PA9 column layout (the lane's own sample judged 17 of 30 rows correct)."""
    d = run_dir(out_root, "survey_bodies", 8)
    tsv = lambda cols, rs: "\t".join(cols) + "\n" + "".join("\t".join(str(c) for c in r) + "\n" for r in rs)
    bodies = [("B00001", "시험위원회", "L900010", "시험 법령 03", "법률", "L900010.A5.P1", "A5", "설치", "", "0", "법무부", "in_force", "2020-01-01", "위원회를 둔다"),
              ("B00002", "시험센터", "L900020", "시험 법령 07", "법률", "L900020.A9.P1", "A9", "설치", "", "0", "교육부", "in_force", "2020-01-01", "센터를 둔다"),
              ("B00003", "위원회", "L900030", "시험 법령 10", "법률", "L900030.A3.P1", "A3", "설치", "", "1", "국토교통부", "in_force", "2020-01-01", "위원회를 둔다")]
    cols = ["body_id", "body", "creator_law_uid", "creator_law", "kind", "creator_uid", "article", "how", "sub_body", "generic",
            "ministry", "force", "creator_promulgated", "sentence"]
    (d / "bodies.tsv").write_text(tsv(cols, bodies), encoding="utf-8")
    ecols = ["body_id", "body", "creator_law", "creator_uid", "src_uid", "src_article", "src_law", "edge", "ambiguous", "force", "generic"]
    er = []
    for b in bodies:
        er.append([b[0], b[1], b[2], b[5], b[5], b[5].rsplit(".", 1)[0], b[2], "creates", 0, "in_force", b[9]])
    for body, law, art, n in (("B00001", "L900012", "L900012.A2", 3), ("B00001", "L900013", "L900013.A1", 1), ("B00001", "L900014", "L900014.A1", 2),
                              ("B00002", "L900022", "L900022.A1", 1), ("B00003", "L900031", "L900031.A2", 2)):
        b = next(x for x in bodies if x[0] == body)
        for k in range(n):
            er.append([body, b[1], b[2], b[5], f"{art}.P{k + 1}", art, law, "refers", 0, "in_force", b[9]])
    (d / "body_edges.tsv").write_text(tsv(ecols, er), encoding="utf-8")
    (d / "law_metrics.bodies.tsv").write_text(tsv(["uid", "title", "kind", "ministry", "force", "bodies_created", "refs_out", "refs_in_other_laws"],
                                                  [["L900010", "시험 법령 03", "법률", "법무부", "in_force", 1, 0, 6]]), encoding="utf-8")
    (d / "duplicate_names.tsv").write_text(tsv(["body", "n"], []), encoding="utf-8")
    (d / "near_duplicate_names.tsv").write_text(tsv(["a", "b"], []), encoding="utf-8")
    (d / "samples.tsv").write_text(tsv(["key", "sentence"], []), encoding="utf-8")
    (d / "counts.json").write_text(json.dumps({"bodies": len(bodies)}), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps({"seed": 1}), encoding="utf-8")


def survey_runs(out_root: Path, doc: dict) -> None:
    """Complexity, style and delegation-scope families with values that differ from law to law (PV1, PV3 charts)."""
    tsv = lambda cols, rs: "\t".join(cols) + "\n" + "".join("\t".join(str(c) for c in r) + "\n" for r in rs)
    nodes = doc["nodes"]
    force = lambda n: "in_force" if n["in_force"] else "not_yet_in_force"
    year = lambda i: 2018 + i % 6
    ccols = ["uid", "title", "kind", "ministry", "force", "promulgated", "n_articles", "n_live", "branch_density", "deleted_shell_share",
             "max_sentence_len_p90", "max_sentence_len_mean", "mean_sentence_len_mean", "max_depth_mean", "dampi_mean", "igyeongu_mean",
             "danseo_mean", "paren_depth_mean", "quote_per_sentence_mean"]
    rows = []
    for i, n in enumerate(nodes):
        rows.append([n["uid"], n["title"], n["kind"], n["group"], force(n), f"{year(i)}-03-01", 10 + i, 10 + i, round(0.02 * (i % 7), 4), 0,
                     100 + 9 * i, 60 + 7 * i, 40 + 3 * i, round(1 + (i % 5) * 0.4, 4), round(0.05 * (i % 4), 4), round(0.02 * (i % 3), 4),
                     round(0.01 * (i % 5), 4), round(0.3 * (i % 3), 4), round(0.1 * (i % 6), 4)])
    d = run_dir(out_root, "survey_complexity", 9)
    (d / "law_metrics.complexity.tsv").write_text(tsv(ccols, rows), encoding="utf-8")
    key = ["key", "force", "n_laws", "n_articles", "n_live", "deleted_shell_share", "branch_share", "max_sentence_len_mean", "max_sentence_len_p90",
           "mean_sentence_len_mean", "mean_sentence_len_p90", "max_depth_mean", "max_depth_p90", "dampi_mean", "dampi_p90", "igyeongu_mean",
           "igyeongu_p90", "danseo_mean", "danseo_p90", "paren_depth_mean", "paren_depth_p90", "quote_per_sentence_mean", "quote_per_sentence_p90"]
    trend = []
    for y in range(2018, 2024):
        for f in ("in_force", "not_yet_in_force"):
            if f == "not_yet_in_force" and y < 2021:
                continue
            k = y - 2018 + (3 if f == "not_yet_in_force" else 0)
            trend.append([y, f, 3 + k, 100 * (1 + k), 100 * (1 + k), 0.02, 0.05, 70 + 4 * k, 130 + 6 * k, 50 + 2 * k, 90, round(1.3 + 0.07 * k, 3), 2,
                          round(0.08 + 0.01 * k, 3), 1, 0.03, 0, 0.01, 0, 0.2, 1, 0.05, 0])
    (d / "trend_by_year.tsv").write_text(tsv(key, trend), encoding="utf-8")
    mins = sorted({n["group"] for n in nodes})
    (d / "by_ministry.tsv").write_text(tsv(key, [[m, "in_force", 3, 100, 100, 0.02, 0.05, 80, 130, 50, 90, 1.5, 2, 0.1, 1, 0.03, 0, 0.01, 0, 0.2, 1, 0.05, 0] for m in mins]), encoding="utf-8")
    (d / "article_metrics.complexity.tsv").write_text(tsv(["uid", "law_uid", "force", "title", "score"], []), encoding="utf-8")
    (d / "top_articles.tsv").write_text(tsv(["rank", "law", "ministry", "uid", "title", "score"], []), encoding="utf-8")
    (d / "counts.json").write_text(json.dumps({"laws": len(nodes)}), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps({"seed": 1}), encoding="utf-8")
    rules = [f"S{k:02d}" for k in range(1, 14)]
    scols = ["uid", "title", "kind", "ministry", "force", "promulgated"] + [f"n_{r}" for r in rules] + ["rules_hit", "total"]
    srows = []
    for i, n in enumerate(nodes):
        hits = [((i * (k + 3)) % 5) if (i + k) % 3 else 0 for k in range(13)]
        srows.append([n["uid"], n["title"], n["kind"], n["group"], force(n), f"{year(i)}-03-01", *hits, sum(1 for h in hits if h), sum(hits)])
    d = run_dir(out_root, "survey_style", 10)
    (d / "law_metrics.style.tsv").write_text(tsv(scols, srows), encoding="utf-8")
    (d / "rule_counts.tsv").write_text(tsv(["id", "label", "kind", "basis", "occurrences", "occurrences_in_force", "occurrences_not_yet", "laws", "laws_in_force", "laws_not_yet",
                                            "share_of_in_force_laws", "suggestion", "source"],
                                           [[r, f"rule {r}", "match", "practice (unverified)", 10, 9, 1, 5, 4, 1, 0.2, "", "fixture"] for r in rules]), encoding="utf-8")
    (d / "by_ministry.tsv").write_text(tsv(["ministry", "force", *rules], [[m, "in_force", *range(13)] for m in mins]), encoding="utf-8")
    (d / "by_promulgation_year.tsv").write_text(tsv(["year", "force", "laws", *rules], [[y, "in_force", 3, *range(13)] for y in range(2018, 2024)]), encoding="utf-8")
    (d / "samples.tsv").write_text(tsv(["key", "snippet"], []), encoding="utf-8")
    (d / "counts.json").write_text(json.dumps({"laws_with_any_hit": len(nodes), "occurrences": 1}), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps({"seed": 1}), encoding="utf-8")
    dcols = ["uid", "title", "kind", "ministry", "force", "n_delegations", "n_stated", "n_partial", "n_blanket", "n_procedure", "n_unclassified", "blanket_share", "candidates"]
    drows = [[n["uid"], n["title"], n["kind"], n["group"], force(n), 4 + i % 5, 2, 1, i % 3, 0, 0, round((i % 3) / (4 + i % 5), 4), i % 3]
             for i, n in enumerate(nodes) if i % 2 == 0]
    d = run_dir(out_root, "survey_delegation_scope", 11)
    (d / "law_metrics.delegation_scope.tsv").write_text(tsv(dcols, drows), encoding="utf-8")
    (d / "by_ministry.tsv").write_text(tsv(["ministry", "force", "stated", "partial", "blanket", "procedure", "unclassified", "candidate"], []), encoding="utf-8")
    (d / "delegations.scope.tsv").write_text(tsv(["uid", "law", "law_kind", "ministry", "sentence", "article_title"], []), encoding="utf-8")
    (d / "samples.tsv").write_text(tsv(["key", "sentence", "article_title"], []), encoding="utf-8")
    (d / "counts.json").write_text(json.dumps({"delegations": 1}), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps({"seed": 1}), encoding="utf-8")


def reader_runs(out_root: Path) -> None:
    law = "L011357"
    a15 = {"uid": f"{law}.A15", "law": law, "law_title": "개인정보 보호법", "label": "제15조", "title": "수집", "in_force": True,
           "later_text": False,
           "mutatis": [{"unit": f"{law}.A15.P4", "surface": "준용한다", "negated": False, "status": "decided", "rule": "mutatis/1",
                        "substitutions": [{"from": "제3조", "to": "제15조", "rule_based": True}],
                        "targets": [{"uid": "L900010.A3", "article": "L900010.A3", "law": "L900010", "label": "제3조", "text": ""},
                                    {"uid": "L011357.A17", "article": "L011357.A17", "law": law, "label": "제17조", "text": ""}]}],
           "terms": {"used": [{"term": "개인정보", "form": "main", "scope": "law", "defined_in": f"{law}.A2.I1", "defined_law": law,
                               "definition": "", "units": [f"{law}.A15.P1"], "n_used": 1},
                              {"term": "정보주체", "form": "delegation_fill", "scope": "law", "defined_in": f"{law}.A2.I3", "defined_law": law,
                               "definition": "", "units": [f"{law}.A15.P2"], "n_used": 1, "uncertain": True,
                               "why": "term filled in from a delegation (delegation_fill)"}],
                     "n_used": 2, "defines": []},
           "delegation": {
               "delegates": [{"kind": "delegation", "level": "law", "unit": f"{law}.A15.P3", "instrument": "대통령령", "dst": "L011468",
                              "via": "delegation", "what": "방법", "surface": "대통령령으로 정하", "dst_title": "시행령"}],
               "lower_articles": [{"depth": 1, "article": "L011468.A14", "law": "L011468", "law_title": "시행령", "label": "제14조",
                                   "units": ["L011468.A14.P1"], "cites": f"{law}.A15", "surface": "법 제15조"}],
               "admrule": [{"kind": "delegation", "level": "admrule", "unit": f"{law}.A15.P5", "dst": "R33600", "title": "고시",
                            "target_kind": "고시", "link": "고시하여야 한다", "via": "lawgo"}],
               "ordinance": [{"kind": "delegation", "level": "ordinance", "unit": f"{law}.A15.P6", "dst": "O2212719", "title": "조례",
                              "link": "조례로", "via": "lawgo"}],
               "upper": []},
           "effective": {"law": law, "promulgated": "2023-03-14", "effective": "2023-09-15", "status": "시행", "later_text": False,
                         "amended": [], "law_decisions": [], "n_buchik_blocks": 1, "n_mentions": 1,
                         "mentions": [{"block": 0, "promulgation": "2023-03-14", "label": "제2조", "title": "경과조치", "text": "",
                                       "uncertain": True, "transitional": {"applies_old": True, "phrase": "종전의 규정에 따른다"}}]},
           "decisions": [{"kind": "nonconforming", "decided": "2022-03-31", "case_no": "2020헌가1", "part": "제1항 제1호",
                          "legislative_action": "개정 시한 2023-12-31", "source": "law text"}],
           "parts": ["mutatis", "terms", "delegation", "effective", "decisions"], "lineage": {}, "bytes": 1}
    a22 = dict(a15, uid=f"{law}.A22", label="제22조", title="동의", mutatis=[], parts=["delegation"],
               delegation={"delegates": [], "lower_articles": [], "admrule": [], "ordinance": [], "upper": [
                   {"kind": "basis", "article": "L900010.A3", "law": "L900010", "units": ["L900010.A3.P1"]}]})
    b = run_dir(out_root, "reader_bundle", 5)
    jl(b / "bundles" / f"{law}.jsonl", [a15, a22])
    i = run_dir(out_root, "reader_impact", 6)
    jl(i / "impact_articles.jsonl", [{
        "uid": f"{law}.A15", "law": law, "label": "제15조", "title": "수집", "deleted": False, "later_text": False,
        "counts": {"1": {"all": 3, "later": 0}, "2": {"all": 2, "later": 0}}, "laws_d1": 3,
        "entries": [
            {"depth": 1, "article": "L011468.A14", "kind": "basis", "via": ["parent"], "src_units": ["L011468.A14.P1"],
             "target_units": [f"{law}.A15.P3"], "n_edges": 1},
            {"depth": 1, "article": f"{law}.A22", "kind": "ref", "via": ["internal"], "src_units": [f"{law}.A22.P1.I1"],
             "target_units": [f"{law}.A15.P1.I1"], "n_edges": 1},
            {"depth": 1, "article": "L900010.A5", "kind": "ref", "via": ["ext"], "src_units": ["L900010.A5.P1"],
             "target_units": [f"{law}.A15"], "n_edges": 1},
            {"depth": 2, "article": "L011468.A15", "kind": "basis", "via": ["parent"], "from": "L011468.A14"}],
        "entries_truncated": False,
        "lower": [{"kind": "delegation", "level": "law", "unit": f"{law}.A15.P3", "instrument": "대통령령", "dst": "L011468",
                   "via": "delegation", "what": "방법"},
                  {"kind": "delegation", "level": "admrule", "unit": f"{law}.A15.P5", "dst": "R33600", "title": "고시",
                   "target_kind": "고시", "link": "고시하여야 한다", "via": "lawgo"},
                  {"kind": "delegation", "level": "ordinance", "unit": f"{law}.A15.P6", "dst": "O2212719", "title": "조례",
                   "link": "조례로", "via": "lawgo"}],
        "lower_counts": {"delegation_law": 1}, "bodies": None, "lineage": {}}])
    jl(i / "impact_units.jsonl", [])
    o = run_dir(out_root, "reader_obligations", 7)
    (o / "obligations").mkdir()
    sheet = {"law": law, "title": "개인정보 보호법", "kind": "법률", "effective": "2023-09-15", "later_text": False, "n_items": 3,
             "actors": [
                 {"actor": "개인정보처리자", "class": "private", "n": 2, "n_uncertain": 0, "items": [
                     {"unit": f"{law}.A15.P1", "article": f"{law}.A15", "label": "제15조", "text": "", "actor": "개인정보처리자",
                      "actor_class": "private", "actor_group": "controller",
                      "filings": [{"noun": "신고", "kind": "notify", "surface": ""}], "to": ["보호위원회"],
                      "deadline": [{"amount": 30, "unit": "day", "phrase": "30일 이내", "surface": "30일 이내"}],
                      "forms": [{"surface": "", "form": "별지 제1호서식", "unit": "L011468.A14.P1", "law": "L011468", "where": "lower article L011468.A14"}],
                      "sanctions": [{"unit": f"{law}.A75.P1", "article": f"{law}.A75", "category": "과태료", "sorts": ["fine"],
                                     "max_won": 30000000, "mandatory": True, "imposer": "보호위원회", "rule": "sanction/1", "match": "exact"}]},
                     {"unit": f"{law}.A22.P1", "article": f"{law}.A22", "label": "제22조", "text": "", "actor": "개인정보처리자",
                      "actor_class": "private", "filings": [{"noun": "등록", "kind": "register", "surface": ""}], "to": [],
                      "deadline": [], "forms": [],
                      "sanctions": [{"unit": f"{law}.A75.P2", "article": f"{law}.A75", "category": "징역", "max_prison_months": 12,
                                     "rule": "sanction/1", "match": "ancestor", "uncertain": True}],
                      "uncertain": True, "why": "inherited from the parent unit"}]},
                 {"actor": "(unknown)", "class": "unknown", "n": 1, "n_uncertain": 1, "items": [
                     {"unit": f"{law}.A15.P3", "article": f"{law}.A15", "label": "제15조", "text": "", "actor": "(unknown)",
                      "actor_class": "unknown", "filings": [{"noun": "보고", "kind": "report", "surface": ""}], "to": [],
                      "deadline": [{"amount": None, "unit": None, "phrase": "지체 없이", "surface": "지체 없이", "open_texture": True}],
                      "forms": [], "sanctions": [], "uncertain": True, "why": "no actor of the table in the unit or its parents"}]}],
             "lineage": {"graph_run": "fixture"}}
    (o / "obligations" / f"{law}.json").write_text(json.dumps(sheet, ensure_ascii=False), encoding="utf-8")


def status_runs(out_root: Path) -> None:
    """The inputs of re/status (RV5b), invented in the shape of the real runs: a cc_status run with one court note and an
    enumerate run whose units carry in-force flags. The exporter (lawlean/export/status.py) turns them into the fixture, so
    re/status is rebuilt like every other family. A unit flag that is in force by its article date says nothing and is not
    exported, so the fixture's in-force flag is dated by the law (basis "law"). The clause text of a "clause" flag is given
    here on purpose: the exporter drops it."""
    law = "L011357"
    cc = run_dir(out_root, "cc_status", 12)
    jl(cc / "cc_status.jsonl", [{
        "law_uid": law, "article": "A15", "target": f"{law}.A15", "kind": "nonconforming", "result": "헌법불합치", "case_no": "2020헌가1",
        "decided": "2022-03-31", "deadline": "2023-12-31", "legislative_action": "개정", "part": "제1항",
        "raw": "[헌법불합치, 2020헌가1, 2022.3.31 ... 2023.12.31을 시한으로 계속 적용]", "source": "lawgo_note", "effective": "2023-09-15"}])
    en = run_dir(out_root, "01_enumerate", 13)
    jl(en / "units.jsonl", [
        {"uid": f"{law}.A15", "in_force": True, "effective": "2023-09-15", "flag_basis": "article"},
        {"uid": f"{law}.A15.P2", "in_force": False, "effective": "2024-01-01", "flag_basis": "clause", "clause": "제2항은 2024년 1월 1일부터 시행한다."},
        {"uid": f"{law}.A15.P1.I1", "in_force": True, "effective": "2023-09-15", "flag_basis": "law"}])


def bracket_rows() -> list[dict]:
    """The 제55조제1항 brackets (limits in won, rate in hundredths); base = tax at the lower limit, computed row by row."""
    lims = [14_000_000, 50_000_000, 88_000_000, 150_000_000, 300_000_000, 500_000_000, 1_000_000_000]
    rates = [6, 15, 24, 35, 38, 40, 42, 45]
    out, base = [], 0
    for k, r in enumerate(rates):
        lo = lims[k - 1] if k else None
        up = lims[k] if k < len(lims) else None
        t = lo or 0
        label = (f"{lo // 10_000:,}만원 초과" if lo else "") + (f" {up // 10_000:,}만원 이하" if up else "")
        tax = f"과세표준의 {r}퍼센트" if not lo else f"{base // 10_000:,}만원 + {lo // 10_000:,}만원을 초과하는 금액의 {r}퍼센트"
        out.append({"lower": lo, "upper": up, "text": {"bracket": label.strip() or f"{up // 10_000:,}만원 이하", "tax": tax},
                    "base": base, "threshold": t, "rate_num": Fraction(r, 100).numerator, "rate_den": Fraction(r, 100).denominator})   # reduced, as ratetable.py writes them
        if up:
            base += (up - t) * r // 100
    return out


def tax_runs(out_root: Path, src: Path) -> None:
    """A tax_chain run whose `tax_view.json` is built by lawlean.tax.readerview from a few invented records (TX8).

    The statute-text fields (`text`, `context`, `heading`) are filled in here on purpose: the exporter drops them,
    and the fixture shows that it does. Uids are the real tax-law uids so the app's tax tests can read them."""
    from lawlean.tax import readerview as RV

    def nd(i, ko, stage, uid, label):
        return {"id": i, "korean": ko, "kind": "amount", "stage": stage, "law": "소득세법", "status": "in_force", "found_by": "pilot_quantities",
                "defined_at": [{"uid": uid, "label": label, "kind": "법률", "status": "in_force"}]}

    nodes = [
        nd("business_income_amount", "사업소득금액", "income", "L001565.A19.P2", "제19조제2항"),
        nd("interest_income_amount", "이자소득금액", "income", "L001565.A16.P2", "제16조제2항"),
        nd("dividend_income_amount", "배당소득금액", "income", "L001565.A17.P2", "제17조제2항"),
        nd("income_deduction_amount", "종합소득공제", "aggregate", "L001565.A50.P1", "제50조제1항"),
        nd("carried_loss_amount", "이월결손금", "aggregate", "L001565.A45.P3", "제45조제3항"),
        nd("nontaxable_income_amount", "비과세소득", "aggregate", "L001565.A12.P1", "제12조제1항"),
        nd("aggregate_income_amount", "종합소득금액", "aggregate", "L001565.A14.P2", "제14조제2항"),
        {"id": "aggregate_taxable_income", "korean": "종합소득과세표준", "kind": "amount", "stage": "base", "law": "소득세법",
         "status": "in_force", "found_by": "pilot_quantities", "defined_at": [{"uid": "L001565.A14.P2", "label": "제14조제2항", "kind": "법률", "status": "in_force"}]},
        {"id": "aggregate_computed_tax", "korean": "종합소득산출세액", "kind": "amount", "stage": "tax", "law": "소득세법",
         "status": "in_force", "found_by": "pilot_quantities", "defined_at": [{"uid": "L001565.A55.P1", "label": "제55조제1항", "kind": "법률", "status": "in_force"}]},
        {"id": "necessary_expenses", "korean": "필요경비", "kind": "amount", "stage": "income", "law": "소득세법",
         "status": "in_force", "found_by": "pilot_quantities", "defined_at": [{"uid": "L001565.A97.P2.I2", "label": "제97조제2항제2호", "kind": "법률", "status": "in_force"}]},
    ]
    edges = [
        {"kind": "operation", "id": "op:L001565.A14.P2#0", "unit": "L001565.A14.P2", "label": "제14조제2항", "file": "소득세법/법률",
         "operations": ["sum"], "operands": [{"node": "business_income_amount"}, {"node": "interest_income_amount"}, {"node": "dividend_income_amount"}],
         "result": "aggregate_income_amount", "text": "종합소득금액은 이자소득금액, 배당소득금액, 사업소득금액을 합산한 금액으로 한다.", "status": "in_force", "confidence": "exact"},
        {"kind": "operation", "id": "op:L001565.A14.P2#1", "unit": "L001565.A14.P2", "label": "제14조제2항", "file": "소득세법/법률",
         "operations": ["minus"], "operands": [{"node": "aggregate_income_amount"}, {"node": "income_deduction_amount"}, {"node": "carried_loss_amount"}, {"node": "nontaxable_income_amount"}],
         "result": "aggregate_taxable_income",
         "text": "종합소득과세표준은 종합소득금액에서 종합소득공제를 뺀 금액으로 한다.", "status": "in_force", "confidence": "exact"},
        {"kind": "operation", "id": "op:L001565.A55.P1#1", "unit": "L001565.A55.P1", "label": "제55조제1항", "file": "소득세법/법률",
         "operations": ["multiply"], "operands": [{"node": "aggregate_taxable_income"}], "result": "aggregate_computed_tax",
         "text": "거주자의 종합소득에 대한 소득세는 종합소득과세표준에 세율을 적용하여 계산한 금액을 그 세액으로 한다.", "status": "in_force", "confidence": "exact"},
        {"kind": "delegation", "id": "deleg:L001565.A14.P2#1", "unit": "L001565.A14.P2", "phrase": "대통령령으로 정하는", "delegate": "대통령령",
         "nodes_near": ["aggregate_taxable_income"], "context": "대통령령으로 정하는 금액", "to_units": [], "to_count": 0, "match": "none", "status": "in_force"},
        {"kind": "delegation", "id": "deleg:L001565.A97.P2.I2#1", "unit": "L001565.A97.P2.I2", "phrase": "대통령령으로 정하는 금액", "delegate": "대통령령",
         "nodes_near": ["necessary_expenses"], "context": "자산별로 대통령령으로 정하는 금액을 더한 금액", "to_units": [], "to_count": 0, "match": "none", "status": "in_force"},
    ]
    tables = [{"id": "table:L001565.A55.P1", "unit": "L001565.A55.P1", "label": "제55조제1항", "heading": "세율", "status": "in_force",
               "quantity": "aggregate_computed_tax", "parse": "parsed",
               "rows": bracket_rows()}]
    run = out_root / "runs" / "20261222-130000-tax_chain-0001"
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"status": "succeeded", "corpus": {"pins": [{"commit": PIN}]}, "code": {"commit": "c" * 40, "dirty": False}}), encoding="utf-8")
    (run / "tax_view.json").write_text(json.dumps(RV.build(nodes, edges, tables, meta={"run": run.name}), ensure_ascii=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=HERE.parents[2], help="lawlean checkout holding the stage and the exporter")
    a = ap.parse_args()
    src = a.src.resolve()
    if not (src / "lawlean" / "export" / "analyses.py").is_file() or not (src / "lawlean" / "lawmap" / "stage.py").is_file():
        print(f"error: {src} has no lawlean/export/analyses.py or lawlean/lawmap/stage.py. Regenerating these fixtures needs lane D's "
              "exporter, which is not in this checkout until lane D is merged into main. Pass --src <lane D checkout>.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(src))
    from lawlean.export import analyses as A

    tmp = Path(tempfile.mkdtemp(prefix="lawlean-fixtures-"))
    try:
        runs = make_inputs(tmp)
        doc = lawmap_run(tmp, runs, src)
        network_run(tmp, doc)
        bodies_run(tmp)
        survey_runs(tmp, doc)
        reader_runs(tmp)
        tax_runs(tmp, src)
        status_runs(tmp)
        dest = tmp / "dest"
        dest.mkdir()
        A.PA = {"network": A.PA["network"], "bodies": A.PA["bodies"],
                "complexity": A.PA["complexity"], "style": A.PA["style"], "delegation_scope": A.PA["delegation_scope"]}          # the other PA families are not part of the fixture
        A.export_analyses(dest, tmp, {"map", "pa", "re", "tax"}, {}, workers=1, allow_dirty=True)
        target = OUT / "analyses"
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(dest / "analyses", target)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"wrote {OUT / 'analyses'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
