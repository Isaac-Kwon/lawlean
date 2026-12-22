# SPDX-License-Identifier: Apache-2.0
"""RV5b: `analyses/re/status/<nnn>.jsonl` + `index.tsv`: court status rows and clause-level in-force flags per law.

Two kinds of lines, read by `app/data/src/unitstatus.ts` (export.md §9):

  {"row":"cc", "target":..., "kind":..., ...}    one court note (cc_status.jsonl row; law_uid, article and `effective` are
                                                 derivable from `target` and left out)
  {"row":"flag", "uid":..., "in_force":bool, "effective":"YYYY-MM-DD", "basis":"clause"|"article"|"law"}

Statute text is not exported: the clause text of a "clause" flag (`unitdates.flag_units` key `clause`) is dropped.
Only flags that say something are kept (not in force, or dated by a 부칙 clause or the law); a unit without a row is "not
recorded", not "in force". Absent data is "not recorded", never "no ruling".
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from lawlean.export.serial import json_line

CC_KEYS = ("target", "kind", "decided", "case_no", "deadline", "legislative_action", "action_date", "part", "raw", "source", "result")
FLAG_BASES = ("clause", "article", "law")


def law_of(uid: str) -> str:
    return uid.partition(".")[0].partition("@")[0]


def cc_line(row: dict) -> tuple[str, str] | None:
    """(law uid, line) of a cc_status row; null and empty values are absent (a reader treats absence as empty)."""
    target = row.get("target")
    if not isinstance(target, str) or not target:
        return None
    out = {"row": "cc"}
    out.update({k: row[k] for k in CC_KEYS if row.get(k) not in (None, "", [], {})})
    out.setdefault("kind", "other")
    return law_of(target), json_line(out)


def flag_line(uid: str, flag: dict) -> tuple[str, str] | None:
    """(law uid, line) of a unit flag, or None when the flag says nothing (in force by the article date)."""
    basis = flag.get("basis") or "article"
    if flag.get("in_force") is None or (flag["in_force"] and basis == "article"):
        return None
    out = {"row": "flag", "uid": uid, "in_force": bool(flag["in_force"]), "basis": basis}
    if flag.get("effective"):
        out["effective"] = flag["effective"]
    return law_of(uid), json_line(out)


def flags_of_units(units) -> dict[str, dict]:
    """Flags of enumerate `units.jsonl` rows: `in_force`, `effective` and, when the stage recorded them, `flag_basis`."""
    out = {}
    for u in units:
        if "in_force" in u and u.get("uid"):
            out[u["uid"]] = {"in_force": u["in_force"], "effective": u.get("effective"), "basis": u.get("flag_basis")}
    return out


def per_law_lines(cc_rows, flags: dict[str, dict]) -> dict[str, list[str]]:
    """Lines per law: cc rows in input order, then flags sorted by uid."""
    cc: dict[str, list[str]] = defaultdict(list)
    for r in cc_rows:
        x = cc_line(r)
        if x:
            cc[x[0]].append(x[1])
    fl: dict[str, list[str]] = defaultdict(list)
    for uid in sorted(flags):
        x = flag_line(uid, flags[uid])
        if x:
            fl[x[0]].append(x[1])
    return {law: cc.get(law, []) + fl.get(law, []) for law in sorted(set(cc) | set(fl))}


def read_jsonl(path: Path):
    with Path(path).open("rb") as f:
        for ln in f:
            if ln.strip():
                yield json.loads(ln)
