# SPDX-License-Identifier: Apache-2.0
"""HS3: scan the pinned legalize-kr text for clause-final predicates of every modality, group, sample, write packets.

Corpus walk, unit uids and the law-level in-force split are HS1's (`lawlean.survey.cannot.run.scan_doc`, `IN_FORCE`/`LATER`): a
law whose frontmatter 시행일자 is after the pin date is `not_yet_in_force`. The files are scanned by a process pool (the clause
splitter of the harness is slow on the whole corpus); results are consumed in file order, so the run is deterministic. Hits are
streamed to `hits/<modality>.jsonl.gz`; identical (modality, sentence, attached verb) are kept once (`pid_alias.tsv`). No model is called.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lawlean.corpus.parse import parse_file
from lawlean.survey.cannot import run as hs1
from lawlean.survey.cannot.run import IN_FORCE, LATER, write_jsonl, write_tsv

from . import extract, sample

SCHEMA = "lawlean.modal-study/v1"
TARGET_TOTAL = 30000
SEED = 20261222
MIN_GROUP = 10       # verb groups with fewer distinct sentences go to the modality's (rare) pool
AMEND_TARGET = 1000  # amendment instructions are sampled on their own, small
RARE_CAP = 500       # sample cap of one (rare) pool
PROMPT_DIR = Path(__file__).resolve().parents[3] / "prompts" / "modal"
OPENCODE_PROMPT = PROMPT_DIR / "opencode.md"
PACKET_FIELDS = ("pid", "uid", "law", "kind", "force", "article", "modality", "sentence", "clause", "attached", "object", "subject", "condition",
                 "proviso", "group", "role", "form", "negated", "modality_full", "attached_quality", "joiner")
KEEP = ("pid", "uid", "law", "law_uid", "kind", "force", "article", "modality", "modality_full", "negated", "sentence", "clause", "attached",
        "attached_source", "action", "object", "subject", "condition", "proviso", "junyong", "passive", "role", "form", "offset", "group", "attached_quality", "joiner")


class PidRegistry:
    """One pid per hit. The corpus walk gives sha1(uid:offset), and a uid is not always unique (two addenda blocks of a law
    whose promulgation numbers restart share it), so the n-th later hit with the same uid and offset hashes "uid:offset#n".
    The first keeps the pid of the walk, which is the pid of earlier runs. A hash that two different keys share is made
    longer; if that is taken too, the run stops. The files are read in a fixed order, so a rerun gives the same pids."""

    def __init__(self) -> None:
        self.seen: Counter = Counter()
        self.used: set[str] = set()
        self.repeats = 0        # hits whose (uid, offset) an earlier hit had
        self.widened = 0        # hits whose short hash another key had

    def assign(self, uid: str, offset: int) -> str:
        n = self.seen[(uid, offset)]
        self.seen[(uid, offset)] += 1
        key = f"{uid}:{offset}#{n}" if n else f"{uid}:{offset}"
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()
        self.repeats += bool(n)
        for size in (10, 20):
            pid = "h" + digest[:size]
            if pid not in self.used:
                self.used.add(pid)
                self.widened += size > 10
                return pid
        raise RuntimeError(f"pid collision that cannot be resolved: {pid} for {key}")


def group_of(h: dict) -> str:
    return f"{h['modality']}|{h['attached']}"


def _scan_file(args: tuple[str, str]) -> tuple[list[dict], list[dict]]:
    path, pin_date = args
    f = Path(path)
    try:
        doc = parse_file(f)
    except Exception as e:  # noqa: BLE001
        return [], [{"error": repr(e), "file": path}]
    hits = []
    for h in hs1.scan_doc(doc, f.stem, pin_date, extract.hits_in_unit, group_of):
        hits.append({k: h[k] for k in KEEP if k in h})
    return hits, []


def scan(repo: Path, pin_date: str, limit: int | None, workers: int, say):
    """Yield (hits, errors) per law file, in sorted file order."""
    files = sorted((repo / "kr").glob("*/*.md"))
    if limit:
        files = files[:limit]
    jobs = [(str(f), pin_date) for f in files]
    if workers <= 1:
        for i, j in enumerate(jobs, 1):
            if i % 250 == 0:
                say(f"scan {i}/{len(jobs)}")
            yield _scan_file(j)
        return
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for i, r in enumerate(ex.map(_scan_file, jobs, chunksize=4), 1):
            if i % 250 == 0:
                say(f"scan {i}/{len(jobs)}")
            yield r


class Acc:
    """Incremental tables over the hit stream: per-group counts and one representative per (modality, sentence, attached verb)."""

    def __init__(self) -> None:
        self.groups: dict[tuple[str, str], dict] = {}
        self.reps: dict[tuple, dict] = {}
        self.dups: dict[tuple, list[str]] = defaultdict(list)
        self.by_mod_force: Counter = Counter()
        self.by_mod_kind: Counter = Counter()
        self.by_mod_role: Counter = Counter()
        self.by_mod_source: Counter = Counter()
        self.negated: Counter = Counter()
        self.by_mod_quality: Counter = Counter()

    def add(self, h: dict) -> None:
        m, a, fk = h["modality"], h["attached"], h["force"]
        self.by_mod_force[(m, fk)] += 1
        self.by_mod_kind[(m, h["kind"])] += 1
        self.by_mod_role[(m, h["role"])] += 1
        self.by_mod_source[(m, h["attached_source"])] += 1
        self.negated[m] += bool(h["negated"])
        self.by_mod_quality[(m, h["attached_quality"])] += 1
        g = self.groups.setdefault((m, a), {"modality": m, "attached": a, "hits": 0, "in_force": 0, "not_yet_in_force": 0, "assertion": 0, "coordinated": 0, "condition": 0, "adverbial": 0,
                                           "negated": 0, "passive": 0, "proviso": 0, "junyong": 0, "kinds": Counter(), "laws": set()})
        g["hits"] += 1
        g[fk] += 1
        g[h["role"]] += 1
        for k in ("negated", "passive", "proviso", "junyong"):
            g[k] += bool(h[k])
        g["kinds"][h["kind"]] += 1
        g["laws"].add(h["law_uid"])
        key = (m, h["sentence"], a)
        r = self.reps.get(key)
        if r is None:
            self.reps[key] = h
        elif h["force"] == IN_FORCE and r["force"] != IN_FORCE:      # an in-force hit represents the identical sentence
            self.dups[key].append(r["pid"])
            self.reps[key] = h
        else:
            self.dups[key].append(h["pid"])

    def alias_rows(self) -> list[dict]:
        return [{"pid": p, "representative": self.reps[k]["pid"]} for k, ps in self.dups.items() for p in ps]


def group_rows(acc: Acc, reps_by_group: dict, sampled_by_group: dict, k: int, include: set[str], pool_name: dict, pools: dict, sampled_by_pool: dict) -> list[dict]:
    rows = []
    for (m, a), g in acc.groups.items():
        gk = f"{m}|{a}"
        reps = reps_by_group.get(gk, [])
        smp = sampled_by_group.get(gk, [])
        n, s = len(reps), len(smp)
        pool = pool_name.get(gk, "")
        rare = bool(pool) and sample.is_rare(pool)
        pn, ps = len(pools.get(pool, ())), len(sampled_by_pool.get(pool, ()))
        rows.append({"modality": m, "attached": a, "hits": g["hits"], "in_force": g["in_force"], "not_yet_in_force": g["not_yet_in_force"],
                     "reps": n, "sampled": s if m in include else 0, "pool": pool, "mode": ("excluded" if m not in include else "rare_pool" if rare else "full" if n <= k else "sampled"),
                     "weight": round(pn / ps, 4) if ps else "", "sampled_in_force": sum(h["force"] == IN_FORCE for h in smp),
                     "sampled_법률": sum(h["kind"] == "법률" for h in smp), "sampled_시행령": sum(h["kind"] == "시행령" for h in smp),
                     "sampled_시행규칙": sum(h["kind"] == "시행규칙" for h in smp),
                     "kind_법률": g["kinds"].get("법률", 0), "kind_시행령": g["kinds"].get("시행령", 0), "kind_시행규칙": g["kinds"].get("시행규칙", 0),
                     "kind_other": sum(v for kk, v in g["kinds"].items() if kk not in ("법률", "시행령", "시행규칙")), "laws": len(g["laws"]),
                     "assertion": g["assertion"], "coordinated": g["coordinated"], "condition": g["condition"], "adverbial": g["adverbial"], "negated": g["negated"], "passive": g["passive"],
                     "proviso": g["proviso"], "junyong": g["junyong"],
                     "example": (reps[0]["sentence"][:160] if reps else "")})
    rows.sort(key=lambda r: (r["modality"], -r["hits"], r["attached"]))
    return rows


def packet_line(h: dict) -> dict:
    return {k: h.get(k) for k in PACKET_FIELDS}


def prompt_sha() -> str:
    return hashlib.sha256(OPENCODE_PROMPT.read_bytes()).hexdigest() if OPENCODE_PROMPT.exists() else ""


def run(repo: Path, out_dir: Path, pin_date: str, limit: int | None = None, say=None, workers: int = 8, target: int = TARGET_TOTAL,
        seed: int = SEED, include_cannot: bool = False, packet_size: int = sample.PACKET_TARGET, min_group: int = MIN_GROUP,
        rare_cap: int = RARE_CAP, amend_target: int = AMEND_TARGET) -> dict:
    t0 = time.monotonic()
    say = say or (lambda m: print(m, file=sys.stderr, flush=True))
    (out_dir / "hits").mkdir(exist_ok=True)
    acc, errors, pids = Acc(), [], PidRegistry()
    fh: dict[str, gzip.GzipFile] = {}
    n_hits = 0
    try:
        for hits, errs in scan(repo, pin_date, limit, workers, say):
            errors += errs
            for h in hits:
                h["pid"] = pids.assign(h["uid"], h["offset"])
                m = h["modality"]
                if m not in fh:
                    fh[m] = gzip.open(out_dir / "hits" / f"{m}.jsonl.gz", "wt", encoding="utf-8", newline="\n", compresslevel=3)
                fh[m].write(json.dumps(h, ensure_ascii=False) + "\n")
                acc.add(h)
                n_hits += 1
    finally:
        for f in fh.values():
            f.close()
    say(f"scanned: {n_hits} hits, {len(errors)} parse errors, {len(acc.reps)} distinct")
    include = {m for m in extract.MODALITIES if m != "non_predicate" and (include_cannot or m != "cannot")}
    reps_by_group: dict[str, list[dict]] = defaultdict(list)
    for h in acc.reps.values():
        reps_by_group[group_of(h)].append(h)
    pools: dict[str, list[dict]] = defaultdict(list)
    pool_name: dict[str, str] = {}
    for g, rows in reps_by_group.items():
        m, a = g.split("|", 1)
        if m in include:
            pool_name[g] = sample.pool_of(m, a, len(rows), min_group)
            pools[pool_name[g]] += rows
    main = {p: v for p, v in pools.items() if not p.startswith("amendment|")}
    amend = {p: v for p, v in pools.items() if p.startswith("amendment|")}
    k, sampled_by_pool = sample.sample_pools(main, target, seed, rare_cap)
    k_amend, s_amend = sample.sample_pools(amend, amend_target, seed, rare_cap) if amend else (0, {})
    sampled_by_pool.update(s_amend)
    for p, rows in sampled_by_pool.items():
        for h in rows:
            h["group"] = p
    sampled_by_group: dict[str, list[dict]] = defaultdict(list)
    for p, rows in sampled_by_pool.items():
        for h in rows:
            sampled_by_group[group_of(h)].append(h)
    n_pools = sum(1 for p in pools if not sample.is_rare(p))
    say(f"K={k} over {n_pools} groups + {len(pools) - n_pools} rare pools, sample {sum(len(v) for v in sampled_by_pool.values())} lines")
    (out_dir / "packets").mkdir(exist_ok=True)
    (out_dir / "opencode").mkdir(exist_ok=True)
    per_mod: dict[str, dict] = {}
    packets_meta = []
    for m in extract.MODALITIES:
        if m not in include:
            continue
        lines = [h for g, rows in sampled_by_group.items() if g.split("|", 1)[0] == m for h in rows]
        pk = sample.build_packets(lines, m, packet_size, seed)
        for name, rows in pk:
            write_jsonl(out_dir / "packets" / f"{name}.jsonl", [packet_line(h) for h in rows])
            packets_meta.append({"packet": f"packets/{name}.jsonl", "modality": m, "lines": len(rows)})
        wt = {g.split("|", 1)[1]: len(v) for g, v in reps_by_group.items() if g.split("|", 1)[0] == m}
        oc = sample.opencode_sample(lines, seed, m, weight=wt)
        write_jsonl(out_dir / "opencode" / f"opencode_{m}.jsonl", [packet_line(h) for h in oc])
        per_mod[m] = {"hits": sum(v for (mm, _), v in acc.by_mod_force.items() if mm == m),
                      "in_force": acc.by_mod_force.get((m, IN_FORCE), 0), "not_yet_in_force": acc.by_mod_force.get((m, LATER), 0),
                      "groups": sum(1 for g in reps_by_group if g.split("|", 1)[0] == m),
                      "reps": sum(len(v) for g, v in reps_by_group.items() if g.split("|", 1)[0] == m),
                      "full_groups": sum(1 for g, v in reps_by_group.items() if pool_name.get(g, "").split("|", 1)[0] == m and not sample.is_rare(pool_name[g]) and len(v) <= k),
                      "capped_groups": sum(1 for g, v in reps_by_group.items() if pool_name.get(g, "").split("|", 1)[0] == m and not sample.is_rare(pool_name[g]) and len(v) > k),
                      "rare_groups": sum(1 for g in reps_by_group if g in pool_name and g.split("|", 1)[0] == m and sample.is_rare(pool_name[g])),
                      "rare_pool_reps": len(pools.get(f"{m}|{sample.RARE}", ())), "rare_pool_sample": len(sampled_by_pool.get(f"{m}|{sample.RARE}", ())),
                      "sample": len(lines), "sample_in_force": sum(h["force"] == IN_FORCE for h in lines), "packets": len(pk), "opencode": len(oc),
                      "negated_hits": acc.negated.get(m, 0)}
    for m in extract.MODALITIES:           # excluded modalities still get their hit counts
        if m not in per_mod:
            per_mod[m] = {"hits": sum(v for (mm, _), v in acc.by_mod_force.items() if mm == m), "in_force": acc.by_mod_force.get((m, IN_FORCE), 0),
                          "not_yet_in_force": acc.by_mod_force.get((m, LATER), 0), "groups": sum(1 for g in reps_by_group if g.split("|", 1)[0] == m),
                          "reps": sum(len(v) for g, v in reps_by_group.items() if g.split("|", 1)[0] == m), "sample": 0, "packets": 0, "opencode": 0,
                          "negated_hits": acc.negated.get(m, 0), "excluded": True}
    rows = group_rows(acc, reps_by_group, sampled_by_group, k, include, pool_name, pools, sampled_by_pool)
    cols = ["modality", "attached", "hits", "in_force", "not_yet_in_force", "reps", "sampled", "pool", "mode", "weight", "sampled_in_force", "sampled_법률", "sampled_시행령",
            "sampled_시행규칙", "kind_법률", "kind_시행령", "kind_시행규칙", "kind_other", "laws", "assertion", "coordinated", "condition", "adverbial", "negated", "passive", "proviso",
            "junyong", "example"]
    write_tsv(out_dir / "groups.tsv", cols, rows)
    write_tsv(out_dir / "pid_alias.tsv", ["pid", "representative"], acc.alias_rows())
    summary = {
        "schema": SCHEMA, "hits": n_hits, "distinct_hits": len(acc.reps), "aliased": n_hits - len(acc.reps),
        "parse_errors": errors[:20], "n_parse_errors": len(errors),
        "pid_repeated_keys": pids.repeats, "pid_widened": pids.widened,
        "sampling": {"target_total": target, "K": k, "K_amendment": k_amend, "amend_target": amend_target, "seed": seed, "min_group": min_group, "rare_cap": rare_cap,
                     "rule": "groups = (modality, attached verb) of distinct sentences; fewer than min_group -> pool (modality, (rare)) capped at rare_cap; every other group capped at K", "unit": "deduplicated (modality, sentence, attached verb)", "stratum": "(kind, law)",
                     "excluded_modalities": sorted(set(extract.MODALITIES) - include), "sample_total": sum(v["sample"] for v in per_mod.values()),
                     "groups_table": "groups.tsv (hits, reps, sampled, pool, weight = pool reps / pool sampled)"},
        "by_modality": per_mod,
        "by_kind": {f"{m}|{kk}": v for (m, kk), v in sorted(acc.by_mod_kind.items())},
        "by_role": {f"{m}|{r}": v for (m, r), v in sorted(acc.by_mod_role.items())},
        "attached_quality": {f"{m}|{s}": v for (m, s), v in sorted(acc.by_mod_quality.items())},
        "attached_source": {f"{m}|{s}": v for (m, s), v in sorted(acc.by_mod_source.items())},
        "packets": packets_meta, "packet_target": packet_size, "opencode_prompt": "prompts/modal/opencode.md", "opencode_prompt_sha256": prompt_sha(),
        "opencode": {"lines_per_modality": sample.OPENCODE_N, "top_groups": sample.OPENCODE_TOP_GROUPS, "per_top_group": sample.OPENCODE_PER_TOP_GROUP,
                     "rest": "random tail from the other sample lines", "biggest": "most distinct sentences in the corpus (reps per group), file in seeded random order"},
        "note": ("modality and lemma come from lawlean.nlp.actions (lemma, rows of lawlean.nlp.modality) on the clauses of lawlean.nlp.decompose; declarative = last clause of a "
                 "sentence with no modal tail; heuristic fields (object, subject, condition) are review aids; law-level in force by frontmatter 시행일자 <= pin date"),
        "seconds": round(time.monotonic() - t0, 1),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return summary

