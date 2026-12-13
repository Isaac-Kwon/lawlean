# SPDX-License-Identifier: Apache-2.0
"""Parser for the '참조조문' (cited provisions) and '참조판례' (cited precedents) sections of precedents, which use many inconsistent notations.

[한국어]
판례 '참조조문' · '참조판례' 섹션 파서.

참조조문 예 (판례마다 표기가 제각각):
  헌법 제37조 제2항, 국가배상법 제2조 제1항
  구 예금자보호법(1997. 12. 31. 법률 제5492호로 개정되어 1998. 9. 16. 법률 제5556호로 개정되기 전의 것) 제2조 제2호 (라)목
  [1] 형법 제268조 / [2] 형법 제268조
  가. 소득세법 제4조 제3항 / 나. 소득세법시행령 제45조 제1항
  법인세법(구) 제66조 제1항,  부가가치세법 제7조 제1항, 제1조 제3항   ← 이름 생략 = 앞 법령
참조판례 예:
  대법원 2017. 9. 21. 선고 2017도7687 판결(공2017하, 2047), 헌법재판소 2015. 9. 24. 선고 2014헌바154 … 결정
  대법원 1986.1.21 선고 85도2514 판결, 1986.6.10 선고 86도700 판결   ← 법원 생략 = 앞 법원
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator

from .ids import MOK_ORDER

RE_GROUP = re.compile(r"\[(\d+)\]|(?:^|(?<=[\s/]))([" + MOK_ORDER + r"])\.\s?(?=[가-힣\s])")
RE_DATE = re.compile(r"(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})")
RE_CHAIN = re.compile(
    r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?"
    r"(?:\s*제\s*(\d+)\s*항)?"
    r"(?:\s*제\s*(\d+)\s*호(?:\s*의\s*(\d+))?)?"
    r"(?:\s*\(?([" + MOK_ORDER + r"])\)?\s*목)?")
RE_FIRST_ART = re.compile(r"제\s*\d+\s*조")


@dataclass
class PrecRef:
    group: int                 # [n] 또는 가/나(1,2…) — 판시사항 번호와 대응. 0 = 번호 없음
    law_name: str
    old: bool                  # '구' 법령 표시
    version_note: str          # 괄호 안 판본 설명 원문
    cutoff: str | None         # 판본 기준일 YYYY-MM-DD
    cutoff_mode: str           # before(개정되기 전) | at(개정된 것/시행) | decided(선고일 기준, 추정)
    parts: list[tuple[str, int, int]] = field(default_factory=list)
    surface: str = ""


def _split_top(text: str, seps: str = ",") -> list[str]:
    """괄호 깊이 0 의 구분자로 자른다."""
    out, depth, cur = [], 0, []
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in seps and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [x.strip() for x in out if x.strip()]


def _groups(text: str) -> list[tuple[int, str]]:
    text = text.replace("［", "[").replace("］", "]")
    text = re.sub(r"\s+", " ", text).strip()
    marks = list(RE_GROUP.finditer(text))
    if not marks:
        return [(0, text)]
    out = []
    if text[:marks[0].start()].strip(" /"):
        out.append((0, text[:marks[0].start()].strip(" /")))
    for i, m in enumerate(marks):
        n = int(m.group(1)) if m.group(1) else MOK_ORDER.index(m.group(2)) + 1
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((n, text[m.end():end].strip(" /")))
    return out


def _version(paren: str) -> tuple[str | None, str]:
    dates = RE_DATE.findall(paren)
    if not dates:
        return None, "decided"
    if "전의 것" in paren or "폐지되기 전" in paren:
        y, m, d = dates[-1]           # '…로 개정되어 … 로 개정되기 전의 것' → 마지막 날짜 직전
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}", "before"
    y, m, d = dates[-1]
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}", "at"


def parse_ref_articles(text: str) -> Iterator[PrecRef]:
    for group, chunk in _groups(text):
        last_name, last_old, last_note, last_cut = "", False, "", (None, "decided")
        for tok in _split_top(chunk, ",/"):
            m = RE_FIRST_ART.search(tok)
            # 이름 부분(괄호 깊이 0 에서 첫 '제N조' 앞)
            prefix, chain = (tok[:m.start()], tok[m.start():]) if m else (tok, "")
            parens = re.findall(r"\(((?:[^()]|\([^()]*\))*)\)", prefix)
            name = re.sub(r"\((?:[^()]|\([^()]*\))*\)", "", prefix).strip()
            old = name.startswith("구 ") or name.startswith("구") and len(name) > 1 and name[1] == " " \
                or any(p.strip() == "구" for p in parens)
            name = re.sub(r"^구\s+", "", name).strip(" .")
            name = re.sub(r"^[" + MOK_ORDER + r"]\.\s*", "", name)          # 앞 그룹표시 '나.' 잔여
            name = re.sub(r"^(?:같은\s*법|동법)\s*", lambda _: (last_name + " ") if last_name else "", name).strip()
            if name and re.match(r"^(?:제\s*\d|[" + MOK_ORDER + r"]$|[" + MOK_ORDER + r"]\s*목)", name) or name and (name.endswith("부칙") or len(name) < 2):
                # '제4항' 처럼 조 없이 이어진 조각, 부칙 인용 → v0 에서는 건너뜀
                continue
            if not name and not chain:
                continue
            if name:
                note = " ".join(p for p in parens if p.strip() != "구")
                last_name, last_old, last_note = name, old, note
                last_cut = _version(note) if note else (None, "decided")
            if not last_name or not chain:
                continue
            for cm in RE_CHAIN.finditer(chain):
                parts = [("article", int(cm.group(1)), int(cm.group(2) or 0))]
                if cm.group(3):
                    parts.append(("paragraph", int(cm.group(3)), 0))
                if cm.group(4):
                    parts.append(("item", int(cm.group(4)), int(cm.group(5) or 0)))
                if cm.group(6):
                    parts.append(("subitem", MOK_ORDER.index(cm.group(6)) + 1, 0))
                yield PrecRef(group, last_name, last_old, last_note, last_cut[0], last_cut[1], parts, cm.group(0))


RE_CASE = re.compile(
    r"(?:(?P<court>대법원|헌법재판소|[가-힣]{2,12}(?:고등|지방|가정|행정|특허|회생)법원(?:\s*[가-힣]{1,6}지원)?|[가-힣]{2,10}지원)\s*)?"
    r"(?P<date>\d{4}\s*\.\s*\d{1,2}\s*\.\s*\d{1,2}\s*\.?)\s*(?:자|선고)?\s*"
    r"(?P<no>\d{2,4}\s*[가-힣]{1,3}\s*\d+)")


def parse_ref_cases(text: str) -> Iterator[dict]:
    text = re.sub(r"\s+", " ", text)
    last_court = None
    for m in RE_CASE.finditer(text):
        court = m.group("court") or last_court
        last_court = court
        y, mo, d = RE_DATE.search(m.group("date")).groups()
        yield {"court": court, "date": f"{int(y):04d}-{int(mo):02d}-{int(d):02d}",
               "case_no": re.sub(r"\s+", "", m.group("no")), "surface": m.group(0).strip()}
