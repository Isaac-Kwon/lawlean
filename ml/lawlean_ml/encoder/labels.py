# SPDX-License-Identifier: Apache-2.0
"""Label space and weak labels of the T1 classify encoder.

Heads: category (one of 14 article roles, masked when no rule applies), norm kinds (multi-label) and
"needs sym" (the article holds at least one norm the symbolic IR has to write as a formula).

Weak labels come from a sym answer (kinds, needs sym) and from the article title and chapter (category). The
category rules follow the definitions in lawlean's classify prompt; they were not fitted to the gold set.
Gold and LLM classify answers are read with the same functions, so all three are comparable.
"""
from __future__ import annotations

import re

CATEGORIES = ("purpose", "definition", "principle", "scope", "substantive", "procedure", "organization",
              "supervision", "sanction_criminal", "sanction_admin", "transitional", "effective_date", "deleted",
              "other")
KINDS = ("obligation", "prohibition", "permission", "right", "power", "definition", "deeming", "presumption",
         "sanction", "delegation", "mutatis", "constitutive", "declaration")
SYM_KINDS = frozenset({"obligation", "prohibition", "permission", "right", "power", "deeming", "presumption",
                       "sanction"})
_SKIP_KIND = {"delegation": "delegation", "sanction": "sanction", "deeming": "deeming",
              "definition": "definition", "mutatis": "mutatis"}

# (category, title pattern); first match wins
_TITLE_RULES = (
    ("purpose", r"^목적$"),
    ("definition", r"정의$|^용어"),
    ("effective_date", r"^시행일"),
    ("transitional", r"경과\s?조치"),
    ("sanction_admin", r"과태료|과징금"),
    ("sanction_criminal", r"벌칙|양벌|벌금|몰수|추징"),
    ("principle", r"기본\s?원칙|기본\s?이념|책무"),
    ("scope", r"적용\s?범위|적용\s?제외|적용의 제외|다른 (법률|법령)(과)?의 관계|적용 특례|적용의 특례"),
    ("supervision", r"검사|조사|감독|시정|자료\s?제출|개선\s?권고|평가|인증"),
    ("organization", r"위원회|위원|구성|설치|조직|임기|회의|사무(처|국|기구)|협의회|심의회"),
    ("procedure", r"절차|신청|신고|통지|송달|이의|재심|재결|심사|결정|기간|방법|청문|접수|서식"),
)


def _rows(answer: dict, key: str) -> list[dict]:
    v = answer.get(key)
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def kinds_of_answer(answer: dict) -> set[str]:
    """Norm kinds present in a sym answer."""
    out = set()
    for n in _rows(answer, "norms"):
        k = _SKIP_KIND.get(n.get("skip")) if n.get("skip") else n.get("kind")
        if k in KINDS:
            out.add(k)
    if _rows(answer, "sanctions"):
        out.add("sanction")
    if _rows(answer, "deemings"):
        out.add("deeming")
    return out


def needs_sym(kinds) -> bool:
    return bool(SYM_KINDS & set(kinds))


def weak_category(title: str, chapter: str, kinds: set[str]) -> str | None:
    """Category from title, then chapter; "substantive" for an untitled rest with conduct norms; else None."""
    title, chapter = (title or "").strip(), chapter or ""
    for category, pattern in _TITLE_RULES:
        if re.search(pattern, title):
            return category
    if "벌칙" in chapter:
        return "sanction_admin" if "과태료" in title else "sanction_criminal"
    if kinds & {"obligation", "prohibition", "right"}:
        return "substantive"
    return None


def classify_answer_kinds(result: dict) -> set[str]:
    """Kind set of an LLM classify answer (prompts/schemas/classify.json)."""
    return {u.get("kind") for u in _rows(result, "unit_kinds") if u.get("kind") in KINDS}
