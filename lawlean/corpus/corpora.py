# SPDX-License-Identifier: Apache-2.0
"""Adapters for the sibling repositories (admrule-kr, ordinance-kr, precedent-kr): each turns one file into (docinfo, parsed).

[한국어]
legalize-kr 자매 저장소 어댑터: 행정규칙(admrule-kr), 자치법규(ordinance-kr), 판례(precedent-kr).

각 어댑터는 파일 하나를 (docinfo, parsed) 로 바꾼다.
  docinfo : docs_{corpus}.jsonl 한 줄 (uid, 제목, 발령기관/지자체, 날짜 …)
  parsed  : parse.parse_text 와 같은 모양 {"meta","articles","buchik","preamble"} (+ 판례는 "sections")
ID 접두: R=행정규칙, O=자치법규, J=판례 (lawlean/corpus/ids.py)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Iterator

from .ids import normalize_title
from .parse import parse_text, split_frontmatter

# 위계 (Lean Tier 와 맞춤). 숫자가 작을수록 상위.
TIER = {"헌법": 0, "법률": 1, "대통령령": 2, "총리령": 3, "부령": 3, "행정규칙": 4,
        "조례": 5, "자치규칙": 6, "판례": 9}


def law_tier(kind: str) -> int:
    if kind in TIER:
        return TIER[kind]
    if kind.endswith("부령") or kind.endswith("령"):
        return 3
    if kind.endswith("규칙"):  # 대법원규칙, 국회규칙 등
        return 3
    return 3


# ---------------------------------------------------------------- 행정규칙
def iter_admrule(repo: Path) -> Iterator[tuple[dict, dict]]:
    for f in sorted(repo.rglob("본문.md")):
        try:
            doc = parse_text(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001  (깨진 YAML 등은 건너뛰고 보고)
            print(f"[skip] {f}: {e!r}", file=sys.stderr)
            continue
        m = doc["meta"]
        rid = str(m.get("행정규칙ID") or "").strip() or "S" + str(m.get("행정규칙일련번호", "")).strip()
        title = str(m.get("행정규칙명", ""))
        info = {
            "uid": f"R{rid}", "corpus": "admrule", "title": title, "title_norm": normalize_title(title),
            "kind": m.get("행정규칙종류"), "tier": TIER["행정규칙"],
            "issuer": (m.get("기관경로") or [m.get("소관부처명")])[-1], "issuer_path": m.get("기관경로") or [],
            "ministry": m.get("소관부처명"), "promulgated": str(m.get("발령일자", "")),
            "effective": str(m.get("시행일자", "")), "status": "현행" if m.get("현행여부") == "Y" else str(m.get("현행여부")),
            "file": str(f.relative_to(repo)), "body_source": m.get("본문출처"),
        }
        yield info, doc


# ---------------------------------------------------------------- 자치법규
ORD_KIND_TIER = {"조례": TIER["조례"], "의회규칙": TIER["자치규칙"], "규칙": TIER["자치규칙"],
                 "훈령": TIER["자치규칙"] + 1, "예규": TIER["자치규칙"] + 1, "고시": TIER["자치규칙"] + 1}


def iter_ordinance(repo: Path) -> Iterator[tuple[dict, dict]]:
    for f in sorted(repo.rglob("본문.md")):
        try:
            doc = parse_text(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001  (깨진 YAML 등은 건너뛰고 보고)
            print(f"[skip] {f}: {e!r}", file=sys.stderr)
            continue
        m = doc["meta"]
        oid = str(m.get("자치법규ID") or "").strip() or "S" + str(m.get("자치법규일련번호", "")).strip()
        gov = m.get("지자체구분") or {}
        kind = str(m.get("자치법규종류", ""))
        title = str(m.get("자치법규명", ""))
        info = {
            "uid": f"O{oid}", "corpus": "ordinance", "title": title, "title_norm": normalize_title(title),
            "kind": kind, "tier": ORD_KIND_TIER.get(kind, 7),
            "issuer": m.get("지자체기관명"), "region": gov.get("광역"), "local": gov.get("기초"),
            "promulgated": str(m.get("공포일자", "")), "effective": str(m.get("시행일자", "")),
            "status": "현행", "file": str(f.relative_to(repo)),
            "source_errors": m.get("원문오류") or [],
        }
        yield info, doc


# ---------------------------------------------------------------- 판례
RE_SECTION = re.compile(r"^##\s+(.+?)\s*$", re.M)
RE_BRACKET = re.compile(r"\[(\d+)\]")


def split_numbered(text: str) -> list[tuple[int, str]]:
    """'[1] … [2] …' → [(1,…),(2,…)]. 번호가 없으면 [(0, 전체)]."""
    text = text.strip()
    if not text:
        return []
    parts = RE_BRACKET.split(text)
    if len(parts) == 1:
        return [(0, text)]
    out = []
    if parts[0].strip():
        out.append((0, parts[0].strip()))
    for i in range(1, len(parts), 2):
        out.append((int(parts[i]), parts[i + 1].strip().rstrip("/").strip()))
    return out


def parse_precedent(src: str) -> dict[str, Any]:
    meta, body = split_frontmatter(src)
    sections: dict[str, str] = {}
    pos = [(m.start(), m.end(), m.group(1)) for m in RE_SECTION.finditer(body)]
    for i, (s, e, name) in enumerate(pos):
        end = pos[i + 1][0] if i + 1 < len(pos) else len(body)
        sections[name] = (sections.get(name, "") + "\n" + body[e:end]).strip()
    return {"meta": meta, "sections": sections,
            "holdings": split_numbered(sections.get("판시사항", "")),
            "summaries": split_numbered(sections.get("판결요지", "")),
            "ref_articles": split_numbered(sections.get("참조조문", "")),
            "ref_cases": split_numbered(sections.get("참조판례", ""))}


def iter_precedent(repo: Path) -> Iterator[tuple[dict, dict]]:
    for f in sorted(repo.rglob("*.md")):
        if f.name == "README.md" or f.parent == repo:
            continue
        try:
            doc = parse_precedent(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[skip] {f}: {e!r}", file=sys.stderr)
            continue
        m = doc["meta"]
        jid = str(m.get("판례일련번호", "")).strip()
        info = {
            "uid": f"J{jid}", "corpus": "precedent", "title": str(m.get("사건명", "")),
            "case_no": str(m.get("사건번호", "")), "court": m.get("법원명"),
            "court_level": f.parent.name, "case_type": f.parent.parent.name,
            "decided": str(m.get("선고일자", "")), "tier": TIER["판례"], "file": str(f.relative_to(repo)),
            "n_holdings": len(doc["holdings"]), "has_ref_articles": bool(doc["ref_articles"]),
            "has_ref_cases": bool(doc["ref_cases"]), "body_chars": len(doc["sections"].get("판례내용", "")),
        }
        yield info, doc


ADAPTERS = {"admrule": iter_admrule, "ordinance": iter_ordinance, "precedent": iter_precedent}
