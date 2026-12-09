"""안정 ID 규칙.

단위 ID (ASCII, Lean 식별자로 바로 쓸 수 있게):
  L{법령ID}                         법령        예) L001706  (민법)
  L{법령ID}.A{조}[_{가지}]           조          예) L001706.A14_2  (제14조의2)
  ... .P{항}                         항          예) L001706.A5.P1
  ... .I{호}[_{가지}]                호          예) L011357.A2.I1_2  (제2조제1호의2)
  ... .S{목}[_{가지}]                목 (가=1)   예) L011357.A2.I1.S3 (제2조제1호다목)

법령ID 는 개정되어도 유지되는 값(법령MST 는 개정마다 바뀜)이라 키로 쓴다.
한글 표기(민법 제14조의2제1항)는 label_ko 로 별도 보관한다.
"""
from __future__ import annotations

import re
import unicodedata

MOK_ORDER = "가나다라마바사아자차카타파하"

_PREFIX = {"article": "A", "paragraph": "P", "item": "I", "subitem": "S"}


def law_uid(law_id: str) -> str:
    return f"L{law_id}"


def seg(kind: str, num: int, branch: int = 0) -> str:
    return f"{_PREFIX[kind]}{num}" + (f"_{branch}" if branch else "")


def label_ko(kind: str, num: int, branch: int = 0) -> str:
    if kind == "article":
        return f"제{num}조" + (f"의{branch}" if branch else "")
    if kind == "paragraph":
        return f"제{num}항"
    if kind == "item":
        return f"제{num}호" + (f"의{branch}" if branch else "")
    if kind == "subitem":
        return MOK_ORDER[num - 1] + (f"의{branch}" if branch else "") + "목"
    raise ValueError(kind)


def normalize_title(title: str) -> str:
    """법령명 비교용 정규화: NFC, 공백 제거, 가운뎃점 통일."""
    t = unicodedata.normalize("NFC", title)
    t = t.replace("·", "ㆍ").replace("・", "ㆍ").replace("‧", "ㆍ")
    return re.sub(r"\s+", "", t)


def make_uid(law_id: str, parts: list[tuple[str, int, int]]) -> str:
    return ".".join([law_uid(law_id)] + [seg(k, n, b) for k, n, b in parts])
