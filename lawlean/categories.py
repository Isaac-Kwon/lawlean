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
