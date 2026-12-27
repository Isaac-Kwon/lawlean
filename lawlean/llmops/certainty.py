# SPDX-License-Identifier: Apache-2.0
"""How certain one converted norm is: the model's own figures checked for form, signals computed without a model,
agreement of two runs, and how well each of these separates right from wrong on hand-read slots.

The figures a model gives (`p`, `fit`) order its own answers; they are not calibrated probabilities until measured.
Signals are stored raw: there is no combined score.
"""
from __future__ import annotations

import math
import re

from lawlean.annot import irscore
from lawlean.quality import grounding

CHOICE_KEYS = ("scope", "items", "holder", "term")
ITEMS = ("all", "any", "other")
TERM = ("same_law", "other_law", "ordinary")
WEAK = ("subject", "cond", "act", "exempt", "tgt", "obj", "kind")
FORMULAS = ("subject", "cond", "act", "exempt")
# the kinds the ending rules of corpus.slots expect; "declaration" is the rules' remainder and says nothing
ENDING = {"prohibition": {"prohibition"}, "cannot": {"prohibition", "constitutive"}, "obligation": {"obligation"},
          "permission|power": {"permission", "power"}, "constitutive": {"constitutive"}, "power": {"power"},
          "right": {"right"}, "presumption": {"presumption"}, "definition": {"skip:definition"},
          "delegation": {"skip:delegation"}, "sanction": {"skip:sanction"}, "deeming": {"skip:deeming"},
          "mutatis": {"skip:mutatis"}}
_ID = re.compile(r"[LROJ]\d+(?:\.[A-Z]\d+(?:_\d+)?)+")
_NAME = re.compile(r"([^\s()∀∃¬∧∨→↔.,=≠{}\[\]@⊤⊥]+)\(")
_REF_LINE = re.compile(r'^  - (\S+) "([^"]*)" → (.*)$')


def _p(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1


def packet_ids(packet: str) -> set[str]:
    return set(_ID.findall(packet))


def open_refs(edges: list[dict]) -> list[dict]:
    """The references of one article the rules did not settle (ambiguous, or the named unit does not exist), numbered."""
    out, seen = [], set()
    for e in edges:
        if e.get("kind") != "ref" or not (e.get("ambiguous") or e.get("dst_missing")):
            continue
        key = (e["src"], e.get("surface"))
        if key in seen:
            continue
        seen.add(key)
        out.append({"r": f"R{len(out) + 1}", "from": e["src"], "surface": e.get("surface", ""),
                    "listed": e.get("dst"), "missing": e.get("dst_missing")})
    return out


def open_refs_block(refs: list[dict]) -> str:
    if not refs:
        return ""
    lines = ["[확인할 참조] 규칙이 정하지 못한 참조. 답의 refs 에 r 번호로 고른다."]
    for x in refs:
        why = f"없는 단위 {x['missing']}" if x.get("missing") else "애매"
        lines.append(f"  {x['r']} {x['from']} \"{x['surface']}\" → {x.get('listed') or '미해소'} ({why})")
    return "\n".join(lines)


def _options(where: str, rows, ok) -> tuple[list, list[str]]:
    kept, errs, total = [], [], 0.0
    if not isinstance(rows, list):
        return [], [f"{where}: not a list"]
    for row in rows:
        if not isinstance(row, dict) or not _p(row.get("p")) or not ok(row):
            errs.append(f"{where}: bad option")
        elif len(kept) == 3 or total + row["p"] > 1 + 1e-6:
            errs.append(f"{where}: more than three or p above 1")
        else:
            total += row["p"]
            kept.append(row)
    return kept, errs


def check_choices(norm: dict, ids: set[str], slots: set[str], names: set[str]) -> tuple[dict, list[str]]:
    """(the open points of one norm that hold, problems). ids: unit ids of the packet; names: declared predicates."""
    got, out, errs = norm.get("choices"), {}, []
    if got is None:
        return out, errs
    where = str(norm.get("slot"))
    if not isinstance(got, dict):
        return out, [f"{where}: choices is not an object"]
    for key, rows in got.items():
        if key not in CHOICE_KEYS:
            errs.append(f"{where}: choices has the unknown key {key}")
            continue
        ok = {"scope": lambda r: isinstance(r.get("v"), list) and all(x in slots or x in ids for x in r["v"]),
              "items": lambda r: r.get("v") in ITEMS,
              "holder": lambda r: r.get("v") is None or r.get("v") in names,
              "term": lambda r: r.get("v") in TERM and isinstance(r.get("word"), str)
              and (r.get("src") is None or r.get("src") in ids)}[key]
        kept, more = _options(f"{where} {key}", rows, ok)
        errs += more
        if kept:
            out[key] = kept
    return out, errs


def check_fit(norm: dict) -> tuple[float | None, list[str], list[str]]:
    """(fit, weak, problems) of one norm."""
    errs = []
    fit = norm.get("fit")
    if not _p(fit):
        fit = None
        errs.append(f"{norm.get('slot')}: fit is missing or not a number from 0 to 1")
    weak = norm.get("weak", [])
    if not isinstance(weak, list) or any(w not in WEAK for w in weak):
        errs.append(f"{norm.get('slot')}: weak has a value outside the list")
        weak = [w for w in weak if w in WEAK] if isinstance(weak, list) else []
    return fit, weak, errs


def check_refs(answer: dict, refs: list[dict], ids: set[str]) -> tuple[list[dict], list[str]]:
    """The reference choices of one answer, in the form the graph stage can read; the graph itself is not changed."""
    by = {x["r"]: x for x in refs}
    out, errs = [], []
    for row in answer.get("refs") or []:
        if not isinstance(row, dict) or row.get("r") not in by:
            errs.append("refs: unknown reference")
            continue
        kept, more = _options(f"refs {row['r']}", row.get("choices"), lambda r: r.get("v") is None or r.get("v") in ids)
        errs += more
        x = by.pop(row["r"])
        if kept:
            out.append({"src": x["from"], "surface": x["surface"], "listed": x["listed"], "dst_missing": x.get("missing"),
                        "choices": [{"dst": c["v"], "p": c["p"]} for c in kept]})
    return out, errs


def _depth(formula: str) -> int:
    d = top = 0
    for ch in formula:
        d += (ch == "(") - (ch == ")")
        top = max(top, d)
    return top


def signals(norm: dict, clause: str, article_text: str, hint: str) -> dict:
    """Raw signals of one slot's answer, from the answer and the statute text alone."""
    kind = f"skip:{norm['skip']}" if norm.get("skip") else str(norm.get("kind"))
    want = ENDING.get(hint)
    out = {"kind_against_ending": None if want is None else kind not in want, "clause_chars": len(clause)}
    if norm.get("skip"):
        return out
    formulas = [str(norm.get(f) or "") for f in FORMULAS]
    used = [n for f in formulas for n in _NAME.findall(f) if n not in grounding.CORE_ROLES]
    covered = grounding.Sources(used + [str(norm.get("tgt") or ""), str(norm.get("obj") or "")])
    words = grounding.morphemes(clause)
    out["uncovered_words"] = round(sum(not covered.has(w) for w in words) / len(words), 4) if words else 0.0
    source = grounding.Sources([article_text])
    out["ungrounded_terms"] = sum(not source.has(t) for _, t in grounding.terms_of(norm))
    out["numbers_missing"] = len(irscore._values(clause) - irscore.ir_values(norm))
    out["formula_chars"] = sum(map(len, formulas))
    out["nesting"] = max(map(_depth, formulas))
    out["quantifiers"] = sum(f.count("∀") + f.count("∃") for f in formulas)
    return out


def _shape(norm: dict, field: str) -> tuple:
    """What a formula says, apart from variable names: its predicates and the number of negations."""
    f = str(norm.get(field) or "")
    return tuple(sorted(_NAME.findall(f))), f.count("¬")


def agreement(first: dict, second: dict) -> dict:
    """Two answers to one slot: the same kind (or skip), conditions, exceptions."""
    kind = lambda n: f"skip:{n['skip']}" if n.get("skip") else n.get("kind")
    out = {"kind": kind(first) == kind(second)}
    if not first.get("skip") and not second.get("skip"):
        out["cond"] = _shape(first, "cond") == _shape(second, "cond")
        out["exempt"] = _shape(first, "exempt") == _shape(second, "exempt")
    return out


def auc(right: list[float], wrong: list[float]) -> dict:
    """How often a right slot has a higher figure than a wrong one (ties count half), with a 95% interval
    (Hanley and McNeil). 0.5 = the figure does not separate; below 0.5 = higher means more often wrong."""
    m, n = len(right), len(wrong)
    if not m or not n:
        return {"auc": None, "right": m, "wrong": n}
    a = sum((x > y) + 0.5 * (x == y) for x in right for y in wrong) / (m * n)
    q1, q2 = a / (2 - a), 2 * a * a / (1 + a)
    se = math.sqrt(max(0.0, (a * (1 - a) + (m - 1) * (q1 - a * a) + (n - 1) * (q2 - a * a)) / (m * n)))
    return {"auc": round(a, 3), "ci95": [round(max(0.0, a - 1.96 * se), 3), round(min(1.0, a + 1.96 * se), 3)],
            "right": m, "wrong": n}
