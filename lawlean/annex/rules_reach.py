# SPDX-License-Identifier: Apache-2.0
"""What a record reaches: the bars and cases that stand beside its sentence. Each step repairs one class of record;
where the source leaves the reach open the record is marked, not widened or narrowed by a guess."""
from __future__ import annotations

import re
from collections import Counter

from . import rules_forms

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


def reach(annex: str, got: dict, record: dict, stats: Counter, log: list[dict]) -> None:
    for step in (bar_waivers, mark_waivers):
        step(annex, got, stats, log)
