# SPDX-License-Identifier: Apache-2.0
"""The second request of a sym/p9 answer: the article as first sent plus the accepted answer, asking what it lacks.

Only the slots with a finding whose quote is in the text are taken over; the merged answer has to pass the validator of
the first one. When it does not after the repair, the first answer stands. Both answers and the findings are kept."""
from __future__ import annotations

import copy
import json
import re

from lawlean.llmops import prompt_trial as PT

TYPES = ("condition", "proviso", "limit", "exception", "time_order", "count", "verb", "holder")
NOT_SHOWN = ("review", "review_candidate", "prompt_version", "replay", "p", "_autoskip")
COLLECTIONS = ("sanctions", "deemings")


def _shown(x):
    if isinstance(x, dict):
        return {k: _shown(v) for k, v in x.items() if k not in NOT_SHOWN}
    return [_shown(v) for v in x] if isinstance(x, list) else x


def user_message(first_user: str, instructions: str, first: dict) -> str:
    return f"{first_user}\n\n{instructions.rstrip()}\n\n[첫 답]\n{json.dumps(_shown(first), ensure_ascii=False)}"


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


def merge(first: dict, raw: dict, req: dict, flagged: set[str]) -> tuple[dict, list[str], list[str]]:
    """(first answer with the flagged slots taken over, slots that changed, changes given without a finding)."""
    merged, changed, ignored = copy.deepcopy(first), set(), []
    norms = {n.get("slot"): n for n in merged.get("norms") or [] if isinstance(n, dict)}
    for n in raw.get("norms") or []:
        slot = n.get("slot")
        if _shown(n) == _shown(norms.get(slot)):
            continue
        if slot in flagged:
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
    used = json.dumps(taken, ensure_ascii=False)
    known = {v.get("name") for v in merged.get("vocab") or [] if isinstance(v, dict)}
    for v in raw.get("vocab") or []:
        name = v.get("name")
        if name and name not in known and f"{name}(" in used:           # new names only; a stored one is not redefined
            merged["vocab"] = [*(merged.get("vocab") or []), v]
            known.add(name)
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
    merged, changed, ignored = merge(req["first"], raw, req, {f["slot"] for f in findings})
    errors = validate(merged) if changed else []
    out = {"raw": raw, "findings": findings, "dropped": bad, "ignored_changes": ignored}
    if not errors:
        out.update(answer=merged, changed=changed)
    return errors, out
