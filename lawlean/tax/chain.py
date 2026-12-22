# SPDX-License-Identifier: Apache-2.0
"""TX1: quantity nodes and operation, delegation, reference and overlay edges of the pilot chain.

Pilot: 소득세법 (법률, 시행령, 시행규칙), resident 종합소득, from 총수입금액 to 납부할 세액, with the companion
laws that act on it (조세특례제한법 reductions and credits, 국세기본법 가산세, 지방세법 개인지방소득세).

Method, all rule-based and reproducible (no model):
  nodes       the quantities of `pilot_quantities.tsv` (names and aliases) placed at the unit that defines them
              (a defined term, a statement "X은 ...", or an article heading), plus the defined terms of the pilot law
              whose name is an amount (…금액, …세액, …소득, 과세표준 …).
  operation   a sentence that matches a form of `vocab/tax_ops.tsv` and names quantities: operation, operands in
              reading order, result when the sentence says what it computes, the condition clause kept as text.
  delegation  a quantity "대통령령으로 정하는 …" and the 시행령 units that cite that article or paragraph as 법 제N조.
  reference   citations in the units above, resolved with the shared reference extractor.
  overlay     companion-law articles that reduce, credit, exclude or add to the pilot amounts.
Every item carries its lineage. Findings are review candidates; nothing is tax advice.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus.ids import normalize_title
from lawlean.graph.refs import Ctx, iter_definitions, iter_refs

from . import clauses, ops, ratetable, units

RULE = "tax_chain/1"
QUANTITIES = Path(__file__).with_name("pilot_quantities.tsv")
PILOT_LAW = "소득세법"
FILES = [("소득세법", "법률"), ("소득세법", "시행령"), ("소득세법", "시행규칙"),
         ("조세특례제한법", "법률"), ("조세특례제한법", "시행령"),
         ("국세기본법", "법률"), ("국세기본법", "시행령"),
         ("지방세법", "법률"), ("지방세법", "시행령")]
AMOUNT_TERM = re.compile(r"(?:금액|세액|소득|과세표준|수입금액|필요경비|공제액?|세율|가액|원가|비용|이자|환급액)$")
OPERATION_SKIP = {"rate", "delegated-amount", "named-amount", "rate-table"}
# forms that only the clause rules emit (TX11); the general sentence matcher does not use them
CLAUSE_FORMS = {"credit_from_tax", "list_clause"}
GUARD = re.compile(r"^(.{4,160}?(?:경우|때|한하여|하는 때에는))")
# weak aliases: generic words that mean a pilot quantity only inside the pilot chain's articles
WEAK = {"산출세액": "aggregate_computed_tax", "과세표준": "aggregate_taxable_income", "결정세액": "aggregate_determined_tax"}


KIND_ORDER = {"법률": 0, "시행령": 1, "시행규칙": 2}


def natural(uid: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", uid))


def read_seeds(path: Path = QUANTITIES) -> list[dict]:
    rows = path.read_text(encoding="utf-8").splitlines()
    head = rows[0].split("\t")
    return [dict(zip(head, r.split("\t"))) for r in rows[1:] if r.strip()]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


OVERLAY_DIR = "collection/inforce-20261209"       # in-force overlay of the F7 collection, under the data directory


def overlay_file(root: Path, law: str, kind: str, overlay: Path | None = None) -> Path:
    """Where the in-force text of a file would sit in the overlay (`kr/<law>/<kind>.md`, as 02e_inforce converts it)."""
    return (overlay if overlay is not None else Path(root) / OVERLAY_DIR) / "kr" / law / f"{kind}.md"


class Corpus:
    """The statute files of the chain at one reference date.

    status "in_force" (default): only text in force on `today`. A file whose pinned text takes effect later is
    replaced by its in-force text from the overlay when one exists (basis `inforce_overlay`); otherwise its units are
    held back (status/basis `future_only`, no guess) and the later version is listed apart in `future`, counted and
    never mixed into the chain. status "all": every pinned file as it is, units carrying their own status.
    """

    def __init__(self, root: Path, status: str = "in_force", today: str = units.PIN_DATE, overlay: Path | None = None):
        self.files: dict[tuple[str, str], units.LawFile] = {}
        self.sha: dict[tuple[str, str], str] = {}
        self.future: list[dict] = []
        self.today = today
        for law, kind in FILES:
            lf = units.load(root, law, kind, today)
            if lf is None:
                continue
            sha = sha256_file(lf.path)
            if status == "in_force" and lf.status != "in_force":
                fut = {"law": law, "kind": kind, "effective": lf.effective, "mst": lf.mst, "units": len(lf.units),
                       "sha256": sha, "overlay": None}
                ov = overlay_file(root, law, kind, overlay)
                alt = units.load(root, law, kind, today, path=ov) if ov.exists() else None
                if alt is not None and alt.status == "in_force" and alt.units:
                    fut["overlay"] = {"effective": alt.effective, "mst": alt.mst, "units": len(alt.units), "sha256": sha256_file(ov)}
                    alt.basis = "inforce_overlay"
                    alt.future = fut
                    lf, sha = alt, sha256_file(ov)
                else:
                    fut["rate_table_units"] = sum(1 for u in lf.units if "┌" in u.raw or "<img" in u.raw)
                    lf.basis, lf.future, lf.status = "future_only", fut, "future_only"
                    lf.units = []
                self.future.append(fut)
            elif status not in ("all", "in_force"):
                lf.units = [u for u in lf.units if u.status == status]
                if not lf.units:
                    continue
            self.files[(law, kind)] = lf
            self.sha[(law, kind)] = sha
        self.by_uid = {u.uid: u for lf in self.files.values() for u in lf.units}
        self.law_ids = {law: self.files[(law, "법률")].law_id for law, k in self.files if k == "법률"}
        self.names = {normalize_title(n): i for n, i in self.law_ids.items()}
        self.id_name = {i: n for n, i in self.law_ids.items()}
        for (law, kind), lf in self.files.items():
            self.id_name[lf.law_id] = law
        self._refs: dict[str, list] = {}
        self.pin = ""

    def resolve(self, name: str):
        return self.names.get(normalize_title(name))

    def refs(self, u: units.Unit) -> list[dict]:
        if u.uid in self._refs:
            return self._refs[u.uid]
        lf = self.files[(u.law, u.kind)]
        art = u.article.split(".A", 1)[1]
        m = re.match(r"(\d+)(?:_(\d+))?", art)
        law_id = lf.law_id
        stat = self.files.get((u.law, "법률"))
        dec = self.files.get((u.law, "시행령"))
        parent = {"법률": None, "시행령": stat.law_id if stat else None,
                  "시행규칙": (dec.law_id if dec else None)}[u.kind]
        root = stat.law_id if stat and u.kind != "법률" else None
        pm = re.search(r"\.P(\d+)", u.uid)
        ctx = Ctx(law_id=law_id, parent_law_id=parent, root_law_id=root, article=(int(m.group(1)), int(m.group(2) or 0)),
                  paragraph=int(pm.group(1)) if pm else None, is_rule=u.kind == "시행규칙", aliases={})
        out = []
        for r in iter_refs(u.text, ctx, self.resolve):
            if r.kind != "ref":
                continue
            t = r.target_uid()
            out.append({"surface": r.surface, "to": t, "via": r.via, "exists": bool(t and t in self.by_uid),
                        "law": self.id_name.get(r.law_id)})
        self._refs[u.uid] = out
        return out


def lineage(kind_rule: str, c: Corpus, uids: list[str], thash: str, extra: dict | None = None) -> dict:
    src = []
    for uid in uids:
        u = c.by_uid.get(uid)
        if u:
            src.append({"uid": uid, "file": f"{u.law}/{u.kind}", "sha256": c.sha[(u.law, u.kind)][:16], "effective": u.effective,
                        "status": u.status})
    return {"rule": kind_rule, "method": "rule_based", "model": None, "rule_table_sha256": thash[:16], "corpus": c.pin,
            "sources": src, "checks": [], **(extra or {})}


def _alias_regex(aliases: list[tuple[str, str, bool]]):
    pats = sorted({a for a, _, _ in aliases}, key=len, reverse=True)
    return re.compile("|".join(re.escape(p) for p in pats))


# a generic "산출세액" after the name of another tax base is that tax's amount, not the pilot chain's
OTHER_BASE = re.compile(r"(?:양도소득|퇴직소득|상속세|증여세|합산과세되는|부동산매매업자의)\s*$")


def mentions(text: str, rx, amap: dict[str, tuple[str, bool]]) -> list[dict]:
    out = []
    for m in rx.finditer(text):
        nid, weak = amap[m.group(0)]
        if weak and OTHER_BASE.search(text[max(0, m.start() - 12):m.start()]):
            continue
        out.append({"node": nid, "surface": m.group(0), "pos": m.start(), "end": m.end(), "weak": weak})
    return out


_SUBJECT_AFTER = re.compile(r"^[\"”]?(?:\s*이?라\s*한다\))?\s*(?:은|는)")
_OBJECT_AFTER = re.compile(r"^(?:과|와|및|,)?[^.]{0,30}?(?:을|를)\s*(?:각각\s*)?(?:계산|산출|산정|결정)한다")


def result_of(sentence: str, ms: list[dict], defined_here: set[str]) -> str | None:
    for m in ms:
        if _SUBJECT_AFTER.match(sentence[m["end"]:m["end"] + 24]):
            return m["node"]
    for m in reversed(ms):
        if _OBJECT_AFTER.match(sentence[m["end"]:]):
            return m["node"]
    d = [m["node"] for m in ms if m["node"] in defined_here]
    return d[0] if d else None


def build(cfg: dict, path_of, params: dict, progress) -> dict:
    root: Path = cfg["data"]
    status = cfg.get("status", "in_force")
    forms = ops.load(cfg.get("table", ops.TABLE))
    thash = ops.table_hash(cfg.get("table", ops.TABLE))
    c = Corpus(root, status, cfg.get("today", units.PIN_DATE), cfg.get("overlay"))
    c.pin = cfg.get("pin", "")
    progress({"phase": "reading", "done": len(c.files), "total": len(FILES)})
    seeds = read_seeds(cfg.get("quantities", QUANTITIES))
    nodes: dict[str, dict] = {}
    aliases: list[tuple[str, str, bool]] = []
    home = {s["id"]: s["law"] for s in seeds}
    for s in seeds:
        nodes[s["id"]] = {"id": s["id"], "korean": s["korean"], "kind": s["kind"], "stage": s["stage"], "law": s["law"],
                          "found_by": "pilot_quantities", "defined_at": [], "defined_how": None}
        for a in s["aliases"].split("|"):
            aliases.append((a, s["id"], False))
    # defined terms of the pilot law that name an amount
    defs: dict[str, list[dict]] = defaultdict(list)       # term -> definitions (all laws and kinds read)
    for (law, kind), lf in c.files.items():
        for u in lf.units:
            if "이하" not in u.text and "란 " not in u.text and "란" not in u.text:
                continue
            for d in iter_definitions(u.text):
                head = u.text[max(0, d["start"] - 60):d["start"]]
                defs[(law, d["term"])].append({"uid": u.uid, "form": d["form"], "head": head, "status": u.status})
    seed_alias = {a for a, _, _ in aliases}
    for (law, term), dl in defs.items():
        if law != PILOT_LAW or not AMOUNT_TERM.search(term) or term in seed_alias or term in WEAK or " " in term.strip():
            continue
        nid = f"term:{law}:{term}"
        nodes[nid] = {"id": nid, "korean": term, "kind": "defined_term", "stage": None, "law": law,
                      "found_by": "defined_term", "defined_at": [], "defined_how": None}
        aliases.append((term, nid, False))
    for w, nid in WEAK.items():
        aliases.append((w, nid, True))
    amap: dict[str, tuple[str, bool]] = {}
    for a, nid, weak in aliases:            # a strong alias wins over a weak one of the same text
        if a not in amap or (amap[a][1] and not weak):
            amap[a] = (nid, weak)
    rx = _alias_regex(aliases)
    # place each node at the units that define it
    for nid, n in nodes.items():
        al = [a for a, i, w in aliases if i == nid and not w]
        hits: list[tuple[int, dict]] = []
        for (law, kind), lf in c.files.items():
            if law != n["law"]:
                continue
            for u in lf.units:
                for a in al:
                    a_ns = a.replace(" ", "")
                    how = None
                    for d in defs.get((law, a), []) + defs.get((law, a_ns), []):
                        if d["uid"] == u.uid:
                            how = "definition"
                    if how is None and re.match(rf"^\s*{re.escape(a)}(?:은|는)\s", u.text):
                        how = "statement"
                    if how is None and u.level == "article" and a_ns in u.heading.replace(" ", ""):
                        how = "heading"
                    if how:
                        hits.append(({"definition": 0, "statement": 1, "heading": 2}[how], {"uid": u.uid, "how": how, "kind": kind,
                                                                                         "status": u.status, "label": u.label}))
        hits.sort(key=lambda h: (h[0], KIND_ORDER[h[1]["kind"]], natural(h[1]["uid"])))
        seen, dl = set(), []
        for _, h in hits:
            if h["uid"] not in seen:
                seen.add(h["uid"])
                dl.append(h)
        n["defined_at"] = dl
        n["first_mentions"] = []
        if not dl:
            for (law, kind), lf in sorted(c.files.items(), key=lambda kv: KIND_ORDER[kv[0][1]]):
                if law == n["law"]:
                    n["first_mentions"] += [u.uid for u in lf.units if any(a in u.text for a in al)][:3]
        n["defined_how"] = dl[0]["how"] if dl else None
        n["status"] = dl[0]["status"] if dl else None
        n["lineage"] = lineage(RULE + "/node", c, [h["uid"] for h in dl[:5]], thash,
                               {"steps": ["alias_table", "definition_scan"]})
    progress({"phase": "nodes", "done": len(nodes), "total": len(nodes)})
    # operation edges
    edges: list[dict] = []
    ops_edges: list[dict] = []
    defined_by_unit: dict[str, set[str]] = defaultdict(set)
    for nid, n in nodes.items():
        for h in n["defined_at"]:
            if h["how"] in ("definition", "statement"):     # a heading alone does not make a sentence's result
                defined_by_unit[h["uid"]].add(nid)
    scan = [(law, kind) for (law, kind) in c.files if law == PILOT_LAW]
    total = sum(len(c.files[k].units) for k in scan)
    done = 0
    nid_counter = Counter()
    mention_fn = lambda t: mentions(t, rx, amap)
    by_stage = {s["id"]: s["stage"] for s in seeds}

    def emit(u, sent, opn, hit, operands, res, steps, guard=True, **extra):
        nid_counter[u.uid] += 1
        g = GUARD.match(sent) if guard else None
        e = {"id": f"op:{u.uid}#{nid_counter[u.uid]}", "kind": "operation", "operations": opn, "forms": sorted(hit),
             "unit": u.uid, "file": f"{u.law}/{u.kind}", "label": u.label, "text": sent,
             "operands": [{"node": o["node"], "surface": o["surface"], "pos": o["pos"], "weak": o["weak"]} for o in operands],
             "result": res, "guard": g.group(1) if g and "경우" in g.group(1) else None,
             "status": u.status, "confidence": "weak_alias" if any(o["weak"] for o in operands) else "alias_match", **extra}
        e["cross_status"] = any(nodes[o["node"]].get("status") not in (None, u.status) for o in operands)
        e["lineage"] = lineage(RULE + "/operation", c, [u.uid], thash, {"steps": steps})
        ops_edges.append(e)
        return e

    for key in scan:
        for u in c.files[key].units:
            done += 1
            if done % 500 == 0:
                progress({"phase": "operations", "done": done, "total": total})
            if not u.text:
                continue
            for sent0 in ops.sentences(u.text):
                # a sum that defines a named amount is its own step
                sums, sent = clauses.sum_clauses(sent0, mention_fn)
                for cl in sums:
                    emit(u, cl["text"], ["sum"], {"sum_total": 1}, cl["operands"], cl["result"],
                         ["sentence_split", "defined_sum_clause", "alias_match"], guard=False, clause="defined_sum")
                masked = clauses.mask_parens(sent)
                ms = mentions(masked, rx, amap)
                if not ms:
                    continue
                # a credit or reduction article that deducts from the computed tax
                if key[1] == "법률":
                    cr = clauses.credit_from_tax(u.heading, sent)
                    comp = [m for m in ms if m["node"] == "aggregate_computed_tax" and masked[m["end"]:m["end"] + 3].startswith("에서")]
                    tgt = {"credit": "tax_credits", "reduction": "tax_reductions"}.get(cr)
                    if cr and comp and tgt in nodes:
                        emit(u, sent, ["minus"], {"credit_from_tax": 1}, comp[:1], tgt,
                             ["sentence_split", "credit_from_tax", "alias_match"], clause="credit_from_tax")
                        continue
                hit = ops.match(sent, [f for f in forms if f.id not in CLAUSE_FORMS])
                opn = [o for o in ops.operations_of(hit, forms) if o not in OPERATION_SKIP]
                if not opn:
                    continue
                res = result_of(masked, ms, defined_by_unit.get(u.uid, set()))
                if set(opn) <= {"minus", "plus"}:
                    spans = [m.span() for f in forms if f.id in hit and f.operation in ("minus", "plus") for m in [f.rx.search(sent)] if m]
                    ms = clauses.operand_window(masked, ms, spans)
                    if res is None and "tax_payable" in nodes and "minus" in opn and clauses.pay_result(sent) \
                            and any(m["node"] == "aggregate_computed_tax" for m in ms):
                        res = "tax_payable"
                operands, seen_ops = [], set()
                for m in ms:
                    if m["node"] == res or m["node"] in seen_ops:
                        continue
                    seen_ops.add(m["node"])
                    operands.append(m)
                if not operands and not res:
                    continue
                emit(u, sent, opn, hit, operands, res, ["sentence_split", "op_forms", "alias_match", "result_rule"])
    # `각 호의 세액을 공제하여 납부한다`: the items are amounts already paid
    gnode, pnode = nodes.get("prepaid_tax"), nodes.get("tax_payable")
    for key in scan:
        lf = c.files[key]
        for u in lf.units:
            if u.level != "paragraph" or not clauses.list_clause(u.text) or pnode is None:
                continue
            items = [x for x in lf.units if x.level == "item" and x.uid.startswith(u.uid + ".I") and x.uid.count(".") == u.uid.count(".") + 1]
            ops_in = []
            for it in items:
                ops_in += [m for m in mentions(clauses.mask_parens(it.text), rx, amap) if not m["weak"]]
            seen, operands = set(), []
            for m in ops_in:
                if m["node"] not in seen:
                    seen.add(m["node"])
                    operands.append(m)
            if len(operands) < 2:
                continue
            sent = ops.sentences(u.text)[0]
            if gnode is not None:
                emit(u, sent, ["sum"], {"list_clause": 1}, operands, gnode["id"], ["list_clause", "alias_match"], clause="item_list")
                emit(u, sent, ["minus"], {"list_clause": 1}, [{"node": gnode["id"], "surface": "각 호의 세액", "pos": 0, "weak": False}],
                     pnode["id"], ["list_clause", "alias_match"], clause="item_list")
            else:
                emit(u, sent, ["minus"], {"list_clause": 1}, operands, pnode["id"], ["list_clause", "alias_match"], clause="item_list")
    # a node with no definition is defined where an operation computes it; a cite `제N조에 따른 <amount>` points at its source
    for e in sorted(ops_edges, key=lambda e: (KIND_ORDER[e["file"].split("/")[1]], natural(e["unit"]))):
        n = nodes.get(e["result"]) if e["result"] else None
        if n is not None and not n["defined_at"] and e.get("clause") != "credit_from_tax":
            u = c.by_uid[e["unit"]]
            n["defined_at"].append({"uid": u.uid, "how": "computed", "kind": u.kind, "status": u.status, "label": u.label})
    # an amount computed by the same operands as a named amount is that amount (e.g. 산출세액 less 감면세액 and 세액공제액)
    inputs_of: dict[str, set[str]] = defaultdict(set)
    dn = nodes.get("aggregate_determined_tax")
    home_article = dn["defined_at"][0]["uid"].split(".")[1] if dn and dn["defined_at"] else None
    for e in ops_edges:
        if e["result"] == "aggregate_determined_tax" and e["unit"].split(".")[1] == home_article:
            inputs_of["aggregate_determined_tax"] |= {o["node"] for o in e["operands"]}
    det = inputs_of.get("aggregate_determined_tax", set()) - {"aggregate_determined_tax"}
    if len(det) >= 2:
        for e in ops_edges:
            have = {o["node"] for o in e["operands"]}
            if e["result"] == "tax_payable" and e.get("clause") is None and det <= have:
                keep = [o for o in e["operands"] if o["node"] not in det]
                first = min((o["pos"] for o in e["operands"] if o["node"] in det), default=0)
                e["operands"] = [{"node": "aggregate_determined_tax", "surface": "(산출세액에서 감면세액과 세액공제액을 공제한 금액)", "pos": first, "weak": False}] + keep
                e["folded"] = sorted(det)
    for key in scan:
        if key[1] != "법률":
            continue
        for u in c.files[key].units:
            if not u.text or u.text.count("제") == 0:
                continue
            masked = clauses.mask_parens(u.text)
            for m in rx.finditer(masked):
                t = clauses.cited_target(masked[max(0, m.start() - 40):m.start()], u.article)
                nid, weak = amap[m.group(0)]
                if not t or nid not in nodes:
                    continue
                if t["same_article"]:
                    uid = f"{u.article}.I{t['item']}"
                else:
                    uid = f"{u.article.split('.A')[0]}.A{t['article']}"
                    if t["paragraph"] and f"{uid}.P{t['paragraph']}" in c.by_uid:
                        uid += f".P{t['paragraph']}"
                    if t["item"] and f"{uid}.I{t['item']}" in c.by_uid:
                        uid += f".I{t['item']}"
                tu = c.by_uid.get(uid)
                if tu is None or tu.uid == u.uid:
                    continue
                if tu.uid not in {h["uid"] for h in nodes[nid]["defined_at"]}:
                    nodes[nid]["defined_at"].append({"uid": tu.uid, "how": "cited", "kind": tu.kind, "status": tu.status, "label": tu.label,
                                                     "cited_in": u.uid})
    for n in nodes.values():
        if n["defined_at"] and n["defined_how"] is None:
            n["defined_how"], n["status"] = n["defined_at"][0]["how"], n["defined_at"][0]["status"]
    edges += ops_edges
    # reference edges: from units that hold a node definition or an operation
    key_units = {e["unit"] for e in ops_edges} | {h["uid"] for n in nodes.values() for h in n["defined_at"]}
    ref_edges = []
    for uid in sorted(key_units):
        u = c.by_uid[uid]
        node_here = sorted({m["node"] for m in mentions(u.text, rx, amap)})
        for r in c.refs(u):
            if r["to"] is None:
                continue
            e = {"id": f"ref:{uid}->{r['to']}", "kind": "reference", "unit": uid, "to": r["to"], "surface": r["surface"], "via": r["via"],
                 "resolved": r["exists"], "target_law": r["law"], "nodes_in_unit": node_here, "status": u.status}
            tu = c.by_uid.get(r["to"])
            e["cross_status"] = bool(tu and tu.status != u.status)
            e["lineage"] = lineage(RULE + "/reference", c, [uid], thash, {"steps": ["reference_extractor"]})
            ref_edges.append(e)
    edges += ref_edges
    progress({"phase": "delegation", "done": 0, "total": 1})
    # delegation edges: "대통령령으로 정하는 <amount>" in the law, and the decree units that cite that article/paragraph
    cited: dict[str, set[str]] = defaultdict(set)         # article-or-paragraph uid -> citing lower-rule units
    for key in c.files:
        if key[0] == PILOT_LAW and key[1] in ("시행령", "시행규칙"):
            for u in c.files[key].units:
                for r in c.refs(u):
                    if r["to"] and r["via"] in ("parent", "root") and r["to"] in c.by_uid:
                        cited[r["to"]].add(u.uid)
                        cited[r["to"].split(".P")[0]].add(u.uid)
    deleg_rx = ops.load(cfg.get("table", ops.TABLE))
    drx = next(f for f in deleg_rx if f.id == "delegated_amount").rx
    deleg_edges = []
    for u in c.files[(PILOT_LAW, "법률")].units if (PILOT_LAW, "법률") in c.files else []:
        for m in drx.finditer(u.text):
            around = u.text[max(0, m.start() - 80):m.end() + 40]
            ms = mentions(around, rx, amap)
            pu = ".".join(u.uid.split(".")[:3]) if ".P" in u.uid else u.uid
            tgt_par = sorted(cited.get(pu, set()))
            tgt_art = sorted(cited.get(u.article, set()))
            tgt, how = (tgt_par, "paragraph") if tgt_par else ((tgt_art, "article") if tgt_art else ([], "none"))
            e = {"id": f"deleg:{u.uid}@{m.start()}", "kind": "delegation", "unit": u.uid, "phrase": m.group(0), "context": around,
                 "nodes_near": sorted({x["node"] for x in ms}), "to_units": tgt[:12], "to_count": len(tgt), "match": how,
                 "delegate": re.match(r"(대통령령|총리령|기획재정부령|부령)", m.group(0)).group(1), "status": u.status}
            e["lineage"] = lineage(RULE + "/delegation", c, [u.uid] + tgt[:3], thash, {"steps": ["delegation_phrase", "citation_index"]})
            deleg_edges.append(e)
    edges += deleg_edges
    # overlay edges from companion laws
    overlay = overlay_edges(c, nodes, thash, rx, amap)
    edges += overlay
    # rate tables
    tables = []
    for key, lf in c.files.items():
        if key[1] != "법률" or key[0] not in (PILOT_LAW, "지방세법"):
            continue
        for u in lf.units:
            if "┌" in u.raw or "<img" in u.raw:
                p = ratetable.parse(u.raw)
                if p["status"] == "not_a_rate_table":
                    continue
                tables.append({"id": f"table:{u.uid}", "unit": u.uid, "file": f"{u.law}/{u.kind}", "label": u.label, "heading": u.heading,
                               "status": u.status, "basis": lf.basis, "effective": lf.effective, "parse": p["status"], "reason": p["reason"], "rows": p["rows"],
                               "quantity": rate_table_node(u, nodes),
                               "lineage": lineage(RULE + "/rate_table", c, [u.uid], thash, {"steps": ["box_drawing_parse", "exact_rationals"]})})
    for n in nodes.values():
        n["in_edges"] = sum(1 for e in ops_edges if e["result"] == n["id"])
        n["used_by"] = sum(1 for e in ops_edges if any(o["node"] == n["id"] for o in e["operands"]))
    return {"c": c, "nodes": nodes, "edges": edges, "tables": tables, "defs": defs, "thash": thash}


def rate_table_node(u: units.Unit, nodes: dict) -> str | None:
    if u.uid.endswith(".A55.P1") and "aggregate_computed_tax" in nodes:
        return "aggregate_computed_tax"
    return None


OVERLAY_HEAD = re.compile(r"세액공제|세액감면|감면|면제|공제|가산세|중복지원|특례")
CREDIT_TEXT = re.compile(r"소득세|산출세액|세액을?\s*(?:공제|감면)")


def overlay_edges(c: Corpus, nodes: dict, thash: str, rx, amap) -> list[dict]:
    out = []
    key = ("조세특례제한법", "법률")
    if key in c.files:
        for u in c.files[key].units:
            if u.level != "article":
                continue
            h = u.heading
            body = " ".join(x.text for x in c.files[key].units if x.article == u.article)
            if "중복지원의 배제" in h:
                kind, targets = "overlap_exclusion", ["tax_credits", "tax_reductions"]
            elif re.search(r"세액공제", h) and "소득세" in body:
                kind, targets = "credit", ["tax_credits"]
            elif re.search(r"(세액)?감면|면제", h) and "소득세" in body:
                kind, targets = "reduction", ["tax_reductions"]
            else:
                continue
            for t in targets:
                if t in nodes:
                    out.append(_ov(c, u, kind, t, h, thash))
    key = ("국세기본법", "법률")
    if key in c.files:
        for u in c.files[key].units:
            if u.level == "article" and "가산세" in u.heading and "penalty_tax" in nodes:
                out.append(_ov(c, u, "penalty_addition", "penalty_tax", u.heading, thash))
    key = ("소득세법", "법률")
    if key in c.files:
        for u in c.files[key].units:
            if u.level == "article" and "가산세" in u.heading and "penalty_tax" in nodes:
                out.append(_ov(c, u, "penalty_addition", "penalty_tax", u.heading, thash))
    key = ("지방세법", "법률")
    if key in c.files:
        for u in c.files[key].units:
            if u.level == "article" and u.article.endswith((".A91", ".A92")) and "local_income_tax" in nodes:
                refs = [r for r in c.refs(u) if r["law"] == "소득세법"] if u.text else []
                out.append(_ov(c, u, "local_derivation", "local_income_tax", u.heading, thash,
                               {"cites_pilot_law": [r["to"] for r in refs if r["to"]][:6]}))
    return out


def _ov(c: Corpus, u: units.Unit, kind: str, target: str, heading: str, thash: str, extra: dict | None = None) -> dict:
    e = {"id": f"ov:{u.uid}->{target}", "kind": "overlay", "overlay": kind, "unit": u.uid, "file": f"{u.law}/{u.kind}",
         "label": u.label, "heading": heading, "to_node": target, "status": u.status, **(extra or {})}
    e["lineage"] = lineage(RULE + "/overlay", c, [u.uid], thash, {"steps": ["heading_rule"]})
    return e
