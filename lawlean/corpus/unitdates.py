# SPDX-License-Identifier: Apache-2.0
"""XK1: per-unit in-force flag from article effective dates (조문시행일자) and law-level versions.

An eflaw body gives every article its own effective date. A unit (article, paragraph, item, subitem) inherits the date
of its article; 항/호-level dates come from 부칙 clauses (unitdates_clause.py, `basis` "clause").
All functions are pure: the rows come from `official_article_dates` (unit_dates.jsonl, I1-I2 `official_parse` headers)
and `inforce.read_list`; nothing is fetched here.

  flag_status       one date against the reference date
  article_of        uid of the article a unit belongs to
  flag_units        {unit uid: flag} for unit records, from article rows, falling back to the law's version
  annotate          add the optional `in_force` and `effective` keys to unit records (additive)
  header_note       one-line note for an IR or Lean header, "" for a unit in force
  staged_articles   article rows that take effect after the reference date

Flag: {"in_force": bool, "effective": "YYYY-MM-DD", "basis": "article" | "law" | "clause"}. A "clause" flag (XK1b,
unitdates_clause.py) comes from a 부칙 clause naming a paragraph or item and adds the clause text under "clause". Absent = no date known. Review
candidates, not verdicts: a date can be wrong for a unit whose own paragraph carries another 부칙 date.
"""
from __future__ import annotations

import re
from typing import Iterable

from . import inforce

DATE = inforce.DATE


def digits(s) -> str:
    return re.sub(r"\D", "", str(s or ""))[:8]


def iso(d: str) -> str:
    d = digits(d)
    return f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 else ""


def flag_status(effective: str, date: str = DATE) -> bool | None:
    """True: in force on `date`; False: takes effect later; None: no usable date (empty or the 9999 placeholder)."""
    d = digits(effective)
    if len(d) != 8 or d.startswith("9999"):
        return None
    return d <= digits(date)


def article_of(uid: str) -> str:
    """`L001706.A904.P1.I2` -> `L001706.A904`; a law uid is returned as is."""
    return ".".join(uid.split(".")[:2])


def staged_articles(rows: Iterable[dict], date: str = DATE) -> list[dict]:
    """Rows of unit_dates.jsonl (uid, law, effective) whose article takes effect after `date`."""
    return [r for r in rows if flag_status(r.get("effective", ""), date) is False]


def flag_units(units: Iterable[dict], article_rows: Iterable[dict], versions: dict[str, list[dict]] | None = None,
               date: str = DATE, clauses: Iterable[dict] | None = None) -> dict[str, dict]:
    """Flags per unit uid. Article rows win; a unit without one takes the law-level version: when every version of
    the law takes effect after `date` (status not_yet), its units are not in force (basis "law"). `clauses` (XK1b, rows of
    unitdates_clause.parse_buchik) date the paragraphs and items they name (basis "clause"); they override the article's."""
    units = list(units)
    by_art = {r["uid"]: r for r in article_rows if r.get("uid")}
    out: dict[str, dict] = {}
    law_cache: dict[str, dict] = {}
    for u in units:
        uid = u["uid"]
        row = by_art.get(article_of(uid))
        st = flag_status(row.get("effective", ""), date) if row else None
        if st is not None:
            out[uid] = {"in_force": st, "effective": iso(row["effective"]), "basis": "article"}
            continue
        law = (u.get("law_uid") or uid.partition(".")[0]).partition("@")[0]
        if versions and law in versions or versions and law.removeprefix("L") in versions:
            rows = versions.get(law) or versions.get(law.removeprefix("L")) or []
            sel = law_cache.setdefault(law, inforce.select_versions(rows, date))
            if sel["status"] == "not_yet":
                out[uid] = {"in_force": False, "effective": iso(sel["first_ef"]), "basis": "law"}
    if clauses:
        from .unitdates_clause import flag_clause_units
        out.update(flag_clause_units(units, clauses, date))
    return out


def annotate(units: Iterable[dict], flags: dict[str, dict]) -> int:
    """Add `in_force`, `effective` and `flag_basis` to the unit dicts that have a flag (existing keys are never changed)."""
    n = 0
    for u in units:
        f = flags.get(u["uid"])
        if f:
            u.setdefault("in_force", f["in_force"])
            u.setdefault("effective", f["effective"])
            if f.get("basis"):    # XK1d: flag basis (clause / article / law); old units lack the key
                u.setdefault("flag_basis", f["basis"])
            n += 1
    return n


def header_note(flag: dict | None) -> str:
    """Note line for an IR or Lean header; empty for a unit in force or without a date."""
    if flag and flag.get("in_force") is False:
        return f"not yet in force (takes effect {flag['effective']})"
    return ""
