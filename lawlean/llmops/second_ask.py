# SPDX-License-Identifier: Apache-2.0
"""The second request of a sym/p9 or p10 answer: the article as first sent plus the accepted answer, asking what it lacks.

Only the slots with a finding whose quote is in the text are taken over; the merged answer has to pass the validator of
the first one. When it does not after the repair, the first answer stands. Both answers and the findings are kept. A
changed norm that turns a duty into a condition or drops an alternative is taken only with a finding of that type."""
from __future__ import annotations

import copy
import json
import re

from lawlean.lean.symir import Parser, SymError
from lawlean.llmops import prompt_trial as PT

TYPES = ("condition", "proviso", "limit", "exception", "time_order", "count", "verb", "holder", "to_condition",
         "alternative")
NOT_SHOWN = ("review", "review_candidate", "prompt_version", "replay", "p", "_autoskip", "qualifiers", "phrase_map", "phrase_check")
COLLECTIONS = ("sanctions", "deemings")


def _shown(x):
    if isinstance(x, dict):
        return {k: _shown(v) for k, v in x.items() if k not in NOT_SHOWN}
    return [_shown(v) for v in x] if isinstance(x, list) else x


PLACES = ("[코드가 고른 볼 곳]\n아래는 코드가 글자만 견주어 고른 것이다. 틀린 표시일 수 있다. 원문과 첫 답을 직접 견주어 정하고, "
          "빠진 것이 아니면 findings 에 적지 않는다. 여기에 없는 곳도 똑같이 본다.")
DUTIES = ("obligation", "prohibition")
_NAME = re.compile(r"([^\s()∀∃¬∧∨→↔.,=≠{}\[\]@⊤⊥]+)\(")
_LEFT = r"(?<![0-9A-Za-z가-힣_ㆍ·])"


def user_message(first_user: str, instructions: str, first: dict, places: list[str] | None = None) -> str:
    look = f"\n\n{PLACES}\n" + "\n".join(f"- {x}" for x in places) if places else ""
    return f"{first_user}\n\n{instructions.rstrip()}{look}\n\n[첫 답]\n{json.dumps(_shown(first), ensure_ascii=False)}"


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def read_findings(raw: dict, req: dict) -> tuple[list[dict], list[str]]:
    """(findings that stand, what is wrong with the others)."""
    slots, text = {s["slot"] for s in req["slots"]}, _squash(req["text"])
    good, bad = [], []
    found = raw.get("findings")
    if not isinstance(found, list):
        return [], ["findings 배열이 없다"]
    for i, f in enumerate(found):
        if not isinstance(f, dict) or not all(isinstance(f.get(k), str) for k in ("slot", "type", "quote")):
            bad.append(f"findings[{i}]: slot, type, quote 가 문자열이어야 한다")
        elif f["slot"] not in slots:
            bad.append(f"findings[{i}]: slot '{f['slot']}' 은 이 조문의 슬롯이 아니다")
        elif f["type"] not in TYPES:
            bad.append(f"findings[{i}]: type '{f['type']}' 은 허용되지 않는다")
        elif len(_squash(f["quote"])) < 2 or _squash(f["quote"]) not in text:
            bad.append(f"findings[{i}]: quote 가 원문에 없다: {f['quote'][:60]}")
        else:
            good.append(f)
    return good, bad


def _strings(x) -> list[str]:
    if isinstance(x, dict):
        return [s for k, v in x.items() if k not in ("note", "gloss") for s in _strings(v)]
    if isinstance(x, list):
        return [s for v in x for s in _strings(v)]
    return [x] if isinstance(x, str) else []


def new_vocab(raw: list, taken: list, known: set[str]) -> list[dict]:
    """The new declarations the taken entries need: named by a formula or a field (a deeming's `as`, a cap's `of`, an
    effect's `unless`), or by the definition of another one that is taken. A stored name is not redefined."""
    offered = {}
    for v in raw:
        if isinstance(v, dict) and v.get("name") and v["name"] not in known:
            offered.setdefault(v["name"], v)
    need, todo = [], _strings(taken)
    while todo:
        said = todo.pop()
        for name in [n for n in offered if n not in need and (said == n or re.search(_LEFT + re.escape(n) + r"\(", said))]:
            need.append(name)
            todo += _strings({k: x for k, x in offered[name].items() if k != "name"})
    return [v for n, v in offered.items() if n in need]


def _tree(text):
    try:
        return Parser(text).parse() if isinstance(text, str) and text.strip() else None
    except (SymError, ValueError, KeyError, IndexError, TypeError):
        return False                                     # not readable: nothing is certain about it


def _alternatives(norm: dict, vocab: dict) -> tuple[int, set[str]] | None:
    """(number of further branches of every ∨ and `alt`, the predicates that stand in one), definitions followed; None
    when a formula cannot be read."""
    count, inside, seen = 0, set(), set()

    def walk(node, branch: bool) -> bool:
        nonlocal count
        k = node[0]
        if k == "atom":
            name = node[1]
            if branch:
                inside.add(name)
            v = vocab.get(name) or {}
            if v.get("kind") == "def" and (name, branch) not in seen:
                seen.add((name, branch))
                t = _tree(v.get("def"))
                return t is not False and (t is None or walk(t, branch))
            return True
        if k in ("∧", "∨"):
            if k == "∨":
                count += len(node[1]) - 1
            return all(walk(x, branch or k == "∨") for x in node[1])
        if k == "¬":
            return walk(node[1], branch)
        if k in ("→", "↔"):
            return walk(node[1], branch) and walk(node[2], branch)
        if k in ("∀", "∃"):
            return walk(node[2], branch)
        return True

    for field in ("subject", "cond", "act", "exempt", "alt"):
        t = _tree(norm.get(field))
        if t is False or (t is not None and not walk(t, field == "alt")):
            return None
    return count + bool(norm.get("alt")), inside


def guard(old: dict, new: dict, types: set[str], vocab: dict) -> list[str]:
    """Why a changed norm may not replace the first one: what a finding of its own has to say first. Only what the
    formulas show for certain; a meaning that moves into a predicate's name or gloss is not seen here."""
    out = []
    if not old or old.get("skip"):
        return out
    names = lambda n, f: set(_NAME.findall(str(n.get(f) or "")))
    if old.get("kind") in DUTIES and "to_condition" not in types:
        moved = (names(old, "act") - names(new, "act")) & (names(new, "cond") - names(old, "cond"))
        if new.get("skip") or new.get("kind") not in DUTIES or moved:
            out.append("to_condition")
    if "alternative" not in types:
        a, b = _alternatives(old, vocab), _alternatives(new, vocab)
        if a and b and b[0] < a[0]:
            everywhere = " ".join(_strings(new))
            todo, seen = set(_NAME.findall(everywhere)), set()
            while todo:
                n = todo.pop()
                if n not in seen:
                    seen.add(n)
                    todo |= set(_NAME.findall(str((vocab.get(n) or {}).get("def") or "")))
            if a[1] - seen:
                out.append("alternative")
    return out


def merge(first: dict, raw: dict, req: dict, flagged: set[str], types: dict[str, set[str]] | None = None,
          guarded: list | None = None) -> tuple[dict, list[str], list[str]]:
    """(first answer with the flagged slots taken over, slots that changed, changes given without a finding). With
    `types` (slot -> its finding types) a norm that `guard` objects to is not taken, and is noted in `guarded`."""
    merged, changed, ignored = copy.deepcopy(first), set(), []
    vocab = {v.get("name"): v for v in [*(raw.get("vocab") or []), *(first.get("vocab") or [])] if isinstance(v, dict)}
    norms = {n.get("slot"): n for n in merged.get("norms") or [] if isinstance(n, dict)}
    for n in raw.get("norms") or []:
        slot = n.get("slot")
        if _shown(n) == _shown(norms.get(slot)):
            continue
        if slot in flagged:
            why = guard(norms.get(slot), n, types.get(slot, set()), vocab) if types is not None else []
            if why:
                guarded.append({"slot": slot, "needs": why})
                continue
            norms[slot] = copy.deepcopy(n)
            changed.add(slot)
        else:
            ignored.append(f"norm {slot}")
    merged["norms"] = [norms[s["slot"]] for s in req["slots"] if s["slot"] in norms]
    taken = [norms[s] for s in changed]
    for name in COLLECTIONS:
        have = list(merged.get(name) or [])
        for e in raw.get(name) or []:
            slot, entry = e.get("slot"), {k: v for k, v in e.items() if k != "slot"}
            at = next((i for i, x in enumerate(have) if isinstance(x, dict) and x.get("id") == entry.get("id")), None)
            if at is not None and _shown(have[at]) == _shown(entry):
                continue
            if slot not in flagged:
                ignored.append(f"{name[:-1]} {entry.get('id')}")
                continue
            if at is None:
                have.append(entry)
            else:
                have[at] = entry
            changed.add(slot)
            taken.append(entry)
        if have or name in merged:
            merged[name] = have
    known = {v.get("name") for v in merged.get("vocab") or [] if isinstance(v, dict)}
    more = new_vocab(raw.get("vocab") or [], taken, known)
    if more:
        merged["vocab"] = [*(merged.get("vocab") or []), *more]
    return merged, [s["slot"] for s in req["slots"] if s["slot"] in changed], ignored


def judge(validate, raw: dict, req: dict, repeat: bool) -> tuple[list[str], dict]:
    """(errors to ask about once, what the row keeps). `validate(ans)` is the validator of the first answer and returns
    its errors. The row has an `answer` only when there is no error."""
    shape = PT.shape_problems({k: v for k, v in raw.items() if k != "findings"})
    if shape:
        return ["wrong type: " + e for e in shape[:12]], {"raw": raw}
    findings, bad = read_findings(raw, req)
    if bad and not repeat:
        return bad, {"raw": raw}
    types: dict[str, set[str]] = {}
    for f in findings:
        types.setdefault(f["slot"], set()).add(f["type"])
    guarded: list[dict] = []
    merged, changed, ignored = merge(req["first"], raw, req, set(types), types, guarded)
    errors = validate(merged) if changed else []
    out = {"raw": raw, "findings": findings, "dropped": bad, "ignored_changes": ignored}
    if guarded:
        out["guarded"] = guarded
    if not errors:
        out.update(answer=merged, changed=changed)
    return errors, out
