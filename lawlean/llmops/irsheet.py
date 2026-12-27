# SPDX-License-Identifier: Apache-2.0
"""The blind reading of a batch run's answers: the two sheets, and the count of the filled verdicts. No model call.

Sheets. Every article of the read list that has an accepted answer and something to judge goes on sheet A or B, whole,
with about equal rows; SHARED of them, chosen by the seed, go on both. A reader sees the article, its slot lines and one
candidate: no code reading, no review mark, nothing about rejections or repairs (the slot lines are those of the first
request). Articles without a row and articles without an accepted answer are on no sheet and are listed and counted in
sealed/sheet_map.json.

Rule for the shared articles (fixed before any answer). Each counts once. By the seed's order, the first half of them
takes sheet A's verdicts and the second half sheet B's, so the shared rows are judged like the others, by one reader.
Beside the count: the two readers' agreement and Cohen's kappa on "faulty row" over the shared rows, and the faulty
share with a shared row counted when either reader, or both, marked it.

sym/p9 (`full`): every slot is a row, ordinary ones too, with kind, who is bound, the formula, conditions, and the
severity of a faulty row; a shared row is faulty when either reader marked it.

sym/p10: a row has one of three states. `right`; `open` (openly incomplete: a column is not good, and everything wrong
is quoted in a qualifier code attached to the row, `covered` = yes); `faulty`. Every count is given twice, `strict`
(open counts as faulty, comparable with sym/p9) and `open_allowed` (open counts as right): whether open may pass is the
owner's to decide. Where the recheck changed a slot, one reader judges both candidates of it, unlabelled and in an order
drawn per article, so that the difference of two readers is not counted as gain or harm of the recheck.

Counts. A row is faulty when any filled column is not a good value. The share of faulty rows is over judged rows. The
share of faulty articles is over the read list without the articles that had nothing to judge; an article with no
accepted answer counts as faulty.
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

from lawlean.llmops import carried
from lawlean.llmops import irbatch as IB
from lawlean.llmops import penalty_read
from lawlean.llmops import prompt_trial as PT

SEED = "ir-p8-tranche1"
SHARED = 20
HARM_AT_MOST = 0.01                  # sym/p9 recheck: right rows made wrong, as a share of the rows read
REPAIR_NOTE = "[이전 답의 오류"
COLUMNS = ("key", "slot", "candidate", "read", "verdict", "effect", "end", "sanction", "condition", "holder", "note")
FULL_COLUMNS = (*COLUMNS[:4], "kind", "who", *COLUMNS[4:-1], "severity", "origin", "note")
VALUES = {"verdict": ("complete", "small_gap", "kind_wrong", "meaning_reversed"),
          "effect": ("right", "wrong", "missing", "rightly_none"), "end": ("there", "missing", "none_stated"),
          "sanction": ("right", "wrong", "left_out", "no_entry", "none_due"), "condition": ("kept", "lost", "reversed", "none_stated"),
          "holder": ("right", "wrong", "missing", "none_stated"), "kind": ("right", "wrong"),
          "who": ("right", "wrong", "missing", "none_stated")}
GOOD = {"verdict": {"complete"}, "effect": {"right", "rightly_none"}, "end": {"there", "none_stated"},
        "sanction": {"right", "none_due"}, "condition": {"kept", "none_stated"}, "holder": {"right", "none_stated"},
        "kind": {"right"}, "who": {"right", "none_stated"}}
NEED = {"meaning": ["verdict"], "effect": ["effect", "end"], "sanction": ["sanction"],
        "body": ["kind", "who", "verdict", "condition"]}
SEVERITY = ("severe", "minor")
ORIGINS = ("model", "no_field", "code", "sheet")        # where a fault comes from
COVERED = ("yes", "no")                                 # sym/p10, on a faulty row: its qualifiers quote all that is wrong
OPEN_COLUMNS = (*FULL_COLUMNS[:-1], "covered", "note")
OPEN_RULES = """
`qualifiers` under an entry are quotes that code attached because the formula does not carry them; they are not part of
the formula. Judge the columns on the formula alone, as if no qualifier were there. Then, on a faulty row, `covered`:
`yes` when everything wrong on the row is something its qualifiers quote (only the quoted text is missing, and nothing
else is wrong), `no` otherwise (always `no` on a row without qualifiers). Leave `covered` empty on a right row.
"""
TOGETHER_RULES = """
Some articles have two candidates, X and Y, for some slots. Judge each row's own candidate against the article text on
its own merits; which of the two is listed first says nothing.
"""
FULL_RULES = """
This sheet has a row for every slot. Columns of `body`: `kind` (`right` | `wrong`; for a skipped slot, the skip class),
`who` (who is bound or empowered: `right` | `wrong` | `missing` | `none_stated`), `verdict` (the formula, or the entry
that carries a skipped slot: `complete` | `small_gap` | `kind_wrong` | `meaning_reversed`), `condition` (conditions,
exceptions, provisos and parenthetical limits of the sentence and what it leans on: `kept` | `lost` | `reversed` |
`none_stated`). A row with any value that is not good also gets `severity`: `severe` (someone acting on X would decide a
case differently) | `minor`, and `origin`: `model` (the answer could have said it and left it out or said it wrong) |
`no_field` (the form of the answer has no place for it) | `code` (the slot was cut wrongly, or what the code set or read
is wrong) | `sheet` (the sheet does not show what is needed to judge it). The `note` under an entry of X is the model's own remark: it is not part of the formula, so
what only the note says is missing. An item of "…하기 위하여 … 둔다" is `constitutive` (decided in advance).
"""
KEEP = ("slot", "skip", "kind", "vars", "subject", "cond", "act", "exempt", "alt", "overrides", "tgt", "tgt_class",
        "obj", "obj_class", "effect", "effect_none", "qualifiers")
HIDDEN = {"p", "review"}                  # "review" holds what the code read where it differs from the answer

RULES = """# Reading rules

One candidate conversion (X) of each article. Judge it against the article text only; do not open any other file than
your sheet and your verdicts file. One row per article and slot, only for the slots listed in the verdicts file. The
column `read` says what to judge for the slot; fill the columns that belong to it and leave the others empty.

- `verdict` (rows with `meaning`): `complete` | `small_gap` | `kind_wrong` | `meaning_reversed` (the formula says the
  opposite or swaps the parties: a negation lost or added; the subject taken from the wrong part of the sentence).
- `effect` (rows with `effect`): `right` (the effect entry says what the sentence does) | `wrong` (an entry that says
  something else, or an entry where the sentence states no effect) | `missing` (the sentence states an effect and there
  is no entry: `"effect":"none"` counts as no entry) | `rightly_none` (`"effect":"none"` and the sentence states none).
  An effect: a bar, no authority or eligibility, a limit, a period, a reduction, lapsing or not lapsing, deeming,
  applying or transferring.
- `end` (rows with `effect`): does the candidate keep the end of an effect or of a window that the text states
  ("...까지", "...할 때까지")? `there` | `missing` | `none_stated`.
- `sanction` (rows with `sanction`): judge the `sanction` entries of that slot's unit against the text (the lead
  sentence of a list counts for its items): `right` | `wrong` (an amount, term, kind or choice the text does not state) |
  `left_out` (the text states an amount, term or kind no entry has) | `no_entry` | `none_due` (the sentence sets no
  sanction and there is no entry). A sentence about how a fine is levied is right as a `levy` entry without an amount.
  The amount of a proviso ("다만 ...") may stand in the entry of the sentence it is an exception to, with its condition:
  that is right for both slots.
- `condition` (rows with `sanction` that have an entry): `kept` (the trigger, or `when`, keeps every condition of the
  sanction sentence and its lead) | `lost` (one is left out) | `reversed` (one is turned into its opposite).
- `holder` (rows with `effect` whose candidate has an effect entry): `right` | `wrong` (not the person who gains, loses
  or is bound) | `missing` (the text states one and the entry has none) | `none_stated`.
- `note`: a few words for every value other than `complete`, `right`, `rightly_none`, `kept`, `there`, `none_stated`,
  `none_due`.

Kind conventions: a numeric ceiling stated "수 없다" is prohibition; barring a claim or appeal, no legal effect, no
authority or no eligibility is constitutive (the act is then a predicate naming the bar); an act one can still do and is
then in breach is prohibition.
"""


# ── the run ──────────────────────────────────────────────────────────────────────────────────────────
def first_requests(rd: Path) -> dict[str, dict]:
    """key -> the request without a repair note."""
    out: dict[str, dict] = {}
    for p in sorted((rd / "requests").glob("*.jsonl.gz")):
        for r in IB.read_lines(p):
            if REPAIR_NOTE not in r["user"]:
                out.setdefault(r["key"], r)
    return out


def read_list(path: Path) -> list[str]:
    with path.open(encoding="utf-8", newline="") as fh:
        return [r["article"] for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)]


def shown_slots(user: str) -> str:
    """The slot lines of a request, without what the code read."""
    text = user[user.index("[규범 슬롯]"):].split("\n[규칙 분해")[0]
    return "\n".join(ln for ln in text.split("\n") if "(코드가" not in ln).rstrip()


def cut_slots(user: str) -> set[str]:
    """Slots shown with the earlier part of their sentence."""
    out, slot = set(), None
    for ln in user.split("\n"):
        m = re.match(r"  (N\d+[a-z]?) \S+ \(", ln)
        if m:
            slot = m.group(1)
        elif slot and ln.lstrip().startswith("(이어받음"):
            out.add(slot)
    return out


def _unit_entry(ans: dict, req: dict, slot: str) -> bool:
    unit = {s["slot"]: s["unit"] for s in req["slots"]}[slot]
    for e in ans.get("sanctions") or []:
        for v in (e.get("src"), e.get("id")) if isinstance(e, dict) else ():
            if isinstance(v, str):
                v = v if v.startswith(req["law"] + ".") else f"{req['law']}.{v}"
                if ".A" in v and (v == unit or v.startswith(unit + ".") or unit.startswith(v + ".")):
                    return True
    return False


def rows_of(req: dict, ans: dict, full: bool = False) -> dict[str, str]:
    """slot -> what a reader judges for it."""
    out = {}
    cut = set(req.get("cannot") or []) | cut_slots(req["user"])
    for s in req["slots"]:
        n = s["slot"]
        what = ["body"] if full else ["meaning"] * (n in cut)
        what += ["effect"] * (n in (req.get("marked") or {}) or any(isinstance(e, dict) for e in PT.effects_of(ans, n)))
        what += ["sanction"] * (s["hint"] == "sanction" or n in (req.get("penalties") or {}) or _unit_entry(ans, req, n))
        if what:
            out[n] = "+".join(what)
    return out


def _hide(x):
    if isinstance(x, dict):
        return {k: _hide(v) for k, v in x.items() if k not in HIDDEN}
    return [_hide(v) for v in x] if isinstance(x, list) else x


def block(req: dict, ans: dict) -> str:
    lines = [json.dumps(_hide({k: n[k] for k in (*KEEP, "effect_none", "note") if n.get(k) not in (None, "", [])}), ensure_ascii=False)
             for n in ans.get("norms") or [] if isinstance(n, dict)]
    for name in ("sanctions", "deemings"):
        lines += [name[:-1] + " " + json.dumps(_hide(x), ensure_ascii=False) for x in ans.get(name) or [] if isinstance(x, dict)]
    known = {v["name"] for v in req.get("lex") or []}
    new = [v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name") not in known]
    if new:                                          # whole, so that a definition shows its formula
        lines.append("new predicates:")
        lines += ["  " + json.dumps(_hide({k: x for k, x in v.items() if k != "src"}), ensure_ascii=False) for v in new]
    return "```\n" + "\n".join(lines) + "\n```\n"


def build_sheets(run: IB.Run, keys: list[str], seed: str = SEED, shared: int = SHARED) -> tuple[dict, dict]:
    """({"A"|"B": {"sheet": text, "verdicts": text}}, the sealed map). The run has to be finished for every listed key."""
    reqs, prog = first_requests(run.rd), run.progress()
    full = (getattr(run, "cfg", None) or {}).get("prompt_version") in IB.P9_VERSIONS
    columns = FULL_COLUMNS if full else COLUMNS
    unknown = [k for k in keys if k not in run.articles]
    open_ = [k for k in keys if k not in prog or not prog[k]["final"]]
    if unknown or open_ or len(set(keys)) != len(keys):
        raise IB.Stop(f"not a finished list: {len(open_)} articles are not final, {len(unknown)} are not of the run, "
                      f"{len(keys) - len(set(keys))} are listed twice")
    judged, no_rows, no_answer, lost = {}, [], [], []
    for k in keys:
        rows = prog[k]["rows"]
        if not rows:                                    # no slots: nothing was sent
            no_rows.append(k)
        elif rows[-1]["status"] != "accepted":
            no_answer.append(k)
        else:
            gone = rows[-1].get("unanswered") or []     # sym/p9: no reader needed, counted as faulty
            lost += [[k, n] for n in gone]
            what = {n: w for n, w in rows_of(reqs[k], rows[-1]["answer"], full).items() if n not in gone}
            if what:
                judged[k] = (what, rows[-1]["answer"])
            elif not gone:
                no_rows.append(k)
    order = lambda tag: (lambda k: PT.seeded(seed, tag, k))
    both = sorted(judged, key=order("both"))[:shared]
    half = (len(both) + 1) // 2
    primary = {k: ("A" if i < half else "B") for i, k in enumerate(both)}
    on: dict[str, list[str]] = {"A": list(both), "B": list(both)}
    count = {s: sum(len(judged[k][0]) for k in both) for s in on}
    for k in sorted((k for k in judged if k not in primary), key=order("read")):
        s = min(count, key=lambda x: (count[x], x))
        on[s].append(k)
        count[s] += len(judged[k][0])
    out = {}
    for s, mine in on.items():
        sheet, rows = [RULES + (FULL_RULES if full else "")], ["\t".join(columns)]
        for k in sorted(mine, key=lambda k: PT.seeded(seed, "order", s, k)):
            what, ans = judged[k]
            sheet.append(f"\n---\n\n## {k}\n\n```\n{reqs[k]['text']}\n```\n\n{shown_slots(reqs[k]['user'])}\n\n### X\n"
                         f"{block(reqs[k], ans)}")
            rows += ["\t".join((k, n, "X", w, *[""] * (len(columns) - 4))) for n, w in what.items()]
        out[s] = {"sheet": "\n".join(sheet) + "\n", "verdicts": "\n".join(rows) + "\n"}
    sealed = {"full": full, "seed": seed, "read": keys, "shared": primary, "no_rows": no_rows, "no_accepted_answer": no_answer,
              "unanswered": lost, "rows": {s: count[s] for s in on}, "articles": {s: len(on[s]) for s in on},
              "expected": {s: sorted(f"{k}\t{n}\t{w}" for k in on[s] for n, w in judged[k][0].items()) for s in on}}
    return out, sealed


def sanction_sheet(run: IB.Run, keys: list[str], limit: int, seed: str = SEED) -> tuple[dict, dict]:
    """sym/p9, term D: one sheet with the sanction rows only, whole articles in the order of the seed until `limit` rows
    are on it. (`{"sheet", "verdicts"}`, the sealed map); the count is over its `sanction` column."""
    reqs, prog = first_requests(run.rd), run.progress()
    three = (getattr(run, "cfg", None) or {}).get("prompt_version") in IB.P10_VERSIONS
    columns = OPEN_COLUMNS if three else FULL_COLUMNS
    sheet, rows, expected, taken = [RULES + FULL_RULES + (OPEN_RULES if three else "")], ["\t".join(columns)], [], []
    qualified: list[str] = []
    for k in sorted(keys, key=lambda k: PT.seeded(seed, "sanction", k)):
        if len(expected) >= limit:
            break
        tries = prog.get(k, {}).get("rows")
        if not tries or tries[-1]["status"] != "accepted":
            continue
        ans = tries[-1]["answer"]
        gone = tries[-1].get("unanswered") or []
        mine = [n for n, w in rows_of(reqs[k], ans).items() if "sanction" in w.split("+") and n not in gone]
        if not mine:
            continue
        taken.append(k)
        qualified += [f"{k}\t{n}" for n in mine if _has_qualifier(ans, reqs[k], n)]
        sheet.append(f"\n---\n\n## {k}\n\n```\n{reqs[k]['text']}\n```\n\n{shown_slots(reqs[k]['user'])}\n\n### X\n"
                     f"{block(reqs[k], ans)}")
        rows += ["\t".join((k, n, "X", "sanction", *[""] * (len(columns) - 4))) for n in mine]
        expected += [f"{k}\t{n}\tsanction" for n in mine]
    return ({"sheet": "\n".join(sheet) + "\n", "verdicts": "\n".join(rows) + "\n"},
            {"seed": seed, "limit": limit, "articles": taken, "rows": len(expected), "expected": sorted(expected),
             **({"qualified": qualified} if three else {})})


def _has_qualifier(ans: dict, req: dict, slot: str) -> bool:
    unit = {s["slot"]: s["unit"] for s in req["slots"]}[slot]
    for coll in carried.COLLECTIONS:
        for e in ans.get(coll) or []:
            if isinstance(e, dict) and e.get("qualifiers") and (
                    e.get("slot") == slot if coll == "norms" else
                    any(isinstance(v, str) and carried._covers(v, unit, req["law"]) for v in (e.get("src"), e.get("id")))):
                return True
    return False


def add_sanction_rows(read: dict, extra: dict) -> dict:
    """The reading counts with the rows of the sanction sheet in term D (and in E, the same rows' conditions)."""
    got = [r for r in extra.values() if r.get("sanction")]
    cond = [r["condition"] for r in got if r.get("condition") not in (None, "")]
    return dict(read, sanction_rows=read["sanction_rows"] + len(got),
                sanction_wrong=read["sanction_wrong"] + sum(r["sanction"] == "wrong" for r in got),
                condition_rows=read["condition_rows"] + len(cond),
                condition_lost_or_reversed=read["condition_lost_or_reversed"] + sum(v in ("lost", "reversed") for v in cond))


# ── both versions of a rechecked list (sym/p9) ───────────────────────────────────────────────────────
READERS = ("A", "B", "C")
VERSIONS = ("F", "R")                                   # the first answer, the answer after the recheck


def paired_sheets(first: IB.Run, again: IB.Run, keys: list[str], seed: str = SEED, shared: int = SHARED) -> tuple[dict, dict]:
    """Three blind sheets over both versions of each listed article. A reader gets one version of an article. One reader
    reads every slot of one version; where the versions differ, a second reader reads the changed slots of the other;
    `shared` articles get a further reader on the first one's version. A slot that is the same in both is read once and
    counts for both. Which version a reader has is in the sealed map only."""
    reqs, p1, p2 = first_requests(first.rd), first.progress(), again.progress()
    open_ = [k for k in keys if not p1.get(k, {}).get("final") or not p2.get(k, {}).get("final")]
    if open_ or len(set(keys)) != len(keys):
        raise IB.Stop(f"not a finished list: {len(open_)} articles are not final in both runs, "
                      f"{len(keys) - len(set(keys))} are listed twice")
    arts, no_rows, no_answer, not_used = {}, [], [], []
    lost = {v: [] for v in VERSIONS}
    for k in keys:
        a = p1[k]["rows"]
        if not a or a[-1]["status"] != "accepted":
            (no_answer if a else no_rows).append(k)
            continue
        b = p2[k]["rows"][-1] if p2[k]["rows"] else {}
        ans = {"F": a[-1]["answer"], "R": b["answer"] if b.get("status") == "accepted" else a[-1]["answer"]}
        if b.get("status") != "accepted":
            not_used.append(k)
        have = {n.get("slot") for n in ans["R"].get("norms") or []}
        gone = {"F": a[-1].get("unanswered") or []}
        gone["R"] = [n for n in gone["F"] if n not in have]
        what = {v: {n: w for n, w in rows_of(reqs[k], ans[v], True).items() if n not in gone[v]} for v in VERSIONS}
        changed = set(b.get("changed") or []) if b.get("status") == "accepted" else set()
        for v in VERSIONS:
            lost[v] += [[k, n] for n in gone[v]]
        arts[k] = (ans, what, [n for n in what["R"] if n in changed or n not in what["F"]])
    order = lambda tag: (lambda k: PT.seeded(seed, tag, k))
    both = set(sorted(arts, key=order("both"))[:shared])
    differing = sorted((k for k in arts if arts[k][2]), key=order("version"))
    lead = {k: VERSIONS[i % 2] for i, k in enumerate(differing)}
    load, cells, per = Counter({r: 0 for r in READERS}), [], {r: {} for r in READERS}

    def give(k: str, version: str, slots: list[str], role: str, taken: set[str]) -> None:
        who = min((r for r in READERS if r not in taken), key=lambda r: (load[r], r))
        taken.add(who)
        per[who][k] = (version, slots)
        load[who] += len(slots)
        cells.extend([who, k, version, n, role] for n in slots)

    for k in sorted(arts, key=order("read")):
        ans, what, diff = arts[k]
        v1 = lead.get(k, VERSIONS[0])                   # the same in both: either name, it counts for both
        v2 = VERSIONS[1 - VERSIONS.index(v1)]
        taken: set[str] = set()
        give(k, v1, list(what[v1]), "lead", taken)
        other = [n for n in what[v2] if n in diff or n not in what[v1]]
        if other:
            give(k, v2, other, "other", taken)
        if k in both:
            give(k, v1, list(what[v1]), "shared", taken)
    out = {}
    for r in READERS:
        sheet, rows = [RULES + FULL_RULES], ["\t".join(FULL_COLUMNS)]
        for k in sorted(per[r], key=lambda k: PT.seeded(seed, "order", r, k)):
            version, slots = per[r][k]
            ans, what, _ = arts[k]
            sheet.append(f"\n---\n\n## {k}\n\n```\n{reqs[k]['text']}\n```\n\n{shown_slots(reqs[k]['user'])}\n\n### X\n"
                         f"{block(reqs[k], ans[version])}")
            rows += ["\t".join((k, n, "X", what[version][n], *[""] * (len(FULL_COLUMNS) - 4))) for n in slots]
        out[r] = {"sheet": "\n".join(sheet) + "\n", "verdicts": "\n".join(rows) + "\n"}
    sealed = {"paired": True, "full": True, "seed": seed, "read": keys, "shared": sorted(both), "no_rows": no_rows,
              "no_accepted_answer": no_answer, "recheck_not_used": not_used, "unanswered": lost,
              "differing": {k: arts[k][2] for k in differing}, "cells": cells, "rows": dict(load),
              "expected": {r: sorted(f"{k}\t{n}\t{arts[k][1][v][n]}" for k, (v, s) in per[r].items() for n in s)
                           for r in READERS}}
    return out, sealed


def paired_counts(sealed: dict, filled: dict) -> dict:
    """The counts of each version and what the recheck did, paired by slot and by article."""
    prim: dict[str, dict] = {v: {} for v in VERSIONS}
    dup: dict[str, dict] = {v: {} for v in VERSIONS}
    for who, k, version, n, role in sealed["cells"]:
        row = filled[who][(k, n)]
        for v in VERSIONS:
            same = n not in sealed["differing"].get(k, [])
            if v == version or same:
                (dup if role == "shared" else prim)[v][(k, n)] = row
    got = {}
    for v in VERSIONS:
        one = {"full": True, "seed": sealed["seed"], "read": sealed["read"], "shared": {},
               "no_rows": sealed["no_rows"], "no_accepted_answer": sealed["no_accepted_answer"],
               "unanswered": sealed["unanswered"][v]}
        got[v] = reading_counts(one, prim[v], {k: max((prim[v][k], r), key=_worse) for k, r in dup[v].items()})
        got[v]["shared"] = {"articles": len(sealed["shared"]), "rows": len(dup[v]),
                            "agreement": round(sum(faulty(prim[v][k]) == faulty(r) for k, r in dup[v].items()) / len(dup[v]), 4)
                            if dup[v] else None,
                            "kappa": kappa([faulty(prim[v][k]) for k in dup[v]], [faulty(r) for r in dup[v].values()])}
        got[v].pop("by_sheet", None)
    final = {v: dict(prim[v]) for v in VERSIONS}
    for v in VERSIONS:
        for k, r in dup[v].items():
            final[v][k] = max((final[v][k], r), key=_worse)
        final[v].update({(k, n): {"unanswered": True, "severity": "severe"} for k, n in sealed["unanswered"][v]})
    moved = _moved(final, sealed["seed"])
    return {"F": got["F"], "R": got["R"], "paired": moved, "recheck_not_used": len(sealed["recheck_not_used"]),
            "articles_that_differ": len(sealed["differing"])}


def _moved(final: dict, seed: str) -> dict:
    """What the recheck did, paired by slot and by article; `final`: version -> {(key, slot): row}."""
    severe = lambda r: r is not None and faulty(r) and r.get("severity") == "severe"
    keys = sorted(set(final["F"]) | set(final["R"]))
    pair = [(final["F"].get(k), final["R"].get(k)) for k in keys]
    bad = lambda r: r is not None and faulty(r)
    moved = {"rows": len(keys),
             "fixed": sum(bad(f) and r is not None and not faulty(r) for f, r in pair),
             "harmed": sum(f is not None and not faulty(f) and bad(r) for f, r in pair),
             "severe_fixed": sum(severe(f) and r is not None and not severe(r) for f, r in pair),
             "severe_harmed": sum(f is not None and not severe(f) and severe(r) for f, r in pair)}
    for name, test in (("faulty", bad), ("severe", severe)):
        per: dict[str, list[int]] = {}
        for k, (f, r) in zip(keys, pair):
            c = per.setdefault(k[0], [0, 0, 0, 0])
            c[0] += test(f)
            c[1] += f is not None
            c[2] += test(r)
            c[3] += r is not None
        moved[f"{name}_change"], moved[f"{name}_change_ci95"] = paired_interval([per[k] for k in sorted(per)], seed)
    moved["harmed_share"] = round(moved["harmed"] / len(keys), 4) if keys else None
    low, high = moved["faulty_change_ci95"]
    moved["gain"] = "shown" if high < 0 else "worse" if low > 0 else "not shown"
    moved["adopt_recheck"] = moved["gain"] == "shown" and moved["severe_change"] <= 0 and \
        (moved["harmed_share"] or 0) <= HARM_AT_MOST
    return moved


def _worse(r: dict) -> tuple[bool, bool]:
    return faulty(r), r.get("severity") == "severe"


def paired_interval(per_article: list[list[int]], seed: str, draws: int = 10000) -> tuple[float, list[float]]:
    """(share after minus share before, its 95% bootstrap interval), resampling articles; rows are
    [faulty before, rows before, faulty after, rows after]."""
    def diff(pick):
        a, n, b, m = (sum(x[i] for x in pick) for i in range(4))
        return (b / m if m else 0.0) - (a / n if n else 0.0)
    rng, size = random.Random(seed), len(per_article)
    got = sorted(diff([per_article[rng.randrange(size)] for _ in range(size)]) for _ in range(draws if size else 0))
    ci = [round(got[int(q * (len(got) - 1))], 4) for q in (0.025, 0.975)] if got else [-1.0, 1.0]
    return round(diff(per_article), 4), ci


# ── one reader for both versions of a slot (sym/p10) ───────────────────────────────────────────────────
def together_sheets(first: IB.Run, again: IB.Run, keys: list[str], seed: str = SEED, shared: int = SHARED) -> tuple[dict, dict]:
    """Three blind sheets over both versions of each listed article. One reader reads an article: every slot once, and
    where the recheck changed a slot both candidates, X and Y, which of them is first drawn per article. `shared`
    articles are read whole by a second reader as well. The versions behind X and Y are in the sealed map only."""
    reqs, p1, p2 = first_requests(first.rd), first.progress(), again.progress()
    open_ = [k for k in keys if not p1.get(k, {}).get("final") or not p2.get(k, {}).get("final")]
    if open_ or len(set(keys)) != len(keys):
        raise IB.Stop(f"not a finished list: {len(open_)} articles are not final in both runs, "
                      f"{len(keys) - len(set(keys))} are listed twice")
    arts, no_rows, no_answer, not_used = {}, [], [], []
    lost = {v: [] for v in VERSIONS}
    for k in keys:
        a = p1[k]["rows"]
        if not a or a[-1]["status"] != "accepted":
            (no_answer if a else no_rows).append(k)
            continue
        b = p2[k]["rows"][-1] if p2[k]["rows"] else {}
        ans = {"F": a[-1]["answer"], "R": b["answer"] if b.get("status") == "accepted" else a[-1]["answer"]}
        if b.get("status") != "accepted":
            not_used.append(k)
        have = {n.get("slot") for n in ans["R"].get("norms") or []}
        gone = {"F": a[-1].get("unanswered") or []}
        gone["R"] = [n for n in gone["F"] if n not in have]
        what = {v: {n: w for n, w in rows_of(reqs[k], ans[v], True).items() if n not in gone[v]} for v in VERSIONS}
        changed = set(b.get("changed") or []) if b.get("status") == "accepted" else set()
        for v in VERSIONS:
            lost[v] += [[k, n] for n in gone[v]]
        arts[k] = (ans, what, [n for n in what["R"] if n in changed or n not in what["F"]])
    order = lambda tag: (lambda k: PT.seeded(seed, tag, k))
    both = set(sorted(arts, key=order("both"))[:shared])
    differing = sorted((k for k in arts if arts[k][2]), key=order("version"))
    first_is = {k: VERSIONS[i % 2] for i, k in enumerate(differing)}       # the version shown as X
    load, per, cells, qualified = Counter({r: 0 for r in READERS}), {r: [] for r in READERS}, [], []
    listed: dict[str, list[tuple[str, str, str]]] = {}                     # key -> (slot, candidate, version)
    for k in sorted(arts, key=order("read")):
        ans, what, diff = arts[k]
        x = first_is.get(k, VERSIONS[0])
        y = VERSIONS[1 - VERSIONS.index(x)]
        listed[k] = [(n, "X", x) for n in what[x]] + [(n, "Y", y) for n in what[y] if n in diff or n not in what[x]]
        qualified += [f"{k}\t{n}\t{c}" for n, c, v in listed[k] if _has_qualifier(ans[v], reqs[k], n)]
        taken: set[str] = set()
        for role in ("lead", "shared") if k in both else ("lead",):
            who = min((r for r in READERS if r not in taken), key=lambda r: (load[r], r))
            taken.add(who)
            per[who].append(k)
            load[who] += len(listed[k])
            cells += [[who, k, v, n, role, c] for n, c, v in listed[k]]
    out = {}
    for r in READERS:
        sheet, rows = [RULES + FULL_RULES + OPEN_RULES + TOGETHER_RULES], ["\t".join(OPEN_COLUMNS)]
        for k in sorted(per[r], key=lambda k: PT.seeded(seed, "order", r, k)):
            ans, what, _ = arts[k]
            versions = {c: v for _, c, v in listed[k]}
            sheet.append(f"\n---\n\n## {k}\n\n```\n{reqs[k]['text']}\n```\n\n{shown_slots(reqs[k]['user'])}\n"
                         + "".join(f"\n### {c}\n{block(reqs[k], ans[versions[c]])}" for c in sorted(versions)))
            rows += ["\t".join((k, n, c, what[v][n], *[""] * (len(OPEN_COLUMNS) - 4))) for n, c, v in listed[k]]
        out[r] = {"sheet": "\n".join(sheet) + "\n", "verdicts": "\n".join(rows) + "\n"}
    sealed = {"paired": True, "together": True, "full": True, "seed": seed, "read": keys, "shared": sorted(both),
              "no_rows": no_rows, "no_accepted_answer": no_answer, "recheck_not_used": not_used, "unanswered": lost,
              "differing": {k: arts[k][2] for k in differing}, "cells": cells, "rows": dict(load), "qualified": qualified,
              "expected": {r: sorted(f"{k}\t{n}\t{c}\t{arts[k][1][v][n]}" for k in per[r] for n, c, v in listed[k])
                           for r in READERS}}
    return out, sealed


def together_counts(sealed: dict, filled: dict) -> dict:
    """{"strict": {...}, "open_allowed": {...}}: the counts of each version and what the recheck did, plus how many
    rows are openly incomplete. `filled`: reader -> verdicts(..., candidates=True)."""
    out: dict = {}
    for term, seen in (("strict", lambda r: r), ("open_allowed", allow_open)):
        prim: dict[str, dict] = {v: {} for v in VERSIONS}
        dup: dict[str, dict] = {v: {} for v in VERSIONS}
        for who, k, version, n, role, c in sealed["cells"]:
            row = seen(filled[who][(k, n, c)])
            for v in VERSIONS:
                if v == version or n not in sealed["differing"].get(k, []):
                    (dup if role == "shared" else prim)[v][(k, n)] = row
        got = {}
        for v in VERSIONS:
            one = {"full": True, "seed": sealed["seed"], "read": sealed["read"], "shared": {},
                   "no_rows": sealed["no_rows"], "no_accepted_answer": sealed["no_accepted_answer"],
                   "unanswered": sealed["unanswered"][v]}
            got[v] = reading_counts(one, prim[v], {k: max((prim[v][k], r), key=_worse) for k, r in dup[v].items()})
            got[v]["shared"] = {"articles": len(sealed["shared"]), "rows": len(dup[v]),
                                "agreement": round(sum(faulty(prim[v][k]) == faulty(r) for k, r in dup[v].items())
                                                   / len(dup[v]), 4) if dup[v] else None,
                                "kappa": kappa([faulty(prim[v][k]) for k in dup[v]], [faulty(r) for r in dup[v].values()])}
            got[v].pop("by_sheet", None)
        final = {v: dict(prim[v]) for v in VERSIONS}
        for v in VERSIONS:
            for k, r in dup[v].items():
                final[v][k] = max((final[v][k], r), key=_worse)
            if term == "strict":
                got[v]["open_rows"] = sum(state(r) == "open" for r in final[v].values())
            final[v].update({(k, n): {"unanswered": True, "severity": "severe"} for k, n in sealed["unanswered"][v]})
        out[term] = {"F": got["F"], "R": got["R"], "paired": _moved(final, sealed["seed"]),
                     "recheck_not_used": len(sealed["recheck_not_used"]), "articles_that_differ": len(sealed["differing"])}
    return out


# ── the count ────────────────────────────────────────────────────────────────────────────────────────
def verdicts(path: Path, expected: list[str], candidates: bool = False,
             qualified: set | None = None) -> dict[tuple, dict]:
    """(key, slot) -> row of a filled file; refused when a row is missing or added, or a value is missing or unknown.
    sym/p10: with `candidates` the rows are told apart by their candidate too, and `qualified` (the rows that have a
    qualifier, as they are keyed) asks for `covered` on faulty rows."""
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)]
    ident = lambda r: (r["key"], r["slot"], r["candidate"]) if candidates else (r["key"], r["slot"])
    got = sorted("\t".join((*ident(r), r["read"])) for r in rows)
    bad = [] if got == expected else [f"{len(set(expected) - set(got))} rows missing, {len(set(got) - set(expected))} not expected"
                                      f"{', rows repeated' if len(got) != len(set(got)) else ''}"]
    for r in rows:
        at = f"{r['key']} {r['slot']}"
        bad += [f"{at}: {c} is empty" for w in r["read"].split("+") for c in NEED.get(w, []) if not r.get(c)]
        bad += [f"{at}: {c} = {r[c]!r}" for c, ok in VALUES.items() if r.get(c) and r[c] not in ok]
        if "severity" in r and (faulty(r) and r["severity"] not in SEVERITY or r["severity"] not in ("", *SEVERITY) or r["severity"] and not faulty(r)):
            bad.append(f"{at}: severity = {r['severity']!r}")
        if "origin" in r and (faulty(r) and r["origin"] not in ORIGINS or r["origin"] and not faulty(r)):
            bad.append(f"{at}: origin = {r['origin']!r}")
        if qualified is not None:
            c = r.get("covered", "")
            if faulty(r) and c not in COVERED or not faulty(r) and c or c == "yes" and ident(r) not in qualified:
                bad.append(f"{at}: covered = {c!r}")
    if bad:
        raise IB.Stop(f"{path.name}: {len(bad)} problems, e.g. {bad[:5]}")
    return {ident(r): r for r in rows}


def faulty(row: dict) -> bool:
    return bool(row.get("unanswered")) or any(row.get(c) and row[c] not in good for c, good in GOOD.items())


def state(row: dict) -> str:
    """sym/p10: "right" | "open" (openly incomplete) | "faulty"."""
    return "right" if not faulty(row) else "open" if row.get("covered") == "yes" else "faulty"


def allow_open(row: dict) -> dict:
    """The row as it counts when an openly incomplete row may pass."""
    if state(row) != "open":
        return row
    better = {"verdict": "complete", "condition": "kept", "effect": "right", "end": "there", "sanction": "right",
              "holder": "right", "kind": "right", "who": "right"}
    return dict(row, **{c: better[c] for c, good in GOOD.items() if row.get(c) and row[c] not in good},
                severity="", origin="")


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if not n:
        return [0.0, 1.0]
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z / d * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def cluster_interval(per_article: list[tuple[int, int]], seed: str, draws: int = 10000) -> list[float]:
    """95% bootstrap interval of faulty/rows, resampling articles."""
    rng, n = random.Random(seed), len(per_article)
    got = []
    for _ in range(draws if n else 0):
        pick = [per_article[rng.randrange(n)] for _ in range(n)]
        rows = sum(r for _, r in pick)
        got.append(sum(f for f, _ in pick) / rows if rows else 0.0)
    got.sort()
    return [round(got[int(q * (len(got) - 1))], 4) for q in (0.025, 0.975)] if got else [0.0, 1.0]


def kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else round((po - pe) / (1 - pe), 4)


def reading_counts(sealed: dict, a: dict, b: dict) -> dict:
    by = {"A": a, "B": b}
    rows: dict[tuple[str, str], dict] = {}
    for s, mine in by.items():
        rows.update({k: r for k, r in mine.items() if sealed["shared"].get(k[0], s) == s})
    share_keys = sorted(k for k in a if k in b)
    if sealed.get("full"):                               # either reader: the strict count
        worse = lambda r: (faulty(r), r.get("severity") == "severe")
        rows.update({k: max((a[k], b[k]), key=worse) for k in share_keys})
    for k, n in sealed.get("unanswered") or []:          # a proviso's own slot left unanswered: faulty and severe
        rows[(k, n)] = {"unanswered": True, "severity": "severe", "origin": "model"}
    per: dict[str, list[int]] = {}
    for (k, _), r in rows.items():
        f = per.setdefault(k, [0, 0])
        f[0] += faulty(r)
        f[1] += 1
    n_rows, n_faulty = len(rows), sum(map(faulty, rows.values()))
    bad_articles = sum(f > 0 for f, _ in per.values()) + len(sealed["no_accepted_answer"])
    articles = len(sealed["read"]) - len(sealed["no_rows"])
    values = {c: dict(Counter(r[c] for r in rows.values() if r.get(c))) for c in VALUES}
    sanction_rows = sum(values["sanction"].values())
    ruled = [r["condition"] for r in rows.values() if r.get("condition") and "sanction" in (r.get("read") or "sanction")]
    cond_rows, lost = len(ruled), sum(v in ("lost", "reversed") for v in ruled)
    other = lambda join: sum(join(faulty(a[k]), faulty(b[k])) for k in share_keys) - sum(faulty(rows[k]) for k in share_keys)
    return {
        "rows": n_rows, "faulty_rows": n_faulty, "faulty_row_share": round(n_faulty / n_rows, 4) if n_rows else None,
        "faulty_row_share_ci95": cluster_interval([tuple(per[k]) for k in sorted(per)], sealed["seed"]),
        "articles": articles, "faulty_articles": bad_articles, "faulty_article_ci95": wilson(bad_articles, articles),
        "articles_read": len(sealed["read"]), "articles_without_rows": len(sealed["no_rows"]),
        "articles_without_accepted_answer": len(sealed["no_accepted_answer"]),
        "faulty_rows_by_column": {c: sum(bool(r.get(c)) and r[c] not in GOOD[c] for r in rows.values()) for c in VALUES},
        "values": values, "sanction_rows": sanction_rows,
        "severe_rows": sum(faulty(r) and r.get("severity") == "severe" for r in rows.values()),
        "unanswered_rows": len(sealed.get("unanswered") or []),
        "faulty_rows_by_origin": dict(Counter(r.get("origin") for r in rows.values() if faulty(r) and r.get("origin"))),
        "sanction_wrong": values["sanction"].get("wrong", 0),
        "sanction_left_out_or_no_entry": values["sanction"].get("left_out", 0) + values["sanction"].get("no_entry", 0),
        "reversed_rows": sum(r.get("verdict") == "meaning_reversed" or r.get("condition") == "reversed" for r in rows.values()),
        "condition_rows": cond_rows, "condition_lost_or_reversed": lost,
        "shared": {"articles": len(sealed["shared"]), "rows": len(share_keys),
                   "agreement": round(sum(faulty(a[k]) == faulty(b[k]) for k in share_keys) / len(share_keys), 4) if share_keys else None,
                   "kappa": kappa([faulty(a[k]) for k in share_keys], [faulty(b[k]) for k in share_keys]),
                   "faulty_row_share_if_either": round((n_faulty + other(lambda x, y: x or y)) / n_rows, 4) if n_rows else None,
                   "faulty_row_share_if_both": round((n_faulty + other(lambda x, y: x and y)) / n_rows, 4) if n_rows else None},
        "by_sheet": {s: {"rows": len(m), "faulty_rows": sum(map(faulty, m.values()))} for s, m in by.items()},
    }


def run_counts(run: IB.Run) -> dict:
    """What the run itself says: first answers, final failures, cache reads and cost."""
    reqs, prog = first_requests(run.rd), run.progress()
    first = Counter()
    for k, s in prog.items():
        answered = next((r for r in s.get("rows") or [] if r["status"] in ("accepted", "rejected", "refused")), None)
        if answered is None or answered["status"] == "accepted":
            continue
        if answered["status"] == "refused" or "answer" not in answered:
            first["unreadable_or_refused"] += 1
        else:
            asked = set(penalty_read.problems(answered["answer"], reqs[k]))
            first["penalty_difference_only" if asked and set(answered["errors"]) <= asked else "form_errors"] += 1
    final = Counter(s["rows"][-1]["status"] if s["final"] else "pending" for s in prog.values() if s.get("rows"))
    summary = run.summary()
    return {"articles_of_run": len(run.articles), "articles_sent": sum(bool(s.get("rows")) for s in prog.values()),
            "first_rejected": sum(first.values()), "first_rejected_by_reason": dict(first),
            "final": dict(final), "failed_after_repair": sum(v for s, v in final.items() if s != "accepted"),
            "cache_read_share_of_input": summary["cache_read_share_of_input"], "spent_usd": round(run.spent(), 4)}


# the bars of ACCEPTANCE.md: (value, at most for running the rest, over this it speaks against)
def decide(run: dict, read: dict, plan_articles: int, full: bool = False, again: dict | None = None) -> dict:
    """`again`: the recheck run, for the version after it. Its cost is per article it asked (it covers only part of the
    first run's), and for that version D-wrong-amount and F are reported without gating (ACCEPTANCE.md of sym/p9)."""
    sent = run["articles_sent"] or 1
    each = run["spent_usd"] / sent
    if again:
        each += again["spent_usd"] / (again["articles_sent"] or 1)
    rest = each * max(0, plan_articles - sent)
    n = run["articles_of_run"] or 1
    share = lambda k, d: k / d if d else 0.0
    bars = {
        "A_failed_after_repair": (share(run["failed_after_repair"], n), 0.02, 0.05),
        "B_first_rejected": (share(run["first_rejected"], n), 0.10, None),
        "C_faulty_rows": (read["faulty_row_share"] or 0.0, 0.10, 0.20),
        "D_wrong_amount_or_kind": (share(read["sanction_wrong"], read["sanction_rows"]), 0.01, 0.02),
        "D_reversed_rows": (read["reversed_rows"], 2, 0.02 * read["rows"]),
        "E_condition_lost_or_reversed": (share(read["condition_lost_or_reversed"], read["condition_rows"]), 0.05, None),
        "F_rest_usd": (round(rest, 2), 200, 250),
    }
    if full:                                             # sym/p9: every slot is read; bars of its ACCEPTANCE.md
        bars.update(A_failed_after_repair=(bars["A_failed_after_repair"][0], 0.01, 0.03),
                    C_faulty_rows=(bars["C_faulty_rows"][0], 0.15, 0.25),
                    C_severe_rows=(share(read["severe_rows"], read["rows"]), 0.05, 0.10),
                    D_wrong_amount_or_kind=(read["sanction_wrong"], 3, 0.02 * read["sanction_rows"]),
                    D_reversed_rows=(share(read["reversed_rows"], read["rows"]), 0.005, 0.02),
                    F_rest_usd=(bars["F_rest_usd"][0], 250, 300))
    out = {k: {"value": round(v, 4), "bar": hi, "holds": v <= hi, "against": no is not None and v > no}
           for k, (v, hi, no) in bars.items()}
    for k in ("D_wrong_amount_or_kind", "F_rest_usd") if again else ():
        out[k]["gates"] = False
    gating = [x for x in out.values() if x.get("gates", True)]
    verdict = "against" if any(x["against"] for x in gating) else \
        "for" if all(x["holds"] for x in gating) else "between"
    return {"bars": out, "outcome": verdict, "plan_articles": plan_articles}
