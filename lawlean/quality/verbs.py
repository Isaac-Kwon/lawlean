# SPDX-License-Identifier: Apache-2.0
"""Legal verb lexicon candidates (PLAN Q1.3): clause-final predicate frequencies with hand-listed
near-synonym groups. The groups and notes are review candidates for the maintainer, not settled definitions."""
from __future__ import annotations

# (group members, needs a distinction in the Lean vocabulary, note)
GROUPS: list[tuple[tuple[str, ...], bool, str]] = [
    (("통지하다", "통보하다", "알리다", "고지하다", "안내하다"), True,
     "All tell someone something; addressee and legal effect may differ (통지/고지 can start periods)."),
    (("공고하다", "고시하다", "공표하다", "공개하다", "게시하다"), True,
     "Publication forms; 고시 can itself be a normative instrument."),
    (("신고하다", "보고하다", "제출하다", "통보하다"), True,
     "Submission to an authority; 신고 may need acceptance (수리) to take effect."),
    (("허가하다", "인가하다", "승인하다", "등록하다", "지정하다", "인증하다", "허가받다", "인가받다", "승인받다"), True,
     "Administrative acts with different legal effects."),
    (("취소하다", "철회하다", "정지하다", "해제하다", "말소하다", "폐지하다"), True,
     "Ending or suspending effect; retroactivity differs."),
    (("갈음하다", "대신하다", "대체하다"), True,
     "Substitution of one act for another: model as alternative performance (alt), not as identity."),
    (("보다", "간주하다", "추정하다"), True, "본다 is a deeming rule; 추정한다 can be rebutted."),
    (("적용하다", "준용하다", "따르다"), True, "준용 applies a rule with the necessary changes."),
    (("두다", "설치하다", "설립하다", "구성하다", "운영하다"), False, ""),
    (("명하다", "명령하다", "요구하다", "요청하다"), True, "Binding order versus request."),
    (("권고하다", "권장하다", "지도하다"), False, "Non-binding steering."),
    (("조사하다", "검사하다", "점검하다", "확인하다", "감독하다", "감사하다"), True, "Different powers and procedures."),
    (("지급하다", "납부하다", "내다", "환급하다", "배상하다", "보상하다"), True,
     "Direction of payment matters; 배상 (unlawful harm) differs from 보상 (lawful loss)."),
    (("부과하다", "징수하다", "처하다"), True, "Imposing, collecting and sentencing are separate acts."),
    (("심의하다", "의결하다", "협의하다", "자문하다", "거치다"), True, "Deliberation, resolution and consultation."),
    (("결정하다", "인정하다", "판단하다", "처분하다"), False, ""),
    (("제공하다", "이전하다", "위탁하다", "공유하다"), True, "Who controls the thing afterwards differs."),
    (("파기하다", "삭제하다", "폐기하다"), False, ""),
    (("임명하다", "위촉하다", "선임하다", "임용하다"), True, "Appointment types differ by appointee status."),
    (("보관하다", "보존하다", "관리하다", "유지하다"), False, ""),
    (("수립하다", "마련하다", "작성하다", "시행하다"), False, ""),
    (("제한하다", "금지하다"), True, "Restriction versus prohibition."),
    (("면제하다", "감면하다", "감경하다"), True, "Full versus partial relief."),
    (("거부하다", "거절하다", "반려하다"), False, ""),
]

# decompose keys that are artefacts of "N으로 하다"
RENAME = {"목적 하다": "목적으로 하다"}
FORCED = ("갈음하다",)
_SPACED_ACTIONS = ("조치", "지원", "결정", "신청", "청문")      # "조치를 하다": the noun is the action
_NEGATION = ("않다", "않는다")                                   # modality, not a verb


def clean(lemma: str) -> str | None:
    """Lexicon form of a decompose lemma, or None for artefacts ("금액으로 하다" read as "금액 하다")."""
    if lemma in RENAME:
        return RENAME[lemma]
    if lemma in _NEGATION:
        return None
    noun, _, verb = lemma.partition(" ")
    if verb == "받다" or (verb == "하다" and noun in _SPACED_ACTIONS):
        return noun + verb
    if verb in ("하다", "되다") and not noun.endswith(("게", "도록")):
        return None
    return lemma


def relatives(lemma: str, known: set[str]) -> tuple[list[str], bool, str]:
    near: list[str] = []
    flag, notes = False, []
    for members, needs, note in GROUPS:
        if lemma in members:
            near += [m for m in members if m != lemma and m in known and m not in near]
            flag = flag or needs
            if note:
                notes.append(note)
    return near, flag, " ".join(notes)
