# SPDX-License-Identifier: Apache-2.0
"""Defect catalogue and checks over (a) the reference graph and (b) a sym run (scripts/17_check.py).

The catalogue and every check marked `lean=True` are implemented twice: here and in lean/Lawlean/Check.lean.
`law_facts()` builds the per-law fact record that both sides read; `check_facts()` is the Python mirror of
`Lawlean.Check.run`. Checks with `lean=False` need the whole corpus at once (cycles, cross-law terms, numbering,
temporal data) and run only here.

결함 목록과 검사. lean=True 인 검사는 Lean(Check.lean)에도 같은 정의가 있고, 생성된 Lean 모듈이 두 결과를 비교한다.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from lawlean.lean import propfm
from lawlean.lean.symir import CORE_ROLES, SymError
from lawlean.corpus.parents import load_laws

# code: (layer, severity, lean?, en, ko) — same order and text as Lawlean.Check.catalogue
CATALOGUE: dict[str, tuple] = {
    "R1": ("graph", 3, True, "reference to a unit that does not exist", "없는 조문을 가리키는 참조"),
    "R2": ("graph", 3, True, "reference to a deleted unit", "삭제된 조문을 가리키는 참조"),
    "R3": ("graph", 2, True, "law name that resolves to no current law (renamed or repealed)", "현행 법령으로 해소되지 않는 법령명 (개명·폐지)"),
    "R4": ("graph", 2, True, "reference to a law that is not in force", "시행 중이 아닌 법령을 가리키는 참조"),
    "R5": ("graph", 1, True, "ambiguous reference", "대상이 둘 이상으로 읽히는 참조"),
    "R6": ("graph", 1, False, "circular reference between articles", "조문 사이 순환 참조"),
    "R7": ("graph", 1, False, "gap in item numbering", "항·호·목 번호의 빈칸"),
    "D1": ("graph", 2, True, "delegation that no subordinate rule takes up", "하위법령이 받지 않은 위임"),
    "D2": ("graph", 2, True, "subordinate rule citing an article without a delegation clause", "위임 문구 없는 조문에 기댄 하위법령"),
    "D3": ("graph", 2, True, "delegation to a subordinate rule that is not in the corpus", "코퍼스에 없는 하위법령으로의 위임"),
    "T1": ("graph", 2, True, "same term defined twice in one law", "한 법령 안에서 같은 용어를 두 번 정의"),
    "T2": ("graph", 2, False, "same term defined differently in laws that cite each other", "서로 인용하는 법령 사이 같은 용어 다른 정의"),
    "T3": ("sym", 3, True, "circular definition", "순환 정의"),
    "T4": ("graph", 1, True, "defined term never used", "정의만 있고 쓰이지 않는 용어"),
    "T5": ("sym", 1, True, "symbol used but never declared", "선언 없이 쓰인 기호"),
    "T6": ("sym", 1, True, "same symbol with different arities", "같은 기호, 다른 인자 수"),
    "N1": ("sym", 1, True, "duty without sanction", "제재 없는 의무·금지"),
    "N2": ("sym", 2, True, "sanction without an identifiable duty", "어떤 의무 위반인지 특정되지 않는 제재"),
    "N3": ("sym", 3, True, "sanction keyed to the breach of a norm that cannot be breached", "위반될 수 없는 규범의 위반에 걸린 제재"),
    "N4": ("sym", 3, True, "obligation and prohibition of the same act", "같은 행위를 명하고 금하는 규범 쌍"),
    "N5": ("sym", 2, True, "permission and prohibition of the same act", "같은 행위를 허용하고 금하는 규범 쌍"),
    "N6": ("sym", 3, True, "condition that can never hold (dead norm)", "성립할 수 없는 요건 (죽은 규범)"),
    "N7": ("sym", 3, True, "exemption that always holds (norm never applies)", "언제나 성립하는 면제 (적용될 수 없는 규범)"),
    "N8": ("sym", 2, True, "impossible or vacuous duty", "이행할 수 없거나 내용 없는 의무"),
    "N9": ("sym", 2, True, "norm without an addressee", "수범자가 없는 규범"),
    "N10": ("sym", 1, True, "duplicate norm", "같은 내용의 규범 중복"),
    "N11": ("sym", 2, True, "penalty without a statutory cap", "상한 없는 벌칙"),
    "N12": ("sym", 3, True, "sanction or override pointing at a norm or unit that is missing", "없는 규범·조문을 가리키는 벌칙·배제"),
    "N13": ("sym", 2, False, "deeming whose scope names missing units", "범위가 없는 조문을 가리키는 간주"),
    "N14": ("sym", 1, True, "delegated symbol never filled", "채워지지 않은 위임 기호"),
    "X1": ("temporal", 1, False, "law or amendment not yet in force", "아직 시행되지 않은 법령·개정"),
    "X2": ("temporal", 2, False, "reference broken by a later amendment the citing law never followed", "개정으로 깨졌는데 인용하는 쪽이 따라 고치지 않은 참조"),
    "X3": ("temporal", 3, False, "reference to a provision held unconstitutional", "위헌·헌법불합치 조문을 가리키는 참조"),
}
LEAN_CODES = [c for c, v in CATALOGUE.items() if v[2]]
DUTY = ("obligation", "prohibition")
LICENSE = ("permission", "right", "power")


def article(uid: str) -> str:
    return ".".join(uid.split(".")[:2])


def law_of(uid: str) -> str:
    return uid.split(".")[0]


# ---------------------------------------------------------------- stable finding ids (SP5)

_UID = re.compile(r"L\d{6}(?:\.[^\s,;]+)*")


def finding_key(f: dict) -> tuple[str, tuple[str, ...], str]:
    """(code, unit uids, normalized key) of a finding: the uids named by `at` and `info`, sorted and deduplicated,
    and what is left of `info` once they are taken out (a term, a date, a decision kind), whitespace collapsed. A finding
    without a uid (a symbol or term name) also keys on its law group.
    Nothing here depends on file order, on run time or on the Python hash seed."""
    text = f"{f['at']} {f.get('info') or ''}"
    uids = tuple(sorted(set(_UID.findall(text))))
    rest = " ".join(_UID.sub(" ", f.get("info") or "").split())
    if not uids:         # a symbol or term name: the law group is part of what identifies it
        rest = f"{f.get('law', '')} {f['at']} {rest}".strip()
    return f["code"], uids, rest


def stamp_ids(findings: list[dict]) -> list[dict]:
    """Add `id` to every finding, in place: `F-` + 12 hex digits of sha256 over the finding key. The same input gives
    the same ids on every run. Findings with an identical key (the same reference cited twice from one unit) get the
    key's occurrence number appended to the hashed text from the second on, so ids stay unique."""
    seen: dict[tuple, int] = {}
    for f in findings:
        k = finding_key(f)
        n = seen[k] = seen.get(k, 0) + 1
        raw = "\x1f".join([k[0], ",".join(k[1]), k[2]] + ([str(n)] if n > 1 else []))
        f["id"] = "F-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return findings


# ---------------------------------------------------------------- graph (02_build_graph output)

@dataclass
class Graph:
    laws: dict            # uid → laws.jsonl row
    deleted: dict         # unit uid → deleted?
    units_by_law: dict    # law → [unit uid] in file order
    edges_by_law: dict    # src law → [edge]
    terms_by_law: dict    # law → [terms.jsonl row]
    used_terms: set       # term ids used somewhere
    inbound: dict         # law → [(cited article, citing unit)] from its subordinate rules
    out: Path
    aux: Path | None = None   # where legal/cc_decisions.jsonl and temporal/drift.csv are read from (default: out)

    def exists(self, uid: str) -> bool:
        return uid in self.deleted or ("." not in uid and uid in self.laws)


def load_graph(out: Path, say=print, aux: Path | None = None) -> Graph:
    laws = {l["uid"]: l for l in load_laws(out / "laws.jsonl")}
    deleted, by_law = {}, defaultdict(list)
    for ln in (out / "units.jsonl").open(encoding="utf-8"):
        # only uid / law / deleted are needed; avoid json-decoding the text of ~10⁶ units twice
        m = re.match(r'\{"uid": "([^"]+)"', ln)
        if not m:
            continue
        uid = m.group(1)
        deleted[uid] = '"deleted": true' in ln
        by_law[law_of(uid)].append(uid)
    say(f"  units {len(deleted):,} in {len(by_law):,} laws")
    edges = defaultdict(list)
    inbound = defaultdict(list)
    for ln in (out / "edges.jsonl").open(encoding="utf-8"):
        e = json.loads(ln)
        sl = law_of(e["src"])
        edges[sl].append(e)
        if e["kind"] == "ref" and e.get("dst"):
            dl = law_of(e["dst"])
            meta = laws.get(sl, {})
            if dl != sl and dl in (meta.get("parent_uid"), meta.get("law_uid_root")):
                inbound[dl].append((article(e.get("dst_missing") or e["dst"]), e["src"]))
    terms = defaultdict(list)
    tp = out / "terms.jsonl"
    if tp.exists():
        for ln in tp.open(encoding="utf-8"):
            t = json.loads(ln)
            if t.get("form") == "main" and t.get("definition_text"):
                terms[t["law_uid"]].append(t)
    used = set()
    up = out / "term_uses.jsonl"
    if up.exists():
        for ln in up.open(encoding="utf-8"):
            used.add(json.loads(ln)["term_id"])
    say(f"  edges {sum(map(len, edges.values())):,}, terms {sum(map(len, terms.values())):,}")
    return Graph(laws, deleted, by_law, edges, terms, used, inbound, out, aux)


def _def_body(text: str) -> str:
    return re.sub(r"^.*?(?:이)?란\s*", "", text or "").strip()


# ---------------------------------------------------------------- sym run (13_sym_run output)

def load_sym(run: Path, parent_of=None, say=print) -> dict[str, dict]:
    """Law group → sym doc. Prefers RUN/lean/*.json (written by 13's report); otherwise merges the accepted
    `part` of every ok row of RUN/answers.jsonl in file order. `run` may also be one answers.jsonl or one doc."""
    run = Path(run)
    docs: dict[str, dict] = {}
    if run.is_dir() and (run / "lean").is_dir() and list((run / "lean").glob("*.json")):
        for p in sorted((run / "lean").glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            docs[d.get("law") or p.stem] = d
        say(f"  sym: {len(docs)} law groups from {run / 'lean'}")
        return docs
    ans = run / "answers.jsonl" if run.is_dir() else run
    if ans.suffix == ".json":
        d = json.loads(ans.read_text(encoding="utf-8"))
        return {d["law"]: d}
    seen = set()
    pipa = Path(__file__).resolve().parents[2] / "sym" / "examples" / "L011357.sym.json"
    for ln in ans.open(encoding="utf-8"):
        r = json.loads(ln)
        if not r.get("ok") or not r.get("part") or r["key"] in seen:
            continue
        seen.add(r["key"])
        g = (parent_of(r["law"]) if parent_of else None) or r["law"]
        if g not in docs:
            # 13_sym_run seeds 개인정보 보호법 with the worked example's lexicon (not repeated in the answers)
            seed = json.loads(pipa.read_text(encoding="utf-8"))["vocab"] if g == "L011357" and pipa.exists() else []
            docs[g] = {"law": g, "vocab": list(seed), "norms": [], "sanctions": [], "deemings": []}
        d = docs[g]
        for k in ("vocab", "norms", "sanctions", "deemings"):
            d[k] += r["part"].get(k) or []
    say(f"  sym: {len(docs)} law groups, {len(seen):,} accepted articles from {ans}")
    return docs


def _walk(node, fn):
    if not isinstance(node, tuple):
        return
    fn(node)
    for x in node[1:]:
        if isinstance(x, tuple):
            _walk(x, fn)
        elif isinstance(x, list):
            for y in x:
                _walk(y, fn)


def _atoms(node) -> list[tuple]:
    out = []
    _walk(node, lambda n: out.append(n) if n[0] == "atom" else None)
    return out


def _refs(node) -> list[tuple]:
    out = []
    _walk(node, lambda n: out.append(n) if n[0] == "ref" else None)
    return out


def _parse(text, errs, where):
    try:
        return propfm.parse(text)
    except SymError as e:
        errs.append((where, str(e)[:200]))
        return None


def _full_uid(ref: str, law: str) -> str:
    return ref if re.match(r"L\d+\.", ref) else f"{law}.{ref}"


def sym_facts(doc: dict, graph: Graph | None = None) -> dict:
    """Norms, sanctions, vocabulary and uses of one law group, reduced for the checks (shared by Python and Lean)."""
    group = doc["law"]
    errs: list = []
    norms, by_id = [], {}
    for n in doc.get("norms") or []:
        law = law_of(n.get("src") or group)
        nid = _full_uid(n["id"], law)
        f = {k: _parse(n.get(k), errs, f"{nid}.{k}") for k in ("subject", "cond", "act", "exempt", "alt")}
        if f["subject"] is None or f["cond"] is None or f["act"] is None:
            continue
        vs = n.get("vars") or []
        x0 = vs[0] if vs else None
        subj_atoms = [a for a in _atoms(f["subject"]) if a[1] not in CORE_ROLES]
        subj = [a[1] for a in subj_atoms if x0 in a[2]] or [a[1] for a in subj_atoms]
        act_atoms = [a for a in _atoms(f["act"]) if a[1] not in CORE_ROLES]
        act = [a[1] for a in act_atoms if len(a[2]) == 1] or [a[1] for a in act_atoms]
        A = propfm.Atoms()
        applies = ("and", propfm.skel(f["subject"], A), propfm.skel(f["cond"], A))
        ex = propfm.skel(f["exempt"], A) if f["exempt"] else propfm.FF
        alt = propfm.skel(f["alt"], A) if f["alt"] else propfm.FF
        (s_app,) = propfm.compact(applies)
        (s_exall,) = propfm.compact(("imp", applies, ex))
        (s_act,) = propfm.compact(("or", propfm.skel(f["act"], A), alt))
        ren = {v: f"v{i}" for i, v in enumerate(vs)}
        canon = n["kind"] + "|" + "|".join(propfm.canon(f[k], ren) if f[k] else "-" for k in ("subject", "cond", "act", "exempt", "alt"))
        N = {"id": nid, "src": n.get("src") or nid, "kind": n["kind"], "subjHeads": sorted(set(subj)),
             "actHeads": sorted(set(act)), "skelApplies": s_app, "skelExemptAll": s_exall, "skelAct": s_act,
             "canon": canon, "overrides": [_full_uid(o, law) for o in n.get("overrides") or []],
             "tgt": role_slot(n.get("tgt")), "obj": role_slot(n.get("obj")), "_f": f, "_vars": vs}
        norms.append(N)
        by_id.setdefault(nid, N)
    sanctions = []
    for s in doc.get("sanctions") or []:
        law = law_of(s.get("src") or group)
        sid = _full_uid(s["id"], law)
        trig = _parse(s.get("trigger"), errs, f"{sid}.trigger")
        subj = _parse(s.get("subject"), errs, f"{sid}.subject")
        subj_names = {a[1] for a in _atoms(subj)} if subj else set()
        own = [a for a in (_atoms(trig) if trig else []) if a[1] not in subj_names and a[1] not in CORE_ROLES]
        S = {"id": sid, "sort": s.get("sort", ""), "breaches": [], "unlicensed": [], "dangling": [], "triggers": [],
             "violates": list(s.get("violates") or []), "caps": len(s.get("cap") or []), "selfContained": bool(own)}
        for _, kind, ref, _args in _refs(trig) if trig else []:
            if kind == "trigger":
                S["triggers"].append(_full_uid(ref, law))
                continue
            full = _full_uid(ref, law)
            if full not in by_id:     # a norm of another law in the group (시행령 cites 법) with the short id
                full = next((i for i in by_id if i.split(".", 1)[1] == ref), full)
            (S["breaches"] if kind == "breach" else S["unlicensed"]).append(full) if full in by_id else S["dangling"].append(full)
        sanctions.append(S)
    vocab, seen = [], set()
    names = {v["name"] for v in doc.get("vocab") or []}
    for v in doc.get("vocab") or []:
        if v["name"] in seen:
            continue
        seen.add(v["name"])
        deps = []
        if v.get("kind") == "def" and v.get("def"):
            body = _parse(v["def"], errs, f"def {v['name']}")
            deps = sorted({a[1] for a in _atoms(body) if a[1] in names and a[1] != v["name"]}) if body else []
        vocab.append({"name": v["name"], "kind": v.get("kind", "prim"), "arity": int(v.get("arity") or 0),
                      "deps": deps, "src": v.get("src") or ""})
    for r, ar in CORE_ROLES.items():
        if r not in seen:
            vocab.append({"name": r, "kind": "core", "arity": ar, "deps": [], "src": ""})
    uses = []
    trees = [x for N in norms for x in N["_f"].values() if x]
    for s in doc.get("sanctions") or []:
        trees += [_parse(s.get("subject"), [], ""), _parse(s.get("trigger"), [], "")]
        trees += [_parse(c.get("when"), [], "") for c in s.get("cap") or []]
    for d in doc.get("deemings") or []:
        trees.append(_parse(d.get("who"), [], ""))
    for v in doc.get("vocab") or []:
        if v.get("kind") == "def":
            trees.append(_parse(v.get("def"), [], ""))
    for t in trees:
        for a in _atoms(t) if t else []:
            uses.append((a[1], len(a[2])))
    uses = sorted(set(uses))
    return {"group": group, "norms": norms, "sanctions": sanctions, "vocab": vocab, "uses": uses,
            "deemings": doc.get("deemings") or [], "parse_errors": errs}


UNKNOWN_SLOT = {"", "-", "—", "?", "없음", "미상", "불명", "해당없음", "n/a", "none", "unknown"}


def role_slot(text) -> str:
    """The `tgt` / `obj` slot of a norm as compared by N4/N5: spaces and quotation marks dropped, case folded.
    "" means unknown (no entry, or a placeholder such as "-" or "미상")."""
    t = re.sub(r"[\s「」『』\"'`]+", "", str(text or "")).lower()
    return "" if t in UNKNOWN_SLOT else t


def slots_compatible(x: str, y: str) -> bool:
    """Two slot values may name the same thing: equal, or at least one unknown."""
    return x == "" or y == "" or x == y


def roles_ok(a, b) -> bool:
    """N4/N5 argument roles (SP2): the two norms must agree on what the act is about (`tgt`) and on its object
    (`obj`), or one of them must leave the slot open. The heads alone ("업무", "신고") also meet across acts that
    only share a verb, which is why the role slots decide the rest."""
    return slots_compatible(a.get("tgt", ""), b.get("tgt", "")) and slots_compatible(a.get("obj", ""), b.get("obj", ""))


def norm_pairs(norms: list[dict]) -> list[dict]:
    """N4/N5 candidates: heads meet, neither overrides the other, joint applicability (names abstraction) satisfiable
    on the skeleton. Exported with their skeleton so Lean re-decides the same thing."""
    out = []
    by_head = defaultdict(list)
    for n in norms:
        if n["kind"] == "prohibition":
            for h in n["actHeads"]:
                by_head[h].append(n)
    for a in norms:
        if a["kind"] not in ("obligation",) + LICENSE:
            continue
        cand = {b["id"]: b for h in a["actHeads"] for b in by_head.get(h, [])}
        for b in cand.values():
            if not pair_ok(a, b, roles=False):      # roles are decided in check_facts / Check.lean from the same pairs
                continue
            A = propfm.Atoms()
            fa, fb = a["_f"], b["_f"]
            j = ("and", ("and", propfm.skel(fa["subject"], A, True), propfm.skel(fa["cond"], A, True)),
                 ("and", propfm.skel(fb["subject"], A, True), propfm.skel(fb["cond"], A, True)))
            if fa["exempt"]:
                j = ("and", j, ("neg", propfm.skel(fa["exempt"], A, True)))
            if fb["exempt"]:
                j = ("and", j, ("neg", propfm.skel(fb["exempt"], A, True)))
            (j,) = propfm.compact(j)
            out.append({"a": a["id"], "b": b["id"], "joint": j})
    return out


def heads_meet(a, b) -> bool:
    return any(h in b["subjHeads"] for h in a["subjHeads"]) and any(h in b["actHeads"] for h in a["actHeads"])


def pair_ok(a, b, roles: bool = True) -> bool:
    return (heads_meet(a, b) and b["src"] not in a["overrides"] and a["src"] not in b["overrides"]
            and (not roles or roles_ok(a, b)))


# ---------------------------------------------------------------- per-law facts (what Lean gets)

def law_facts(group: str, members: list[str], graph: Graph | None, sym: dict | None, today: str) -> dict:
    """Facts of one law group (a statute + its subordinate rules, or a single law)."""
    F = {"law": group, "members": list(members), "units": [], "refs": [], "delegs": [], "inbound": [], "lawsInForce": [],
         "lawsKnown": [], "terms": [], "termUses": [], "norms": [], "pairs": [], "sanctions": [], "vocab": [], "uses": []}
    members = [m for m in members if graph and m in graph.units_by_law]
    if graph and members:
        units = {u: graph.deleted[u] for m in members for u in graph.units_by_law[m]}
        known = set()
        for e in (e for m in members for e in graph.edges_by_law.get(m, [])):
            if e["kind"] == "ref":
                dst = e.get("dst_missing") or e.get("dst") or ""
                F["refs"].append({"src": e["src"], "dst": dst, "kind": "ref", "lawName": e.get("law_name") or "",
                                  "ambiguous": bool(e.get("ambiguous"))})
                for u in (dst, article(dst)) if dst else ():
                    if u in graph.deleted:
                        units.setdefault(u, graph.deleted[u])
                    elif "." not in u and u in graph.laws:
                        units.setdefault(u, False)
                if dst and law_of(dst) not in members and law_of(dst) in graph.laws:
                    known.add(law_of(dst))
            elif e["kind"] == "delegation":
                d = {"src": e["src"], "instrument": e.get("to") or "", "subLaws": [e["dst_law"]] if e.get("dst_law") else []}
                if d not in F["delegs"]:
                    F["delegs"].append(d)
        if sym:
            for n in sym["norms"]:
                for o in n["overrides"]:
                    if o in graph.deleted:
                        units.setdefault(o, graph.deleted[o])
        F["units"] = [{"id": u, "deleted": d} for u, d in units.items()]
        F["inbound"] = [list(x) for m in members for x in graph.inbound.get(m, [])]
        F["lawsKnown"] = sorted(known)
        # in force = status 시행 (laws.jsonl holds the latest version; a pending amendment is X1, not R4)
        F["lawsInForce"] = sorted(k for k in known if graph.laws[k].get("status", "시행") == "시행")
        for t in (t for m in members for t in graph.terms_by_law.get(m, [])):
            F["terms"].append({"id": t["id"], "term": t["term"], "definedIn": t["defined_in"], "scope": law_of(t["defined_in"]) + ":" + (t.get("scope") or ""),
                               "body": _def_body(t["definition_text"])[:300]})
        F["termUses"] = sorted({t["id"] for t in F["terms"]} & graph.used_terms)
    if sym:
        F["norms"] = sym["norms"]
        F["pairs"] = norm_pairs(sym["norms"])
        F["sanctions"] = sym["sanctions"]
        F["vocab"] = sym["vocab"]
        F["uses"] = sym["uses"]
    return F


# ---------------------------------------------------------------- checks (mirror of Lawlean.Check.run)

def _dedup(xs):
    out = []
    for x in xs:
        if x not in out:
            out.append(x)
    return out


def skipped_by_width(F: dict) -> list[dict]:
    """Norms that the finite checks could not decide in one law group (SP3). `Fm.sat` answers "not shown
    unsatisfiable" for a skeleton wider than propfm.MAX_WIDTH atoms, so N6, N7, N8 and the N4/N5 joint test pass
    such a norm without looking at it. One row per norm: the checks that were skipped and the widest skeleton."""
    rows: dict[str, dict] = {}

    def hit(nid, check, w):
        r = rows.setdefault(nid, {"law": F["law"], "norm": nid, "checks": [], "width": 0})
        if check not in r["checks"]:
            r["checks"].append(check)
        r["width"] = max(r["width"], w)
    for n in F["norms"]:
        w = propfm.width(n["skelApplies"])
        if w > propfm.MAX_WIDTH:
            hit(n["id"], "N6", w)
        w = propfm.width(n["skelExemptAll"])
        if w > propfm.MAX_WIDTH and propfm.sat(n["skelApplies"]):
            hit(n["id"], "N7", w)
        w = propfm.width(n["skelAct"])
        if w > propfm.MAX_WIDTH and n["kind"] in DUTY:
            hit(n["id"], "N8", w)
    byid = {}
    for n in F["norms"]:
        byid.setdefault(n["id"], n)
    for p in F["pairs"]:
        w = propfm.width(p["joint"])
        if w > propfm.MAX_WIDTH and pair_ok(byid[p["a"]], byid[p["b"]]) and byid[p["b"]]["kind"] == "prohibition":
            for i in (p["a"], p["b"]):
                hit(i, "N4/N5", w)
    return sorted(rows.values(), key=lambda r: r["norm"])


def role_removed_pairs(F: dict) -> list[dict]:
    """N4/N5 candidates that the role comparison removed in one law group: the pair would have been reported
    (heads meet, no override, joint skeleton satisfiable) but its `tgt` / `obj` slots are not compatible."""
    byid = {}
    for n in F["norms"]:
        byid.setdefault(n["id"], n)
    out = []
    for p in F["pairs"]:
        a, b = byid[p["a"]], byid[p["b"]]
        if pair_ok(a, b, roles=False) and not roles_ok(a, b) and b["kind"] == "prohibition" and propfm.sat(p["joint"]):
            code = "N4" if a["kind"] == "obligation" else "N5" if a["kind"] in LICENSE else None
            if code:
                out.append({"code": code, "law": F["law"], "a": a["id"], "b": b["id"], "a_tgt": a["tgt"], "a_obj": a["obj"],
                            "b_tgt": b["tgt"], "b_obj": b["obj"]})
    return out


def check_facts(F: dict) -> list[dict]:
    units = {}
    for u in F["units"]:
        units.setdefault(u["id"], u)      # Lean find? = first match
    unit = units.get
    fd = []

    def add(code, at, info=""):
        fd.append({"code": code, "law": F["law"], "at": at, "info": info})
    # refs
    fr = []
    for code, p in (("R1", lambda r: r["dst"] != "" and unit(r["dst"]) is None),
                    ("R2", lambda r: r["dst"] != "" and ((unit(r["dst"]) or {}).get("deleted") or (unit(article(r["dst"])) or {}).get("deleted"))),
                    ("R3", lambda r: r["dst"] == "" and r["lawName"] != ""),
                    ("R4", lambda r: r["dst"] != "" and law_of(r["dst"]) not in F["members"] and law_of(r["dst"]) in F["lawsKnown"]
                     and law_of(r["dst"]) not in F["lawsInForce"]),
                    ("R5", lambda r: r["ambiguous"])):
        fr += [(code, r) for r in F["refs"] if p(r)]
    for code, r in fr:
        add(code, r["src"], r["dst"] + r["lawName"])
    inb_arts = [a for a, _ in F["inbound"]]
    gap = lambda d: bool(d["subLaws"]) and article(d["src"]) not in inb_arts  # noqa: E731
    for d in F["delegs"]:
        if gap(d):
            add("D1", d["src"], d["instrument"])
    for d in F["delegs"]:
        if not d["subLaws"] and d["instrument"] not in ("조례", "규칙"):
            add("D3", d["src"], d["instrument"])
    for a in _dedup(inb_arts):
        if not any(article(d["src"]) == a for d in F["delegs"]):
            add("D2", a)
    for t in F["terms"]:
        if any(u["term"] == t["term"] and u["scope"] == t["scope"] and u["definedIn"] != t["definedIn"]
               and u["body"] != t["body"] and u["definedIn"] < t["definedIn"] for u in F["terms"]):
            add("T1", t["definedIn"], t["term"])
    for t in F["terms"]:
        if t["id"] not in F["termUses"]:
            add("T4", t["definedIn"], t["term"])
    # vocabulary
    vocab = {}
    for v in F["vocab"]:
        vocab.setdefault(v["name"], v)
    for v in F["vocab"]:
        if v["kind"] == "def":
            seen, stack = set(), list(v["deps"])
            while stack:
                x = stack.pop()
                if x in seen:
                    continue
                seen.add(x)
                stack += vocab[x]["deps"] if x in vocab else []
            if v["name"] in seen:
                add("T3", v["name"])
    used = _dedup([s for s, _ in F["uses"]])
    for s in used:
        if s not in vocab:
            add("T5", s)
    for s in used:
        if s in vocab and any(t == s and n != vocab[s]["arity"] for t, n in F["uses"]):
            add("T6", s)
    for v in F["vocab"]:
        if v["kind"] == "delegated" and any(article(d["src"]) == article(v["src"]) and gap(d) for d in F["delegs"]):
            add("N14", v["name"])
    # norms
    is_duty = lambda n: n["kind"] in DUTY  # noqa: E731
    for n in F["norms"]:
        if is_duty(n) and not any(n["id"] in s["breaches"] or n["id"] in s["unlicensed"] for s in F["sanctions"]):
            add("N1", n["id"])
    for n in F["norms"]:
        if not propfm.sat(n["skelApplies"]):
            add("N6", n["id"])
    for n in F["norms"]:
        if propfm.sat(n["skelApplies"]) and propfm.valid(n["skelExemptAll"]):
            add("N7", n["id"])
    for n in F["norms"]:
        if is_duty(n) and (not propfm.sat(n["skelAct"]) or propfm.valid(n["skelAct"])):
            add("N8", n["id"])
    for n in F["norms"]:
        if not n["subjHeads"] and n["kind"] in DUTY + LICENSE:
            add("N9", n["id"])
    for n in F["norms"]:
        if any(m["canon"] == n["canon"] and m["id"] < n["id"] for m in F["norms"]):
            add("N10", n["id"])
    if F["units"]:
        for n in F["norms"]:
            for o in n["overrides"]:
                if unit(o) is None:
                    add("N12", n["id"], o)
    byid = {}
    for n in F["norms"]:
        byid.setdefault(n["id"], n)
    for p in F["pairs"]:
        a, b = byid[p["a"]], byid[p["b"]]
        if pair_ok(a, b) and b["kind"] == "prohibition" and propfm.sat(p["joint"]):
            if a["kind"] == "obligation":
                add("N4", a["id"], b["id"])
            elif a["kind"] in LICENSE:
                add("N5", a["id"], b["id"])
    for s in F["sanctions"]:
        if not (s["breaches"] or s["unlicensed"] or s["dangling"] or s["violates"] or s["triggers"] or s["selfContained"]):
            add("N2", s["id"])
    for s in F["sanctions"]:
        for i in s["breaches"]:
            if i in byid and not is_duty(byid[i]):
                add("N3", s["id"], i)
    for s in F["sanctions"]:
        if s["caps"] == 0:
            add("N11", s["id"])
    for s in F["sanctions"]:
        if s["dangling"]:
            add("N12", s["id"], ",".join(s["dangling"]))
    return fd


# ---------------------------------------------------------------- corpus-wide checks (Python only)

# X3 splits by cause (SP1). The kind sets the severity; it is not an evidence tier.
X3_KINDS = {"obsolete": 1, "active": 3}
# decision kinds that strike a provision (wholly or in part); 한정합헌 keeps it
STRUCK = ("unconstitutional", "nonconforming", "limited_unconstitutional")


def severity(f: dict) -> int:
    """Severity of one finding: the catalogue's, except for a finding split by cause (X3), where the kind sets it."""
    return X3_KINDS.get(f.get("kind"), CATALOGUE[f["code"]][1])


def x3_kind(decision: dict, deleted: dict, dst: str) -> tuple[str, str]:
    """(kind, reason) for a reference to a provision held unconstitutional or nonconforming.
    obsolete: the struck provision has lost effect in the text: the legislature deleted or rewrote it after the
      decision (cc_decisions `legislative_action`), or the cited unit is itself marked deleted. The citation is
      stale; fixing it is cleanup.
    active: the struck provision is still in the text, so the citing provision still depends on it."""
    act = decision.get("legislative_action") or ""
    if act == "삭제":
        return "obsolete", "provision deleted by the legislature after the decision"
    if act == "개정":
        return "obsolete", "provision rewritten by the legislature after the decision"
    if deleted.get(dst) or deleted.get(article(dst)):
        return "obsolete", "cited unit is marked deleted"
    return "active", "struck provision still in the text"


def cc_annotation_kinds(path: Path, deleted: dict | None = None) -> dict[str, list[dict]]:
    """The annotations of a cc_decisions.jsonl split by cause (SP1b): {"obsolete": [...], "active": [...]}. Each record
    gets `kind` and `why`. The target is the article, or the 부칙 article (L{id}.B{공포번호}.A{조}) the note sits in."""
    out: dict[str, list[dict]] = {"obsolete": [], "active": []}
    for ln in path.open(encoding="utf-8"):
        c = json.loads(ln)
        if c.get("kind") in STRUCK and c.get("target"):
            kind, why = x3_kind(c, deleted or {}, c["target"])
            out[kind].append({**c, "kind_x3": kind, "why": why})
    return out


def read_cc_status(path: Path | None) -> list[dict]:
    """Rows of a cc_status.jsonl (XK3, lawlean/official_parse/ccstatus.py); [] when absent."""
    if not path or not Path(path).is_file():
        return []
    with Path(path).open(encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def corpus_checks(graph: Graph | None, syms: dict, today: str, laws_filter: set | None = None,
                  cc_status: Path | None = None) -> list[dict]:
    """`cc_status`: a cc_status.jsonl whose notes join cc_decisions.jsonl for X3; default legal/cc_status.jsonl of the
    graph's aux (or out) directory when it exists. A note with a legislative action wins over a plain decision."""
    fd = []

    def add(code, law, at, info="", **extra):
        fd.append({"code": code, "law": law, "at": at, "info": info, **extra})
    if graph:
        laws = [l for l in graph.laws if not laws_filter or l in laws_filter]
        _article_cycles(graph, add, laws_filter)
        _numbering_gaps(graph, add, laws_filter)
        _cross_law_terms(graph, add, laws_filter)
        for law in laws:
            eff = graph.laws[law].get("effective") or ""
            if eff > today:
                add("X1", law, law, eff)
        dp = (graph.aux or graph.out) / "temporal" / "drift.csv"
        if dp.exists():
            with dp.open(encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    src = r.get("src") or r.get("source") or ""
                    if (r.get("drift") or r.get("is_drift") or "").lower() in ("1", "true", "yes", "drift") and \
                            (not laws_filter or law_of(src) in laws_filter):
                        add("X2", law_of(src), src, r.get("target") or r.get("dst") or "")
        cp = (graph.aux or graph.out) / "legal" / "cc_decisions.jsonl"
        sp = Path(cc_status) if cc_status else (graph.aux or graph.out) / "legal" / "cc_status.jsonl"
        status = read_cc_status(sp)
        if cp.exists() or status:
            void = {}
            for ln in cp.open(encoding="utf-8") if cp.exists() else []:
                c = json.loads(ln)
                if c.get("kind") in STRUCK and c.get("target"):
                    void[c["target"]] = c
            for c in status:
                if c.get("kind") in STRUCK and c.get("target") and (c["target"] not in void or c.get("legislative_action")):
                    void[c["target"]] = c
            for law, es in graph.edges_by_law.items():
                if laws_filter and law not in laws_filter:
                    continue
                for e in es:
                    d = e.get("dst") or ""
                    hit = void.get(d) or void.get(article(d)) if d else None
                    if hit:
                        kind, why = x3_kind(hit, graph.deleted, d)
                        add("X3", law, e["src"], f"{kind}: {d} {hit.get('kind')} {hit.get('decided') or ''} ({why})",
                            kind=kind)
    for g, S in syms.items():
        units = graph.deleted if graph else None
        for d in S["deemings"]:
            for u in (d.get("scope") or {}).get("uids") or []:
                full = _full_uid(u, law_of(d.get("src") or g))
                if units is not None and full not in units:
                    add("N13", law_of(d.get("src") or g), _full_uid(d.get("id", "?"), law_of(d.get("src") or g)), full)
    return fd


def _article_cycles(graph: Graph, add, laws_filter):
    adj = defaultdict(set)
    for law, es in graph.edges_by_law.items():
        for e in es:
            if e["kind"] == "ref" and e.get("dst") and "." in e["dst"]:
                a, b = article(e["src"]), article(e["dst"])
                if a != b:
                    adj[a].add(b)
    index, low, on, stack, comps, n = {}, {}, set(), [], [], [0]
    import sys
    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))

    def strong(v):        # iterative Tarjan
        work = [(v, iter(sorted(adj.get(v, ()))))]
        index[v] = low[v] = n[0]; n[0] += 1; stack.append(v); on.add(v)
        while work:
            node, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = n[0]; n[0] += 1; stack.append(w); on.add(w)
                    work.append((w, iter(sorted(adj.get(w, ())))))
                    break
                if w in on:
                    low[node] = min(low[node], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    comp = []
                    while True:
                        w = stack.pop(); on.discard(w); comp.append(w)
                        if w == node:
                            break
                    if len(comp) > 1:
                        comps.append(sorted(comp))
    for v in list(adj):
        if v not in index:
            strong(v)
    for c in comps:
        laws = sorted({law_of(a) for a in c})
        for law in laws:
            if not laws_filter or law in laws_filter:
                add("R6", law, next(a for a in c if law_of(a) == law), f"{len(c)} articles: " + " → ".join(c[:6]))


_SEG = re.compile(r"^([APIS])(\d+)(?:_(\d+))?$")


def _numbering_gaps(graph: Graph, add, laws_filter):
    for law, units in graph.units_by_law.items():
        if laws_filter and law not in laws_filter:
            continue
        kids = defaultdict(set)
        for u in units:
            parts = u.split(".")
            if len(parts) < 2:
                continue
            m = _SEG.match(parts[-1])
            if m and not m.group(3):
                kids[(".".join(parts[:-1]), m.group(1))].add(int(m.group(2)))
        for (parent, kind), nums in kids.items():
            top = max(nums)
            miss = [i for i in range(1, top) if i not in nums]
            if miss and len(miss) <= 20:
                add("R7", law, parent, f"{kind}{','.join(map(str, miss))}")


def _cross_law_terms(graph: Graph, add, laws_filter):
    cites = defaultdict(set)
    for law, es in graph.edges_by_law.items():
        for e in es:
            d = e.get("dst") or e.get("dst_law")
            if d and law_of(d) != law:
                cites[law].add(law_of(d))
    for law, meta in graph.laws.items():
        if meta.get("parent_uid"):
            cites[law].add(meta["parent_uid"])
    defs = defaultdict(dict)
    for law, ts in graph.terms_by_law.items():
        for t in ts:
            if t.get("scope", "law") == "law":
                defs[law].setdefault(t["term"], (t["defined_in"], _def_body(t["definition_text"])))
    for a, bs in cites.items():
        if laws_filter and a not in laws_filter:
            continue
        for b in bs:
            for term, (ua, body_a) in defs.get(a, {}).items():
                tb = defs.get(b, {}).get(term)
                if tb and tb[1] != body_a and not re.search(r"「[^」]*」\s*제\d+조", body_a):  # borrowed definitions refer
                    add("T2", a, ua, f"{term} ≠ {tb[0]}")
