# SPDX-License-Identifier: Apache-2.0
"""Two forms of a general rule whose content stands in a list under its sentence.

`by_ground`: the lead sentence says that an amount is reduced or raised "as distinguished below" and each case of the
list states its own share or amount. `application_order`: the list gives the order in which the items are applied.

No calculator reads these kinds yet. The lead sentence therefore keeps its status (`partial` or `none`), the record says
so in `unparsed`, and the segment names the kind in `missing`, so an answer that needs the sentence is still refused.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from fractions import Fraction

from . import rules

KINDS = ("by_ground", "application_order")

_LEAD = re.compile(r"다음(?: 각 (?:호|목))?의 구분에 따[른라]")
_CHANGES = {"raise": re.compile(r"가중|늘[리려릴]"), "lower": re.compile(r"감경|경감|줄[이여일]")}
_ORDER = re.compile(r"다음의 순서에 따라 (?P<of>[^.]*?)(?:을|를) 가중하거나 감경한다")
_STEP = re.compile(r"(?P<item>[가-하])목의 (?P<by>.+?)에 의한 (?P<direction>가중|감경)\.?")
_FIGURE = (r"(?:(?P<share>100분의 ?\d+|\d+분의 ?\d+)|(?P<amount>\d[\d,]*(?:억|천|백)?만? ?원))")
# "…인 경우: 100분의 20의 범위", "…: 직전에 부과된 과태료 금액의 2분의 1", "…: 제2호의 개별기준에 따른 과태료 금액"
_CASE = re.compile(r"(?P<ground>.+?) ?: ?(?:(?P<base>[^:]*?(?:금액|과태료))(?:의 )?)??(?:" + _FIGURE + r"(?:의 범위)?)?\.?")
_PREVIOUS = re.compile(r"직전에 부과")
# the sentence itself gives the power ("감경할 수 있다"); a ceiling "as distinguished below" or a factor to multiply by does not
_PERMITS = re.compile(r"(?:감경|경감|줄[이여일]|가중|늘[리려릴])[^.]{0,12}?수 있")
_TABLE_ITSELF = re.compile(r"개별 ?기준에 따른 (?:과태료|과징금)(?: 금액)?")
_NO_ADJUSTMENT = re.compile(r"^다만[^.]*(?:그렇지 ?아?니?|그러하지)")
_GROUP = re.compile(r"(?P<mark>\d+\)) ?(?P<word>가중|감경) ?사유")
_EXCEPTS = re.compile(r"\((?P<words>[^()]*?(?P<marks>\d+\))에 해당하는 경우는 제외한다)\)")


def _share(text: str) -> str:
    m = re.fullmatch(r"(\d+)분의 ?(\d+)", text)
    return f"{m[2]}/{m[1]}" if m else ""


def _below(segments: list[dict], at: int) -> list[dict]:
    """The segments of the list under the sentence at `at` (a proviso beside it is passed over)."""
    path, out = segments[at]["path"], []
    for s in segments[at + 1:]:
        if s["path"][:len(path)] != path:
            break
        if len(s["path"]) > len(path):
            out.append(s)
    return out


def _combining(segments: list[dict], at: int) -> dict:
    """How several cases of one list come together, where a sentence of the same item says it."""
    path = segments[at]["path"]
    for s in segments:
        t = s["text"]
        if s["path"][:len(path) - 1] != path[:-1] or not re.search(r"사유", t):
            continue
        if m := re.search(r"(?:2개|둘|2) ?이상.{0,60}?합(?:하여|산하여).{0,80}?(100분의 ?\d+|\d+분의 ?\d+)", t):
            return {"how": "summed", "at_most": _share(m[1]), "source": t}
    return {"how": "not_stated", "at_most": "", "source": ""}


def _case(mark: str, text: str, direction: str, of: str) -> dict | None:
    excluded = [m["marks"] for m in _EXCEPTS.finditer(text)]
    m = _CASE.fullmatch(_EXCEPTS.sub("", text).strip())
    if not m or not (m["share"] or m["amount"] or m["base"]):
        return None
    base = (m["base"] or "").strip()
    share, amount = _share(m["share"] or ""), (m["amount"] or "").replace(" ", "")
    if not share and not amount:
        if not _TABLE_ITSELF.search(base):
            return None
        share = "1/1"                                   # "…: 제2호의 개별기준에 따른 과태료 금액": that amount itself
    if amount:
        kind, base = "none", ""
    elif _PREVIOUS.search(base):
        kind = "previous_imposed"
    else:
        kind, base = "table_amount", base.removeprefix("해당 ") or of
    return {"mark": mark, "direction": direction, "ground": [m["ground"].strip()], "share": share, "amount": amount,
            "base": kind, "base_words": base, "mode": "up_to", "excluded_marks": excluded}


def _cases_of_the_list(below: list[dict], direction: str, of: str) -> tuple[list[dict], list[str]]:
    """The cases written as list items; an item under a case is one of its grounds."""
    cases: list[dict] = []
    why: list[str] = []
    depth = len(below[0]["path"]) if below else 0
    for s in below:
        mark = s["path"][-1]
        if len(s["path"]) == depth:
            case = _case(mark, s["text"], direction, of)
            if case:
                if re.fullmatch(r"다음의 어느 하나에 해당하는 경우", case["ground"][0]):
                    case["ground"] = []
                cases.append(case)
            elif not s["text"].startswith("삭제"):
                why.append(f"{mark} states no share or amount")
        elif cases and len(s["path"]) == depth + 1 and s["path"][depth - 1] == cases[-1]["mark"]:
            cases[-1]["ground"].append(s["text"])
    return cases, why


def _cases_of_a_table(blocks: list[dict] | None, lead: str, of: str, direction: str) -> list[dict]:
    """The cases written as rows of a table drawn under the sentence: "1) …" beside "100분의 20"."""
    flat = re.sub(r"\s", "", lead)
    for block in blocks or []:
        rows = block.get("rows") or []
        for i, row in enumerate(rows):
            if not any(flat in re.sub(r"\s", "", c) for c in row if isinstance(c, str)):
                continue
            cases = []
            for below in rows[i + 1:]:
                cells = [c for j, c in enumerate(below) if isinstance(c, str) and c.strip() and c not in below[:j]]
                m = len(cells) == 2 and re.fullmatch(r"(\d+\)|[가-하]\)) ?(.+)", cells[0].strip())
                share = m and _share(cells[1].strip())
                if share:
                    cases.append({"mark": m[1], "direction": direction, "ground": [m[2]], "share": share, "amount": "",
                                  "base": "table_amount", "base_words": of, "mode": "up_to", "excluded_marks": []})
                elif cases or len(cells) != 2:
                    break
            return cases
    return []


def _grouped(lines: list[str], lead: str, share: str, of: str) -> list[dict]:
    """One share for the whole list, the list split under "1) 가중사유" and "2) 감경사유"."""
    its = rules.items(lines)
    at = next((i for i, it in enumerate(its) if lead in it["text"]), None)
    cases: list[dict] = []
    direction = ""
    for it in its[at + 1:] if at is not None else []:
        if m := _GROUP.fullmatch(f"{it['mark']} {it['text']}".strip()) or _GROUP.fullmatch(it["text"]):
            direction = "raise" if m["word"] == "가중" else "lower"
        elif direction and rules._is_ground(it["text"]):
            cases.append({"mark": it["mark"], "direction": direction, "ground": [it["text"]], "share": share,
                          "amount": "", "base": "table_amount", "base_words": of, "mode": "up_to",
                          "excluded_marks": []})
        elif cases:
            break
    return cases if {c["direction"] for c in cases} == {"raise", "lower"} else []


def _by_ground(segments: list[dict], at: int, lines: list[str], blocks: list[dict] | None) -> dict | None:
    lead = segments[at]["text"]
    said = [d for d, rx in _CHANGES.items() if rx.search(lead)]
    if not _LEAD.search(lead) or not said or not _PERMITS.search(lead):
        return None
    of = re.search(r"(?:제[\d]+호(?: 및 제\d+호)?의 (?:개별 ?기준에 따른 )?|제\d+호에 따른 )?"
                   r"(?P<of>(?:과태료|과징금|업무정지)(?: 금액| 기간)?)", _LEAD.sub("", lead))
    of = of["of"] if of else ""
    share = re.search(r"(100분의 ?\d+|\d+분의 ?\d+)(?:의)? 범위", lead)
    why: list[str] = []
    if share:
        cases = _grouped(lines, lead, _share(share[1]), of)
    else:
        direction = said[0] if len(said) == 1 else ""
        below = _below(segments, at)
        cases, why = _cases_of_the_list(below, direction, of)
        if below and (first := re.fullmatch(r"(\d+)\)", below[0]["path"][-1])) and int(first[1]) > 1:
            why.append(f"the list begins at {below[0]['path'][-1]}")
        if not cases:
            cases, why = _cases_of_a_table(blocks, lead, of, direction), []
    if not cases or any(w.endswith("states no share or amount") for w in why):
        return None                                     # a list read only in part is not held
    exceptions = [s["text"] for s in segments if s["path"] == segments[at]["path"] and _NO_ADJUSTMENT.search(s["text"])]
    return {"exceptions": exceptions, "direction": "both" if len(said) == 2 else said[0], "of": of, "cases": cases,
            "combine": _combining(segments, at), "incomplete": why}


def _application_order(segments: list[dict], at: int) -> dict | None:
    m = _ORDER.search(segments[at]["text"])
    if not m:
        return None
    steps, why = [], []
    for s in _below(segments, at):
        step = _STEP.fullmatch(s["text"].strip())
        if step:
            steps.append({"mark": s["path"][-1], "item": step["item"], "by": step["by"],
                          "direction": "raise" if step["direction"] == "가중" else "lower"})
        else:
            why.append(f"{s['path'][-1]} is not read")
    if not steps:
        return None
    return {"of": m["of"], "steps": steps, "incomplete": why}


def attach(annex: str, got: dict, record: dict, blocks: list[dict] | None, stats: Counter, log: list[dict]) -> None:
    """Adds the records of the two forms to `got` (of `parse_annex`, after the model readings and the checks). `record`
    is the annex_tables record. Earlier records keep their places (`applies_to` counts them)."""
    for where in ("general_rules", "notes"):
        segments = [s for s in got["segments"] if s.get("where") == where]
        lines = [x for e in record.get(where) or [] for x in rules.entry_lines(e, blocks)]
        for at, s in enumerate(segments):
            if s["status"] not in ("partial", "none"):
                continue
            for kind, params in (("by_ground", _by_ground(segments, at, lines, blocks)),
                                 ("application_order", _application_order(segments, at))):
                if not params:
                    continue
                same = [r for r in got["rules"] if r["source"] == s["text"] and r.get("path") == s["path"]]
                heads = [{c["text"] for c in r.get("conditions") or []} for r in same]
                shared = set.intersection(*heads) if heads else set()
                rec = rules._rec(kind, "may" if re.search(r"수 있다", s["text"]) else "must",
                                 conditions=[c for c in (same[0]["conditions"] if same else []) if c["text"] in shared])
                rec.update(params=params, source=s["text"], path=s["path"], where=where, origin="pattern",
                           unparsed=f"not read by the calculator: {kind}")
                got["rules"].append(rec)
                s["missing"] = [*(s.get("missing") or []), [kind, s["text"]]]
                s.setdefault("unparsed", s["text"])
                stats[f"forms.{kind}"] += 1
                log.append({"annex": annex, "outcome": "partial", "check": "form", "detail": kind, "text": s["text"]})


# ---- what limits a sentence, on each record it limits ---------------------------------------------------------------
_LIMITED = re.compile(r"에만|만 ?해당|에 ?한정|로 ?한정|에 ?한하|에 ?한해")
# a limit that opens the sentence: it is of everything the sentence says
_OPENING = re.compile(r"^(?:\(주\)|비 ?고|[\s:：]|\d+\.)*(?P<l>(?:(?![은는] )[^,.()\d]){2,30}?에 ?(?:한하여|한해|한정하여))(?= )")   # no topic: it is no clause
# a limit in brackets on the step the sentence begins with: "…을 산정할 때(…만 해당한다)"
_OF_THE_STEP = re.compile(r"^[^.(]{0,60}?할 때\((?P<l>[^()]*(?:만 해당|로 한정)[^()]*)\)")
# a limit in brackets that says which of a thing is meant; later records about the same thing are limited with it
_OF_A_THING = re.compile(r"\((?P<l>[^()]*?(?P<n>[가-힣]{2,8})만 해당한다)\)")
_TWO_DAMAGES = re.compile(r"인명 ?피해(?:와|가)[^.]{0,30}?재산 ?피해가 (?:같이 )?발생")


def _texts(r: dict) -> str:
    return " ".join([*(c.get("text", "") for c in r.get("conditions") or []), str(r.get("scope") or ""),
                     *(str(v) for v in r["params"].values())])


def _limit_on(r: dict, words: str) -> None:
    held = [c["text"] for c in r.get("conditions") or [] if _LIMITED.search(c["text"])]
    if words not in _texts(r) and not any(x in words for x in held):
        r["conditions"] = [*r.get("conditions", []), {"mark": "", "text": words, "of": "inline"}]


def hold(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Puts a limit of a sentence on every record it limits, and refuses a record that cannot hold it. Records keep
    their places."""
    for s in got["segments"]:
        text = s["text"]
        same = [(n, r) for n, r in enumerate(got["rules"]) if r["source"] == text and r.get("path") == s["path"]]
        if not same:
            continue

        def note(check: str, detail: str) -> None:
            stats[f"limit.{check}"] += 1
            log.append({"annex": annex, "outcome": "held", "check": check, "detail": detail, "text": text})

        for check, found in (("opening", _OPENING.search(text)), ("of_the_step", _OF_THE_STEP.search(text))):
            if found:
                for _, r in same:
                    _limit_on(r, found["l"])
                note(check, found["l"])
        if m := _OF_A_THING.search(text):
            kinds = {r["kind"] for _, r in same if m["l"] in _texts(r)}
            for _, r in same:
                if r["kind"] in kinds and m["n"] in _texts(r) and m["l"] not in _texts(r):
                    _limit_on(r, m["l"])
                    note("of_a_thing", m["l"])
        # "…사이의 부상이 중복된 경우에만 … 한 등급 높은 금액": a record of the heaviest alone says neither
        if "경우에만" in text:
            for _, r in same:
                if r["kind"] == "heaviest" and "에만" not in _texts(r):
                    why = "not held: limit: the case the sentence is confined to"
                    r["unparsed"] = why
                    s.update(status="partial", unparsed=text,
                             missing=[*(s.get("missing") or []), ["heaviest", text]])
                    note("refused", why)
        if _TWO_DAMAGES.search(text):
            sums = [n for n, r in same if r["kind"] == "sum_of_several"]
            for n, r in same:
                if r["kind"] == "sum_of_several":
                    r["scope"] = "two kinds of damage of one case"
                    note("damage_scope", r["scope"])
                elif r["kind"] == "cap" and sums and r.get("applies_to") is None:
                    r["applies_to"] = sums[0]           # "합산하는 경우에도 …을 초과할 수 없다": a ceiling on that sum
                    note("ceiling_of_the_sum", text[:80])


# ---- a period of a case is no counting window -------------------------------------------------------------------
# "…N년 … 인 경우에는 …": the period says which case is meant
_PERIOD_IN_CASE = re.compile(r"\d+ ?(?:년|개월)에?(?: ?간| ?동안| ?이내| ?내)?에?[^.]*?(?:경우|자가)(?:에는)?")
# a sentence that says over which period the violations of the annex are counted
_STATES_WINDOW = re.compile(r"경우(?:에)?(?: ?이를)? ?(?:적용|산정|계산)|"
                            r"(?:부과|처분)[^.]{0,6}기준(?:\([^()]*\))?(?:의 적용)?(?:일)?(?:은|는)(?=[^.]*?\d+ ?(?:년|개월))")
_EFFECT = {"reduction", "aggravation", "replacement", "exclusion", "cap", "floor", "heaviest", "sum_of_several",
           "per_unit_addition", "added_sanction", "other"}


def _without(got: dict, gone: list[dict]) -> None:
    """Takes records out; `applies_to` and the kinds listed on each segment follow."""
    at = {n for n, r in enumerate(got["rules"]) if any(r is g for g in gone)}
    for r in got["rules"]:
        to = r.get("applies_to")
        if to is not None:
            r["applies_to"] = None if to in at else to - sum(1 for n in at if n < to)
    got["rules"] = [r for n, r in enumerate(got["rules"]) if n not in at]
    for s in got["segments"]:
        for g in gone:
            if g["source"] == s["text"] and g.get("path") == s["path"] and g["kind"] in s.get("rules", []):
                kinds = list(s["rules"])
                kinds.remove(g["kind"])
                s["rules"] = kinds


def drop_case_windows(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A `repeat_window` made of the period in another rule's case is taken out; the case stays on that rule."""
    for s in got["segments"]:
        text = s["text"]
        m = _PERIOD_IN_CASE.search(text)
        if not m or _STATES_WINDOW.search(text):
            continue
        same = [r for r in got["rules"] if r["source"] == text and r.get("path") == s["path"]]
        windows = [r for r in same if r["kind"] == "repeat_window"]
        others = [r for r in same if r["kind"] != "repeat_window"]
        if not windows or not others:
            continue
        period = re.match(r"\d+ ?(?:년|개월)", m[0])[0]
        effects = [r for r in others if r["kind"] in _EFFECT]
        if effects and not any(period in _texts(r) for r in effects):
            for r in effects:
                _limit_on(r, text[:m.end()])
        _without(got, windows)
        stats["window.of_a_case"] += len(windows)
        log.append({"annex": annex, "outcome": "dropped", "check": "window_of_a_case", "detail": period, "text": text})


# ---- a provision the sentence sets aside is not what the rule refers to -------------------------------------------
def drop_set_aside_refs(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        ref = r["params"].get("ref") or (r.get("limit") or {}).get("ref")
        if not ref or not re.search(re.escape(ref) + r"[^.,]{0,25}?에 ?도 (?:불구|상관)", r["source"]):
            continue
        r["params"].pop("ref", None)
        r.update(limit=None, sets_aside=ref)
        why = "no ceiling: the provision named is the one the sentence sets aside" if r["kind"] == "cap" else \
            "not held: reference: the provision named is the one the sentence sets aside"
        r["unparsed"] = why
        for s in got["segments"]:
            if s["text"] == r["source"] and s["path"] == r.get("path"):
                s.update(status="partial", unparsed=s["text"],
                         missing=[*(s.get("missing") or []), [r["kind"], s["text"]]])
        stats["ref.set_aside"] += 1
        log.append({"annex": annex, "outcome": "refused", "check": "set_aside_ref", "detail": ref, "text": r["source"]})


# ---- a sentence about some items limits those items alone ----------------------------------------------------------
_MOK = r"[가-하]목(?: ?\d+\))*"
_HEADED = r"(?:제2호 ?|위 표의? )"
_MOKS = _MOK + r"(?:(?: ?[ㆍ,] ?| 및 | 또는 |부터 )(?:" + _HEADED + r"|같은 호 )?" + _MOK + r")*(?:까지)?"
# "제2호라목에 대한 과태료의 금액은", "위 표의 바목에 따른 … 기간은": what the sentence is about; an item named without
# the heading counts only where the sentence is about it ("가목에 대한"), not where it points at a sibling sentence
_ABOUT_ITEMS = re.compile(
    r"(?P<items>(?:" + _HEADED + _MOKS + r"(?=(?:에 (?:대한|대하여는|따른|해당하는)|의) )"
    r"|" + _MOKS + r"(?=에 (?:대한|대하여는) )))"
    r"(?:에 (?:대한|대하여는|따른|해당하는)|의) (?:[가-힣]+ ){0,3}?(?:과태료|과징금|금액|총액|기간)(?:의)? ?"
    r"(?:[가-힣]+ ){0,2}?[가-힣]*(?:은|는) ")
_REACH_KINDS = {"reduction", "aggravation", "replacement", "cap", "floor", "exclusion"}


def _holds_items(r: dict, mok: list[str], records: list[dict]) -> bool:
    held = [c.get("text", "") for c in r.get("conditions") or [] if c.get("of") == "items"]
    held += [str((r.get("items") or {}).get("only", ""))]
    if r["kind"] in ("reduction", "aggravation", "replacement"):
        held.append(r.get("scope") or "")
    to = r.get("applies_to")
    if to is not None and 0 <= to < len(records) and records[to] is not r:
        return _holds_items(records[to], mok, records)
    return all(x in " ".join(held) for x in mok)


# "위 표의 가목은 … 적용하지 않는다", "위 표의 마목 및 바목의 경우 …": the rows an exclusion is about
_EXCLUDED_ITEMS = re.compile(r"(?:위 표의? (?P<a>" + _MOKS + r")(?:은|는|의 경우(?:에는)?) "
                             r"|제2호(?P<b>" + _MOKS + r")의 개별 ?기준에 따른 )")


def hold_items(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A record of a sentence about named items ("제2호라목에 대한 과태료의 금액은 …") holds them: as a condition of
    kind "items", which the looked-up row decides, where the sentence opens with them; else it is refused."""
    for r in got["rules"]:
        if r["kind"] not in _REACH_KINDS or r.get("unparsed"):
            continue
        m = _ABOUT_ITEMS.search(r["source"])
        if r["kind"] == "exclusion" and (e := _EXCLUDED_ITEMS.search(r["source"])):
            items = e["a"] or e["b"]
            if not _holds_items(r, [x + "목" for x in re.findall(r"([가-하])목", items)], got["rules"]):
                r["items"] = {"only": items}
                r["conditions"] = [{"mark": "", "text": items, "of": "items"},
                                   *(c for c in r.get("conditions") or []
                                     if not (items in c["text"] and len(c["text"]) <= len(items) + 12))]
                stats["items.held"] += 1
                log.append({"annex": annex, "outcome": "held", "check": "items", "detail": items, "text": r["source"]})
            continue
        if not m or r["kind"] == "exclusion":
            continue
        items = " ".join(m["items"].replace("위 표의 ", "").replace("위 표 ", "").split())
        if _holds_items(r, [x + "목" for x in re.findall(r"([가-하])목", items)], got["rules"]):
            continue
        opens = re.fullmatch(r"(?:다만,? ?|이 경우,? ?)?", r["source"][:m.start()])
        if opens and "같은 호" not in items:
            r["items"] = {"only": items}
            r["conditions"] = [{"mark": "", "text": items, "of": "items"},
                               *(c for c in r.get("conditions") or [] if not c["text"].startswith(m["items"]))]
            stats["items.held"] += 1
            log.append({"annex": annex, "outcome": "held", "check": "items", "detail": items, "text": r["source"]})
            continue
        r["unparsed"] = "not held: items: the items the sentence names"
        for s in got["segments"]:
            if s["text"] == r["source"] and s["path"] == r.get("path"):
                s.update(status="partial", unparsed=s["text"],
                         missing=[*(s.get("missing") or []), [r["kind"], s["text"]]])
        stats["items.refused"] += 1
        log.append({"annex": annex, "outcome": "refused", "check": "items", "detail": items, "text": r["source"]})


# ---- an extra payment has its own range: it is no ceiling of the table amount -----------------------------------------
_EXTRA_WITHIN = re.compile(r"(?:원|%|퍼센트)의? ?(?:범위(?:에서| ?내에서| 안에서)|이내에서)[^.]{0,80}?"
                           r"(?:추가로|별도로|더하여|가산하여|덧붙여) (?:[가-힣]+ )?(?:지급|지원|부과)")


def drop_extra_ceilings(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"월 300,000원의 범위에서 … 금액을 추가로 지급할 수 있다": the range is that of what is paid on top, so a
    ceiling read from it is taken out and the sentence is left unread."""
    gone = [r for r in got["rules"] if r["kind"] == "cap" and not r.get("unparsed")
            and _EXTRA_WITHIN.search(r["source"])]
    if not gone:
        return
    _without(got, gone)
    for r in gone:
        for s in got["segments"]:
            if s["text"] == r["source"] and s["path"] == r.get("path"):
                s.update(status="partial", unparsed=s["text"],
                         missing=[*(s.get("missing") or []), ["other", s["text"]]])
        stats["cap.extra_payment"] += 1
        log.append({"annex": annex, "outcome": "refused", "check": "extra_payment", "detail": "not a ceiling",
                    "text": r["source"]})


# ---- an item takes the discretion of its lead -----------------------------------------------------------------------
_RAISES = r"(?:가중|늘리|늘려|늘릴)"
_LOWERS = r"(?:감경|경감|줄이|줄여|줄일|낮출|낮추)"


def _lead_grants(segments: list[dict], path: list, act: str) -> str:
    """The sentence over an item that gives discretion over the act, "" where the nearest sentence that speaks of the
    act orders it or none speaks. A lead "다목에 따라 … 가중하는 경우에는 다음의 구분에 따른다" passes the word to 다목."""
    may = re.compile(act + r"[^.]{0,30}?수 (?:있|있으)")
    for depth in range(len(path) - 1, 0, -1):
        for s in segments:
            if s["path"] != path[:depth]:
                continue
            if may.search(s["text"]):
                return s["text"]
            if m := re.search(r"([가-하])목에 따라[^.]{0,40}?" + act, s["text"]):
                for x in segments:
                    if x["path"] == [*s["path"][:-1], m[1] + "."] and may.search(x["text"]):
                        return x["text"]
            elif re.search(act + r"[^.]{0,20}?(?:하여야|해야)", s["text"]):
                return ""
    return ""


# a reduction the sentence itself orders: "영업정지기간을 감경한다", "15일을 감경하고", "… 업무정지 처분으로 줄인다". One of a
# pair ("감경 또는 가중한다", "늘리거나 줄인다") is the case the lead's power covers, and is left to the lead
_ORDERED_LESS = re.compile(r"(?<!또는 )(?<!가중ㆍ)(?<!늘리거나 )(?:(?:감경|감면|경감)(?:\([^()]*\))?(?:한다|하고|하되|하며)(?![가-힣])"
                           r"|(?:범위에서|처분으로) 줄(?:이고|인다))")


def ordered_reductions(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A reduction the annex orders is not a power: `may` would let it be withheld from the person concerned."""
    for r in got["rules"]:
        lighter = r["kind"] == "reduction" or r["kind"] == "replacement" and r["params"].get("direction") != "heavier"
        if not lighter or r["modality"] != "may" or "수 있" in r["source"] or not _ORDERED_LESS.search(r["source"]) \
                or re.search(r"(?:감경|감면|경감)하는 경우", r["source"]):       # the power is in deciding to reduce
            continue
        r["modality"] = "must"
        stats["modality.ordered_reduction"] += 1
        log.append({"annex": annex, "outcome": "held", "check": "modality", "detail": "ordered", "text": r["source"]})


def take_lead_modality(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…의 경우에는 … 가중하거나 감경할 것" under "…가중하거나 감경할 수 있다": the item says how much, the lead says that it
    is a power, so the record is `may`. An item that orders the act itself ("하여야 한다") stays `must`."""
    for r in got["rules"]:
        kind, path = r["kind"], r.get("path") or []
        if kind not in ("reduction", "aggravation", "replacement") or r["modality"] != "must" or len(path) < 2:
            continue
        act = _RAISES if kind == "aggravation" or r["params"].get("direction") == "heavier" else _LOWERS
        if re.search(act + r"[^.]{0,30}?(?:하여야|해야)|(?:하여야|해야) ?한다", r["source"]) \
                or act == _LOWERS and _ORDERED_LESS.search(r["source"]):
            continue
        if lead := _lead_grants(got["segments"], path, act):
            r["modality"] = "may"
            stats["modality.of_the_lead"] += 1
            log.append({"annex": annex, "outcome": "held", "check": "modality", "detail": lead, "text": r["source"]})


# ---- arrears bar a reduction --------------------------------------------------------------------------------------
_MONEY = r"(?P<m>과태료|과징금)"
# "…경우로서 위반행위자가 과태료를 체납하고 있지 않은 경우에는 … 줄일 수 있다": the bar stands inside the case
_NOT_IN_ARREARS = re.compile(r",? ?(?:위반 ?행위자가 )?" + _MONEY + r"(?:를|을)? ?(?:체납|미납)하고 있지 (?:않은|아니한) 경우(?:에는|에)?$")
# "다만, 과태료를 체납하고 있는 위반행위자의 경우에는 제외한다", stated as a sentence of its own
_BARS = re.compile(_MONEY + r"(?:를|을) ?(?:체납|미납)하고 있는 (?:위반 ?행위자|위반 ?행위|사업자|경우)[^.\[(]{0,40}?"
                   r"(?:그렇지 않|그러하지 아니|제외한다|(?:줄일|감경할|감경하거나 면제할|줄이거나 면제할) 수 ?(?:는 )?없"
                   r"|감경하지 아니한다|줄이지 않)")


def hold_arrears(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A reduction that arrears bar carries the bar as an exception, which the query's `arrears` decides."""
    reductions = [r for r in got["rules"] if r["kind"] == "reduction"]

    def bar(r: dict, money: str, source: str) -> None:
        unless = r.get("unless") or []
        if any("체납" in c["text"] or "미납" in c["text"] for c in unless):
            return
        r["unless"] = [*unless, {"mark": "", "of": "inline",
                                 "text": money + ("를" if money == "과태료" else "을") + " 체납하고 있는 위반행위자"}]
        stats["arrears.held"] += 1
        log.append({"annex": annex, "outcome": "held", "check": "arrears", "detail": "unless", "text": source})

    for r in reductions:
        kept = []
        for c in r.get("conditions") or []:
            text = c.get("text", "").strip(" ,")
            if not (m := _NOT_IN_ARREARS.search(text)):
                kept.append(c)
                continue
            bar(r, m["m"], r["source"])
            rest = text[:m.start()]
            rest = re.sub(r"경우로서$", "경우", re.sub(r"해당하고$", "해당하는 경우", rest))
            if rest:
                kept.append({**c, "text": rest})
        if r.get("conditions"):
            r["conditions"] = kept
    for s in got["segments"]:
        if not (m := _BARS.search(s["text"])):
            continue
        if any(r["kind"] == "exclusion" and r["source"] == s["text"] for r in got["rules"]):
            continue
        near = [r for r in reductions if r.get("path") == s["path"]] if s["text"].startswith("다만") else reductions
        for r in near:
            bar(r, m["m"], s["text"])
        if near and not s["rules"] and len(s["text"]) <= 80:
            s.update(status="full", read_by="the reduction it bars")
            s.pop("unparsed", None)
            s.pop("missing", None)


# ---- forms of sentence a reading gets wrong ----------------------------------------------------------------------
_EACH_GROUND = re.compile(r"(?:사유|경우|건|항목|요소)[^.]{0,6}마다[^.]{0,80}?씩")
_ACT_NAMED = re.compile(r"법 ?제\d+")
_HALF_OF_EACH = re.compile(r"(?:중한|무거운|높은)[^.]{0,30}(?:나머지|다른|각각)[^.]{0,30}분의 ?\d+[^.]{0,10}(?:더하|가산|합산)")
_ENDINGS = r"[가-힣 ]{0,10}?(?:취소|말소|폐쇄)"
_ENDING_LIST = re.compile(r"(?P<list>" + _ENDINGS + r"(?:(?: 또는 |[ㆍ,] ?)" + _ENDINGS + r")+)(?: ?처분)?인 경우")
_NOT_LIFTED = re.compile(r"(?:면제|제외|배제)(?:하|되)지 ?(?:아니|않)")
_ONE_MEASURE = re.compile(r"산정한 금액 중 (?:높은|많은|큰) 금액")
_INCLUDES = re.compile(r"포함(?:하며|한다|하되|하고)$")
_RATE_ON_PRODUCT = re.compile(r"곱한 금액에[^.]{0,30}(?:율|비율)")
_SOURCE = r"「[^」]+」(?: ?별표 ?[\d의]+)?"
_SOURCES = re.compile(_SOURCE + r"(?:(?:[ㆍ,] ?| 또는 | 및 )(?:" + _SOURCE + r"|별표 ?[\d의]+))+")


def _sq(text: str) -> str:
    return re.sub(r"\s", "", text)


def _partly(got: dict, r: dict, kind: str) -> None:
    for s in got["segments"]:
        if s["text"] == r["source"] and s["path"] == r.get("path"):
            s.update(status="partial", unparsed=s["text"], missing=[*(s.get("missing") or []), [kind, s["text"]]])


def _substitute(source: str, text: str) -> bool:
    """Is the condition that of a substitute in brackets, "(…경우에는 …으로 한다)"? The amount the sentence states
    outside the brackets is not confined to it."""
    return any(text.strip(" ,") in m[0] and "경우에는" in m[0] and m[0].endswith("으로 한다)")
               for m in re.finditer(r"\([^()]*\)", source))


def mend_forms(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Repairs a record where the form of its sentence shows what was read wrong, and refuses it where the record
    cannot say what the sentence does."""
    gone, more = [], []

    def note(check: str, outcome: str, r: dict) -> None:
        stats[f"form.{check}"] += 1
        log.append({"annex": annex, "outcome": outcome, "check": "form", "detail": check, "text": r["source"]})

    def refuse(check: str, why: str, r: dict) -> None:
        r["unparsed"] = "not held: " + why
        _partly(got, r, r["kind"])
        note(check, "refused", r)

    for r in got["rules"]:
        kind, p, source = r["kind"], r["params"], r["source"]
        conditions = r.get("conditions") or []
        kept = []
        for c in conditions:
            text = c.get("text", "").strip(" ,.")
            if c.get("of") != "items" and _INCLUDES.search(text):
                note("inclusion_is_no_condition", "held", r)
            elif c.get("of") != "items" and kind == "base_amount" and _substitute(source, text):
                note("substitute_in_brackets", "held", r)
                _partly(got, r, "other")
            else:
                kept.append(c)
        if len(kept) < len(conditions):
            r["conditions"] = kept
        if r.get("unparsed"):
            continue
        if kind in ("reduction", "aggravation") and p.get("fraction") and p.get("mode") != "per_ground" \
                and _EACH_GROUND.search(source):
            p["mode"] = "per_ground"
            note("share_per_ground", "held", r)
        elif kind == "cap" and p.get("value") == "sum of the separate standards" \
                and _ACT_NAMED.search(str(p.get("object", ""))):
            refuse("ceiling_of_the_act", "the ceiling named is that of the Act, not the sum", r)
        elif kind == "aggravation" and p.get("fraction_of") != "each other standard" and _HALF_OF_EACH.search(source):
            p.update(object="heaviest standard", fraction_of="each other standard", mode="add")
            r["scope"] = r.get("scope") or "several violations"
            note("share_of_each_other", "held", r)
        elif kind == "exclusion" and p.get("what") == "excluded" and _NOT_LIFTED.search(source):
            gone.append(r)
            _partly(got, r, "other")
            note("not_lifted_is_no_exclusion", "refused", r)
        elif kind == "rounding" and p.get("mode") == "up" and re.search(r"버린|버리", source):
            p["mode"] = "down"
            if re.search(r"1 ?로 본다", source):
                refuse("cut_read_as_raised", "less than 1 counts as 1", r)
            else:
                note("cut_read_as_raised", "held", r)
        elif kind == "heaviest" and _ONE_MEASURE.search(source) and "위반" not in source:
            gone.append(r)
            _partly(got, r, "other")
            note("measure_is_no_heaviest", "refused", r)
        elif kind == "proportional_formula" and _RATE_ON_PRODUCT.search(source):
            refuse("formula_without_rate", "the rate applied to the product", r)

    for s in got["segments"]:
        here = [r for r in got["rules"] if r["source"] == s["text"] and r.get("path") == s["path"]]
        swaps = [r for r in here if r["kind"] == "replacement" and r["params"].get("from")]
        if swaps and (m := _ENDING_LIST.search(s["text"])):
            named = [x.strip() for x in re.split(r" 또는 |[ㆍ,]", m["list"])]
            froms = [_sq(r["params"]["from"]) for r in swaps]
            missing = [x for x in named if not any(_sq(x) in f or _sq(x).endswith(f) for f in froms)]
            base = next((r for r in swaps if not r.get("unparsed") and any(_sq(x).endswith(_sq(r["params"]["from"])) for x in named)), None)
            for x in missing if base else []:
                more.append((base, {**base, "params": {**base["params"], "from": x}}))
                note("ending_left_out", "held", base)
        refs = [r for r in here if r["kind"] == "reference" and r["params"].get("ref")]
        if refs and (m := _SOURCES.search(s["text"])):
            name, parts = "", []
            for x in re.findall(_SOURCE + r"|별표 ?[\d의]+", m[0]):
                name = x.split("」")[0] + "」" if x.startswith("「") else name
                parts.append(x if x.startswith("「") else f"{name} {x}")
            held = [_sq(r["params"]["ref"]) for r in refs]
            if any(_sq(x) in held for x in parts):
                for x in parts:
                    if not any(_sq(x) in h or h in _sq(x) for h in held):
                        more.append((refs[0], {**refs[0], "params": {**refs[0]["params"], "ref": x}}))
                        note("reference_left_out", "held", refs[0])
    if gone:
        _without(got, gone)
    for base, new in more:                                          # at the end: `applies_to` keeps its places
        got["rules"].append(new)
        for s in got["segments"]:
            if s["text"] == new["source"] and s["path"] == new.get("path"):
                s["rules"] = [*s["rules"], new["kind"]]


# ---- a ceiling that lost the sum it is, or the raise it limits ---------------------------------------------------
_SUM_BESIDE = r"합산한 (?:기간|금액)(?:이나|이거나| 또는|과) ?"
_WITH_THIS = re.compile(r"(?:다만, ?)?이 경우")
_ONLY_RAISING = re.compile(r"(?:다만,? ?)?(?:이 경우,? )?(?:[^ ]+(?:을|를) )?(?:늘릴 때|늘리는 경우|가중하는 경우|가중 ?처분하는 경우"
                           r"|늘리더라도|가중하더라도)(?:에도|에는|라도)?")
_DEDUCTED = re.compile(r"(?:뺀|차감한|공제한) (?:나머지 )?(?:금액|기간)")
_SUBJECT_IN_FACTOR = re.compile(r"^.*(?:금액|부과액)은 ")
_CASE_AND_BASIS = re.compile(r"(?P<a>다음의 어느 하나에 해당하는 경우로서),? (?P<b>[^,]*?처분 ?기준이 [^,]*?인 경우(?:에는|에)?)")


def link_ceilings(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"이 경우 … 합산한 … 넘을 수 없다" limits the raise the sentence before it states, not every value. A ceiling
    of "각 처분기준을 합산한 기간이나 1년" is both. A lead over items and the case of the standard are two conditions."""
    records = got["rules"]

    def note(check: str, r: dict) -> None:
        stats[f"form.{check}"] += 1
        log.append({"annex": annex, "outcome": "held", "check": "form", "detail": check, "text": r["source"]})

    more = []
    for r in records:
        for c in list(r.get("conditions") or []):
            if m := _CASE_AND_BASIS.fullmatch(c.get("text", "").strip(" ,.")):
                at = r["conditions"].index(c)
                r["conditions"][at:at + 1] = [{**c, "text": m["a"]}, {**c, "text": m["b"]}]
                note("case_and_basis", r)
        if r["kind"] == "exclusion" and _DEDUCTED.search(r["source"]) and not r.get("unparsed"):
            r["unparsed"] = "not held: an amount taken off is no exclusion"
            _partly(got, r, "exclusion")
            note("deduction_is_no_exclusion", r)
        to = str(r["params"].get("to") or "")
        if r["kind"] == "replacement" and to.startswith("업무정지") and "검사" + to.split()[0] in r["source"]:
            r["params"]["to"] = "검사" + to.split()[0]
            note("measure_named_in_full", r)
        if r["kind"] == "proportional_formula":
            for k in ("factor_a", "factor_b"):
                if _SUBJECT_IN_FACTOR.match(str(r["params"].get(k) or "")):
                    r["params"][k] = _SUBJECT_IN_FACTOR.sub("", r["params"][k])
                    note("subject_is_no_factor", r)
        if r["kind"] == "cap" and (aside := [c for c in r.get("conditions") or []
                                             if c.get("text", "").strip(" ,").endswith("에도 불구하고")]):
            r["conditions"] = [c for c in r["conditions"] if c not in aside]
            note("notwithstanding_is_no_condition", r)
        if r["kind"] == "cap":
            # "늘릴 때에도" says which value the ceiling is for, which the sentence shows without a condition
            held_to = [c for c in r.get("conditions") or [] if _ONLY_RAISING.fullmatch(c.get("text", "").strip(" ,"))]
            if held_to:
                r["conditions"] = [c for c in r["conditions"] if c not in held_to]
                if r.get("applies_to") is None and (at := _raise_before(got, r)) is not None:
                    r["applies_to"] = at
                note("raising_is_no_condition", r)
        limit = r.get("limit") or {}
        if r["kind"] != "cap" or limit.get("kind") != "fixed":
            continue
        source = r["source"]
        if (not r.get("conditions") and r.get("applies_to") is None and _WITH_THIS.match(source)
                and ("합산" in source or "가중" in source) and (at := _raise_before(got, r)) is not None):
            r["applies_to"] = at
            note("ceiling_of_the_raise_before", r)
        if not r.get("unparsed") and re.search(_SUM_BESIDE + re.escape(str(limit.get("value"))), source) and not any(
                x["kind"] == "cap" and x["source"] == source and (x.get("limit") or {}).get("kind") == "sum_of_parts"
                for x in records):
            more.append({**r, "params": {**r["params"], "value": "sum of the separate standards"},
                         "limit": {"kind": "sum_of_parts"}})
            note("sum_beside_number", r)
    records += more
    _idle_limit(got, note)


def _idle_limit(got: dict, note) -> None:
    """"감경 사유가 여러 개 있는 경우라도 … 2분의 1을 넘을 수 없다" beside one reduction by no more than that share limits
    nothing that rule can give: it is kept as text, and is no ceiling of the result."""
    reductions = [r for r in got["rules"] if r["kind"] == "reduction"]
    shares = [_stated_share(r["params"].get("fraction")) for r in reductions]
    if not reductions or len({r["source"] for r in reductions}) != 1 or None in shares \
            or any(r["params"].get("mode") != "up_to" for r in reductions):
        return
    for r in got["rules"]:
        limit = r.get("limit") or {}
        if r["kind"] != "cap" or limit.get("kind") != "reduction_at_most" or (top := _stated_share(limit["value"])) is None \
                or max(shares) > top:
            continue
        note("limit_on_reductions_is_idle", r)
        r.update(kind="other", params={"text": r["source"], "reductions_at_most": limit["value"]}, limit=None,
                 unparsed="")
        for s in got["segments"]:
            if s["text"] == r["source"] and s["path"] == r.get("path"):
                s["rules"] = ["other" if k == "cap" else k for k in s["rules"]]


def _stated_share(text) -> Fraction | None:
    return Fraction(text) if re.fullmatch(r"\d+/\d+", str(text or "")) else None


def _raise_before(got: dict, cap: dict) -> int | None:
    """The record of the raise in the sentence of this ceiling or the one before it, under the same item."""
    here = next((k for k, s in enumerate(got["segments"])
                 if s["text"] == cap["source"] and s["path"] == cap.get("path")), None)
    if here is None:
        return None
    for s in got["segments"][here::-1][:2]:
        if s["path"] != cap.get("path"):
            break
        same = [(n, x) for n, x in enumerate(got["rules"]) if x["source"] == s["text"] and x.get("path") == s["path"]]
        if any(x["kind"] == "per_repetition" for _, x in same):
            break
        for kind in ("aggravation", "sum_of_several"):
            if found := [n for n, x in same if x["kind"] == kind]:
                return found[-1]
    return None


# ---- several violations: one added total, or a disposition each ----------------------------------------------------
_NO_SUM = (("the longer of two measures and the excess of the other is no sum",
            re.compile(r"길거나 같[^.]*?(?:병과|동시에)")),
           ("the heaviest and a share of each other is no plain sum", re.compile(r"(?:나머지|가벼운)[^.]{0,60}?분의")),
           ("an average worked out from amounts is no rule of several violations", re.compile(r"나눈 금액")))
_ADDED = re.compile(r"합산|합한|합하|더하|더한|누산|합계")
_IMPOSED = re.compile(r"부과(?:한다|하며|하되|하여야)")                 # fines imposed each come to their total
_EACH_APART = re.compile(r"각각|각기|별로|마다")


def say_how(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """`how` of a sum over several violations: "added" where one total is stated or fines are imposed each, and
    "separately" where a disposition is given for each, which is no added period. Unsaid where the words say neither."""
    for r in got["rules"]:
        if r["kind"] != "sum_of_several":
            continue
        source = r["source"]
        if why := next((why for why, form in _NO_SUM if form.search(source)), None):
            r["unparsed"] = "not held: " + why
            _partly(got, r, r["kind"])
            stats["form.no_sum"] += 1
            log.append({"annex": annex, "outcome": "refused", "check": "form", "detail": "no_sum", "text": source})
        elif _ADDED.search(source) or _IMPOSED.search(source):
            r["params"]["how"] = "added"
        elif _EACH_APART.search(source):
            r["params"]["how"] = "separately"


# ---- a lead sentence that only announces its items ----------------------------------------------------------------
_ITEM_LEAD = re.compile(r"둘 이상[^.]{0,120}?(?:경우|때)(?:에는|에)? ?다음(?: 각 목)?의 (?:기준|구분)에 따라 (?:행정)?처분(?:을)? ?한다\.?$")


def drop_read_leads(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"둘 이상의 위반행위를 한 경우 …에는 다음의 기준에 따라 처분한다": where every item under it is read in full,
    the items say all that the sentence says, so a model's record that only keeps it as text is taken out. The case of
    the sentence stays with its text, which stands over the items."""
    for s in got["segments"]:
        path = s["path"]
        if not path or not _ITEM_LEAD.search(" ".join(s["text"].split())):
            continue
        items = [x for x in got["segments"] if len(x["path"]) > len(path) and x["path"][:len(path)] == path]
        if not items or any(x["status"] != "full" for x in items):
            continue
        kept = [r for r in got["rules"] if r["source"] == s["text"] and r.get("path") == path]
        if any(r["kind"] != "other" for r in kept):
            continue
        _without(got, kept)
        s.update(status="full", read_by_items=True)
        s.pop("unparsed", None)
        s.pop("missing", None)
        stats["lead.read_by_items"] += 1
        log.append({"annex": annex, "outcome": "kept", "check": "lead", "detail": "read by the items under it",
                    "text": s["text"]})


# ---- "이 경우" as a condition says nothing ------------------------------------------------------------------------
_POINTER = re.compile(r"(?:다만,? ?)?(?:이|그|위의?|그러한|이러한) ?(?:경우|때)(?:에(?:는|도)?)?")
_CASE_CLAUSE = re.compile(r"^.*?(?:경우|때)(?:에는)?(?=[ ,.]|$)")
# the kinds whose reach a case changes; a definition or a way of counting goes on from the sentence before as it is
_REACHED = {"reduction", "aggravation", "replacement", "exclusion", "cap", "floor", "heaviest", "sum_of_several"}
_QUALIFIED = ("aggravation", "sum_of_several", "reduction")


def _is_pointer(c: dict) -> bool:
    return bool(_POINTER.fullmatch(c.get("text", "").strip(" ,")))


def _shared_cases(records: list[dict]) -> list[str]:
    each = [[c["text"] for c in r.get("conditions") or [] if c.get("of") != "listed" and not _is_pointer(c)
             and re.search(r"(?:경우|때)(?:에는|에)?$", c["text"].strip(" ,"))] for r in records]
    return [t for t in each[0] if all(t in x for x in each[1:])] if each else []


def resolve_pointers(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Takes "이 경우" out of the conditions. Where the sentence before gives the rule that is qualified, a ceiling is
    put on that rule (`applies_to`); otherwise the case pointed to is carried. Segments are read in order."""
    for i, s in enumerate(got["segments"]):
        text = s["text"]
        same = [r for r in got["rules"] if r["source"] == text and r.get("path") == s["path"]]
        pointing = [r for r in same if any(_is_pointer(c) for c in r.get("conditions") or [])]
        if not pointing:
            continue
        head = re.match(r"(?:다만, ?)?(?:이|그) 경우", text)
        inside = re.match(r"(?P<case>(?:(?!다만)[^.])+?경우)\. ?이 경우", text)     # "…한 경우. 이 경우 …"
        before, prev = [], None
        if head:
            prev = next((p for p in reversed(got["segments"][:i])
                         if p.get("where") == s.get("where") and p["path"] == s["path"]), None)
            if prev:
                before = [r for r in got["rules"] if r["source"] == prev["text"] and r.get("path") == prev["path"]]
        for r in pointing:
            r["conditions"] = [c for c in r["conditions"] if not _is_pointer(c)]
            how, carried = "dropped", []
            ahead = before or [x for x in same if x is not r and x["kind"] == "aggravation"]   # "…있으며, 이 경우 …"
            to = None
            both = {"sum_of_several", "aggravation"} <= {x["kind"] for x in ahead}       # a ceiling on both of them
            for k in () if both else _QUALIFIED:                        # one rule of the kind, or the one read the same way as this
                found = [x for x in ahead if x["kind"] == k]
                found = found if len(found) < 2 else [x for x in found if x.get("origin") == r.get("origin")]
                if len(found) == 1:
                    to = found
                    break
            if r["kind"] == "cap" and to and r.get("applies_to") is None:
                r["applies_to"] = next(n for n, x in enumerate(got["rules"]) if x is to[0])
                how = "applies_to"
                if not head:
                    carried = _shared_cases(to)
            elif inside:
                carried = [inside["case"]]
            elif r["kind"] in _REACHED and before:
                formula = [x for x in before if x["kind"] == "proportional_formula"]
                if not any(x["kind"] in ("reduction", "aggravation") for x in before):
                    # "이 경우" after a formula is of what the formula computes
                    carried = _shared_cases(before) or ([prev["text"]] if formula else [])
            elif r["kind"] in _REACHED and not head:
                carried = _shared_cases([x for x in same if x is not r and x["kind"] == "aggravation"])
            elif r["kind"] in _REACHED and prev and (m := _CASE_CLAUSE.match(prev["text"])):
                carried = [m[0]]
            for words in carried:
                if words not in _texts(r):
                    r["conditions"].append({"mark": "", "text": words, "of": "carried"})
                    how = "carried" if how == "dropped" else how
            stats[f"pointer.{how}"] += 1
            log.append({"annex": annex, "outcome": how, "check": "pointer", "detail": " / ".join(carried), "text": text})


# ---- a condition that does not restrict, and one that takes in too much ------------------------------------------
# "늘리는 경우에도", "사유가 여러 개 있는 경우라도": the ceiling holds then too, which restricts nothing
_EVEN_THEN = re.compile(r"(?:경우|때)(?:에도|라도)$")
_RAISING = re.compile(r"가중|늘리|늘려|가산")
_SUMMING = re.compile(r"합산|합하")
# "A 경우에는 무거운 기준에 따르며, B 경우에는": the second case belongs to what follows, not to the heaviest
_TWO_CLAUSES = re.compile(r"(?P<first>^.*?(?:경우|때)(?:에는|에)?) .*?(?:따르며|따르되|따르고|처분하되|부과하되),? .*(?:경우|때)(?:에는)?$")


def trim_conditions(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A ceiling loses an "…경우에도" condition, and is put on the rule it is stated for where its figure is its own;
    where that rule is not to be told, the condition stays. A heaviest standard keeps only its own case."""
    order = {(s["text"], tuple(s["path"])): i for i, s in enumerate(got["segments"])}

    def note(how: str, r: dict, detail: str) -> None:
        stats[f"condition.{how}"] += 1
        log.append({"annex": annex, "outcome": how, "check": "condition", "detail": detail, "text": r["source"]})

    for r in got["rules"]:
        for c in list(r.get("conditions") or []):
            words = c.get("text", "").strip(" ,")
            if r["kind"] == "heaviest" and (m := _TWO_CLAUSES.match(words)):
                c["text"] = m["first"]
                note("first_case", r, words)
            if r["kind"] != "cap" or not _EVEN_THEN.search(words):
                continue
            own = (r.get("limit") or {}).get("kind") == "fixed" and not r["unparsed"]
            if own and r.get("applies_to") is None:
                kind = "sum_of_several" if _SUMMING.search(words) else "aggravation" if _RAISING.search(words) else None
                at = order.get((r["source"], tuple(r.get("path") or ())))
                near = [(order.get((x["source"], tuple(x.get("path") or ()))), n, x)
                        for n, x in enumerate(got["rules"]) if x["kind"] == kind and x.get("path") == r.get("path")]
                near = [t for t in near if at is not None and t[0] is not None and t[0] <= at]
                if not near:
                    continue
                last = max(t[0] for t in near)                  # the nearest sentence before that states such a rule
                found = [t for t in near if t[0] == last]
                found = found if len(found) < 2 else [t for t in found if t[2].get("origin") == r.get("origin")]
                if len(found) != 1:
                    continue
                r["applies_to"] = found[0][1]
            r["conditions"] = [x for x in r["conditions"] if x is not c]
            note("even_then", r, words)


# ---- what a record may stand for: bounds, scopes, conditions and exclusions ---------------------------------------
_BOUND = r"(?:을|를)?(?:(?:이하|미만|이상|초과)(?:인|일)(?:경우|때)|(?:을|를)?초과하는(?:경우|때))"
_ONE_ACT = re.compile(r"(?:하나의|1개의|1의|한 개의|동일한) (?:위반 ?)?(?:행위|사유|사항)(?:가|이)? ?(?:둘|2) ?(?:개 )?이상의? ?"
                      r"(?=[^.,]{0,20}?(?:기준|대상|규정))")
_SEVERAL_ACTS = re.compile(r"(?:위반 ?(?:행위|사항)|위반한 행위)(?:가|이) (?:둘|2|두) ?(?:가지 |개 )?이상|"
                           r"(?:둘|2) ?이상의 위반 ?행위(?:를 한|가 있는)")
_NO_COUNT = re.compile(r"제외한 (?:위반 ?행위의 )?횟수|횟수 산정 ?시[^.]*?고려하지 (?:않는다|아니한다)|같은 경우만 해당한다")
_EXCLUDES = re.compile(r"부과 ?대상에서 제외|적용하지 (?:않|아니)")
_CARRIED_OVER = re.compile(r"초과하더라도 [^.]*?전액 지급할 수 있(?:으나|되)")
_CURE = re.compile(r"(?P<a>[^.]*?(?:(?:경고|시정 ?명령|변경 ?명령|시정 ?권고)인 경우|경고를 할 때))(?:에는)?,? "
                   r"[^.]*?(?P<b>(?:그 기간 동안|처분권자가) [^.]*?(?:않으면|않았을 때))")
# the words of a base-amount sentence that name its subject or the period of its basis
_SUBJECT_ONLY = re.compile(r"위반 ?행위를 한 [^,]*의|[^,]*속(?:한|하는) (?:해|연도)의 (?:전년도|직전 ?년도)[^,]*|"
                           r"(?:(?!에 대한|대하여|대해|부터|에게)[^,])*(?:과징금|수수료)(?:은|는)")
_CASE_ONLY = re.compile(r"(?:다만,? )?(?P<a>[^.]*?(?:경우|때))")


_MAY_WAIVE = re.compile(r"면제(?:(?:할|해 줄|하여 줄) 수 있|하거나[^.]{0,60}?수 있)")
# the second half of a condition cut in two by a bracket
_FRAGMENT = re.compile(r"(?:이 다른|이 지난|의 감경 ?사유)")


def _rejoin(r: dict, note) -> None:
    """"…처분기준(법 … 제외한다)이 다른 경우": the words after the bracket belong to the words before it."""
    for key in ("conditions", "unless"):
        held = r.get(key) or []
        for c in list(held):
            text = c.get("text", "")
            at = r["source"].find(text)
            if not _FRAGMENT.match(text) or at < 1 or r["source"][at - 1] != ")":
                continue
            depth, start = 0, at - 1
            while start >= 0:
                depth += {")": 1, "(": -1}.get(r["source"][start], 0)
                if depth == 0:
                    break
                start -= 1
            if start <= 0:
                continue
            head = next((x for x in held if x is not c and r["source"][:start].rstrip().endswith(x.get("text", "\0"))),
                        None)
            c["text"] = (head["text"] if head else r["source"][:start].rstrip()) + text
            if head:
                held.remove(head)
            note("condition_cut_by_a_bracket", r)


def _as_text(got: dict, r: dict, why: str) -> None:
    """The record keeps its sentence and stands for no value: kind "other"."""
    _without_kind = r["kind"]
    for s in got["segments"]:
        if s["text"] == r["source"] and s["path"] == r.get("path") and _without_kind in s.get("rules", []):
            kinds = list(s["rules"])
            kinds[kinds.index(_without_kind)] = "other"
            s["rules"] = kinds
    r.update(kind="other", params={"text": r["source"]}, limit=None, applies_to=None, unparsed=why)


def hold_apart(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A record says no more than its sentence: a bound of a case is no ceiling, one act under several standards is
    not several violations, a condition is what must be true, a counting scope excludes nothing."""
    def note(check: str, r: dict) -> None:
        stats[f"apart.{check}"] += 1
        log.append({"annex": annex, "outcome": "held", "check": "apart", "detail": check, "text": r["source"]})

    squeeze = lambda t: re.sub(r"[\s.,]", "", str(t))
    gone = []
    for r in got["rules"]:
        source = r["source"]
        if r["kind"] in ("cap", "floor"):
            value = squeeze((r.get("limit") or {}).get("value") or r["params"].get("value") or "")
            text = squeeze(source)
            ends = [m.end() for m in re.finditer(re.escape(value), text)] if value else []
            if ends and all(re.match(_BOUND, text[e:]) for e in ends) or not value and "단계별" in text:
                note("bound_is_no_limit", r)
                _as_text(got, r, "kept as text: the bound of a case or tier is no ceiling")
                continue
            if _CARRIED_OVER.search(source):
                note("carried_over_is_no_limit", r)
                _as_text(got, r, "kept as text: what is carried to the next year limits nothing paid now")
                continue
        if r["kind"] == "exclusion" and _CARRIED_OVER.search(source):
            note("carried_over_is_no_limit", r)
            _as_text(got, r, "kept as text: what is carried to the next year limits nothing paid now")
            continue
        if r["kind"] == "exclusion" and _NO_COUNT.search(source) and not _EXCLUDES.search(source) \
                and any(x is not r and x["source"] == source and x["kind"].startswith("repeat_") for x in got["rules"]):
            note("count_scope_is_no_exclusion", r)
            gone.append(r)
            continue
        if r["kind"] == "heaviest" and (one := _ONE_ACT.search(source)) \
                and not _SEVERAL_ACTS.search(_ONE_ACT.sub(" ", source)):
            r["scope"] = "one violation, several criteria"
            if not any(_ONE_ACT.search(c.get("text", "")) for c in r.get("conditions") or []):
                end = re.search(r"(?:경우|때|하면)", source[one.end():])
                if end:
                    r["conditions"] = [{"mark": "", "text": source[one.start():one.end() + end.end()], "of": "inline"},
                                       *(r.get("conditions") or [])]
            note("one_act_is_not_several", r)
        if r["kind"] == "base_amount":
            said = squeeze(str(r["params"].get("of") or "") + " " + str(r["params"].get("basis") or ""))
            keep = [c for c in r.get("conditions") or []
                    if re.search(r"경우|때", c.get("text", "")) or c.get("of") == "items"
                    or not (squeeze(re.sub(r"(?:은|는)$", "", c.get("text", "").strip(" ,."))) in said
                            or _SUBJECT_ONLY.fullmatch(c.get("text", "").strip(" ,.")))]
            if len(keep) < len(r.get("conditions") or []):
                r["conditions"] = keep
                note("subject_is_no_condition", r)
        for c in list(r.get("conditions") or []):
            if c.get("of") in ("items", "deleted") or squeeze(c.get("text", "")) != squeeze(source):
                continue
            if m := _CURE.match(source):
                parts = [m["a"].removeprefix("다만, "), m["b"]]
            elif m := _CASE_ONLY.match(source):
                parts = [m["a"]]
            else:
                continue
            if parts == [c["text"]]:
                continue
            at = r["conditions"].index(c)
            r["conditions"][at:at + 1] = [{**c, "text": x} for x in parts]
            note("condition_is_the_case", r)
        # an exemption the authority may give is kept with the reduction or exclusion of its sentence
        if _MAY_WAIVE.search(source) and not re.search(r"면제할 수 없", source) and r["kind"] in ("reduction", "exclusion"):
            if r["kind"] == "exclusion" and not re.search(r"제외|적용하지 (?:아니|않)", source):
                r["modality"] = "may"
            elif r["kind"] == "exclusion":
                continue
            if r["params"].get("waiver") != "allowed":
                r["params"]["waiver"] = "allowed"
                note("may_exempt", r)
    for r in got["rules"]:
        _rejoin(r, note)
    seen: list[str] = []
    for r in got["rules"]:
        if r["kind"] == "reference" and r["params"].get("ref") == "법":
            note("the_act_is_no_reference", r)
            gone.append(r)
            continue
        same = json.dumps([r.get(k) for k in ("kind", "modality", "scope", "params", "conditions", "unless", "limit",
                                               "applies_to", "items", "path", "where", "source", "unparsed")],
                          ensure_ascii=False, sort_keys=True)
        if same in seen:
            note("read_twice", r)
            gone.append(r)
        seen.append(same)
    if gone:
        _without(got, gone)
    # "… 그 중 무거운 처분만 적용하고 합산·가중하여 처분하지 않는다": every raise and sum of the annex has the exception
    for alone in [r for r in got["rules"] if r["kind"] == "heaviest" and r["params"].get("alone")]:
        for c in alone.get("conditions") or []:
            for r in got["rules"]:
                if r["kind"] not in ("aggravation", "sum_of_several") or r["source"] == alone["source"] \
                        or not (str(r.get("scope") or "").startswith("several")
                                or r["params"].get("object") == "heaviest standard"):
                    continue
                if not any(x.get("text") == c["text"] for x in r.get("unless") or []):
                    r["unless"] = [*(r.get("unless") or []), {"mark": "", "text": c["text"], "of": "inline"}]
                    note("never_added_or_raised", r)


# ---- the items a record holds for, typed ---------------------------------------------------------------------------
_HO = r"제 ?\d+호(?:의 ?\d+)?"
_ITEM = r"(?:(?:" + _HO + r"|같은 ?호)(?: ?[가-힣]목)?(?:\d+\))*|[가-힣]목(?:\d+\))*|\d+\))"
_ITEM_LIST = (r"(?:위 표 (?:중 )?|위 표의 )?" + _ITEM + r"(?:(?:까지)?(?: ?[ㆍ·,] ?| 및 | 또는 |부터 |와 |과 )(?:위 표의? )?" + _ITEM + r")*(?:까지)?")
# the grammatical places where the items are what the rule holds for; "…에 따라 감경하여" only points at them
_HOLDS_FOR = re.compile(
    r"(?<!비고 )(?P<items>" + _ITEM_LIST + r")(?:"
    r"(?:의 (?:개별 ?기준|규정))?(?:에 ?(?:따른|해당하는)|의) (?:각각의 )?(?=위반 ?행위|처분(?! ?기준을 (?:적용|따))|영업 ?정지|과태료|과징금|"
    r"효력 ?정지|지급 ?제한|도시철도채권)"
    r"|의 (?=위반 ?행위의? (?:횟수|차수))|의 (?=기준은 적용하지)|의 (?=영업 ?정지 기간은)"
    r"| 각 목에 (?=해당하는 위반 ?행위)|의 (?=과태료 부과 ?기준에 해당하는)"
    r"|의 규정에 따른 (?=처분 ?기준의 \d+분의)|에 ?따라 부과할 (?=과태료|과징금))")
_PIECE = re.compile(r"(?:(?P<ho>" + _HO + r"|같은 ?호) ?)?(?:(?P<mok>[가-힣])목)?(?P<subs>(?:\d+\))*)")


def typed_items(words: str) -> list[dict] | None:
    """"제2호가목부터 다목까지 및 마목1)" as [{under, from, to}, {under, mark, sub}]; None if a part is not understood.
    `under` is the heading the marks stand under as the words state it ("" where they state none)."""
    text = words.strip()
    table = bool(re.match(r"위 표", text))
    under = "위 표" if table else ""
    text = re.sub(r"위 표(?: 중|의)? ?", "", text)
    text = re.sub(r"(?:의)? ?(?:개별 ?기준|규정)$|까지(?:의)?$| 각 목$", "", text)
    out: list[dict] = []
    ranged = False
    if m := re.fullmatch(r"(?:(" + _HO + r") ?)?([가-힣])목(\d+\))부터 (\d+\))", text):     # "나목1)부터 5)까지"
        return [{"under": m[1] or under, "mark": m[2], "sub_from": m[3], "sub_to": m[4]}]
    for piece in re.split(r"( ?[ㆍ·,] ?| 및 | 또는 |부터 |와 |과 )", text):
        if piece == "부터 ":
            ranged = True
            continue
        if not piece or re.fullmatch(r" ?[ㆍ·,] ?| 및 | 또는 |와 |과 ", piece):
            continue
        m = _PIECE.fullmatch(piece.strip().removesuffix("까지").strip())
        if not m or not m[0]:
            return None
        ho = m["ho"] and re.sub(r" (?=\d)", "", m["ho"])
        subs = re.findall(r"\d+\)", m["subs"])
        if m["mok"]:
            if ho and not ho.startswith("같은"):
                under = ("위 표 " if table else "") + ho
            entry = {"under": under, "mark": m["mok"]}
        elif ho:
            entry = {"under": "위 표" if table else "", "mark": ho}
        elif subs and out and "sub" in out[-1] and not ranged:        # "나목1)ㆍ2)": one mark, two sub-items
            out[-1]["sub"] += subs
            continue
        else:
            return None
        if subs:
            entry["sub"] = subs
        if ranged:
            if not out or "mark" not in out[-1] or "sub" in out[-1] or subs:
                return None
            first = out.pop()
            entry = {"under": first["under"], "from": first["mark"], "to": entry["mark"]}
            ranged = False
        out.append(entry)
    return out if out and not ranged else None


def _only_item_scope(why: str) -> bool:
    return why.startswith("not held: item_scope") and all(
        p.startswith("item_scope") for p in why.removeprefix("not held: ").split("; "))


def _named_items(source: str) -> set[tuple[str, str]]:
    """{(words, "only" | "except")} of the items a sentence says a rule holds for. Items of another annex ("별표 4
    제1호가목") are not rows of this one; a bracket that gives these items another value, or leaves them out, says the
    rule around it holds for all but them."""
    found = set()
    for m in _HOLDS_FOR.finditer(source):
        before, after = source[:m.start()], source[m.end():]
        # "제2호" alone is the individual standards as a whole, no limit
        if not re.search(r"[가-힣]목|제 ?\d+호", m["items"]) or re.fullmatch(r"제 ?2호|.*목.*(?:및|또는) 제 ?2호", m["items"]) or re.search(r"별표 ?\d*(?:의 ?\d+)? ?$", before) \
                or after.startswith("영업정지 1일"):
            continue
        inside = before.count("(") > before.count(")")
        rest = after.split(")")[0] if inside else after[:40]
        out = inside and not re.search(r"만 ?해당|한정", rest) or re.match(r"[^,.()]{0,20}?(?:은|는) 제외", rest)
        found.add((m["items"], "except" if out else "only"))
    for m in re.finditer(r"(?<![가-힣])(?P<items>" + _ITEM_LIST + r")(?= 외의 위반 ?행위)", source):
        found = {(w, k) for w, k in found if w != m["items"]} | {(m["items"], "except")}
    return found


# ---- two readings of one sentence -----------------------------------------------------------------------------------
def one_reading(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Where a model's replacement and a pattern's read one sentence with the same measure, period and mode but the
    model's `to` is only the end of the pattern's ("업무정지 처분" for "검정업무정지"), the sentence decides: the whole
    word it has is taken."""
    bare = lambda t: re.sub(r" ?처분$", "", str(t)).replace(" ", "")
    patterns = [r for r in got["rules"] if r["kind"] == "replacement" and r["origin"] == "pattern"]
    for r in got["rules"]:
        if r["kind"] != "replacement" or r["origin"] != "model":
            continue
        p, source = r["params"], r["source"].replace(" ", "")
        for other in patterns:
            q = other["params"]
            if other["source"] != r["source"] or any(p.get(k) != q.get(k) for k in ("from", "value", "mode")):
                continue
            short, whole = bare(p.get("to")), bare(q.get("to"))
            if short != whole and whole.endswith(short) and str(p.get("value")).replace(" ", "") + "의" + whole in source:
                p["to"] = q["to"]
                stats["readings.decided_by_the_sentence"] += 1
                log.append({"annex": annex, "outcome": "held", "check": "readings", "detail": q["to"],
                            "text": r["source"]})


# ---- the longer of two measures and the excess of the other ---------------------------------------------------------
_MEASURE = (r"(?:(?:영업|사업)의 (?:전부|일부)|영업|업무|품목류 ?(?:제조)?|품목(?: 또는 품목류)? ?(?:제조|업무)?) ?정지")
_LONGER = re.compile(r"(?P<first>" + _MEASURE + r")(?:처분)? ?기간이 (?P<second>" + _MEASURE
                     + r")(?:처분)? ?기간보다 길거나 같")
_EACH_BY = re.compile(r"처분 ?기간(?:을|를)? ?(?:각각 )?(?P<by>[가-힣]목|\d+\))에 따라 산정")
_AS_FOR = re.compile(r"(?P<first>" + _MEASURE + r")와 1 이상의 (?P<second>" + _MEASURE + r")에 해당하는 때에는 이를 준용")
UNREAD_LONGER = "not read by the calculator: the longer of two measures and the excess of the other"


def two_measures(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"A기간이 B기간보다 길거나 같으면 A처분만 하고, 짧으면 A처분과 (그 초과기간에 대한) B처분을 병과한다", in one sentence
    or in two beside each other: one record per pair of measures. The record is unread until the calculator reads
    the form, so that it refuses instead of adding or taking the heavier."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        text = " ".join(s["text"].split())
        found = _LONGER.search(text)
        if not found:
            continue
        rest, other = text[found.end():], None
        if "짧" not in rest and "그렇지 않은" not in rest:       # the second half stands in the sentence after
            other, after = s, segments[at + 1] if at + 1 < len(segments) else None
            rest = " ".join(after["text"].split()) if after else ""
            if found["first"].replace(" ", "") + "기간이" not in rest.replace(" ", "") or "짧" not in rest:
                continue
            s = after
        if re.search(r"그렇지 않은 경우에는[^.]{0,60}병과", rest):
            shorter = "both_whole"
        elif re.search(r"짧[^.]{0,80}초과 ?(?:하는 )?기간에 대(?:한|해서)", rest):
            shorter = "first_and_excess_of_second"
        elif re.search(r"짧[은을] ?(?:경우|때)에는 " + re.escape(found["first"]) + r"처분과 " +
                       re.escape(found["second"]) + r"처분을 병과", rest):
            shorter = "both_whole"                              # no excess is spoken of: both in full
        else:
            continue
        pairs = [(found["first"], found["second"])]
        if more := _AS_FOR.search(rest):
            pairs.append((more["first"], more["second"]))
        by = _EACH_BY.search(text)
        for first, second in pairs:
            rec = rules._rec("sum_of_several", "must", scope="several violations", mode="longer_and_excess",
                             first=first, second=second, at_least_as_long="first_only", shorter=shorter,
                             **({"each_by": by["by"]} if by else {}))
            rec.update(source=s["text"], path=s["path"], where=s.get("where"), origin="pattern",
                       unparsed=UNREAD_LONGER, **({"with_sentence": other["text"]} if other else {}))
            got["rules"].append(rec)
            stats["forms.longer_and_excess"] += 1
            log.append({"annex": annex, "outcome": "partial", "check": "form", "detail": "longer_and_excess",
                        "text": s["text"]})
        for x in (s, other):
            if x is not None:
                x.update(status="partial", unparsed=x["text"])
        s["rules"] = [*s.get("rules", []), *["sum_of_several"] * len(pairs)]


def type_items(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A record limited to items lists them in `items.list`. One refused only because nothing held the items is held
    to them by a condition of kind "items"."""
    freed: list[dict] = []
    for r in got["rules"]:
        items = dict(r.get("items") or {})
        key = next((k for k in ("only", "except") if items.get(k)), None)
        words = items.get(key) if key else None
        if not words:
            words = next((c["text"] for c in r.get("conditions") or [] if c.get("of") == "items"), None)
            key = "only"
        if not words:
            found = _named_items(r["source"])
            refused = "item_scope" in r.get("unparsed", "")
            if len(found) != 1:
                if refused or found:
                    stats["items.not_typed"] += 1
                continue
            (words, key), = found
        listed = typed_items(words)
        if listed is None:
            stats["items.not_typed"] += 1
            continue
        items.update({key: words, "list": listed})
        r["items"] = items
        stats["items.typed"] += 1
        if _only_item_scope(r.get("unparsed", "")) and key == "only":
            if not any(c.get("of") == "items" for c in r.get("conditions") or []):
                r["conditions"] = [{"mark": "", "text": words, "of": "items"}, *(r.get("conditions") or [])]
            r["unparsed"] = ""
            freed.append(r)
            log.append({"annex": annex, "outcome": "held", "check": "items", "detail": words, "text": r["source"]})
    for r in freed:
        for s in got["segments"]:
            if s["text"] != r["source"] or s["path"] != r.get("path"):
                continue
            left = [x for x in s.get("missing") or [] if x[0] != "item_scope"]
            if not left and not any(x["unparsed"] for x in got["rules"]
                                    if x["source"] == s["text"] and x.get("path") == s["path"]):
                s.update(status="full", unparsed="")
                s.pop("missing", None)
