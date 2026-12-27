# SPDX-License-Identifier: Apache-2.0
"""What a record reaches: the bars and cases that stand beside its sentence. Each step repairs one class of record;
where the source leaves the reach open the record is marked, not widened or narrowed by a guess."""
from __future__ import annotations

import re
from collections import Counter

from . import rules, rules_forms

_sq = lambda t: re.sub(r"\s", "", str(t))


def _held(log: list[dict], stats: Counter, annex: str, check: str, r: dict) -> None:
    stats[f"reach.{check}"] += 1
    log.append({"annex": annex, "outcome": "held", "check": "reach", "detail": check, "text": r["source"]})


def _mark(got: dict, r: dict, why: str) -> None:
    if not r.get("unparsed"):
        r["unparsed"] = "not held: " + why
        rules_forms._partly(got, r, r["kind"])


def _of(got: dict, s: dict) -> list[dict]:
    return [r for r in got["rules"] if r["source"] == s["text"] and r.get("path") == s["path"]]


def _under(got: dict, path: list) -> list[str]:
    return [s["text"] for s in got["segments"] if len(s["path"]) > len(path) and s["path"][:len(path)] == path]


# ---- bars and provisos of a waiver ------------------------------------------------------------------------------------
_ARREARS = re.compile(r"^다만,? ?(?P<m>과태료|과징금)(?:를|을) ?(?:체납|미납)하고 있는")
_NO_WAIVER = re.compile(r"면제(?:할 수 (?:는 )?없|하지 (?:않|아니))")
_NOT_SO = re.compile(r"^다만,? (?P<c>[^.]{5,200}?(?:때|경우))에는 (?:그러하지 (?:아니하다|않다)|그렇지 않다)")
_THAT_ITEM = re.compile(r"^(?P<m>[가-힣])목에도 불구하고[^.]*?" + _NO_WAIVER.pattern)


def bar_waivers(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A proviso belongs to the sentence before it (or to the item it names): every record of that sentence that
    waives or reduces carries it. A proviso that bars only the waiver is an exception of the waiver record; on a record
    that both reduces and waives, `waiver` then says `allowed_except`."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        text = " ".join(s["text"].split())
        arrears, named = _ARREARS.search(text), _THAT_ITEM.search(text)
        only = bool(_NO_WAIVER.search(text)) and not arrears and (text.startswith("다만") or bool(named))
        all_of = None if arrears or only else _NOT_SO.search(text)
        if not (arrears or only or all_of):
            continue
        if named:
            path = [*s["path"][:-1], named["m"] + "."]
            before = [x for x in segments if x["path"] == path]
        else:
            before = [x for x in segments[:at] if x["path"] == s["path"] and not x["text"].startswith("다만")
                      and not x["text"].rstrip(".").endswith("말한다")][-1:]
        targets = [r for x in before for r in _of(got, x)
                   if r["params"].get("waiver") or r["kind"] == "reduction"]
        waivers = [r for r in targets if r["params"].get("waiver")]
        if not waivers:
            continue
        if arrears:
            words = arrears["m"] + ("를" if arrears["m"] == "과태료" else "을") + " 체납하고 있는 위반행위자"
        else:
            words = all_of["c"] if all_of else text
        grounds = _under(got, s["path"]) if named else []
        for r in targets:
            unless = r.get("unless") or []
            if arrears and any("체납" in c["text"] or "미납" in c["text"] for c in unless):
                continue
            if only and r["kind"] != "exclusion":
                if r["params"].get("waiver"):
                    r["params"].update(waiver="allowed_except", waiver_unless=grounds or [words])
                    _held(log, stats, annex, "waiver_barred_in_a_case", r)
                continue
            r["unless"] = [*unless, *({"mark": "", "of": "inline", "text": t} for t in grounds or [words])]
            _held(log, stats, annex, "proviso_of_a_waiver", r)
        for r in _of(got, s):                                   # the bar's own record limits this sentence's record
            to = r.get("applies_to")
            if to is not None and got["rules"][to].get("path") != waivers[0].get("path"):
                r["applies_to"] = next(n for n, x in enumerate(got["rules"]) if x is waivers[0])
    for r in got["rules"]:                                      # one exception once
        if r.get("unless"):
            r["unless"] = list({_sq(c["text"]): c for c in r["unless"]}.values())


# a sentence that reduces and exempts at once: "줄이거나 면제할 수 있다", "감경 또는 면제", "면제하거나 … 경감하여"
_BOTH = re.compile(r"(?:줄이|줄여|감경|경감|감면|가중ㆍ감경)[^.]{0,40}?(?:거나|또는|,)[^.]{0,40}?면제|면제(?:하거나|할 수 있거나)[^.]{0,60}?(?:감경|경감|감면|줄)")


def mark_waivers(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Every record that exempts says whether its sentence also reduces (`waiver_shares` "sentence", else "alone"),
    and whether another sentence of the annex reduces on grounds of its own (`own_grounds`)."""
    listed = lambda r: {_sq(c["text"]) for c in r.get("conditions") or [] if c.get("of") == "listed"}
    for r in got["rules"]:
        if not r["params"].get("waiver"):
            continue
        same = any(x["kind"] == "reduction" and x["source"] == r["source"] and x.get("path") == r.get("path")
                   for x in got["rules"])
        other = any(x["kind"] == "reduction" and x["source"] != r["source"] and listed(x) - listed(r)
                    for x in got["rules"])
        r["params"].update(waiver_shares="sentence" if same or _BOTH.search(r["source"]) else "alone",
                           own_grounds=other)


# a sentence that reduces and exempts at once: "줄이거나 면제할 수 있다", "감경 또는 면제", "면제하거나 … 경감하여"
_BOTH = re.compile(r"(?:줄이|줄여|감경|경감|감면|가중ㆍ감경)[^.]{0,40}?(?:거나|또는|,)[^.]{0,40}?면제|면제(?:하거나|할 수 있거나)[^.]{0,60}?(?:감경|경감|감면|줄)")


def mark_waivers(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Every record that exempts says whether its sentence also reduces (`waiver_shares` "sentence", else "alone"),
    and whether another sentence of the annex reduces on grounds of its own (`own_grounds`)."""
    listed = lambda r: {_sq(c["text"]) for c in r.get("conditions") or [] if c.get("of") == "listed"}
    for r in got["rules"]:
        if not r["params"].get("waiver"):
            continue
        same = any(x["kind"] == "reduction" and x["source"] == r["source"] and x.get("path") == r.get("path")
                   for x in got["rules"])
        other = any(x["kind"] == "reduction" and x["source"] != r["source"] and listed(x) - listed(r)
                    for x in got["rules"])
        r["params"].update(waiver_shares="sentence" if same or _BOTH.search(r["source"]) else "alone",
                           own_grounds=other)


# ---- the exception of a lead reaches the sentences that go on from it --------------------------------------------------
_GOES_ON = re.compile(r"^(?:이 경우|이때|이 때|그 경우)")
_BY_THE_FOLLOWING = re.compile(r"다음의? ?(?:각 (?:목|호)의 )?(?:기준|방법|구분)(?:에 (?:따라|따른))")
_ITEMS_TAIL = re.compile(r"(?:은|는)? ?제외(?:한다|하며|하고|함)?$")
_OF_A_MEASURE = re.compile(r"(?P<m>[가-힣]+제한) ?(?:기준|기간)(?:은|는)?(?: 제외한다)?$")


def _lead_of(segments: list[dict], at: int) -> tuple[list[dict], dict | None]:
    """(the leads the sentence goes on from, the sentence before a proviso that stands between)."""
    s = segments[at]
    if _GOES_ON.match(s["text"]):
        for n in range(at - 1, -1, -1):
            x = segments[n]
            if x["path"] != s["path"]:
                break
            if _GOES_ON.match(x["text"]):
                continue
            earlier = segments[n - 1] if n and segments[n - 1]["path"] == s["path"] else None
            return [x], earlier if x["text"].startswith("다만") else None
        return [], None
    return [x for x in segments[:at] if len(s["path"]) > len(x["path"]) and s["path"][:len(x["path"])] == x["path"]
            and _BY_THE_FOLLOWING.search(x["text"])], None


def _excepted(got: dict, lead: dict, up: bool) -> tuple[list[str], dict | None]:
    """(what the lead excepts from a raise (`up`) or a reduction, its `items` with an exception)."""
    same = [r for r in _of(got, lead) if r["kind"] in ("reduction", "aggravation") and _raises(r) == up]
    if same:
        words = [c["text"] for r in same for c in r.get("unless") or []]
        items = next((r["items"] for r in same if (r.get("items") or {}).get("except")), None)
        return list(dict.fromkeys(words)), items
    words = []                                       # no record of the lead: the brackets of its sentence
    for m in rules.RE_EXCEPT.finditer(lead["text"]):
        before = lead["text"][:m.start()].rstrip()
        if before.endswith("가중") and not up or re.search(r"(?:감경|경감|감면)$", before) and up:
            continue
        words.append(re.sub(r"(경우)에는$", r"\1", m["x"].strip()))
    return words, None


def inherit_exception(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…처분(제2호가목은 제외한다)을 감경할 수 있다. 이 경우 …": the sentence that goes on says how much, under the
    lead's exception. An exception of one measure does not reach a sentence about another; where the words leave
    that open the record is marked."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        here = [r for r in _of(got, s) if r["kind"] in ("reduction", "aggravation", "replacement")]
        if not here:
            continue
        leads, earlier = _lead_of(segments, at)
        for r in here:
            up = _raises(r)
            if earlier is not None and _excepted(got, earlier, up) != ([], None):
                _mark(got, r, "whether the exception of the sentence before the proviso reaches this one is open")
                _held(log, stats, annex, "exception_of_the_lead_open", r)
            for lead in leads:
                words, items = _excepted(got, lead, up)
                have = {_sq(c["text"]) for c in r.get("unless") or []}
                gained = []
                for w in words:
                    measure = _OF_A_MEASURE.search(w)
                    if measure and measure["m"] not in s["text"]:
                        if re.search(r"그 (?:처분|기준|기간)", s["text"]):
                            _mark(got, r, "whether the lead's exception reaches this sentence is open: " + w)
                            _held(log, stats, annex, "exception_of_the_lead_open", r)
                        continue
                    if _sq(w) not in have:
                        gained.append(w)
                if gained:
                    r["unless"] = [*(r.get("unless") or []), *({"mark": "", "text": w, "of": "inline"} for w in gained)]
                mine = r.get("items") or {}
                took = bool(gained)
                if items and not any(_OF_A_MEASURE.search(w) for w in words) and mine.get("except") != items["except"]:
                    if mine.get("only") or mine.get("except"):
                        _mark(got, r, "the items of this sentence and the lead's exception " + items["except"])
                        _held(log, stats, annex, "exception_of_the_lead_open", r)
                    else:
                        r["items"] = {k: ([dict(e) for e in v] if k == "list" else v) for k, v in items.items()}
                        took = True
                if took:
                    _held(log, stats, annex, "exception_of_the_lead", r)


def bare_item_exception(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"제2호(가목 및 라목은 제외한다)": an exception that was kept with its closing words names the items alone."""
    for r in got["rules"]:
        if r["kind"] not in ("reduction", "aggravation", "replacement"):
            continue
        for c in r.get("unless") or []:
            words = _ITEMS_TAIL.sub("", c["text"]).strip()
            if words == c["text"] or not re.fullmatch(rules.ITEMS, words) or not rules.RE_NAMES_ITEM.search(words):
                continue
            m = re.search(r"(제\d+호)(?:의)?(?: ?개별 ?기준)? ?[(\[]\s*" + re.escape(words), r["source"])
            c["text"] = (m[1] if m and not words.startswith("제") else "") + words
            if c["text"].startswith("제") and not r.get("items"):
                r["items"] = {"except": c["text"]}
            _held(log, stats, annex, "bare_item_exception", r)


# ---- what the sentences under a lead take from it ---------------------------------------------------------------------
_NOT_FOUND = "다음의 기준에 따라 / the listed grounds were not found"


def carry_lead_case(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…특별한 사유가 있다고 인정될 때는 처분을 다음의 기준에 따라 낮출 수 있다. 1) …": the items say how much in the
    lead's case. The lead's record was marked for a list of grounds it does not have where every item under it is read."""
    segments = got["segments"]
    for s in segments:
        if not _BY_THE_FOLLOWING.search(s["text"]):
            continue
        leads = [r for r in _of(got, s) if r["kind"] in ("reduction", "aggravation")]
        under = [x for x in segments if len(x["path"]) > len(s["path"]) and x["path"][:len(s["path"])] == s["path"]]
        below = [r for x in under for r in _of(got, x) if r["kind"] in ("reduction", "aggravation", "replacement")]
        for r in below:
            lead = next((d for d in leads if _raises(d) == _raises(r)), None)
            if lead is None:
                continue
            have = {_sq(c["text"]) for c in r.get("conditions") or []}
            gained = [{**c, "of": "carried"} for c in lead.get("conditions") or []
                      if c.get("of") == "inline" and _sq(c["text"]) not in have]
            if gained:
                r["conditions"] = [*(r.get("conditions") or []), *gained]
                _held(log, stats, annex, "case_of_the_lead", r)
        if below and all(x.get("status") == "full" for x in under):
            for r in leads:
                if r.get("unparsed") == _NOT_FOUND:
                    r["unparsed"] = ""
                    r["params"].setdefault("mode", "unstated")
                    _held(log, stats, annex, "the_items_say_how_much", r)


# ---- a bracket after "가중하거나 감경" --------------------------------------------------------------------------------
_RAISE_OR_LOWER = re.compile(r"가중하거나 (?:감경|경감)[(\[](?P<x>[^()\[\]]*?)(?:은|는)? ?제외")


def raise_left_open(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"가중하거나 감경(…은 제외한다)할 수 있다": the bracket may cover the raise too. The raise is not applied
    silently."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        leads = [s, *_lead_of(segments, at)[0]]
        m = next((m for x in leads if (m := _RAISE_OR_LOWER.search(x["text"]))), None)
        if not m:
            continue
        for r in _of(got, s):
            if r["kind"] == "aggravation":
                _mark(got, r, "whether the bracket covers the raise too is open: " + m["x"])
                _held(log, stats, annex, "raise_left_open", r)


# ---- a proviso under a lead that bars those in arrears ----------------------------------------------------------------
_NOT_IN_ARREARS = re.compile(r"(?:체납|미납)하고 있지 (?:않|아니)")


def arrears_left_open(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…체납하고 있지 않은 경우에는 …줄일 수 있다. 다만, 7)에 해당하는 경우에는 …줄여야 한다.": the proviso does not
    say whether it too is only for those not in arrears."""
    segments = got["segments"]
    for before, s in zip(segments, segments[1:]):
        if not (s["text"].startswith("다만") and before["path"] == s["path"] and _NOT_IN_ARREARS.search(before["text"])):
            continue
        for r in _of(got, s):
            if r["kind"] == "reduction":
                _mark(got, r, "whether the lead's arrears bar reaches this proviso is open")
                _held(log, stats, annex, "arrears_left_open", r)


# ---- an exception of one of two measures ------------------------------------------------------------------------------
def one_measure(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"지급제한 기준(제2호가목은 제외한다) 또는 등록제한 기간의 2분의 1 범위에서": the named items are excepted from the
    first measure only, so the record does not except them. A record holds one measure's exception nowhere else: it is
    kept in `except_of_measure` and the record is marked."""
    for r in got["rules"]:
        for c in r.get("unless") or []:
            m = _OF_A_MEASURE.search(c["text"])
            if not m or not re.search(re.escape(c["text"]) + r"[^)\]]{0,6}[)\]] ?또는 [가-힣]+제한", r["source"]):
                continue
            items = r.pop("items", None) or {}
            r["except_of_measure"] = {"measure": m["m"], "words": c["text"],
                                      **({"items": items["except"], "list": items.get("list") or []}
                                         if items.get("except") else {})}
            r["unless"] = [x for x in r["unless"] if x is not c]
            r["unparsed"] = f"not held: the exception holds for the {m['m']} measure only: {c['text']}"
            rules_forms._partly(got, r, r["kind"])
            _held(log, stats, annex, "exception_of_one_measure", r)
            break


# ---- a reference takes no grounds -------------------------------------------------------------------------------------
def reference_without_grounds(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """The grounds listed under a sentence belong to its raise or reduction, not to the record of what it refers to."""
    for r in got["rules"]:
        if r["kind"] != "reference" or not any(c.get("of") == "listed" for c in r.get("conditions") or []):
            continue
        r["conditions"] = [c for c in r["conditions"] if c.get("of") not in ("listed", "unread")]
        if not any(x["kind"] in ("reduction", "aggravation") and x["source"] == r["source"] for x in got["rules"]):
            _mark(got, r, "the listed grounds under the sentence belong to no rule")
        _held(log, stats, annex, "reference_without_grounds", r)


# ---- a sentence that only exempts -------------------------------------------------------------------------------------
_LOWERS = re.compile(r"감경|감면|경감|줄이|줄여|줄일|낮|가볍|감액|감하")


def exemption_alone(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"수수료를 면제할 수 있다" lowers nothing by part: its record is an exemption, not a reduction."""
    for r in got["rules"]:
        if r["kind"] == "reduction" and r["params"].get("waiver") and not _LOWERS.search(r["source"]):
            r["kind"] = "exclusion"
            r["params"]["what"] = "excluded"
            _held(log, stats, annex, "exemption_alone", r)


# ---- the case of the clause before is not the sum's --------------------------------------------------------------------
_HEAVIEST_CLAUSE = re.compile(r"(?:중한|무거운)[^.]{0,60}?(?:부과하고|따르고|하며),")


def sum_case(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…하나의 행위가 …에는 가장 중한 과태료를 부과하고, …경합하는 경우에는 …각각 부과한다": the case of the
    first clause is the heaviest rule's."""
    for r in got["rules"]:
        if r["kind"] != "sum_of_several" or not (m := _HEAVIEST_CLAUSE.search(r["source"])):
            continue
        where = [(r["source"].find(c["text"]), c) for c in r.get("conditions") or [] if c.get("of") == "inline"]
        before = [c for at, c in where if 0 <= at < m.start()]
        if before and any(at >= m.end() for at, _ in where):
            r["conditions"] = [c for c in r["conditions"] if c not in before]
            _held(log, stats, annex, "case_of_the_clause_before", r)


# ---- the case a sentence opens with -----------------------------------------------------------------------------------
_OPENS_ONE = re.compile(r"^(?:다만,? )?(?:[가-힣]목 (?:외에 )?)?(?P<c>(?:하나의|1개의|1의|한 개의) [^.]{0,80}?(?:경우|때|하면))")


def carry_case(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"하나의 행위로 둘 이상의 위반행위가 발생한 경우 …": the rule is for that case, and its records say so."""
    for r in got["rules"]:
        if r["kind"] not in ("heaviest", "aggravation", "sum_of_several"):
            continue
        m = _OPENS_ONE.search(" ".join(r["source"].split()))
        if not m or any(re.search(r"하나의|1개의|1의|한 개의", c["text"]) for c in r.get("conditions") or []):
            continue
        r["conditions"] = [{"mark": "", "text": m["c"], "of": "inline"}, *(r.get("conditions") or [])]
        _held(log, stats, annex, "opening_case", r)


# ---- "이 경우" goes on under the same listed grounds -------------------------------------------------------------------
def _raises(r: dict) -> bool:
    return r["kind"] == "aggravation" or r["params"].get("direction") == "heavier"


_OF_A_DISPOSITION = re.compile(r"(?:정지|제한|취소|폐쇄|말소|경고)(?:의|인| 처분의)? ?경우|(?:경감|감경)하는 경우")


def carry_grounds(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…다음의 어느 하나에 해당하는 경우에는 감경할 수 있다. 이 경우 …": the sentence after says how much under the
    same grounds, so its records list them too."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        if not s["text"].startswith(("이 경우", "다만")):
            continue
        donors: list[dict] = []
        for x in reversed(segments[:at]):
            if x["path"] != s["path"]:
                break
            donors = [r for r in _of(got, x) if r["kind"] in ("reduction", "aggravation")
                      and any(c.get("of") == "listed" for c in r.get("conditions") or [])]
            if donors or not x["text"].startswith(("이 경우", "다만")):
                break
        for r in _of(got, s):
            if r["kind"] not in ("reduction", "aggravation", "replacement") \
                    or any(c.get("of") == "listed" for c in r.get("conditions") or []):
                continue
            # a proviso goes on under the same grounds only where its case says which disposition it is about
            if s["text"].startswith("다만") and not all(_OF_A_DISPOSITION.search(c["text"])
                                                       for c in r.get("conditions") or [] if c.get("of") == "inline"):
                continue
            donor = next((d for d in donors if _raises(d) == _raises(r)), None)
            if donor is None:
                continue
            have = {_sq(c["text"]) for c in r.get("conditions") or []}
            r["conditions"] = [*(r.get("conditions") or []), *(
                dict(c) for c in donor["conditions"] if c.get("of") in ("listed", "unread") and _sq(c["text"]) not in have)]
            if "listed item" in donor.get("unparsed", "") or any(c.get("of") == "unread" for c in donor["conditions"]):
                _mark(got, r, "a listed item of the grounds was not read")
            _held(log, stats, annex, "grounds_of_the_sentence_before", r)


# ---- grounds under a heading of their own -----------------------------------------------------------------------------
_HEADING = re.compile(r"(?:[가-힣]\)|\d+\)|\d+\.|[가-힣]\.|\(\d+\)|[①-⑮]|:)"
                      r"(?P<h>(?:가중|감경|경감|감면)(?:처분)?(?:사유|사항|기준|요소))")
_LABELLED = re.compile(r"^(?:\d+\) ?)?(?P<h>가중|감경|경감|감면) ?(?:사유|사항)")
# a heading that was listed as if it were a ground: "효력정지기간을 늘려서 처분할 수 있는 경우"
_AS_GROUND = re.compile(r"^[^.]{0,40}?(?:(?P<up>늘려서|가중하여)|(?P<down>줄여서|감경하여|감경할|감경하거나 면제할|면제할))"
                        r"[^.]{0,20}?수 있는 경우$")


def _sides(c: str, source: str, blob: str) -> set[bool]:
    """{True: stands under a heading that raises, False: that lowers} for each place the ground stands."""
    if m := _LABELLED.match(c):
        return {m["h"] == "가중"}
    start = max(blob.find(_sq(source)[:40]), 0)
    heads = [(m.start(), m["h"].startswith("가중")) for m in _HEADING.finditer(blob, start)]
    found, at = set(), blob.find(_sq(c), start)
    while at >= 0:
        before = [up for where, up in heads if where < at]
        if before:
            found.add(before[-1])
        at = blob.find(_sq(c), at + 1)
    return found


def split_grounds(annex: str, got: dict, record: dict, stats: Counter, log: list[dict]) -> None:
    """Grounds to raise and grounds to lower, each under its heading, stay apart; a waiver keeps only the grounds
    that allow one."""
    blob = _sq(" ".join(str(e.get("text", "") if isinstance(e, dict) else e)
                        for key in ("general_rules", "notes") for e in record.get(key) or []))
    segments = got["segments"]
    for r in got["rules"]:
        if r["kind"] not in ("reduction", "aggravation", "replacement", "exclusion"):
            continue
        listed = [c for c in r.get("conditions") or [] if c.get("of") == "listed"]
        if not listed:
            continue
        drop: set[str] = set()
        texts = {c["text"] for c in listed}
        headings = {x["text"]: (m, set(_under(got, x["path"]))) for x in segments
                    if (m := _AS_GROUND.match(x["text"])) and (x["text"] in texts or texts & set(_under(got, x["path"])))}
        if r["kind"] != "exclusion":
            up = _raises(r)
            sides = {c["text"]: _sides(c["text"], r["source"], blob) for c in listed}
            if set().union(set(), *sides.values()) == {True, False}:
                drop |= {t for t, x in sides.items() if x == {not up}}
        no_waiver: set[str] = set()
        for text, (m, below) in headings.items():
            drop.add(text)
            if r["kind"] != "exclusion" and bool(m["up"]) != _raises(r):
                drop |= below
            if not m["up"] and "면제" not in text:
                no_waiver |= below | {text}
        if r["params"].get("waiver") and no_waiver:
            if r["kind"] == "exclusion":
                drop |= no_waiver
            else:
                r["params"].update(waiver="allowed_for_some_grounds",
                                   waiver_grounds=[c["text"] for c in listed if c["text"] not in no_waiver | drop])
                _held(log, stats, annex, "waiver_for_some_grounds", r)
        if drop & {c["text"] for c in listed}:
            r["conditions"] = [c for c in r["conditions"] if c.get("of") != "listed" or c["text"] not in drop]
            _held(log, stats, annex, "grounds_of_the_other_heading", r)
            if not any(c.get("of") == "listed" for c in r["conditions"]):
                _mark(got, r, "no listed ground stands under the heading of this rule")
        if r["params"].get("waiver") and any(re.search(r"(?:감경|경감)할 필요", c["text"]) and "면제" not in c["text"]
                                             for c in r["conditions"]):
            r["note"] = "a listed ground speaks of a reduction only; whether it also allows the waiver is open"


# ---- one rule's grounds on another --------------------------------------------------------------------------------------
def off_other_rule(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A sentence that first says how several violations are added up and then lists cases for a raise: the cases are
    the raise's. A heaviest rule in brackets for one listed ground is not held for all of them."""
    for r in got["rules"]:
        if r["kind"] not in ("sum_of_several", "heaviest"):
            continue
        source = r["source"]
        listed = [c for c in r.get("conditions") or [] if c.get("of") == "listed"]
        if not listed:
            continue
        summed, cases = re.search(r"더하여|합산", source), source.find("다음의 어느 하나")
        if summed and cases > summed.start():
            r["conditions"] = [c for c in r["conditions"] if c.get("of") != "listed" and "다음의" not in c["text"]]
            _held(log, stats, annex, "grounds_of_the_raise", r)
        elif re.search(r"\[\d+\)의 경우에는[^\]]*(?:많은|무거운)", source):
            _mark(got, r, "grounds: the rule in brackets is for one listed ground")
            _held(log, stats, annex, "grounds_of_one_case", r)


# ---- "up to" read as "exactly" ----------------------------------------------------------------------------------------
def up_to(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        p = r["params"]
        if r["kind"] not in ("aggravation", "reduction") or p.get("mode") != "exact":
            continue
        top, _, part = str(p.get("fraction") or "").partition("/")
        figure = f"{part}분의 ?{top}" if part else re.escape(str(p.get("value") or ""))
        if figure and re.search(figure + r"(?:까지| ?(?:의 )?범위)[^.]{0,20}?(?:가중|감경|경감|늘|줄)", r["source"]) \
                or r["kind"] == "aggravation" and re.search(r"합산한 (?:기간|금액)까지 가중", r["source"]):
            p["mode"] = "up_to"
            _held(log, stats, annex, "up_to", r)


# ---- items read from words that do not limit the record ---------------------------------------------------------------
def mend_items(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        items = r.get("items") or {}
        only, out = items.get("only"), items.get("except")
        conditions = r.get("conditions") or []
        source = r["source"]
        if only == "항목" or only and r["kind"] == "repeat_window" \
                and re.search(r"적용하되, ?" + re.escape(only) + r"에 따른", source):
            # "같은 항목의 위반행위" names no item; an item named only by the second clause does not limit the window
            r.pop("items")
            r["conditions"] = [c for c in conditions if not (c.get("of") == "items" and c["text"] == only)]
            _held(log, stats, annex, "no_item_limit", r)
        elif out and any(out in c["text"] and not re.search(r"외의|제외", c["text"]) for c in conditions):
            # the record of the case in brackets holds for those items, not for all but them
            items["only"] = items.pop("except")
            _held(log, stats, annex, "items_of_the_case", r)


# ---- another minimum in brackets --------------------------------------------------------------------------------------
_OTHER_MINIMUM = re.compile(r"(?P<a>\d+개월) 이상\[(?P<who>[^\[\]]+?)(?P<b>\d+개월) 이상\]")


def bracket_minimum(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"3개월 이상[…까지는 4개월 이상]의 정지처분으로": two minimums; a record that takes the bracket for its case
    would narrow the replacement to those items."""
    for s in got["segments"]:
        if not (m := _OTHER_MINIMUM.search(s["text"])):
            continue
        same = [r for r in _of(got, s) if r["kind"] == "replacement"]
        if not same:
            continue
        for r in same:
            r["unparsed"] = f"not held: two minimums, {m['a']} and in brackets {m['b']}: {m['who'].strip()}"
        first, rest = same[0], same[1:]
        first["conditions"] = [c for c in first.get("conditions") or [] if c["text"] not in m["who"] + m["b"]]
        rules_forms._without(got, rest)
        _held(log, stats, annex, "two_minimums", first)


# ---- a bar on reducing read as an exemption ---------------------------------------------------------------------------
_NOT_REDUCED = re.compile(r"(?:줄이지|감경하지|경감하지) ?(?:않|아니)")
_SOME_ONLY = re.compile(r"추가로 (?:감경|경감)|(?:[가-힣]목|제\d+호)에 따라 (?:줄이지|감경하지)")


def no_reduction(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        if r["kind"] != "exclusion" or r["params"].get("what") != "excluded" or not _NOT_REDUCED.search(r["source"]):
            continue
        r["params"]["what"] = "no reduction"
        _held(log, stats, annex, "a_bar_on_reducing", r)
        if _SOME_ONLY.search(r["source"]):
            _mark(got, r, "only the reductions the sentence names are barred")


# ---- an amount that is another period ---------------------------------------------------------------------------------
_TAKEN_OFF = re.compile(r"그 (?:제한|처분|정지)? ?기간(?:만큼)?을 (?:감경|차감|공제|뺀)")


def deducted_period(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        if r["kind"] == "reduction" and not r.get("unparsed") and _TAKEN_OFF.search(r["source"]) \
                and not any(r["params"].get(k) for k in ("fraction", "value", "money")):
            _mark(got, r, "the amount taken off is another period")
            _held(log, stats, annex, "amount_is_another_period", r)


# ---- two standards referred to ----------------------------------------------------------------------------------------
_APPLIED = re.compile(r"에 대해서는 (?P<w>[^.\"“”]+? 및 [^.\"“”]+?)의 처분 ?기준을 적용한다")


def both_referred(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"…에 대해서는 영 제5조제1항 전단 및 별표 1 제2호머목의 처분기준을 적용한다": both are referred to."""
    for r in got["rules"]:
        if r["kind"] == "reference" and (m := _APPLIED.search(r["source"])) and r["params"].get("ref") != m["w"]:
            r["params"]["ref"] = m["w"]
            _held(log, stats, annex, "both_referred", r)


# ---- an amount per ground under a power -------------------------------------------------------------------------------
def say_why_may(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        if r["params"].get("mode") == "per_ground" and r["modality"] == "may" and "수 있" not in r["source"] \
                and re.search(r"(?:감경|가중)(?:\([^()]*\))?한다", r["source"]):
            r["note"] = ("the sentence ends in 한다 and states the amount of each ground; may, because the sentence "
                         "over it says that raising or reducing is a power (수 있다)")


STEPS = (bar_waivers, exemption_alone, bare_item_exception, inherit_exception, carry_lead_case, raise_left_open,
         arrears_left_open, one_measure, reference_without_grounds, mark_waivers, carry_case, sum_case, carry_grounds, off_other_rule, up_to, mend_items, bracket_minimum, no_reduction,
         deducted_period, both_referred, say_why_may)


# ---- cases joined by "or" -------------------------------------------------------------------------------------------
_OPEN_OR = re.compile(r"(?:거나|(?:경우|때) ?(?:와|또는|혹은))$")
_OF_A_HO = re.compile(r"^(?P<ho>제\d+호)에 따른 ")


def _join(a: str, b: str, texts: list[str]) -> str:
    """How two conditions of a sentence are joined: "or", "list" (a comma), "open" (an "or" whose other side is not
    where the next condition begins) or "" (all must hold, or unrelated)."""
    for text in texts:
        at = text.find(a)
        to = text.find(b, at + len(a)) if at >= 0 else -1
        if to < 0:
            continue
        gap, tail = text[at + len(a):to].strip(), a.rstrip(" ,.")
        bare = gap.strip(" ,ㆍ")
        if bare in ("또는", "혹은") and re.search(r"(?:경우|때|거나)$", tail) or not bare and _OPEN_OR.search(tail) \
                or bare in ("와", "과") and re.search(r"(?:경우|때)$", tail):
            return "or"
        if re.search(r"(?:거나|또는|혹은)$", tail) or re.match(r"(?:또는|혹은)\b", bare) or re.search(r"이나$", tail):
            return "open"
        return "list" if not bare and ("," in gap or a.endswith(",")) else ""
    return ""


def _groups(plain: list[dict], texts: list[str]) -> tuple[list[list[dict]], bool]:
    """(runs of conditions any one of which suffices, whether a join is left open)."""
    joins = [_join(x["text"], y["text"], texts) for x, y in zip(plain, plain[1:])]
    for n in range(len(joins) - 1, -1, -1):              # "A, B, 그 밖에 …": the commas of a list that ends so
        if joins[n] == "list" and (plain[n + 1]["text"].startswith("그 밖에") or joins[n + 1:n + 2] == ["or"]):
            joins[n] = "or"
    groups, run = [], [plain[0]] if plain else []
    for join, c in zip(joins, plain[1:]):
        if join == "or":
            run.append(c)
            continue
        if len(run) > 1:
            groups.append(run)
        run = [c]
    if len(run) > 1:
        groups.append(run)
    return groups, "open" in joins


def alternatives(annex: str, got: dict, record: dict, stats: Counter, log: list[dict]) -> None:
    """"…경미한 부주의로 인한 경우이거나, …책임 없는 사유로 인한 경우에는": any one suffices, so the cases are listed
    grounds, not conditions that must all hold. A record lists one group of grounds: where it has another, or where
    the other side of an "or" is not found, it is marked. An alternative that names its own 호 ("해당 호에 따른") has
    a record of its own for that row."""
    for r in list(got["rules"]):
        plain = [c for c in r.get("conditions") or [] if c.get("of") in ("inline", "carried") and c.get("text")]
        if len(plain) < 2:
            continue
        groups, left_open = _groups(plain, [r["source"], *(s["text"] for s in got["segments"])])
        if left_open or len(groups) > 1 or groups and any(c.get("of") == "listed" for c in r["conditions"]):
            _mark(got, r, "cases joined by \"or\" are kept as separate conditions")
            _held(log, stats, annex, "alternatives_left_open", r)
            continue
        if not groups:
            continue
        [group] = groups
        rows = [_OF_A_HO.match(c["text"]) for c in group]
        if all(rows) and len({m["ho"] for m in rows}) == len(group) and "해당 호" in r["source"] and not r.get("items"):
            rest = [c for c in r["conditions"] if c not in group]
            made = []
            for c, m in zip(group, rows):
                made.append({**r, "params": dict(r["params"]), "conditions": [dict(c), *(dict(x) for x in rest)],
                             "items": {"only": m["ho"], "list": [{"under": "", "mark": m["ho"]}]}})
            r.update(made[0])
            got["rules"].extend(made[1:])            # at the end: `applies_to` points by position
            _held(log, stats, annex, "alternative_of_its_own_row", r)
            continue
        texts = {c["text"] for c in group}
        r["conditions"] = [{**c, "of": "listed"} if c.get("text") in texts and c.get("of") != "items" else c
                           for c in r["conditions"]]
        _held(log, stats, annex, "alternatives", r)


# ---- what is only weighed is no condition ------------------------------------------------------------------------------
_WEIGHED = re.compile(r"(?:(?!경우|때|인정|로서|아니|않).)*(?:을|를) ?(?:모두 |종합적으로 )?(?:고려|참작)(?:하여|해서),?")


def _in_a_weighed_list(c: str, source: str) -> bool:
    """"A, B, C 등을 고려하여" split into A, B and C: each piece is one of the things weighed."""
    at = source.find(c)
    tail = source[at + len(c):] if at >= 0 else ""
    m = re.search(r"(?:고려|참작)(?:하여|해서)", tail)
    return bool(m) and tail.startswith((",", "(", "을 ", "를 ")) and not re.search(r"(?:고|며|서|여)$", c) \
        and not re.search(r"경우|때|인정|수 ", c + tail[:m.start()])


# "다음 1) 및 2)의 사유를 고려하여": the words point at a list of cases
_A_LIST = re.compile(r"(?:(?<![가-힣])(?:다음|아래)|\d\)(?:부터| ?(?:및|과|와) ?\d\))|[가-힣]목의)[^,]{0,30}?(?:사유|사항|어느 ?하나)")


def weighing(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"위반행위의 동기와 그 결과 등을 고려하여" says what the authority weighs: denying it rules nothing out. It is
    kept in `params.weighed` and is no condition. A phrase that also states a case stays a condition."""
    for r in got["rules"]:
        if r["kind"] == "exclusion":
            continue
        gone = [c for c in r.get("conditions") or [] if c.get("of") in ("inline", "carried")
                and (_WEIGHED.fullmatch(" ".join(c.get("text", "").split()))
                     or _in_a_weighed_list(c.get("text", ""), " ".join(r["source"].split())))]
        if r["kind"] in ("reduction", "aggravation", "replacement") \
                and not any(c.get("of") == "listed" for c in r.get("conditions") or []):
            # the list is not on the record: the words stay, and nothing is computed past them
            if pointing := [c for c in gone if _A_LIST.search(c["text"])]:
                gone = [c for c in gone if c not in pointing]
                _mark(got, r, "the cases the words refer to are not listed")
                _held(log, stats, annex, "list_referred_to_not_listed", r)
        if not gone:
            continue
        r["conditions"] = [c for c in r["conditions"] if c not in gone]
        r["params"] = {**r["params"], "weighed": list(dict.fromkeys(c["text"] for c in gone))}
        _held(log, stats, annex, "weighed", r)


# ---- "다만, 제2호가목 또는 아목에 해당하면 낮출 수 없다" -----------------------------------------------------------------
_ITEM_CASE = re.compile(r"(?P<items>" + rules.ITEMS + r"(?: ?\d\)(?:ㆍ\d\))*)?)"
                        r"(?:에 해당하(?:면|는 (?:경우|때)(?:에는)?)|의 위반 ?행위)")
_ITEM_BAR = re.compile(r"다만,? " + _ITEM_CASE.pattern + r",? (?:낮출|감경할|경감할|줄일) 수 (?:는 )?없다\.?")
_LOWERING = ("reduction", "replacement", "step_replacement", "other")


def _listed_items(words: str, key: str) -> dict | None:
    entries = rules_forms.typed_items(re.sub(r"(?<=목) (?=\d\))", "", words))       # "가목 1)ㆍ2)"
    return {key: words, "list": entries} if entries else None


def item_bars(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A proviso that bars the reduction for items of the annex holds for those rows only: its record says so in
    `items`. Under a lead that goes on in sub-items ("다음의 구분에 따라"), every reduction of the lead and of the
    sub-items leaves those rows out. A proviso that no pattern read gets its record here."""
    segments = got["segments"]
    for at, s in enumerate(segments):
        text = " ".join(s["text"].split())
        lead = segments[at - 1] if at and segments[at - 1]["path"] == s["path"] else None
        if (m := _ITEM_BAR.fullmatch(text)) and not _of(got, s) and lead:
            got["rules"].append({"kind": "exclusion", "modality": "must", "scope": "", "origin": "pattern",
                                 "params": {"what": "no reduction"}, "limit": None, "unparsed": "", "applies_to": None,
                                 "conditions": [{"mark": "", "of": "inline", "text": m["items"]}], "source": s["text"],
                                 "path": s["path"], **{k: s[k] for k in ("where", "slot") if k in s}})
            _held(log, stats, annex, "proviso_of_items_read", got["rules"][-1])
        for r in _of(got, s):
            if r["kind"] != "exclusion" or r["params"].get("what") != "no reduction":
                continue
            cases = [c for c in r.get("conditions") or [] if c.get("of") in ("inline", "items")]
            if len(cases) != 1:
                continue
            words = cases[0]["text"].rstrip(" .")
            if found := _ITEM_CASE.fullmatch(words):
                words = found["items"]
            elif not (m and words == m["items"]):
                continue
            if not (items := _listed_items(words, "only")):
                continue
            r["items"] = items
            r["conditions"] = [{"mark": "", "of": "items", "text": words}]
            _held(log, stats, annex, "proviso_of_items", r)
            if not lead:
                continue
            below = [x for x in segments[at + 1:] if len(x["path"]) > len(s["path"])
                     and x["path"][:len(s["path"])] == s["path"]]
            targets = [t for x in (lead, *below) for t in _of(got, x) if t["kind"] in _LOWERING
                       and (t["kind"] != "other" or re.search(r"낮[추출]|감경|경감|줄[이일]", t["source"]))]
            if targets and r.get("unparsed") == "the sentence it qualifies was not read":
                r["unparsed"] = ""
            if not (_BY_THE_FOLLOWING.search(lead["text"]) and below):
                continue
            for t in targets:
                if (t.get("items") or {}).get("except") == words:
                    continue
                if t.get("items"):
                    _mark(got, t, "the items of this sentence and the lead's exception " + words)
                    _held(log, stats, annex, "exception_of_the_lead_open", t)
                else:
                    t["items"] = _listed_items(words, "except")
                    _held(log, stats, annex, "proviso_of_the_lead", t)


# ---- "…처분을 받은 날부터 3년 이내에 다시 같은 위반행위를 한 경우에는 … 처분을 해야 한다" ------------------------------
_REPEAT_THEN = re.compile(
    r"(?:다만,? )?(?:위반행위에 대하여 )?(?:진료제한 조치를 받은 [^,.]{2,20}[이가] )?(?P<case>(?P<from>업무정지|영업정지|과징금 부과|진료제한 조치)(?: ?처분)?[을를] 받은 날부터 "
    r"(?P<n>\d+)년 이내에 다시 (?:(?P<same>같은 위반행위를) (?:(?:하였거나 (?P<other>[^.]+?한 경우))|한 경우)에는|"
    r"[^.]{0,40}?위반행위를 하면)) "
    r"(?:(?P<to>[가-힣 ]{2,20}?) ?처분을 해야 한다|그 지정을 (?P<cancel>취소)한다)\.?")


def repeat_then(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A repeat within so many years of one disposition brings another one: a replacement that is heavier, under the
    case, and where the annex states no counting window of its own, the window the sentence states."""
    for s in list(got["segments"]):
        m = _REPEAT_THEN.fullmatch(" ".join(s["text"].split()))
        if not m:
            continue
        case = m["case"].removesuffix("에는").strip()
        if m["other"]:                                   # "…를 하였거나 … 위반행위를 한 경우": either case
            cases = [case.split(" 하였거나 ")[0] + " 한 경우", m["other"]]
            conditions = [{"mark": "", "of": "listed", "text": t} for t in cases]
        else:
            conditions = [{"mark": "", "of": "inline", "text": case}]
        source = {"source": s["text"], "path": s["path"], "origin": "pattern", "modality": "must", "scope": "",
                  "limit": None, "unparsed": "", "applies_to": None, **{k: s[k] for k in ("where", "slot") if k in s}}
        new = {"kind": "replacement", **source, "conditions": conditions,
               "params": {"mode": "replace", "from": m["from"].removesuffix(" 부과").removesuffix(" 조치"),
                          "to": "지정취소" if m["cancel"] else m["to"], "direction": "heavier"}}
        old = _of(got, s)
        if any(r["kind"] != "other" for r in old):
            continue
        if old:
            old[0].clear()
            old[0].update(new)
            rules_forms._without(got, old[1:])
        else:
            got["rules"].append(new)
        _held(log, stats, annex, "a_repeat_brings_another_measure", new)
        if m["same"] and not any(r["kind"] == "repeat_window" for r in got["rules"]):
            # the window is that of this repeat: it counts after the disposition the sentence names
            window = {"kind": "repeat_window", **source, "conditions": [{"mark": "", "of": "inline", "text": case}],
                      "params": {"years": m["n"], "same": "same violation"}}
            basis = {"kind": "repeat_count_basis", **source, "conditions": [],
                     "params": {"start": "disposition_received", "end": "violated_again"}}
            got["rules"] += [window, basis]
            _held(log, stats, annex, "a_window_the_repeat_states", window)


# ---- "지정취소의 경우에는 업무정지 6개월로 낮출 수 있다" ------------------------------------------------------------------
_LOWERED_TO = re.compile(r"(?P<from>지정 ?취소|허가 ?취소|등록 ?취소|영업 ?폐쇄)의 경우에는 (?P<to>업무 ?정지|영업 ?정지) (?P<v>\d+개월)로 "
                         r"(?:낮출|감경할|경감할|줄일) 수 있다\.?")


def lowered_to(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    for r in got["rules"]:
        m = r["kind"] == "other" and _LOWERED_TO.fullmatch(" ".join(r["source"].split()))
        if not m:
            continue
        r.update(kind="replacement", modality="may", unparsed="",
                 params={"mode": "exact", "from": m["from"], "to": m["to"], "value": m["v"]})
        _held(log, stats, annex, "a_cancellation_lowered_to_a_suspension", r)


# ---- what concerns one reduction only, and general sentences no pattern read ------------------------------------------
_LIMIT_OF_ITS_OWN = re.compile(r"감경 ?기간은 ?\d+(?:일|개월)을 초과할 수 없다")
_BAR_ON_A_GROUND = re.compile(r"(?:을|를) 사유로 (?:한 )?(?:감경|경감)(?:을)? (?:받을|할) 수 (?:는 )?없다")
_UNREAD_RULES = (
    ("sum_of_several", re.compile(r"(?:제한|정지)[^.]{0,30}(?:기간|일수)[^.]*합산한다\.?$")),
    ("cap", re.compile(r"초과(?:하면|하는 경우에는)[^.]{0,40}(?:개월|년)(?:로|으로) (?:본다|한다)\.?$")),
    ("other", re.compile(r"(?:위반행위를 (?:하면|한 경우에는)|업무를 (?:수행|한) 경우에는)[^.]*(?:제한|정지|취소)한다\.?$")),
)


def one_reduction_only(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """"감경기간은 15일을 초과할 수 없다", "건설업 교육을 사유로 감경을 받을 수 없다": a limit or a bar on the reduction for
    one ground. No record says which reduction that is, so it is marked rather than applied to all."""
    for r in got["rules"]:
        said = " ".join(r["source"].split())
        why = "the limit is on the reduction of its own sentence only" \
            if r["kind"] == "cap" and r.get("applies_to") is None and _LIMIT_OF_ITS_OWN.search(said) else \
            "only the reduction on the ground the sentence names is barred" \
            if r["kind"] == "exclusion" and _BAR_ON_A_GROUND.search(said) else ""
        if why:
            _mark(got, r, why)
            _held(log, stats, annex, "one_reduction_only", r)


def mark_unread_rules(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A sum, a cap on it or another measure that no pattern read and no record states goes on record as unread."""
    for s in got["segments"]:
        if s.get("status") != "none" or _of(got, s):
            continue
        text = " ".join(s["text"].split())
        kind = next((k for k, words in _UNREAD_RULES if words.search(text)), None)
        if not kind:
            continue
        r = {"kind": kind, "modality": "must", "scope": "", "params": {}, "limit": None, "conditions": [],
             "source": s["text"], "path": s["path"], "origin": "mark", "unparsed": s["text"], "applies_to": None,
             **{k: s[k] for k in ("where", "slot") if k in s}}
        got["rules"].append(r)
        _held(log, stats, annex, "unread_rule_marked", r)


# ---- "~인지 여부" under "…을 고려하여" ---------------------------------------------------------------------------------
def matters_weighed(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """A listed item "…인지 여부" under a lead that says what is considered is a matter weighed, not a case one of
    which must hold. Where no listed item beside it names a case, the others are matters too."""
    segments = got["segments"]
    paths = {" ".join(s["text"].split()): s["path"] for s in segments}
    for r in got["rules"]:
        listed = [c for c in r.get("conditions") or [] if c.get("of") == "listed"]
        asked = [c for c in listed if re.search(r"여부\.?$", c["text"])
                 and (path := paths.get(" ".join(c["text"].split())))
                 and any(x["path"] == path[:-1] and "고려" in x["text"] for x in segments)]
        if not asked:
            continue
        if not any(re.search(r"(?:경우|때)(?:\([^()]*\))?\.?$", c["text"]) for c in listed):
            asked = listed
        gone = {c["text"] for c in asked}
        r["conditions"] = [c for c in r["conditions"] if not (c.get("of") == "listed" and c["text"] in gone)]
        r["params"] = {**r["params"], "weighed": list(dict.fromkeys([*r["params"].get("weighed", []), *sorted(gone)]))}
        _held(log, stats, annex, "matters_weighed", r)


# ---- "식품의약품안전처장, … 구청장은 다음의 어느 하나에 해당하는 경우에는" ------------------------------------------------
def actor_in_case(annex: str, got: dict, stats: Counter, log: list[dict]) -> None:
    """Who may reduce is no condition: the actor is taken off the words of the case, and off the record where only
    the announcement of the listed grounds is left."""
    for r in got["rules"]:
        actor = r["params"].get("actor")
        if not actor:
            continue
        listed = any(c.get("of") == "listed" for c in r.get("conditions") or [])
        kept = []
        for c in r.get("conditions") or []:
            text = c.get("text", "")
            rest = next((text[len(actor) + 2:] for p in ("은 ", "는 ") if text.startswith(actor + p)), None)
            if c.get("of") != "inline" or rest is None:
                kept.append(c)
                continue
            if not (listed and rules.RE_BARE_LEAD.fullmatch(rest)):
                kept.append({**c, "text": rest})
            _held(log, stats, annex, "actor_is_no_condition", r)
        r["conditions"] = kept


# ---- what the words of `items` name -----------------------------------------------------------------------------------
_OF_AN_ACT = re.compile(r"제\d+(?:조(?:의\d+)?|항)$")
_ROW_WORDS = re.compile(r"^(?:까지(?:의 규정)?)?(?:의)? ?(?:개별 ?기준|(?:(?:의 규정)?에 ?(?:따른|해당하는) )?위반 ?행위)")
_AMOUNT_WORDS = re.compile(r"^(?:까지(?:의 규정)?)?(?:의 규정)?(?:(?:에 ?따(?:른|라)|에서)(?: ?(?:산정|계산|정)한?)? ?(?:1일당 )?"
                           r"(?:과징금|과태료|부과|금액|영업 ?정지 ?기간|업무 ?정지 ?기간|처분 ?기준|감경|기준)|의 (?:영업|업무)정지 기간은)")
_ROW_MARK = re.compile(r"\s*(?:제 ?(\d+)호|([가-힣])(?=[.)])|(\d+)(?=[.)]))")


def _row_marks(record: dict) -> set[str]:
    return {next(x for x in m.groups() if x) for t in record.get("tables") or [] for c in t.get("cells") or []
            for key in c.get("row_key") or [] if (m := _ROW_MARK.match(str(key)))}


def _general_rule(segments: list[dict], path: list, mok: str) -> bool:
    """Does a general rule with this mark stand beside the sentence's own item?"""
    n = len(path)
    return bool(path) and any(len(x["path"]) >= n and x["path"][:n - 1] == path[:n - 1]
                              and x["path"][n - 1].rstrip(".)") == mok for x in segments)


_A_SECTION = re.compile(r"(?:의)? ?(?:개별 ?기준|과태료 ?부과 ?기준)")


def _sections(segments: list[dict], record: dict) -> set[str]:
    """The numbers of the sections ("2. 개별기준") an annex that titles its tables so is divided into."""
    titled = {m[1] for t in record.get("tables") or []
              if (m := re.match(r"\s*(\d+)\. ?(?:개별|일반|과태료|행정)", t.get("section") or ""))}
    top = {s["path"][0].rstrip(".") for s in segments if s["path"] and re.fullmatch(r"\d+\.", s["path"][0])}
    return titled | top if titled else set()


def items_name(annex: str, got: dict, record: dict, stats: Counter, log: list[dict]) -> None:
    """Each entry of `items.list` says in `names` what it names: a "row" of the table, a "paragraph" of the annex (a
    general rule or a section, which limits no row), or "unsure". An item of an Act ("법 제82조제1항제8호") is no item
    of the annex and is taken out."""
    rows = _row_marks(record)
    paragraphs = {step.rstrip(".") for s in got["segments"] for step in s["path"]}
    divided = _sections(got["segments"], record)
    for r in got["rules"]:
        items = r.get("items") or {}
        key = next((k for k in ("only", "except") if items.get(k)), None)
        if not key or not items.get("list"):
            continue
        words, source = items[key], r["source"]
        # only a list whose every 호 is a section: a list that mixes one with something else stays as it was
        numbers = {m[1] for e in items["list"] if (m := re.match(r"제 ?(\d+)호", e.get("mark") or e.get("from") or ""))}
        sections = divided if numbers <= divided else set()
        at = source.find(words)
        before, after = (source[:at].rstrip(), source[at + len(words):]) if at >= 0 else ("", "")
        if _OF_AN_ACT.search(before):
            r.pop("items")
            r["conditions"] = [c for c in r.get("conditions") or [] if not (c.get("of") == "items" and c["text"] == words)]
            _held(log, stats, annex, "item_of_an_act", r)
            continue
        for e in items["list"]:
            mark = e.get("mark") or e.get("from") or ""
            bare = re.sub(r"^제 ?(\d+)호.*", r"\1", mark)
            # "제3호의 개별기준", "제3호의 과태료 부과기준": a 호 of the annex that holds the standards, not a row
            if not e["under"] and mark.startswith("제") and _A_SECTION.match(after):
                e["names"] = "paragraph"
                continue
            # "가목 및 나목에 따른 처분" without a 호 is the general rules 가 and 나 beside the sentence
            if not e["under"] and mark and _general_rule(got["segments"], r.get("path") or [], mark[0]) \
                    and re.search(r"[가-힣]목", words) and not re.search(r"제\d+호(?:의)?(?: ?개별 ?기준)?(?:의)? ?$", before) \
                    and not _ROW_WORDS.search(after) and not before.endswith(("위 표의", "위 표", "개별기준")):
                e["names"] = "paragraph"
            elif e["under"] in ("제2호",) or e["under"].startswith("위 표") or before.endswith(("위 표의", "위 표", "개별기준")):
                e["names"] = "row"
            elif _ROW_WORDS.search(after):
                e["names"] = "row"
            elif _AMOUNT_WORDS.search(after) and mark.startswith("제") and bare in sections:
                e["names"] = "paragraph"          # "제3호에 따른 과태료 금액": the amounts of a section
            elif _AMOUNT_WORDS.search(after) and mark.startswith("제"):
                # general rules and rows may both be numbered
                e["names"] = "unsure" if bare in rows else "paragraph"
            elif _AMOUNT_WORDS.search(after) and bare in paragraphs:
                e["names"] = "paragraph"
            elif bare in rows:
                e["names"] = "row"
            elif mark.startswith("제") or bare in paragraphs:
                e["names"] = "paragraph"
            else:
                e["names"] = "unsure"
        stats.update(f"items.names_{e['names']}" for e in items["list"])


def reach(annex: str, got: dict, record: dict, stats: Counter, log: list[dict]) -> None:
    lowered_to(annex, got, stats, log)
    for step in STEPS:
        step(annex, got, stats, log)
    item_bars(annex, got, stats, log)
    repeat_then(annex, got, stats, log)
    weighing(annex, got, stats, log)
    matters_weighed(annex, got, stats, log)
    actor_in_case(annex, got, stats, log)
    one_reduction_only(annex, got, stats, log)
    mark_unread_rules(annex, got, stats, log)
    split_grounds(annex, got, record, stats, log)
    alternatives(annex, got, record, stats, log)
    mark_waivers(annex, got, stats, log)
    items_name(annex, got, record, stats, log)
