# SPDX-License-Identifier: Apache-2.0
"""Rule-based extractors for structures specific to statutes: 준용 (mutatis mutandis), 간주/추정 (deeming vs presumption), 경과규정, periods and deadline(), definition scope, constitutional-court annotations, delegation clauses. Lean counterpart: lean/Lawlean/Legal.lean.

[한국어]
법령 특유 구조 추출기 (규칙 기반): 준용, 간주/추정, 경과규정, 기간, 정의 범위, 위헌 표시, 위임 문구.
Lean 짝은 lean/Lawlean/Legal.lean. 03d_legal_checks.py 가 전 코퍼스에 돌린다.
"""
from __future__ import annotations

import calendar
import datetime as dt
import re

# ---------- 준용 ----------
RE_MUTATIS = re.compile(r"준용한다|준용된다|준용하되")
RE_MUTATIS_SCOPE = re.compile(r"([^.。]{0,80}?)에\s*관하여는\s*[^.]{0,120}?준용한다")
RE_SUBST = re.compile(r"[“\"「‘']([^”\"」’']{1,60})[”\"」’']\s*(?:은|는)\s*[“\"「‘']([^”\"」’']{1,60})[”\"」’']\s*(?:으로|로)")
RE_SUBST_PLAIN = re.compile(r"이\s*경우\s*(?:[^.]{0,40}?중\s*)?[“\"]?([^“”\"]{1,40}?)[”\"]?(?:은|는)\s*[“\"]?([^“”\"]{1,40}?)[”\"]?(?:으로|로)\s*본다")


def mutatis(text: str) -> dict | None:
    """준용 문구 → {scope, substitutions:[(A,B)], partial}. 없으면 None."""
    if not RE_MUTATIS.search(text):
        return None
    subs = RE_SUBST.findall(text)
    if not subs:
        subs = [m for m in RE_SUBST_PLAIN.findall(text) if "준용" not in m[0]]
    m = RE_MUTATIS_SCOPE.search(text)
    return {"scope": m.group(1).strip() if m else "",
            "substitutions": [list(s) for s in subs],
            "partial": bool(re.search(r"(?:을|를)\s*제외하고|(?:만|에\s*한하여)\s*준용|중\s*[^.]{0,30}준용", text)),
            "mutatis_mutandis": "준용" in text}


# ---------- 간주 / 추정 ----------
RE_SENT = re.compile(r"[^.]+?(?:본다|추정한다|간주한다)\.")


def deeming(text: str) -> list[dict]:
    """'~로 본다'(간주: 반증 불가) vs '~로 추정한다'(추정: 반증 가능). 준용 치환문('이 경우 "A"는 "B"로 본다')은 제외."""
    out = []
    for s in RE_SENT.findall(text):
        s = s.strip()
        if "추정한다" in s:
            kind = "presumption"
        else:
            if re.search(r"이\s*경우\s*[“\"「]", s) or ("준용" in text and RE_SUBST.search(s)):
                continue  # 준용 치환
            kind = "deeming"
        out.append({"kind": kind, "sentence": s[-300:]})
    return out


# ---------- 경과규정 (부칙) ----------
RE_TRANSITIONAL = re.compile(r"종전의\s*(?:규정|예)에\s*(?:따른다|의한다)|종전의\s*[^.]{0,40}?(?:규정|예)를\s*적용한다|"
                             r"이\s*법\s*시행\s*(?:전|당시)[^.]{0,200}?(?:본다|따른다|적용한다)")


def transitional(text: str) -> dict | None:
    m = RE_TRANSITIONAL.search(text)
    if not m:
        return None
    applies_old = bool(re.search(r"종전의\s*(?:규정|예)", text))
    cond = re.search(r"(이\s*법\s*(?:시행|개정)[^.]{0,120}?)(?:에\s*대해서는|에\s*대하여는|에는|은|는)\s", text)
    return {"applies_old": applies_old, "condition": cond.group(1).strip() if cond else "", "phrase": m.group(0)[:200]}


# ---------- 기간 ----------
RE_PERIOD = re.compile(r"(\d+)\s*(일|주|주일|개월|월|년)\s*(이내|안에|이상|이하|이 지난|이 경과한|까지|전까지|전에|후|부터)")
RE_PERIOD_WORD = re.compile(r"지체\s*없이|즉시|지체없이|바로|신속히|상당한\s*기간")
UNIT = {"일": "day", "주": "week", "주일": "week", "개월": "month", "월": "month", "년": "year"}


def periods(text: str) -> list[dict]:
    out = [{"amount": int(n), "unit": UNIT[u], "phrase": p, "surface": m.group(0)}
           for m in RE_PERIOD.finditer(text) for n, u, p in [m.groups()]]
    out += [{"amount": None, "unit": None, "phrase": w.group(0), "surface": w.group(0), "open_texture": True}
            for w in RE_PERIOD_WORD.finditer(text)]
    return out


def _add_months(d: dt.date, months: int) -> dt.date:
    y, m = divmod(d.month - 1 + months, 12)
    y += d.year
    m += 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def deadline(start: dt.date, amount: int, unit: str, *, count_first_day: bool = False,
             holidays: set[dt.date] | frozenset = frozenset(), saturday_off: bool = True) -> dt.date:
    """민법 기간 계산의 말일.
    - 제157조: 초일 불산입 (오전 0시부터 시작하면 산입 → count_first_day=True)
    - 제160조: 주·월·연은 역(曆)에 의해 계산, 기산일에 해당하는 날의 전일로 만료, 그 날이 없으면 그 달 말일
    - 제161조: 말일이 토요일 또는 공휴일이면 그 다음 날 만료
    holidays: 공휴일 집합 (관공서의 공휴일에 관한 규정). 비우면 일요일만 공휴일로 본다.
    """
    first = start if count_first_day else start + dt.timedelta(days=1)  # 기산일
    if unit == "day":
        end = first + dt.timedelta(days=amount - 1)
    elif unit == "week":
        end = first + dt.timedelta(days=7 * amount - 1)
    elif unit in ("month", "year"):
        months = amount * (12 if unit == "year" else 1)
        target = _add_months(first, months)
        # 기산일에 해당하는 날의 전일. 해당일이 없으면(_add_months 가 말일로 잘랐으면) 그 달 말일
        if target.day != first.day:
            end = target
        else:
            end = target - dt.timedelta(days=1)
    else:
        raise ValueError(unit)
    while end.weekday() == 6 or (saturday_off and end.weekday() == 5) or end in holidays:
        end += dt.timedelta(days=1)
    return end


# ---------- 정의 범위 ----------
RE_DEF_SCOPE = re.compile(r"이\s*(법|영|규칙|조례|장|절|조|항|편|관)\s*(?:및\s*[^에]{0,40})?에서")


RE_DEF_PROVISION = re.compile(r"^\s*(?:같은\s*)?(?:법|영|규칙)?\s*(?:별표\s*\d+\s*)?(?:제\d+조[^\"“]{0,60}?|[^\"“]{0,20}?)에서\s*[“\"]")


def definition_scope(text: str) -> str:
    """정의가 미치는 범위: law / part / chapter / section / article / paragraph / provision(특정 조항의 문구만 풀이)."""
    if RE_DEF_PROVISION.match(text) and not RE_DEF_SCOPE.search(text[:40]):
        return "provision"
    m = RE_DEF_SCOPE.search(text[:200])
    return {"법": "law", "영": "law", "규칙": "law", "조례": "law", "편": "part", "장": "chapter", "절": "section",
            "관": "subsection", "조": "article", "항": "paragraph"}.get(m.group(1), "law") if m else "law"


# ---------- 위헌·헌법불합치 표시 ----------
RE_CC1 = re.compile(r"\[(?:(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})\.?\s*[^\]]{0,40}?에\s*의하여\s*)?(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})\.?\s*"
                    r"헌법재판소에서\s*(단순위헌|위헌|헌법불합치|한정위헌|한정합헌)\s*결정된\s*([^\]]{0,120}?)(?:을|를)?\s*(삭제|개정)[^\]]*\]")
RE_CC2 = re.compile(r"\[(단순위헌|위헌|헌법불합치|한정위헌|한정합헌),\s*(\d{4}헌[가-힣]{1,2}\d+)[^,\]]*,\s*(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})\.?\s*([^\]]*)\]")


def _d(s: str) -> str:
    y, m, d = re.findall(r"\d+", s)[:3]
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def cc_annotations(text: str) -> list[dict]:
    out = []
    for m in RE_CC1.finditer(text):
        amended, decided, kind, part, action = m.groups()
        out.append({"kind": "unconstitutional" if kind in ("위헌", "단순위헌") else
                    {"헌법불합치": "nonconforming", "한정위헌": "limited_unconstitutional", "한정합헌": "limited_constitutional"}[kind],
                    "decided": _d(decided), "case_no": None, "part": part.strip(), "legislative_action": action,
                    "action_date": _d(amended) if amended else None, "raw": m.group(0)[:300]})
    for m in RE_CC2.finditer(text):
        kind, case_no, decided, rest = m.groups()
        out.append({"kind": "unconstitutional" if kind in ("위헌", "단순위헌") else
                    {"헌법불합치": "nonconforming", "한정위헌": "limited_unconstitutional", "한정합헌": "limited_constitutional"}[kind],
                    "decided": _d(decided), "case_no": case_no, "part": rest.strip()[:200], "legislative_action": None,
                    "action_date": None, "raw": m.group(0)[:300]})
    return out


# ---------- 위임 문구 ----------
RE_DELEGATES = re.compile(r"(대통령령|총리령|[가-힣]+부령|부령|국회규칙|대법원규칙|헌법재판소규칙|중앙선거관리위원회규칙|감사원규칙|조례|규칙)\s*으?로\s*정"
                          r"|(?:고시|훈령)\s*(?:로|으로)?\s*정|위임")
RE_CLAIMS_DELEGATION = re.compile(r"법\s*제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호)?(?:[^.]{0,40}?)에\s*(?:따라|따른|의하여|서)\s*"
                                  r"(?:[^.]{0,30}?)(?:대통령령|총리령|부령|[가-힣]+부령)으로\s*정하는")


def delegates(text: str) -> bool:
    return bool(RE_DELEGATES.search(text))
