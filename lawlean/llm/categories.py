# SPDX-License-Identifier: Apache-2.0
"""Article categories v2 (2026-12-09): `category` is the article's ROLE only; the character of each norm
(obligation / power / right …) lives in the per-norm `kind`. Spec: gold thread, category_v2.md.

[한국어] category = 조문의 역할(목적·정의·실체·절차·조직·감독·벌칙 …). 규범의 성격은 norm 의 kind.
"""
from __future__ import annotations

CATEGORIES = ["purpose", "definition", "principle", "scope", "substantive", "procedure", "organization",
              "supervision", "sanction_criminal", "sanction_admin", "transitional", "effective_date", "deleted", "other"]

V1 = ["purpose", "definition", "scope", "principle", "obligation", "prohibition", "permission", "right", "power",
      "state_duty", "procedure", "organization", "sanction_criminal", "sanction_admin", "deeming", "presumption",
      "special_rule", "delegation", "mutatis", "transitional", "effective_date", "deleted", "other"]

_SUPERVISION_WORDS = ("자료제출", "자료의 제출", "조사", "검사", "시정", "중지", "명령", "권고", "의견", "평가", "인증", "감독")
_SANCTION_WORDS = ("벌칙", "양벌", "벌금", "징역")


def convert_v1(old: str, title: str = "", kinds: list[str] | None = None) -> str:
    """Best-effort v1 → v2 mapping for stored results (the model should answer v2 directly).
    v1 결과를 v2 로 자동 변환 (근사)."""
    if old in CATEGORIES and old not in ("principle",):
        return old
    t = title or ""
    if old in ("obligation", "prohibition", "permission", "right", "power", "state_duty"):
        if old == "power" and any(w in t for w in _SUPERVISION_WORDS):
            return "supervision"
        if old == "state_duty" and ("책무" in t or "노력" in t):
            return "principle"
        return "substantive"
    if old == "special_rule":
        return "scope" if ("적용" in t or "관계" in t) else "substantive"
    if old in ("deeming", "presumption", "mutatis", "delegation"):
        if any(w in t for w in _SANCTION_WORDS) or "의제" in t:
            return "sanction_criminal"
        return "substantive"
    return old if old in CATEGORIES else "other"


# ---------- v3: norm-level axes (gold/norm_axes.md, 2026-12-09) ----------
ROLES = ["purpose", "principle", "definition", "scope", "establishment", "composition", "competence", "conduct",
         "entitlement", "liability", "procedure", "supervision", "sanction_criminal", "sanction_admin", "delegation",
         "transitional", "effective_date", "other"]
TO_CLASSES = ["state", "agency", "official", "court", "constitutional", "designated", "private_entity", "individual",
              "anyone", "rulemaker", "mixed", "none"]
OBJ_CLASSES = ["personal_data", "record", "body", "proceeding", "money", "measure", "right", "rule", "act"]
TGT_CLASSES = OBJ_CLASSES + ["person"]  # direct object of the verb (tgt) may also be a person

ROLE_GROUP = {"purpose": "purpose", "principle": "principle", "definition": "definition", "scope": "scope",
              "establishment": "organization", "composition": "organization", "competence": "organization",
              "conduct": "substantive", "entitlement": "substantive", "liability": "substantive",
              "procedure": "procedure", "supervision": "supervision", "sanction_criminal": "sanction_criminal",
              "sanction_admin": "sanction_admin", "transitional": "transitional", "effective_date": "effective_date",
              "other": "other", "delegation": None}
# a paragraph that only delegates takes the group of what it delegates (approximated from the object class)
OBJ_GROUP = {"proceeding": "procedure", "record": "procedure", "body": "organization", "money": "sanction_admin",
             "measure": "supervision", "rule": "scope", "personal_data": "substantive", "right": "substantive",
             "act": "substantive"}


def _group_of(norms: list[dict]) -> str:
    groups = [ROLE_GROUP.get(n.get("role", ""), "other") for n in norms]
    counted = [g for g in groups if g]
    if not counted:  # delegation only
        for n in norms:
            g = OBJ_GROUP.get(n.get("object_class", ""))
            if g:
                return g
        return "other"
    best = max(counted.count(g) for g in set(counted))
    return next(g for g in counted if counted.count(g) == best)  # tie → first norm's group


def paragraph_of(uid: str, article: str) -> str:
    rest = uid[len(article):].lstrip(".")
    first = rest.split(".")[0] if rest else ""
    return f"{article}.{first}" if first.startswith("P") else article


def derive_categories(article: str, norms: list[dict]) -> dict:
    """Article category, paragraph categories and role profile from per-norm roles (norm_axes.md §6).
    규범의 role 로 조문·항 카테고리를 집계한다."""
    with_role = [n for n in norms if isinstance(n, dict) and n.get("role")]
    if not with_role:
        return {}
    paras: dict[str, list[dict]] = {}
    for n in with_role:
        paras.setdefault(paragraph_of(n.get("source") or article, article), []).append(n)
    profile: dict[str, int] = {}
    for n in with_role:
        profile[n["role"]] = profile.get(n["role"], 0) + 1
    parts = [{"units": [p], "category": _group_of(ns), "derived": True} for p, ns in paras.items() if p != article]
    # article = majority over PARAGRAPH categories (one vote each, tie → first paragraph), so a long list of
    # item slots in one paragraph cannot outvote the rest (PIPA 제15조, 제18조). 조문 = 항 카테고리의 다수결.
    votes = [p["category"] for p in parts] or [_group_of(with_role)]
    best = max(votes.count(v) for v in set(votes))
    art_cat = next(v for v in votes if votes.count(v) == best)
    return {"category": art_cat, "role_profile": profile,
            **({"category_parts": parts} if len(parts) > 1 else {})}
