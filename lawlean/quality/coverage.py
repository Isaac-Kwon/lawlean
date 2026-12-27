# SPDX-License-Identifier: Apache-2.0
"""Q6.1 source-to-IR coverage gate: does a sym answer account for what the article text contains?

A deterministic, rule-based omission check, not a correctness check. A failed article is a review candidate; it is
flagged and listed for a rerun, never dropped. Passing does not mean the answer is correct.

Checks (each is "ok", "fail", "deferred" or "n/a"):
  valid       lawlean's validator (structure, then the Lean emitter) refuses the answer
  slots       norms do not line up one-to-one with the article's norm slots
  formula     a formula that the sym parser rejects
  proviso     exception words ("다만", "제외", "불구하고" ...) without exempt / alt / overrides / negation
  items       a 호 or 목 leaves no trace, or an "어느 하나" list has fewer branches than items
  sanctions   a penalty sentence without a sanctions entry, or a "위반" penalty without @breach / @unlicensed
  mutatis     a 준용 sentence that the answer does not even mark
  deeming     a 본다 / 추정한다 sentence without a deemings entry or a deeming / presumption norm
  delegation  a "...령으로 정한다" sentence without a delegated symbol
  anchors     (new in Q6.1) a cited article (제N조), a quoted law name (「...」) or a quoted term ("...") of the
              source that the answer does not carry as a reference, a symbol or a word of a gloss / note

The first nine are the checks of lawlean-ml's M5.2 gate (commit f704ecb), moved here so that lawlean-ml calls this
module and the two sets of numbers cannot drift apart. `gate` covers all ten checks; `gate_m52` leaves out
`anchors`, which is what M5.2 reported. The gate is "fail" if any check fails, else "deferred" if any is deferred,
else "pass".
"""
from __future__ import annotations

import json
import re
import importlib.util
import copy
from pathlib import Path

from lawlean.corpus.ids import make_uid
from lawlean.corpus.slots import article_slots, split_for
from lawlean.graph import legal
from lawlean.lean.symir import Parser, SymError

VERSION = "coverage/v1"
ROOT = Path(__file__).resolve().parents[2]

_sym_trial = None


def sym_trial():
    """scripts/sym_trial.py: the validator of one answer (structure, then the Lean emitter)."""
    global _sym_trial
    if _sym_trial is None:
        spec = importlib.util.spec_from_file_location("lawlean_sym_trial", ROOT / "scripts" / "sym_trial.py")
        _sym_trial = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_sym_trial)
    return _sym_trial


def validate(answer: dict, uid: str, slots: list[dict], law_id: str) -> tuple[dict, list[str]]:
    """The validator on one answer by itself (no law lexicon: unknown symbols are auto-declared by the emitter).
    tgt / obj axes are not required, as in the recheck of batch_recover. Returns (doc, errors); the answer is
    not modified."""
    empty = {"norms": [], "sanctions": [], "deemings": []}
    try:
        return sym_trial().check(copy.deepcopy(answer), uid, slots, [], uid.split(".")[0], empty, require_axes=False)
    except Exception as e:  # noqa: BLE001 - a malformed answer is a failed answer
        return {}, [f"malformed answer: {type(e).__name__}: {str(e)[:120]}"]


M52_CHECKS = ("valid", "slots", "formula", "proviso", "items", "sanctions", "mutatis", "deeming", "delegation")
CHECKS = M52_CHECKS + ("anchors",)
OMISSION_CHECKS = ("proviso", "items", "sanctions", "mutatis", "deeming", "delegation")
ITEM_OVERLAP = 0.25    # share of an item's character bigrams that must occur in the answer
_EXCEPTION = re.compile(r"(다만[,\s]|그러하지\s*(?:아니|않)|제외(?:하고|한다|하되|하며|한\s|된다)|불구하고)")
_SANCTION = re.compile(r"(처한다|과태료[를을]? ?부과한다|과태료를 부과|과징금을 부과|과료에 처|몰수한다)")
# a penalty named by the unit: the slot hint alone also matches taxes ("…부과한다") and tax recapture ("추징한다")
_PENALTY_WORD = re.compile(r"(과태료|과징금|벌금|징역|금고|과료|몰수|처한다)")
_PENALTY_PROCEDURE = re.compile(r"부과ㆍ징수|부과[·]징수|중\s*가장\s*중한")
# "…에도 불구하고" toward another statute has no override target inside this law
_OTHER_LAW_NOTWITHSTANDING = re.compile(r"(?:「[^」]*」(?:[^.。「]{0,60}?)|다른\s*법(?:률|령)(?:의\s*규정)?)에도\s*불구하고")
# 준용 substitution ("A"는 "B"로 본다): not a legal fiction of its own
_SUBSTITUTION = re.compile(r"[“\"][^”\"]{1,60}[”\"]\s*(?:은|는)\s*[“\"][^”\"]{1,80}[”\"]\s*(?:으로|로)")
_MUTATIS = re.compile(r"준용(한다|하며|하고|된다|되며|하되)")
_DELEGATION = re.compile(r"(대통령령|총리령|부령|[가-힣]+부령|[가-힣]+규칙|조례|고시|훈령)\s*(?:등)?(?:으로|로)\s*정(?:한다|하는|할|해|하여|한 )")
_ONE_OF = re.compile(r"어느\s*하나")
_HANGUL = re.compile(r"[가-힣]+")
_NEG = ("¬", "≠", "⊥")
_FORMULA_FIELDS = ("subject", "cond", "act", "exempt", "alt")


def units(law_id: str, article: dict) -> list[dict]:
    """[{uid, kind, text}] for the article and everything below it."""
    out = []

    def walk(node, parts):
        parts = parts + [(node["kind"], node["num"], node["branch"])]
        uid = make_uid(law_id, parts)
        out.append({"uid": uid, "kind": node["kind"], "text": node.get("text") or "",
                    "parent": make_uid(law_id, parts[:-1]) if len(parts) > 1 else None})
        for child in node.get("children") or []:
            walk(child, parts)

    walk(article, [])
    return out


def _rows(answer: dict, key: str) -> list[dict]:
    v = answer.get(key)
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _bigrams(text: str) -> set[str]:
    return {w[i:i + 2] for w in _HANGUL.findall(text) for i in range(len(w) - 1)}


def _tail(uid: str) -> str:
    """"L000001.A3.P2.I1" → "A3.P2.I1"."""
    return uid.split(".", 1)[-1]


def _mentions(blob: str, uid: str) -> bool:
    return re.search(re.escape(_tail(uid)) + r"(?![0-9_])", blob) is not None


def _live(u: dict) -> bool:
    return not u["text"].strip().startswith("삭제")


def _formulas(answer: dict):
    for n in _rows(answer, "norms"):
        for f in _FORMULA_FIELDS:
            if not n.get("skip") and n.get(f):
                yield f"{n.get('slot')}.{f}", n[f]
    for s in _rows(answer, "sanctions"):
        for f in ("subject", "trigger"):
            if s.get(f):
                yield f"{s.get('id')}.{f}", s[f]
    for d in _rows(answer, "deemings"):
        if d.get("who"):
            yield f"{d.get('id')}.who", d["who"]
    for v in _rows(answer, "vocab"):
        if v.get("def"):
            yield f"{v.get('name')}.def", v["def"]


def _negated(*texts) -> bool:
    return any(c in str(t) for t in texts for c in _NEG)


def _handles_exception(norm: dict) -> bool:
    return bool(norm.get("exempt") or norm.get("alt") or norm.get("overrides")
                or _negated(norm.get("subject", ""), norm.get("cond", ""), norm.get("act", "")))


def _answer_negates(answer: dict) -> bool:
    return any(_negated(f) for _, f in _formulas(answer)) or \
        any(_handles_exception(n) for n in _rows(answer, "norms") if not n.get("skip"))


def _alternatives(answer: dict) -> int:
    """Largest number of disjuncts any formula of the answer has (count of ∨ plus one)."""
    return max((str(f).count("∨") + 1 for _, f in _formulas(answer)), default=0)


def _has_exception(text: str) -> bool:
    return bool(_EXCEPTION.search(_OTHER_LAW_NOTWITHSTANDING.sub(" ", text)))


def _check(status: str, detail=()) -> dict:
    return {"status": status, "detail": list(detail)}


def _proviso(slots, us, norms, answer) -> dict:
    """Units with exception words must be answered by their slot's norm, else somewhere in the answer."""
    flagged = {s["slot"] for s in slots if s.get("proviso")}
    by_unit: dict[str, list[dict]] = {}
    for s in slots:
        by_unit.setdefault(s["unit"], []).append(s)
    for u in us:
        if _live(u) and _has_exception(u["text"]):
            flagged |= {s["slot"] for s in by_unit.get(u["uid"], [])[-1:]}
    loose = [u["uid"] for u in us if _live(u) and u["uid"] not in by_unit and _has_exception(u["text"])]
    if not flagged and not loose:
        return _check("n/a")
    anywhere = _answer_negates(answer)
    bad, later = [], []
    # several slots can share one sentence's exception (coordinated clauses): one handled slot of a unit is enough
    for unit, group in by_unit.items():
        hit = [s for s in group if s["slot"] in flagged]
        if not hit:
            continue
        ns = [norms.get(s["slot"]) for s in group]
        if any(n is not None and not n.get("skip") and _handles_exception(n) for n in ns):
            continue
        if any(norms.get(s["slot"]) is not None and norms[s["slot"]].get("skip") for s in hit):
            (later if not anywhere else []).append(unit)
        else:
            bad.append(unit)
    if loose and not anywhere:
        bad += loose
    return _check("fail", bad) if bad else _check("deferred", later) if later else _check("ok")


def _items(slots, us, answer, blob) -> dict:
    items = [u for u in us if u["kind"] in ("item", "subitem") and _live(u)]
    if not items:
        return _check("n/a")
    wording = _bigrams(blob)
    missing = []
    for u in items:
        own = _bigrams(re.sub(r"<[^>]*>", "", u["text"]))
        if own and not _mentions(blob, u["uid"]) and len(own & wording) / len(own) < ITEM_OVERLAP:
            missing.append(u["uid"])
    slot_units = {s["unit"] for s in slots}
    alternatives = _alternatives(answer)
    for parent in (u for u in us if _ONE_OF.search(u["text"])):
        kids = [u for u in items if u["parent"] == parent["uid"]]
        if len(kids) < 2 or all(k["uid"] in slot_units for k in kids):
            continue    # per-item slots are covered by the slot check
        if sum(_mentions(blob, k["uid"]) for k in kids) >= len(kids):
            continue    # every item is cited
        if alternatives < len(kids):
            missing.append(f"{parent['uid']}: {len(kids)} items, {alternatives} branches")
    return _check("fail", missing) if missing else _check("ok")


def _sanctions(slots, us, answer) -> dict:
    text_of = {u["uid"]: u["text"] for u in us}
    parent_of = {u["uid"]: u["parent"] for u in us}

    def named(uid):    # the unit or the list head above it names a penalty, and is not about procedure
        chain = [text_of.get(uid, ""), text_of.get(parent_of.get(uid), "")]
        return any(_PENALTY_WORD.search(t) for t in chain) and not _PENALTY_PROCEDURE.search(chain[0])

    need = [s["unit"] for s in slots if s["hint"] == "sanction" and named(s["unit"])]
    texts = [u["text"] for u in us
             if _live(u) and _SANCTION.search(u["text"]) and not _PENALTY_PROCEDURE.search(u["text"])]
    if not need and not texts:
        return _check("n/a")
    have = _rows(answer, "sanctions")
    if not have:
        return _check("fail", need or ["no sanctions entry"])
    lost = []
    per_item = [x for x in need if ".I" in x]
    branches = sum(str(h.get("trigger", "")).count("∨") + 1 for h in have)
    if len(need) > 1 and len(have) < len(need) and branches < len(per_item):
        names = " ".join(f"{h.get('id')} {h.get('src')}" for h in have)
        lost = [x for x in per_item if not _mentions(names, x)]
    triggers = " ".join(str(h.get("trigger", "")) for h in have)
    if any("위반" in u["text"] for u in us if _live(u)) and not re.search(r"@(breach|unlicensed|trigger)\[", triggers):
        lost.append("위반 penalty without @breach/@unlicensed")
    return _check("fail", lost) if lost else _check("ok")


def _mutatis(slots, us, norms, blob) -> dict:
    if not (any(s["hint"] == "mutatis" for s in slots) or any(_MUTATIS.search(u["text"]) for u in us)):
        return _check("n/a")
    if any(n.get("skip") == "mutatis" for n in norms.values()) or "준용" in blob:
        return _check("deferred", ["IR has no representation of the applied provisions"])
    return _check("fail", ["준용 not marked"])


def _deeming(us, norms, answer) -> dict:
    found = [(u["uid"], d["kind"]) for u in us if _live(u) for d in legal.deeming(u["text"])
             if not _SUBSTITUTION.search(d["sentence"])]
    if not found:
        return _check("n/a")
    has_entry = bool(_rows(answer, "deemings"))
    kinds = {n.get("kind") for n in norms.values() if not n.get("skip")}
    lost = sorted({f"{uid}: {kind}" for uid, kind in found if not (has_entry or kind in kinds)})
    return _check("fail", lost) if lost else _check("ok")


def _delegation(us, norms, answer, lexicon) -> dict:
    found = [u["uid"] for u in us if _live(u) and _DELEGATION.search(u["text"])]
    if not found:
        return _check("n/a")
    declared = any(v.get("kind") == "delegated" for v in _rows(answer, "vocab"))
    names = lexicon.get("delegated") or set()
    used = any(name + "(" in str(f) for _, f in _formulas(answer) for name in names)
    if declared or used:
        return _check("ok")
    here = _tail(found[0]).split(".")[0]
    if any(a.endswith("." + here) for a in lexicon.get("delegated_src") or ()):
        return _check("deferred", ["delegated symbol declared by another answer for this article"])
    return _check("fail", found[:5])


# ---- anchors (Q6.1) ----------------------------------------------------------------------------------------
_CITE_RUN = re.compile(r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?")
# a 「law」 and the article / paragraph / item numbers that follow it belong to that other law
_OTHER_LAW_RUN = re.compile(r"「[^」]*」(?:\s*(?:제\s*\d+\s*(?:조(?:\s*의\s*\d+)?|항|호|목)|[,ㆍ·]|및|또는|부터|까지))*")
_LAW_QUOTE = re.compile(r"「([^」]{2,60})」")
_TERM_QUOTE = re.compile(r"[“\"]([^”\"]{2,40})[”\"]")
_THIS_LAW = re.compile(r"이\s*(?:법|영|령|규칙|조례)\s*$")
_NAMED_OTHER = re.compile(r"[가-힣]*(?:법|령|규칙|조례)\s*$")
_LAW_UID = re.compile(r"\b([LROJ]\d{5,})\b")
TERM_OVERLAP = 0.5     # share of a quoted term's character bigrams that must occur in the answer's words
_SKIPS = re.compile(r"[\s·ㆍ,.()「」“”\"'‘’]+")


def _squash(text: str) -> str:
    return _SKIPS.sub("", text)


def _own_number(uid: str) -> tuple[str, str]:
    m = re.search(r"\.A(\d+)(?:_(\d+))?(?![0-9])", uid)
    return (m.group(1), m.group(2) or "") if m else ("", "")


def cited_articles(text: str, own: tuple[str, str]) -> list[tuple[str, str]]:
    """제N조(의M) cited in a unit text as an article of the same law: not after 「law」, 같은 법, a named other law."""
    text = _OTHER_LAW_RUN.sub(" ", text)
    out = []
    for m in _CITE_RUN.finditer(text):
        before = text[max(0, m.start() - 20):m.start()].rstrip()
        if before and not _THIS_LAW.search(before) and _NAMED_OTHER.search(before):
            continue        # 같은 법 제5조, 동법 제5조, 시행령 제5조
        if before.endswith("같은 법") or before.endswith("동법"):
            continue
        key = (m.group(1), m.group(2) or "")
        if key != own and key not in out:
            out.append(key)
    return out


def _cite_in(blob: str, n: str, m: str) -> bool:
    if m:
        return bool(re.search(rf"제\s*{n}\s*조\s*의\s*{m}(?!\d)", blob) or re.search(rf"(?<![0-9A-Za-z_])A{n}_{m}(?![0-9_])", blob))
    return bool(re.search(rf"제\s*{n}\s*조(?!\s*의\s*\d)", blob) or re.search(rf"(?<![0-9A-Za-z_])A{n}(?![0-9_])", blob))


def _answer_words(answer: dict) -> tuple[str, set[str]]:
    """The whole answer as text, and the character bigrams of its names, phrases, glosses, notes and formulas."""
    blob = json.dumps(answer, ensure_ascii=False)
    return blob, _bigrams(blob)


def _anchors(law_id: str, us: list[dict], answer: dict) -> dict:
    blob, wording = _answer_words(answer)
    flat = _squash(blob)
    own = _own_number(us[0]["uid"])
    own_law = us[0]["uid"].split(".")[0]
    # a law the answer names by another uid (a symbol's src, a delegation) counts for one missing name each
    spare = len({u for u in _LAW_UID.findall(blob) if u != own_law})
    miss, total = [], 0
    for u in us:
        if not _live(u):
            continue
        text = re.sub(r"<[^>]*>", "", u["text"])
        for n, m in cited_articles(text, own):
            total += 1
            if not _cite_in(blob, n, m):
                miss.append(f"{_tail(u['uid'])}: 제{n}조" + (f"의{m}" if m else ""))
        for name in _LAW_QUOTE.findall(text):
            total += 1
            if _squash(name) not in flat:
                if spare > 0:
                    spare -= 1
                else:
                    miss.append(f"{_tail(u['uid'])}: 「{name}」")
        for term in _TERM_QUOTE.findall(_SUBSTITUTION.sub(" ", text)):
            total += 1
            own_bi = _bigrams(term)
            if _squash(term) in flat or (own_bi and len(own_bi & wording) / len(own_bi) >= TERM_OVERLAP):
                continue
            miss.append(f"{_tail(u['uid'])}: \"{term}\"")
    if not total:
        return _check("n/a")
    return _check("fail", miss) if miss else _check("ok")


def triage(law_id: str, article: dict, answer: dict, lexicon: dict | None = None) -> dict:
    """→ {"gate": pass|deferred|fail, "gate_m52": the same without `anchors`, "checks": {name: {status, detail}}}.

    lexicon: what the law group already declares: {"delegated": {names}, "delegated_src": {article uids}}."""
    slots = article_slots(law_id, article, split_for(n.get("slot") for n in _rows(answer, "norms")))
    norms = {n.get("slot"): n for n in _rows(answer, "norms")}
    us = units(law_id, article)
    blob = json.dumps(answer, ensure_ascii=False)
    checks = {}

    _, errors = validate(answer, us[0]["uid"], slots, law_id)
    checks["valid"] = _check("fail", [e[:160] for e in errors[:3]]) if errors else _check("ok")

    want = [s["slot"] for s in slots]
    got = [n.get("slot") for n in _rows(answer, "norms")]
    checks["slots"] = _check("ok") if got == want else _check("fail", [f"want {len(want)} slots, got {len(got)}"])

    bad = []
    for where, f in _formulas(answer):
        try:
            Parser(f).parse()
        except (SymError, TypeError, AttributeError) as e:
            bad.append(f"{where}: {str(e)[:80]}")
    checks["formula"] = _check("fail", bad[:5]) if bad else _check("ok")

    checks["proviso"] = _proviso(slots, us, norms, answer)
    checks["items"] = _items(slots, us, answer, blob)
    checks["sanctions"] = _sanctions(slots, us, answer)
    checks["mutatis"] = _mutatis(slots, us, norms, blob)
    checks["deeming"] = _deeming(us, norms, answer)
    checks["delegation"] = _delegation(us, norms, answer, lexicon or {})
    checks["anchors"] = _anchors(law_id, us, answer)

    def gate_of(names):
        states = {checks[n]["status"] for n in names}
        return "fail" if "fail" in states else "deferred" if "deferred" in states else "pass"

    gate, gate_m52 = gate_of(CHECKS), gate_of(M52_CHECKS)
    missing_axes = sum(not all(n.get(f) for f in ("tgt", "tgt_class", "obj", "obj_class"))
                       for n in norms.values() if not n.get("skip"))
    return {"gate": gate, "gate_m52": gate_m52, "checks": checks, "axes_missing": missing_axes}


def features(law_id: str, article: dict) -> dict:
    """Size and hard features of an article (independent of any answer)."""
    slots = article_slots(law_id, article)
    us = [u for u in units(law_id, article) if _live(u)]
    text = " ".join(u["text"] for u in us)
    return {"slots": len(slots), "chars": len(text),
            "provisos": sum(_has_exception(u["text"]) for u in us),
            "items": sum(u["kind"] in ("item", "subitem") for u in us),
            "sanction_sentences": sum(bool(_SANCTION.search(u["text"])) for u in us),
            "mutatis": sum(bool(_MUTATIS.search(u["text"])) for u in us),
            "deeming": sum(len(legal.deeming(u["text"])) for u in us),
            "delegation": sum(bool(_DELEGATION.search(u["text"])) for u in us),
            "definition": int(any(s["hint"] == "definition" for s in slots))}


def rule_category(f: dict, article: dict) -> str:
    """Coarse category from rules alone (no classify labels exist for the corpus)."""
    title = article.get("title") or ""
    if article.get("deleted"):
        return "deleted"
    if f["sanction_sentences"] or "벌칙" in title or "과태료" in title or "과징금" in title:
        return "sanction"
    if f["definition"] or "정의" in title:
        return "definition"
    if f["mutatis"]:
        return "mutatis"
    if "목적" == title:
        return "purpose"
    if f["delegation"] and f["slots"] <= 1:
        return "delegation"
    return "general"
