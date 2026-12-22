# SPDX-License-Identifier: Apache-2.0
"""Clause-final predicates of Korean statutes → (action, modality), and action families for shared Lean symbols.

lemma():  "신고하여야 한다" → ("신고하다", "obligation"); "승인을 받아야 한다" → ("받다", obligation) with
          object noun 승인 → action key "승인받다"; "처리하여서는 아니 된다" → ("처리하다", "prohibition").
FAMILIES: editable seed groups of near-synonyms (one Lean event predicate per family; members stay as
          sub-predicates). Keys are English Lean-friendly names.
서술어를 기본형으로 돌리고 양태(의무·금지·허용)를 떼어 낸 뒤, 비슷한 행위를 묶는다.
"""
from __future__ import annotations

import re

# (pattern at the end of the clause, modality). The pattern is removed; what remains ends with the verb form.
MODAL_TAILS = [
    (re.compile(r"(?<![에로디기])서[는도]?\s*(?:아니|안)\s*된다$"), "prohibition"),        # 하여서는 / 해서는 / 하여서도 ... : the connective 서 is part of the tail
    (re.compile(r"\s*아니\s*된다$"), "prohibition"),
    (re.compile(r"\s*안\s*된다$"), "prohibition"),
    (re.compile(r"\s*수\s*없다$"), "cannot"),
    (re.compile(r"\s*못한다$"), "cannot"),
    (re.compile(r"야\s*한다$"), "obligation"),
    (re.compile(r"\s*수\s*있다$"), "may"),
    (re.compile(r"지\s*아니한다$"), "negation"),
    (re.compile(r"지\s*아니하다$"), "negation"),
    (re.compile(r"(?<=[가-힣])로\s*본다$"), "deeming"),
    (re.compile(r"\s*추정한다$"), "presumption"),
]

# last-word conjugated form → lemma (ordered: longer first)
_CONJ = [
    ("하여", "하다"), ("하여서", "하다"), ("해", "하다"), ("할", "하다"), ("한다", "하다"), ("하는", "하다"), ("하", "하다"),
    ("되어", "되다"), ("될", "되다"), ("된다", "되다"), ("되", "되다"), ("돼", "되다"),
    ("받아", "받다"), ("받을", "받다"), ("받는다", "받다"), ("받", "받다"),
    ("알려", "알리다"), ("알릴", "알리다"), ("알린다", "알리다"),
    ("두어", "두다"), ("둘", "두다"), ("둔다", "두다"),
    ("보아", "보다"), ("볼", "보다"), ("본다", "보다"),
    ("가진다", "가지다"), ("가질", "가지다"), ("가져", "가지다"),
    ("따라", "따르다"), ("따를", "따르다"), ("따른다", "따르다"),
    ("내야", "내다"), ("내어", "내다"), ("낼", "내다"), ("낸다", "내다"),
    ("거쳐", "거치다"), ("거칠", "거치다"), ("거친다", "거치다"),
    ("들어", "듣다"), ("들을", "듣다"), ("듣는다", "듣다"),
    ("잃는다", "잃다"), ("잃을", "잃다"),
    ("갖추어", "갖추다"), ("갖출", "갖추다"), ("갖춘다", "갖추다"),
    ("이다", "이다"),
]
LIGHT = ("하다", "되다", "받다")         # noun + light verb → the noun carries the action
JOSA_TAIL = re.compile(r"(을|를|이|가|은|는|의|에|에게|으로|로|과|와|도)$")


_CONTRACTED = (("려", "리다"), ("쳐", "치다"), ("져", "지다"), ("퍼", "프다"), ("써", "쓰다"), ("켜", "키다"),
               ("혀", "히다"), ("겨", "기다"), ("녀", "니다"), ("워", "우다"), ("춰", "추다"), ("줘", "주다"))


def _dict_form(w: str) -> str:
    """Dictionary form of the verb word left in front of a stripped "서는 아니 된다": 먹어 → 먹다, 빌려주어 → 빌려주다, 버려 → 버리다,
    and a vowel stem whose 서 was cut with the tail (가져가 → 가져가다, 보내 → 보내다)."""
    for end, rep in _CONTRACTED:
        if w.endswith(end) and (len(w) > 1 or end in ("줘", "써", "켜")):
            return w[: -len(end)] + rep
    if w.endswith("여") and not w.endswith("하여"):      # 것이어서 → 것여: noun + 이어
        return w[:-1] + "이다"
    if w.endswith(("어", "아", "여")):
        return w[:-1] + "다"
    return w + "다"


def lemma(clause: str) -> tuple[str, str, str] | None:
    """(action_key, lemma, modality) of a clause, or None. action_key is the noun for noun+하다/되다 and
    noun+받다 (승인받다), else the verb lemma."""
    c = re.sub(r"\([^()]*\)", "", clause or "")          # "(이하 …라 한다)" and other parentheticals
    c = re.sub(r"[.\s]+$", "", c)
    if not c:
        return None
    mod = "declarative"
    via_seo = False           # the tail took the connective with it ("해서는 안 된다"): what is left is the stem or its -어/-아/-여 form
    for rx, m in MODAL_TAILS:
        mt = rx.search(c)
        if mt:
            via_seo = mt.group(0).startswith("서")
            c = rx.sub("", c)
            mod = m
            break
    words = c.split()
    if not words:
        return None
    # "통지하지 아니할 수 있다": negation inside the modality → verb is the word before, mod gets "+not"
    if len(words) >= 2 and re.fullmatch(r"아니(할|하|한|하여|하도록|하게)?", words[-1]) and words[-2].endswith("지"):
        words = words[:-2] + [words[-2][:-1] + "다"]
        mod = mod + "+not" if mod != "declarative" else "negation"
    w = words[-1]
    lem = None
    for form, base in _CONJ:
        if w.endswith(form) and len(w) >= len(form):
            stem = w[: -len(form)]
            lem = stem + base
            break
    if lem is None:
        if w.endswith("다"):
            lem = w
        elif via_seo:
            lem = _dict_form(w)
        else:
            return None
    # causative "X하게 하다" / "X하도록 하다": the caused action carries the meaning
    if lem == "하다" and len(words) >= 2 and re.search(r"(하게|하도록|되도록|받게|받도록)$", words[-2]):
        inner = re.sub(r"(게|도록)$", "다", words[-2])
        r = lemma(inner)
        if r:
            return r[0], words[-2] + " 하다", mod
    if lem == "그러하다":      # "다만, … 경우에는 그러하지 아니하다": exemption from the main norm
        return "proviso_exempt", "그러하지 아니하다", mod
    # light verbs: "신고하다" → 신고; "조치를 하다" / "승인을 받다" → the object noun
    for lv in LIGHT:
        if lem.endswith(lv):
            noun = lem[: -len(lv)]
            if len(noun) == 1:      # 정하다, 말하다, 가하다: the verb is not noun + 하다
                return lem, lem, mod
            if noun:
                return (noun if lv != "받다" else noun + "받다"), lem, mod
            if len(words) >= 2:
                obj = JOSA_TAIL.sub("", words[-2])
                if obj and obj != words[-2]:
                    return (obj if lv != "받다" else obj + "받다"), f"{obj} {lv}", mod
            return lv, lem, mod
    return lem, lem, mod


# editable seed families: Lean symbol → members (action keys). One event predicate per family.
FAMILIES: dict[str, list[str]] = {
    "report":      ["신고", "보고", "제출", "통보"],
    "notify":      ["통지", "알리다", "고지", "안내"],
    "publish":     ["공개", "공고", "공표", "게시", "고시"],
    "approve":     ["허가", "승인", "인가", "등록", "지정", "인증", "면허", "허가받다", "승인받다", "인가받다",
                    "등록받다", "지정받다", "인증받다"],
    "revoke":      ["취소", "철회", "정지", "해제", "말소", "폐지", "해임", "해촉", "면직"],
    "appoint":     ["임명", "위촉", "선임", "선출", "임용", "추천"],
    "establish":   ["두다", "설치", "설립", "구성", "운영"],
    "delegate":    ["정하다"],
    "apply_mutatis": ["준용"],
    "deem":        ["보다"],
    "impose":      ["부과", "징수", "처하다", "가산"],
    "pay":         ["지급", "납부", "내다", "환급", "배상", "보상", "보조"],
    "order":       ["명령", "명하다", "요구", "요청"],
    "recommend":   ["권고", "권장", "지도"],
    "inspect":     ["조사", "검사", "점검", "출입", "확인", "감독", "감사"],
    "consult":     ["협의", "의견 듣다", "듣다", "심의", "의결", "거치다", "자문"],
    "decide":      ["결정", "판단", "인정", "재결", "처분"],
    "destroy":     ["파기", "삭제", "폐기", "말소"],
    "collect_use": ["수집", "이용", "처리", "보유", "생성"],
    "provide":     ["제공", "이전", "전송", "공유", "위탁"],
    "comply":      ["따르다", "준수", "이행", "갖추다"],
    "plan":        ["수립", "시행", "마련", "작성", "추진"],
    "support":     ["지원", "협조", "노력"],
    "apply":       ["신청", "청구", "제기", "이의신청"],
    "protect":     ["보호", "보장", "보전"],
    "lose":        ["잃다", "상실", "소멸"],
    "violate":     ["위반", "위배"],
    "refuse":      ["거부", "거절", "반려"],
    "keep":        ["보관", "보존", "관리", "유지"],
    "regard":      ["고려", "존중", "참작", "감안"],
    "perform":     ["수행", "실시", "집행", "대행"],
    "restrict":    ["제한", "금지", "차단"],
    "include":     ["포함", "구분", "표시", "명시", "기재"],
    "consent":     ["동의", "동의받다"],
    "take_measure": ["조치"],
    "define":      ["말하다"],
    "exempt":      ["proviso_exempt", "면제", "감면", "감경"],
    "apply_law":   ["적용"],
}


def family_of(key: str) -> str:
    for fam, mem in FAMILIES.items():
        if key in mem:
            return fam
    return ""
