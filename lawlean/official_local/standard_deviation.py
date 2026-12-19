# SPDX-License-Identifier: Apache-2.0
"""Deviation from the standard ordinance (LAWGO_ANALYSES N6).

Ordinances of the same name in many local governments (같은 이름 조례 묶음, `ordinance_families` of stage 3b: kind and title
without the government's name, at least five governments) mostly follow a model text. Within a family the articles are
matched by their title, the numbers in them (위원 수, 임기, 수수료, 과태료, 기간 …, read with the quantity parser
lawlean.lean.quantity) are matched by type, unit, bound word and order of appearance, and a government whose number is far from
the family's majority value is listed. The input is the pinned ordinance-kr as the stage 01b tables.

The match by title and order is a heuristic: two governments may use a title for different matters, and a different order of
numbers in one article misplaces a pair. A far value can be a deliberate local decision; the rows are review candidates.
"""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from lawlean.lean import quantity as Q

from .common import (C, Board, Cache, MissingData, Result, Scope, bar, emit, read_jsonl, read_lines, share, split_uid, uid_of)

FAMILY_MIN = 5                  # governments in a family (as the families of stage 3b)
MAJORITY = 0.5                  # share of a slot's governments that holds the same value
FACTOR = 2.0                    # a value this many times the majority, or its inverse, is far
MIN_SLOT = FAMILY_MIN           # governments needed for a slot to be compared
CONTEXT = 14
CLASSES = {
    "far_above_majority": (f"the value is at least {FACTOR:g} times the value most governments of the family use",
                           f"값이 지자체 다수가 쓰는 값의 {FACTOR:g}배 이상"),
    "far_below_majority": (f"the value is at most 1/{FACTOR:g} of the value most governments of the family use",
                           f"값이 지자체 다수가 쓰는 값의 1/{FACTOR:g} 이하"),
}
_P_DAYS = {"years": 365, "months": 30, "weeks": 7, "days": 1}


def family_of(d: dict) -> tuple[str, str]:
    """(kind, title without the government's name and spaces), the family key of stage 3b."""
    t = str(d.get("title") or "")
    for pre in filter(None, [d.get("issuer"), d.get("region"), d.get("local") if not str(d.get("local") or "_").startswith("_") else None]):
        if t.startswith(pre):
            t = t[len(pre):].strip()
            break
    return str(d.get("kind") or ""), re.sub(r"\s+", "", t)


def scalar(v: dict) -> tuple[tuple, Fraction] | None:
    """((type, unit, bound word), number) of a typed value, or None for a kind this analysis does not compare."""
    cmp = ""
    if v["t"] == "bound":
        cmp, v = v["cmp"], v["v"]
    t = v["t"]
    if t == "money":
        return (t, "", cmp), Fraction(v["won"])
    if t == "period":
        return (t, "", cmp), Fraction(sum(v.get(k, 0) * n for k, n in _P_DAYS.items())) + Fraction(v.get("hours", 0), 24)
    if t == "count":
        return (t, v["unit"], cmp), Fraction(v["n"])
    if t == "age":
        return (t, "", cmp), Fraction(v["years"])
    if t in ("ratio", "times"):
        return (t, "", cmp), Fraction(v["num"], v["den"])
    if t == "amount":
        return (t, v["unit"], cmp), Fraction(v["num"], v["den"])
    return None


def article_values(texts: list[str]) -> list[dict]:
    """The comparable values of one article in order, each with its slot (type, unit, bound word, nth of that kind)."""
    seen: Counter = Counter()
    out = []
    for text in texts:
        for m in Q.parse_text(text):
            if m.kind != "value" or m.value is None:
                continue
            sc = scalar(m.value)
            if sc is None or sc[1] <= 0:
                continue
            kind, num = sc
            seen[kind] += 1
            out.append({"slot": kind + (seen[kind],), "kind": kind, "number": num, "shown": Q.show(Q.strip_bound(m.value)),
                        "context": text[max(0, m.start - CONTEXT):m.end].replace("\n", " ")})
    for v in out:
        v["kind_count"] = seen[v["kind"]]
    return out


def fnum(x: Fraction) -> float | int:
    return int(x) if x.denominator == 1 else round(float(x), 4)


def compare(slot_values: list[dict]) -> dict:
    """Spread of one slot: mode, its share, the median and the governments far from the mode (if there is a majority)."""
    nums = [x["number"] for x in slot_values]
    mode, k = Counter(nums).most_common(1)[0]
    out = {"n": len(nums), "mode": fnum(mode), "mode_share": share(k, len(nums)), "median": fnum(Fraction(statistics.median(nums))),
           "min": fnum(min(nums)), "max": fnum(max(nums)), "distinct": len(set(nums)), "majority": k / len(nums) >= MAJORITY}
    far = []
    if out["majority"]:
        for x in slot_values:
            if x["number"] == mode:
                continue
            ratio = x["number"] / mode
            if ratio >= Fraction(FACTOR).limit_denominator(100):
                far.append((x, "far_above_majority", ratio))
            elif ratio <= 1 / Fraction(FACTOR).limit_denominator(100):
                far.append((x, "far_below_majority", ratio))
    return {**out, "far": far, "near": out["distinct"] - 1 - len({x["number"] for x, _, _ in far}) if out["majority"] else 0}


def standard_deviation(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("docs_ordinance")
    fam: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for d in read_jsonl(a.units / "docs_ordinance.jsonl", cache):
        key = family_of(d)
        if key[1]:
            fam[key].append(d)
    families = {k: ds for k, ds in fam.items() if len({str(d.get("issuer")) for d in ds}) >= FAMILY_MIN
                and (not scope or any(scope.has(d.get("uid"), d.get("title"), k[1]) for d in ds))}
    if not families:
        raise MissingData(f"no family of at least {FAMILY_MIN} governments in docs_ordinance.jsonl of {a.units}")
    owner = {d["uid"]: (k, str(d.get("issuer") or "(none)")) for k, ds in families.items() for d in ds}
    board.step("units_ordinance")
    # family -> article title -> slot -> [value rows]
    found: dict[tuple, dict[str, dict[tuple, list]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    state = {"key": None, "title": "", "texts": []}
    done: set[tuple[str, str]] = set()
    n_articles = 0

    def flush() -> None:
        nonlocal n_articles
        key = state["key"]
        if key is None or not state["title"]:
            return
        doc, art = key
        fk, gov = owner[doc]
        tkey = re.sub(r"\s+", "", state["title"])
        if (doc, tkey) in done:
            return
        done.add((doc, tkey))
        n_articles += 1
        for v in article_values(state["texts"]):
            found[fk][tkey][v["slot"]].append({**v, "government": gov, "doc": doc, "article": f"{doc}.A{art}"})

    n = 0
    for n, line in enumerate(read_lines(a.units / "units_ordinance.jsonl", cache), 1):
        if n % 100000 == 0:
            board.tick(n)
        uid = uid_of(line)
        doc, art = split_uid(uid)
        if doc not in owner or not art.startswith("A"):
            continue
        u = json.loads(line)
        if u.get("deleted"):
            continue
        key = (doc, art[1:])
        if key != state["key"]:
            flush()
            state.update(key=key, title="", texts=[])
        if u.get("kind") == "article":
            state["title"] = str(u.get("title") or "")
        if u.get("text"):
            state["texts"].append(str(u["text"]))
    flush()
    board.step("compare", len(found))
    rows, slot_rows, fam_rows = [], [], []
    count: Counter = Counter()
    per_gov: dict[str, Counter] = defaultdict(Counter)
    for i, (fk, by_title) in enumerate(sorted(found.items())):
        kind, name = fk
        govs = {d.get("issuer") for d in families[fk]}
        f = Counter()
        for tkey, slots in sorted(by_title.items()):
            usual: dict[tuple, int] = {}                 # the usual number of values of a kind in this article
            for slot, vals in slots.items():
                if slot[3] == 1:
                    usual[slot[:3]] = Counter({v["government"]: v["kind_count"] for v in vals}.values()).most_common(1)[0][0]
            for slot, vals in sorted(slots.items()):
                by_gov: dict[str, dict] = {}
                for v in vals:
                    by_gov.setdefault(v["government"], v)
                vals = [v for v in by_gov.values() if v["kind_count"] == usual.get(slot[:3])]
                count["values_not_aligned"] += len(by_gov) - len(vals)
                if len(vals) < MIN_SLOT:
                    continue
                cmp = compare(vals)
                f["slots"] += 1
                f["slots_with_majority"] += cmp["majority"]
                for x in vals:
                    per_gov[x["government"]]["compared"] += 1
                slot_rows.append({"family": name, "kind": kind, "article_title": tkey, "slot": f"{slot[0]}:{slot[1]}:{slot[2]}#{slot[3]}",
                                  **{k: cmp[k] for k in ("n", "mode", "mode_share", "median", "min", "max", "distinct", "majority")}})
                for x in vals:
                    if cmp["majority"] and fnum(x["number"]) != cmp["mode"]:
                        per_gov[x["government"]]["differing"] += 1
                for x, cls, ratio in cmp["far"]:
                    f["far"] += 1
                    per_gov[x["government"]]["far"] += 1
                    count[cls] += 1
                    rows.append({"family": name, "kind": kind, "government": x["government"], "article": x["article"],
                                 "article_title": tkey, "slot": slot_rows[-1]["slot"], "value": x["shown"],
                                 "number": fnum(x["number"]), "majority_value": cmp["mode"], "majority_share": cmp["mode_share"],
                                 "governments_compared": cmp["n"], "ratio": round(float(ratio), 3), "context": x["context"], "class": cls})
        fam_rows.append({"family": name, "kind": kind, "governments": len(govs), "articles_compared": len(by_title),
                         "slots_compared": f["slots"], "slots_with_majority": f["slots_with_majority"], "far_values": f["far"]})
        board.tick(i + 1)
        board.peek(rows, dict(count))
    order = {c: k for k, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["family"], r["article_title"], r["government"]))
    fam_rows.sort(key=lambda r: (-r["far_values"], -r["governments"], r["family"]))
    gov_rows = sorted(({"government": g, "values_compared": c["compared"], "differing_from_majority": c["differing"],
                        "far_values": c["far"], "share_far": share(c["far"], c["compared"])} for g, c in per_gov.items()),
                      key=lambda r: (-r["far_values"], r["government"]))
    coverage = {"families": len(families), "families_with_comparison": sum(1 for r in fam_rows if r["slots_compared"]),
                "ordinances_in_families": len(owner), "articles_read": n_articles, "units_read": n,
                "values_not_aligned": count["values_not_aligned"], "slots_compared": len(slot_rows), "slots_with_majority": sum(1 for r in slot_rows if r["majority"])}
    res = Result("official_local_standard_deviation", "Deviation from the standard ordinance", "표준조례와의 편차", CLASSES,
                 None)
    res.step("families", "Families of ordinances with the same name (at least five governments)", "같은 이름 조례 묶음(5곳 이상)",
             fam_rows, {"families": len(families)})
    res.step("slots", "Slots compared: one number of one article across the governments of a family", "비교한 칸: 조문별 숫자",
             slot_rows, {"slots": len(slot_rows)})
    res.step("far", "Values far from the majority", "다수 값에서 먼 값", rows, {k: count[k] for k in CLASSES if count[k]})
    res.step("per_government", "Far values per government", "지자체별 먼 값", gov_rows, {"governments": len(gov_rows)})
    emit(res, a, dest, cache, rows,
         [C("family", "Family", "text", "조례 묶음"), C("government", "Government", "text", "지자체"),
          C("article_title", "Article", "text", "조문 제목"), C("value", "Value", "text", "값"),
          C("majority_value", "Majority", "text", "다수 값"), C("governments_compared", "Governments", "int", "비교한 지자체"),
          C("class", "Class", "text", "분류"), C("context", "Context", "text", "앞 문맥")],
         {**{f"coverage.{k}": v for k, v in coverage.items()}, "far_values": len(rows),
          "governments_with_far_values": sum(1 for r in gov_rows if r["far_values"])},
         ["Input: docs_ordinance.jsonl and units_ordinance.jsonl of stage 01b (the pinned ordinance-kr). Sizes and hashes are in snapshot.jsonl.",
          f"Family: kind and title without the government's name, spaces removed (as `ordinance_families` of 03b); at least {FAMILY_MIN} governments.",
          "Article match: the article title with spaces removed, the first article of that title in each ordinance.",
          "Numbers: `lawlean.lean.quantity.parse_text` on every unit of the article (money, period as 365/30/7/1 days per year/month/week/day,",
          "  counts by unit, ratios, ages, amounts); a slot is type + unit + bound word (이내, 이하 …) + nth number of that kind in the article.",
          "Alignment: in an article only the governments with the usual number of values of that kind are compared; the others are counted in `coverage.values_not_aligned`.",
          f"A slot is compared when at least {MIN_SLOT} governments have it. The majority value is the most common value, taken as a majority when at least",
          f"  {MAJORITY:.0%} of the governments hold it; a value {FACTOR:g} times that value or more (or its inverse or less) is far, otherwise a difference is only counted.",
          "families.jsonl, slots.jsonl, governments.jsonl: per family the compared slots, per slot the spread (mode, share, median, min, max), per government the far values.",
          "**The match is a heuristic.** A shared title may cover different matters and a different order of numbers pairs the wrong ones;",
          "  a local value may be a deliberate decision. Read `context` and the article before judging."],
         {"coverage": coverage, "parameters": {"family_min": FAMILY_MIN, "majority": MAJORITY, "factor": FACTOR}},
         chart={"title": "Far values by class", "title_ko": "분류별 먼 값 수", "points": [[k, count[k]] for k in CLASSES if count[k]]},
         extra={"families": fam_rows, "slots": slot_rows, "governments": gov_rows},
         charts=[bar("far_by_government", "Far values per government (top 30)", "지자체별 먼 값(상위 30)",
                     [[r["government"], r["far_values"]] for r in gov_rows[:30]])],
         scope=scope)
