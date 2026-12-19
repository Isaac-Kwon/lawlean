# SPDX-License-Identifier: Apache-2.0
"""XK8: a deterministic structure baseline (Kiwi clause split) against the norm fields of the symbolic IR.

Unit = a 본문/항, that is an `article` or `paragraph` unit of the graph run with text. The IR norms (`src` = any uid
under the unit) belong to the nearest article/paragraph ancestor, so a norm made from a 호 counts for its 항.

Baseline side (no model; `lawlean.nlp.clauses` only), per unit text:
* `cond`      a clause of kind `condition` (…경우, …때, …면) in a non-proviso sentence;
* `exc`       an exception marker: `proviso` (a sentence that starts with 다만), `excl` (제외하고/제외한다/… 외에는, or
              the same in parentheses);
* `ending`    the modality of the sentence-final clause of the first non-proviso sentence (obligation, prohibition,
              may, may+not, cannot, deeming, presumption, negation, declarative); `proviso_ending` the same for the
              first proviso sentence;
* `enum`      the text ends in a 각 호/각 목 lead-in, so effect and condition live in the child units.

IR side, per unit: the norm kinds, `cond` rich (a clause beyond a bare sort: ∃, ∨, ¬, →, a typed value or an `@`
reference; plain conjunctions of unary predicates are sort bindings and do not count), `exempt` or `alt` present,
deemings, skip slots.

Dimensions: `kind` (baseline ending against IR norm kinds through `COMPAT`; a declarative ending is not informative),
`cond`, `exc`. Disagreement codes (review candidates, not errors; a reading may legitimately differ):

  K1 kind_conflict         baseline ending and IR kinds are disjoint under COMPAT
  U1 no_norm               baseline ending is deontic (obligation/prohibition/may/cannot) but the answer holds no norm and no skip
  E1 exc_text_no_exempt    exception marker in the text, no `exempt`/`alt` in the IR and at most one norm for the unit
  E2 exempt_no_exc_text    IR has `exempt` without an exception marker in the text
  C1 cond_text_no_cond     condition clause in the text, no rich `cond` in any norm
  C2 cond_ir_no_text       rich `cond` in the IR, no condition clause in the text (weak)

Rerun candidates: units with K1, U1 or E1 (the strong codes). Pure functions over rows already read; the stage wrapper
is `scripts/structure_baseline.py`.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.nlp import clauses as CL

UNIT_KINDS = ("article", "paragraph")
CODES = {"K1": "kind_conflict", "U1": "no_norm", "E1": "exc_text_no_exempt", "E2": "exempt_no_exc_text",
         "C1": "cond_text_no_cond", "C2": "cond_ir_no_text"}
STRONG = ("K1", "U1", "E1")
DEONTIC = ("obligation", "prohibition", "may", "may+not", "cannot")
# baseline ending → IR norm kinds that count as agreement. `cannot` ("할 수 없다") is open in the SPEC (prohibition or
# no-power statement), so both readings are accepted here and the check does not decide it.
COMPAT = {
    "obligation": {"obligation"},
    "prohibition": {"prohibition"},
    "may": {"permission", "power", "right"},
    "may+not": {"permission", "power", "right"},
    "cannot": {"prohibition", "power"},
    "deeming": {"constitutive", "presumption", "declaration"},
    "presumption": {"presumption", "constitutive"},
}
_ENUM_END = re.compile(r"(각\s*(호|목)|다음)[^.]{0,30}$")
_EXCL = re.compile(r"제외(하고|한다|하며|하되)|외에는|제외한 |제외하는 ")
_RICH = re.compile(r"[∃∨¬→↔@{]")
_TRIVIAL = {"", "⊤", "⊥", "True", "False", "true", "false", None}
_PLACEHOLDER = re.compile(r"^\s*(삭제|[<＜(（]\s*삭제)")


def split_unit(text: str) -> dict:
    """Baseline structure of one unit text."""
    cls = CL.analyze(text)
    by_s: dict[int, list[dict]] = defaultdict(list)
    for c in cls:
        by_s[c["s"]].append(c)
    body = next((s for s in sorted(by_s) if not by_s[s][0]["proviso"]), None)
    prov = next((s for s in sorted(by_s) if by_s[s][0]["proviso"]), None)

    def final(s):
        return next((c for c in reversed(by_s[s]) if c["kind"] == "main"), by_s[s][-1]) if s is not None else None

    cond = [c["text"] for s in by_s if not by_s[s][0]["proviso"] for c in by_s[s] if c["kind"] == "condition"]
    excl = bool(_EXCL.search(text))
    exc = "proviso" if prov is not None else ("excl" if excl else "")
    be, pe = final(body), final(prov)
    return {"clauses": len(cls), "sentences": len(by_s), "cond": len(cond), "cond_text": "; ".join(cond),
            "exc": exc, "ending": be["modality"] if be else "", "proviso_ending": pe["modality"] if pe else "",
            "enum": bool(_ENUM_END.search(text.strip().rstrip(".")))}


def nearest_unit(uid: str, units: set[str]) -> str | None:
    parts = uid.split(".")
    while parts:
        u = ".".join(parts)
        if u in units:
            return u
        parts.pop()
    return None


def rich(formula) -> bool:
    return formula not in _TRIVIAL and bool(_RICH.search(formula))


def ir_unit(norms: list[dict], deemings: list[dict], skips: list[str]) -> dict:
    kinds = Counter(n.get("kind", "") for n in norms)
    return {"norms": len(norms), "kinds": "+".join(sorted(kinds)), "kind_set": set(kinds),
            "cond_rich": any(rich(n.get("cond")) for n in norms),
            "cond_any": any(n.get("cond") not in _TRIVIAL for n in norms),
            "exempt": any(n.get("exempt") not in _TRIVIAL for n in norms),
            "alt": any(n.get("alt") not in _TRIVIAL for n in norms),
            "deemings": len(deemings), "skips": "+".join(sorted(set(skips)))}


def compare(b: dict, ir: dict) -> dict:
    """Agreement per dimension and the disagreement codes of one unit."""
    ending = b["ending"]
    if ending in COMPAT and ir["norms"]:
        kind = "agree" if ir["kind_set"] & COMPAT[ending] or (ending in ("deeming", "presumption") and ir["deemings"]) else "disagree"
    elif ending in DEONTIC and not ir["norms"]:
        kind = "no_norm"
    elif ending in ("deeming", "presumption") and ir["deemings"]:
        kind = "agree"
    else:
        kind = "uninformative"
    cond = ("both" if b["cond"] and ir["cond_rich"] else "text_only" if b["cond"] else "ir_only" if ir["cond_rich"] else "neither")
    has_exc = bool(b["exc"])
    ir_exc = ir["exempt"] or ir["alt"]
    exc = "both" if has_exc and ir_exc else "text_only" if has_exc else "ir_only" if ir_exc else "neither"
    codes = []
    if kind == "disagree":
        codes.append("K1")
    if kind == "no_norm" and not ir["skips"]:
        codes.append("U1")
    if exc == "text_only" and ir["norms"] and ir["norms"] <= 1:
        codes.append("E1")
    if exc == "ir_only":
        codes.append("E2")
    if cond == "text_only" and ir["norms"]:
        codes.append("C1")
    if cond == "ir_only":
        codes.append("C2")
    return {"kind": kind, "cond": cond, "exc": exc, "codes": codes}


def load_answers(sym_dir: Path) -> tuple[dict, list]:
    """(first accepted row per key, all keys in plan order)."""
    accepted: dict[str, dict] = {}
    keys: list[str] = []
    seen = set()
    with (sym_dir / "answers.jsonl").open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            k = r.get("key")
            if k and k not in seen:
                seen.add(k)
                keys.append(k)
            if r.get("ok") and r.get("part") and k not in accepted:
                accepted[k] = r
    return accepted, keys


def skip_kinds(answer: dict) -> list[str]:
    return sorted({n["skip"] for n in (answer or {}).get("norms") or [] if isinstance(n, dict) and n.get("skip")})


def audit(sym_dir: Path, units_path: Path, laws: set[str] | None = None, progress=lambda *a, **k: None) -> dict:
    """{'units': [row]}: a row per 본문/항 with text of an article that has an accepted answer, plus the not-answered count."""
    progress("answers")
    accepted, keys = load_answers(sym_dir)
    wanted = set(keys)
    texts: dict[str, str] = {}
    progress("units")
    with units_path.open(encoding="utf-8") as fh:
        for ln in fh:
            r = json.loads(ln)
            if r.get("kind") not in UNIT_KINDS or r.get("deleted") or not (r.get("text") or "").strip():
                continue
            if laws and r.get("law_uid", r["uid"].split(".")[0]) not in laws:
                continue
            if _PLACEHOLDER.match(r["text"]):
                continue
            if r["uid"].split(".")[0] and ".".join(r["uid"].split(".")[:2]) in wanted:
                texts[r["uid"]] = r["text"]
    uids = set(texts)
    norms: dict[str, list] = defaultdict(list)
    deem: dict[str, list] = defaultdict(list)
    skips: dict[str, list] = defaultdict(list)
    for k, r in accepted.items():
        part = r["part"]
        for n in part.get("norms") or []:
            u = nearest_unit(n.get("src") or "", uids)
            if u:
                norms[u].append(n)
        for d in part.get("deemings") or []:
            u = nearest_unit(d.get("src") or "", uids)
            if u:
                deem[u].append(d)
        sk = skip_kinds(r.get("answer") or {})
        if sk:
            for u in uids:
                if u == k or u.startswith(k + "."):
                    skips[u] += sk
    rows = []
    for i, (uid, text) in enumerate(sorted(texts.items()), 1):
        progress("split", i, len(texts))
        b = split_unit(text)
        art = ".".join(uid.split(".")[:2])
        ans = art in accepted
        ir = ir_unit(norms.get(uid, []), deem.get(uid, []), skips.get(uid, []))
        c = compare(b, ir) if ans else {"kind": "no_answer", "cond": "no_answer", "exc": "no_answer", "codes": []}
        rows.append({"unit": uid, "law": uid.split(".")[0], "answered": int(ans), "chars": len(text),
                     "b_cond": b["cond"], "b_exc": b["exc"], "b_ending": b["ending"], "b_proviso_ending": b["proviso_ending"],
                     "b_enum": int(b["enum"]), "ir_norms": ir["norms"], "ir_kinds": ir["kinds"], "ir_cond_rich": int(ir["cond_rich"]),
                     "ir_exempt": int(ir["exempt"]), "ir_alt": int(ir["alt"]), "ir_deemings": ir["deemings"], "ir_skips": ir["skips"],
                     "kind": c["kind"], "cond": c["cond"], "exc": c["exc"], "codes": " ".join(c["codes"]),
                     "strong": int(any(x in STRONG for x in c["codes"])), "text": text[:160].replace("\t", " ").replace("\n", " ")})
    return {"units": rows}


def summary_rows(units: list[dict]) -> list[dict]:
    """Agreement per dimension over answered units: agree / compared and the split of the other cases."""
    ans = [u for u in units if u["answered"]]
    out = [{"dimension": "units", "value": "total", "n": len(units)}, {"dimension": "units", "value": "answered", "n": len(ans)}]
    for dim in ("kind", "cond", "exc"):
        for v, n in sorted(Counter(u[dim] for u in ans).items()):
            out.append({"dimension": dim, "value": v, "n": n})
    k = Counter(u["kind"] for u in ans)
    cmp_ = k["agree"] + k["disagree"]
    out.append({"dimension": "kind", "value": "agreement_rate", "n": f"{k['agree'] / cmp_:.3f}" if cmp_ else ""})
    for dim, yes in (("cond", ("both", "neither")), ("exc", ("both", "neither"))):
        c = Counter(u[dim] for u in ans)
        tot = sum(c.values())
        out.append({"dimension": dim, "value": "agreement_rate", "n": f"{sum(c[y] for y in yes) / tot:.3f}" if tot else ""})
    codes = Counter(x for u in ans for x in u["codes"].split())
    for code, name in CODES.items():
        out.append({"dimension": "code", "value": f"{code} {name}", "n": codes.get(code, 0)})
    out.append({"dimension": "rerun", "value": "candidates", "n": sum(u["strong"] for u in ans)})
    return out


def law_rows(units: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for u in units:
        if u["answered"]:
            by[u["law"]].append(u)
    out = []
    for law, us in sorted(by.items()):
        k = Counter(u["kind"] for u in us)
        cmp_ = k["agree"] + k["disagree"]
        out.append({"law": law, "units": len(us), "kind_agree": k["agree"], "kind_disagree": k["disagree"],
                    "kind_agreement": f"{k['agree'] / cmp_:.3f}" if cmp_ else "",
                    "cond_text_only": sum(u["cond"] == "text_only" for u in us), "exc_text_only": sum(u["exc"] == "text_only" for u in us),
                    "rerun_candidates": sum(u["strong"] for u in us)})
    return out
