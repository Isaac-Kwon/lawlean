# SPDX-License-Identifier: Apache-2.0
"""SP4 rule checks that need no IR: citation wording, sanctions whose target is deleted, R3 split by deeming rules.

Reads the output of stages 01-02 (units.jsonl, laws.jsonl, edges.jsonl, parsed/*.json) and, for the sanction
check, the sanction records of the rule extraction (sanctions.jsonl, X1.1). Every finding is a review candidate,
never an error: legal discretion or a quotation of old text may make it valid.

Checks (code -> meaning):
  W1  citation chain whose units do not descend (제30항제3항, 제5호제3항, 제2조제5조)
  W2  article, paragraph or item number 0 (제0조)
  W3  「」 broken (unclosed, unopened, nested, empty)
  S1  a sanction whose breach target (the duty it punishes) is a deleted unit or lies under a deleted article
  S2  the same, but the target unit does not exist at all (an article that exists without that paragraph)
  T1  R3 edge (a law name that resolves to no current law) classified:
        renamed_deemed     a 부칙 rule deems a citation of the old law to be a citation of a current law
                           (tier "explicit": 「A」 is deemed 「B」; tier "citation": 종전의 「A」 cited elsewhere is
                           deemed cited as this law), so the name is renamed, not missing
        succession_deemed  only acts done under the old law are deemed done under a current law (weaker)
        missing            neither

Per item lineage (PROTOCOL: every item carries its lineage): source unit with text hash and corpus pin, rule id,
inputs with run ids and hashes, code commit, model (none), prompt hash (none), repairs (none), checks run.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Callable

SAMPLE = 30
SEED = 20261213
RULES = {
    "W1": ("wording/citation_rank", 1), "W2": ("wording/zero_number", 1), "W3": ("wording/bracket", 1),
    "S1": ("sanction/deleted_target", 1), "S2": ("sanction/missing_target", 1),
    "T1": ("r3/deemed_name", 1),
}
CHECK_OF = {"W1": "wording", "W2": "wording", "W3": "wording", "S1": "sanction_deleted",
            "S2": "sanction_deleted", "T1": "r3_split"}
CHECKS = ("wording", "sanction_deleted", "r3_split")

_NUM = r"\d+(?:의\d+)?"
_CHAIN = re.compile(r"(?:제" + _NUM + r"(?:조|항|호))+")
_PIECE = re.compile(r"제(" + _NUM + r")(조|항|호)")
_RANK = {"조": 0, "항": 1, "호": 2}
_LAWNO = re.compile(r"(?:령|률|칙|례)\s*$")          # "법령 제93호제2조": 제93호 is a number of the act itself
_ZERO = re.compile(r"제0(?:조|항|호)")
_BOX = re.compile(r"[┌┐└┘├┤┬┴┼│]|<img ")                # table layout: cells cut a citation or a bracket in two
_NORM = lambda s: re.sub(r"\s+", "", s)               # noqa: E731


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def item_id(code: str, uids: list[str], key: str) -> str:
    """Stable across reruns on the same input (SP5 style): hash of code, unit uids and the normalised key."""
    return hashlib.sha256("\x1f".join([code, *sorted(uids), _NORM(key)]).encode("utf-8")).hexdigest()[:16]


# ---- reading ---------------------------------------------------------------------------------------------------

def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                yield json.loads(ln)


def load_units(path: Path) -> dict[str, dict]:
    return {r["uid"]: {"parent": r.get("parent"), "law": r["law_uid"], "deleted": bool(r["deleted"]),
                       "text": r["text"], "label": r.get("label_ko", "")} for r in read_jsonl(path)}


# ---- W: wording ------------------------------------------------------------------------------------------------

def chain_faults(text: str) -> list[tuple[str, str]]:
    """(chain, why) for each citation chain in which a unit does not sit below the previous one."""
    out = []
    for m in _CHAIN.finditer(text):
        pieces = _PIECE.findall(m.group(0))
        for (n1, u1), (n2, u2) in zip(pieces, pieces[1:]):
            if _RANK[u2] <= _RANK[u1]:
                if _RANK[pieces[0][1]] == 2 and _LAWNO.search(text[:m.start()]):
                    break                                 # 제N호 here is the number of an act
                out.append((m.group(0), f"제{n1}{u1} is followed by 제{n2}{u2}"))
                break
    return out


def bracket_faults(text: str) -> list[str]:
    """Faults of 「」 pairing: unopened, nested, unclosed, empty."""
    out, open_at = [], None
    for i, ch in enumerate(text):
        if ch == "「":
            if open_at is not None:
                out.append("nested: 「 inside 「")
            open_at = i
        elif ch == "」":
            if open_at is None:
                out.append("unopened: 」 without 「")
            elif not text[open_at + 1:i].strip():
                out.append("empty: 「」")
                open_at = None
            else:
                open_at = None
    if open_at is not None:
        out.append("unclosed: 「 without 」")
    return out


def wording_findings(units: dict[str, dict], progress: Callable | None = None):
    n = 0
    for uid, u in units.items():
        n += 1
        if progress and n % 20000 == 0:
            progress({"phase": "wording", "done": n, "total": len(units)})
        if u["deleted"] or not u["text"]:
            continue
        t = u["text"]
        for chain, why in chain_faults(t):
            yield "W1", uid, chain, why
        if _BOX.search(t):
            continue                                   # W2 and W3 skip table layout and form templates
        m = _ZERO.search(t)
        if m:
            yield "W2", uid, m.group(0), "number 0 in a citation"
        for why in dict.fromkeys(bracket_faults(t)):
            yield "W3", uid, why.split(":")[0], why


# ---- S: sanction -> deleted target -----------------------------------------------------------------------------

def target_state(uid: str, units: dict[str, dict], laws=()) -> tuple[str, str | None]:
    """('deleted', the deleted unit) | ('missing', the nearest existing ancestor) | ('absent', None) | ('ok', None)."""
    if "." not in uid:
        return ("ok", None) if uid in laws else ("absent", None)        # a whole law
    u = units.get(uid)
    if u is not None:
        cur, seen = uid, 0
        while cur and cur in units and seen < 12:
            if units[cur]["deleted"]:
                return "deleted", cur
            cur, seen = units[cur]["parent"], seen + 1
        return "ok", None
    parts = uid.split(".")
    for k in range(len(parts) - 1, 0, -1):
        anc = ".".join(parts[:k])
        if anc in units:
            if units[anc]["deleted"]:
                return "deleted", anc
            return "missing", anc
    return "absent", None


def sanction_findings(records, units: dict[str, dict], laws, progress: Callable | None = None):
    """([(code, record, ref, state, via_unit)], counts) for the breach targets that are deleted or missing."""
    stats = Counter()
    out = []
    n = 0
    for r in records:
        n += 1
        if progress and n % 2000 == 0:
            progress({"phase": "sanctions", "done": n, "total": 0})
        if r.get("type") != "sanction":
            stats["not_a_sanction_record"] += 1
            continue
        stats["sanction_records"] += 1
        if r["unit"] not in units:
            stats["sanction_unit_not_in_units"] += 1
            continue
        if units[r["unit"]]["deleted"]:
            stats["sanction_unit_deleted"] += 1
            continue
        refs = (r.get("breach") or {}).get("refs") or []
        if not refs:
            stats["no_breach_target_recorded"] += 1
        for ref in refs:
            uid = ref.get("uid")
            if not uid:
                stats["ref_without_uid"] += 1
                continue
            stats["breach_refs"] += 1
            st, via = target_state(uid, units, laws)
            stats["target_" + st] += 1
            if st in ("deleted", "missing", "absent"):
                out.append((("S1" if st == "deleted" else "S2"), r, ref, st, via))
    return out, stats


def load_broken(path: Path | None) -> dict:
    """(src unit, target uid) -> row of the analyses' broken_refs.csv, for the cross-reference."""
    import csv
    if not path or not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as fh:
        return {(r["src"], r["target"]): r for r in csv.DictReader(fh)}


# ---- T: R3 split -----------------------------------------------------------------------------------------------

_OLD = re.compile(r"(?:종전의|구|폐지된|개정 전의|폐지 전의)\s*「([^」]+)」")
_EXPLICIT = re.compile(r"「([^」]+)」[^「」。]{0,20}?(?:은|는)\s*(?:이 (?:법|영|규칙)에 따른\s*|이 (?:법|영|규칙)의\s*)?"
                       r"「([^」]+)」[^「」。]{0,16}?(?:으로|로)\s*본다")
_DEEM = ("본다", "보며", "보고", "갈음")


def deeming_rules(parsed_dir: Path, titles: dict[str, str], progress: Callable | None = None) -> list[dict]:
    """부칙 sentences that map an old law name to a current law. One row per (old name, sentence)."""
    rules = []
    files = sorted(parsed_dir.glob("*.json"))
    for k, f in enumerate(files):
        if progress and k % 500 == 0:
            progress({"phase": "buchik", "done": k, "total": len(files)})
        d = json.loads(f.read_text(encoding="utf-8"))
        host = d["uid"]
        for bi, b in enumerate(d.get("buchik") or []):
            for si, s in enumerate(re.split(r"\n|(?<=다\.)\s+", b.get("text") or "")):
                if not any(w in s for w in _DEEM):
                    continue
                base = {"host_law": host, "buchik_index": bi, "promulgation": b.get("promulgation"),
                        "sentence": s.strip()}
                for a, t in _EXPLICIT.findall(s):
                    if _NORM(t) in titles and "종전" not in a:
                        rules.append({**base, "tier": "explicit", "old": _NORM(a), "new_law": titles[_NORM(t)],
                                      "new_name": t})
                olds = _OLD.findall(s)
                if olds:
                    tier = "citation" if "인용" in s else "acts"
                    for a in olds:
                        rules.append({**base, "tier": tier, "old": _NORM(a), "new_law": host, "new_name": None})
    return rules


def r3_edges(edges_path: Path):
    for r in read_jsonl(edges_path):
        if r.get("kind") == "ref" and not r.get("dst") and r.get("law_name"):
            yield r


_TIER_ORDER = {"explicit": 0, "citation": 1, "acts": 2}


def r3_split(edges, rules: list[dict], laws: dict[str, dict], units: dict[str, dict]):
    by_old: dict[str, list[dict]] = defaultdict(list)
    for r in rules:
        if r["new_law"] in laws:
            by_old[r["old"]].append(r)
    for rs in by_old.values():
        rs.sort(key=lambda r: (_TIER_ORDER[r["tier"]], r["host_law"], r["buchik_index"]))
    rows = []
    for e in edges:
        name = _NORM(e["law_name"])
        cand = by_old.get(name, [])
        src_law = e["src"].split(".")[0]
        if not cand:
            rows.append((e, "missing", None, src_law, []))
            continue
        best = [r for r in cand if r["tier"] == cand[0]["tier"]]
        votes = Counter(r["new_law"] for r in best)
        top = max(votes.values())
        rule = next(r for r in best if votes[r["new_law"]] == top)       # most often named successor, then lowest id
        succ = sorted({r["new_law"] for r in cand})
        cls = "succession_deemed" if rule["tier"] == "acts" else "renamed_deemed"
        rows.append((e, cls, rule, src_law, succ))
    return rows


# ---- items with lineage ---------------------------------------------------------------------------------------

def lineage(ctx: dict, code: str, source_uid: str | None, source_text: str | None, law: str | None,
            checks: list[dict]) -> dict:
    rid, ver = RULES[code]
    return {
        "source": {"unit": source_uid, "law": law, "text_sha256": sha256_text(source_text) if source_text is not None else None,
                   "corpus": "legalize-kr", "corpus_pin": ctx["pin"]},
        "rule": {"id": rid, "version": ver, "check": CHECK_OF[code]},
        "inputs": ctx["inputs"],
        "code_commit": ctx["code_commit"], "model": None, "prompt_sha256": None,
        "repairs": [],                       # none applied: the items are read straight from the inputs
        "checks": checks, "lean": None, "api_confirmation": None,
    }


def make_items(units, laws, w_findings, s_findings, t_rows, broken, ctx) -> list[dict]:
    items = []
    for code, uid, key, why in w_findings:
        u = units[uid]
        items.append({"item_id": item_id(code, [uid], f"{key}|{why}"), "check": CHECK_OF[code], "code": code,
                      "law": u["law"], "unit": uid, "label": u["label"], "match": key, "why": why,
                      "excerpt": excerpt(u["text"], key),
                      "lineage": lineage(ctx, code, uid, u["text"], u["law"],
                                         [{"id": "text_not_deleted", "result": True}])})
    for code, r, ref, st, via in s_findings:
        u, tgt = units[r["unit"]], ref["uid"]
        b = broken.get((r["unit"], tgt)) or broken.get((r.get("head"), tgt))
        items.append({
            "item_id": item_id(code, [r["unit"], tgt], ref.get("surface", "")), "check": "sanction_deleted",
            "code": code, "law": r["law"], "unit": r["unit"], "label": u["label"], "target": tgt,
            "target_state": st, "target_via": via, "target_law": ref.get("law"), "surface": ref.get("surface"),
            "sanction_category": r.get("category"), "sanction_sorts": r.get("sorts"),
            "sanction_sentence": r.get("head_sentence"), "breach_basis": (r.get("breach") or {}).get("basis"),
            "in_analyses_broken_refs": b is not None, "analyses_grade": (b or {}).get("grade"),
            "lineage": lineage(ctx, code, r["unit"], u["text"], r["law"],
                               [{"id": "sanction_record_decided", "result": r.get("status") == "decided"},
                                {"id": "breach_target_state", "result": st},
                                {"id": "in_analyses_broken_refs", "result": b is not None}])
            | {"upstream": {"record_rule": r.get("rule"), "record_run": ctx["sanctions_run"]}}})
    for e, cls, rule, src_law, succ in t_rows:
        src = units.get(e["src"])
        items.append({
            "item_id": item_id("T1", [e["src"]], f"{e['law_name']}|{e.get('surface')}|{e.get('start')}"),
            "check": "r3_split", "code": "T1", "law": src_law, "unit": e["src"], "label": (src or {}).get("label", ""),
            "law_name": e["law_name"], "surface": e.get("surface"), "class": cls,
            "deeming": None if rule is None else {
                "tier": rule["tier"], "host_law": rule["host_law"], "host_title": laws[rule["host_law"]]["title"],
                "new_law": rule["new_law"], "new_title": (laws.get(rule["new_law"]) or {}).get("title"),
                "buchik_index": rule["buchik_index"], "promulgation": rule["promulgation"],
                "sentence": rule["sentence"], "same_law": rule["host_law"] == src_law,
                "candidate_laws": succ, "ambiguous_successor": len({x for x in succ}) > 1},
            "lineage": lineage(ctx, "T1", e["src"], (src or {}).get("text"), src_law,
                               [{"id": "edge_unresolved_law_name", "result": True},
                                {"id": "deeming_rule_found", "result": rule is not None}])})
    items.sort(key=lambda x: (x["check"], x["code"], x["unit"], x["item_id"]))
    return items


def excerpt(text: str, key: str, w: int = 40) -> str:
    i = text.find(key)
    i = max(i, 0)
    return text[max(0, i - w):i + len(key) + w].replace("\n", " ")


# ---- samples and summary -------------------------------------------------------------------------------------

def sample_rows(items: list[dict]) -> dict[str, list[dict]]:
    """30 rows per check, seeded. R3: from the rows a deeming rule moved out of 'missing' (the new claim)."""
    out = {}
    for ck in CHECKS:
        pool = [i for i in items if i["check"] == ck and (ck != "r3_split" or i["class"] != "missing")]
        rnd = random.Random(f"{SEED}:{ck}")
        pool = sorted(pool, key=lambda i: i["item_id"])
        out[ck] = sorted(rnd.sample(pool, min(SAMPLE, len(pool))), key=lambda i: i["item_id"])
    return out


def sample_view(it: dict) -> dict:
    keep = ("item_id", "check", "code", "law", "unit", "label")
    v = {k: it[k] for k in keep}
    if it["check"] == "wording":
        v |= {"match": it["match"], "why": it["why"], "excerpt": it["excerpt"]}
    elif it["check"] == "sanction_deleted":
        v |= {k: it[k] for k in ("surface", "target", "target_state", "target_via", "sanction_sentence",
                                 "in_analyses_broken_refs")}
    else:
        v |= {"law_name": it["law_name"], "class": it["class"], "deeming": it["deeming"]}
    return v


def summarize(items, stats: dict, rules: list[dict], n_units: int, judgements: dict | None) -> dict:
    by_code = Counter(i["code"] for i in items)
    t1 = Counter(i["class"] for i in items if i["code"] == "T1")
    tiers = Counter((i["deeming"] or {}).get("tier") for i in items if i["code"] == "T1" and i["deeming"])
    names = defaultdict(Counter)
    for i in items:
        if i["code"] == "T1":
            names[i["class"]][_NORM(i["law_name"])] += 1
    s = {
        "units_scanned": n_units, "items": len(items), "by_code": dict(sorted(by_code.items())),
        "wording_units": len({i["unit"] for i in items if i["check"] == "wording"}),
        "sanction": dict(stats),
        "sanction_in_analyses_broken_refs": sum(1 for i in items if i["check"] == "sanction_deleted"
                                                and i["in_analyses_broken_refs"]),
        "r3_edges": sum(t1.values()), "r3_by_class": dict(t1), "r3_deemed_by_tier": dict(tiers),
        "r3_distinct_names": {c: len(v) for c, v in names.items()},
        "deeming_rules_found": len(rules), "deeming_rules_by_tier": dict(Counter(r["tier"] for r in rules)),
        "note": "Findings are review candidates, not errors.",
    }
    if judgements:
        s["sample_judgements"] = judge_summary(judgements)
    return s


def judge_summary(j: dict) -> dict:
    out = {}
    for ck, rows in (j.get("checks") or {}).items():
        c = Counter(r["verdict"] for r in rows.values())
        n = sum(c.values())
        out[ck] = {"n": n, **dict(c), "flagged_correct_pct": round(100 * c.get("correct", 0) / n, 1) if n else None}
    return out


# ---- driver ------------------------------------------------------------------------------------------------

def run(cfg: dict, out: Callable[[str], Path], ctx: dict, progress: Callable | None = None) -> dict:
    """cfg: graph (dir with units/laws/edges/parsed), sanctions (file or None), broken (csv or None),
    judgements (parsed json or None). out(name) gives the path of an output file."""
    g: Path = cfg["graph"]
    t0 = time.monotonic()
    units = load_units(g / "units.jsonl")
    laws = {r["uid"]: r for r in read_jsonl(g / "laws.jsonl")}
    titles = {r["title_norm"]: u for u, r in laws.items()}
    broken = load_broken(cfg.get("broken"))
    w = list(wording_findings(units, progress))
    stats: Counter = Counter()
    s: list = []
    if cfg.get("sanctions"):
        s, stats = sanction_findings(read_jsonl(cfg["sanctions"]), units, laws, progress)
    rules = deeming_rules(g / "parsed", titles, progress)
    t_rows = r3_split(r3_edges(g / "edges.jsonl"), rules, laws, units)
    items = make_items(units, laws, w, s, t_rows, broken, ctx)
    samples = sample_rows(items)
    judged = cfg.get("judgements")
    if progress:
        progress({"phase": "writing", "done": 1, "total": 1})
    with out("items.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for i in items:
            fh.write(json.dumps(i, ensure_ascii=False) + "\n")
    with out("deeming_rules.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in rules:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with out("samples.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for ck in CHECKS:
            for it in samples[ck]:
                row = sample_view(it)
                if judged:
                    row["judgement"] = ((judged.get("checks") or {}).get(ck) or {}).get(it["item_id"])
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    if judged:
        out("judgements.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summ = summarize(items, stats, rules, len(units), judged)
    summ["sample_size"] = {ck: len(v) for ck, v in samples.items()}
    out("summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out("report.md").write_text(report(summ, ctx, judged), encoding="utf-8", newline="\n")
    counts = {"unit": "row", "total": len(items), "ok": len(items), "failed": 0, "skipped": 0}
    return {"counts": summ, "manifest_counts": counts, "seconds": round(time.monotonic() - t0, 1)}


def report(s: dict, ctx: dict, judged: dict | None) -> str:
    L = ["# SP4 rule checks without IR", "",
         "Every row is a review candidate, not an error: a quotation of old text, a table or legal discretion may make",
         "it valid. Item ids are stable across reruns on the same inputs. Per-item lineage is in `items.jsonl`.", "",
         "Inputs: " + ", ".join(f"{k} `{v}`" for k, v in ctx["input_runs"].items()), ""]
    c = s["by_code"]
    L += ["## Wording (W1-W3)", "",
          f"Units scanned (not deleted): {s['units_scanned']:,}. Findings: W1 citation chain not descending "
          f"{c.get('W1', 0)}, W2 number 0 {c.get('W2', 0)}, W3 broken 「」 {c.get('W3', 0)} "
          f"({s['wording_units']} units).", ""]
    st = s["sanction"]
    L += ["## Sanction whose target article is deleted (S1, S2)", "",
          f"Sanction records {st.get('sanction_records', 0):,}; breach targets recorded {st.get('breach_refs', 0):,}; "
          f"records without a recorded target {st.get('no_breach_target_recorded', 0):,}. "
          f"Target deleted (S1): {c.get('S1', 0)}; target unit missing (S2): {c.get('S2', 0)}. "
          f"Of these, {s['sanction_in_analyses_broken_refs']} are also in the analyses' broken_refs.", ""]
    r = s["r3_by_class"]
    L += ["## R3 split (T1)", "",
          f"R3 edges (law name resolves to no current law): {s['r3_edges']:,}. "
          f"renamed, deemed: {r.get('renamed_deemed', 0)} edges ({s['r3_distinct_names'].get('renamed_deemed', 0)} names); "
          f"succession deemed only: {r.get('succession_deemed', 0)} edges "
          f"({s['r3_distinct_names'].get('succession_deemed', 0)} names); missing: {r.get('missing', 0):,} edges "
          f"({s['r3_distinct_names'].get('missing', 0)} names). "
          f"Deeming sentences found: {s['deeming_rules_found']} {s['deeming_rules_by_tier']}.", ""]
    L += ["## Sample judgement", "",
          f"{SAMPLE} rows per check (seeded, `samples.jsonl`; for T1 drawn from the rows a deeming rule moved out of "
          "missing).", ""]
    if judged:
        L += [f"Judged by {judged.get('made_by')} (model {judged.get('model')}) from the source text, not by the owner.", ""]
        for ck, v in s["sample_judgements"].items():
            L.append(f"- {ck}: {v}")
        L += ["", judged.get("notes", "")]
    else:
        L.append("Not yet judged.")
    return "\n".join(L) + "\n"
