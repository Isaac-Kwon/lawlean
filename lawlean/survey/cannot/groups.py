# SPDX-License-Identifier: Apache-2.0
"""HS1: stem classes of the attached verb. The class is a derived grouping for the labelling step, not a legal category.

The key of a hit is its attached verb (`attached`: 청구하다, 받다, 하다 ...). The class comes from the noun of a
noun+하다/되다 verb or from the native verb; anything not listed is `other`. Order matters: the first matching class wins.
"""
from __future__ import annotations

CLASSES: list[tuple[str, tuple[str, ...]]] = [
    ("claim_defence", ("청구", "대항", "주장", "항변", "요구", "행사", "상계", "원용", "대위", "반환", "구상", "배상", "변제", "압류",
                        "추급", "공제", "회수", "환수", "징수", "추징", "변상", "보상", "감액", "채권", "권리", "이의", "몰수", "수령", "상환", "갚")),
    ("disposal", ("처분", "양도", "담보", "양수", "매각", "증여", "매매", "거래", "임대", "전대", "질권", "설정", "이전", "취득",
                   "소유", "상속", "승계", "매도", "매수", "대여", "대부", "교환", "환가", "분할", "합병", "소멸", "점유", "보유", "철거", "공매", "등기")),
    ("office", ("겸직", "겸", "취임", "임용", "임명", "위촉", "선임", "선출", "재임", "연임", "재직", "채용", "보임", "해임", "파면",
                 "면직", "중임", "대행", "직무", "복직", "근무", "종사", "피선", "당선", "후보", "위원", "추천", "지명", "겸임", "취업", "퇴직",
                 "복무", "고용", "전보", "전직", "영위", "평정", "취업", "선정", "파견", "휴직")),
    ("procedural", ("신청", "제기", "제출", "항소", "상고", "불복", "소", "고소", "고발", "신고", "진정", "청원", "심판", "제소",
                     "재심", "항고", "심사", "소송", "재판", "송달", "통지", "공고", "공개", "열람", "등록", "접수", "조회", "의견", "출석",
                     "진술", "증언", "참석", "참여", "응시", "응모", "입찰", "투표", "참가", "기피", "회피")),
    ("authority_act", ("결정", "의결", "허가", "지정", "승인", "인가", "명령", "징계", "취소", "해제", "해지", "철회", "변경", "무효",
                        "확정", "개시", "면제", "부과", "선고", "판결", "인정", "인증", "등재", "지급", "교부", "발급", "교체", "정지")),
    ("exceed_limit", ("초과", "넘", "상회", "하회", "미달", "초과하")),
    ("purpose_ability", ("달성", "완료", "완성", "마치", "끝내", "종결", "충족", "회복", "확보", "감당", "견디", "책임지", "부담")),
    ("cognition", ("확인", "알", "알아보", "식별", "예측", "예견", "예상", "파악", "판독", "산정", "산출", "계산", "특정", "구분", "판단", "발견", "증명",
                    "입증", "기대", "조사", "측정", "평가", "추정", "조작", "조종")),
    ("continuation", ("계속", "유지", "지속", "연장", "존속", "보존", "보전", "보호", "지키", "준수", "이행")),
    ("refusal", ("거부", "거절", "포기", "응", "회피", "기피", "동의", "수용", "수리")),
    ("money_flow", ("이체", "입금", "지출", "출납", "수납", "납입", "발행", "충당", "배정", "분양", "반납", "입주")),
    ("conduct_use", ("사용", "이용", "영업", "운영", "개설", "설립", "출입", "수행", "이행", "납부", "납입", "운행", "운전", "조업", "제조", "판매",
                      "수출", "수입", "반출", "반입", "채취", "방류", "배출", "설치", "건축", "건설", "착공", "개발", "경영", "관리", "보관",
                      "소지", "휴대", "표시", "광고", "선전", "홍보", "생산", "공급", "제공", "보급", "방해", "침해", "누설", "공개",
                      "실시", "처리", "집행", "적용", "진행", "시행", "개최", "소집", "체결", "활용", "관여", "작성", "첨부", "가입", "통보", "요청",
                      "보고", "기재", "게재", "게시", "서명", "서명날인", "시정", "협의", "부여", "구성", "조정", "제한")),
]
NATIVE_CLASS = {"받다": "obtain", "볼": "deem", "보다": "deem", "되다": "deem_status", "알다": "unknowable", "있다": "exist",
                "없다": "exist", "하다": "bare_do", "아니하다": "double_negation", "않다": "double_negation", "못하다": "double_negation",
                "얻다": "obtain", "가지다": "obtain", "갖다": "obtain", "넘다": "exceed_limit", "두다": "do_place", "내다": "do_place", "주다": "do_place"}


def stem_class(attached: str, noun: str, double_negation: bool) -> str:
    if double_negation:
        return "double_negation"
    if attached in NATIVE_CLASS:
        return NATIVE_CLASS[attached]
    key = noun or attached[:-1]
    for name, words in CLASSES:
        if key in words:
            return name
    for name, words in CLASSES:        # a longer noun that ends in a listed one (반환청구, 손해배상)
        if noun and any(noun.endswith(w) and len(w) >= 2 for w in words):
            return name
    if attached.endswith("받다"):
        return "obtain"
    if attached.endswith("되다") and noun:
        return "passive_other"
    return "other"
