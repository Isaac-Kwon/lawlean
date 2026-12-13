# SPDX-License-Identifier: Apache-2.0
"""Addenda (부칙) units: ids, the block/article scan, 헌법재판소 annotations and references into a 부칙 (SP1b).

A 부칙 is a list of blocks, one per amending act (`부칙 <제8793호,2007.12.21>`). Its articles are not units of the
statute, so they get their own ids, keyed by the act's promulgation number (stable across amendments):
  L{법령ID}.B{공포번호}              a 부칙 block        예) L001327.B8793
  L{법령ID}.B{공포번호}.A{조}[_{가지}] an article of it   예) L001327.B8793.A2
A block whose header carries no number keeps the old law-level id L{법령ID}.부칙.

[한국어]
부칙 단위 ID. 부칙 조문은 본문 단위가 아니므로 개정 법률의 공포번호로 따로 id 를 매긴다.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterator

from . import ids

RE_BLOCK = re.compile(r"^부칙(?:\(([^)]*)\))?\s*<([^>]*)>\s*$")
RE_PROM = re.compile(r"제(\d+)호")
RE_ART_LINE = re.compile(r"^제(\d+)조(?:의(\d+))?(?![\d가-힣]*항)(?=[\s(<]|$)")
RE_ART_SURFACE = re.compile(r"^제(\d+)조(?:의(\d+))?")
# "법인세법 부칙(2008.12.26 법률 제9267호) 제9조는 …": the annotation names the 부칙 article itself
RE_NAMED = re.compile(r"부칙\s*\([^)]*?제(\d+)호\)\s*제(\d+)조(?:의(\d+))?")

_SUFFIX = re.compile(r"\s*(?:중|일부|전부)?\s*개정\s*(?:법률|령|규칙)$|\s*(?:제정|폐지)\s*(?:법률|령|규칙)$|\s*등$")
_BEFORE_A = re.compile(r"제(\d+)호\s*「?(?P<name>[^」()]{0,60}?)」?\s*부칙\s*$")
_BEFORE_B = re.compile(r"「(?P<name>[^」(]{1,40})\([^)]*?제(\d+)호\)」\s*부칙\s*$")


def promulgation_no(header: str) -> int | None:
    m = RE_PROM.search(header or "")
    return int(m.group(1)) if m else None


def block_uid(law_uid: str, prom: int | None) -> str:
    return f"{law_uid}.B{prom}" if prom else f"{law_uid}.부칙"


def article_uid(law_uid: str, prom: int | None, num: int, branch: int = 0) -> str:
    return f"{block_uid(law_uid, prom)}.{ids.seg('article', num, branch)}" if prom else f"{law_uid}.부칙"


def parse_uid(uid: str) -> tuple[str, int, tuple[int, int] | None] | None:
    """`L001327.B8793.A2_1` → ("L001327", 8793, (2, 1)); a block id gives article None; anything else None."""
    m = re.fullmatch(r"(L\d+)\.B(\d+)(?:\.A(\d+)(?:_(\d+))?)?", uid)
    if not m:
        return None
    return m.group(1), int(m.group(2)), (int(m.group(3)), int(m.group(4) or 0)) if m.group(3) else None


def is_buchik_uid(uid: str) -> bool:
    return bool(re.search(r"\.B\d+(?:\.A\d+(?:_\d+)?)?$", uid)) or uid.endswith(".부칙")


def block_articles(text: str) -> set[tuple[int, int]]:
    """(조, 가지) of the lines of a block's text that open an article (`제2조 삭제`, `제3조 (제목) …`)."""
    out = set()
    for ln in text.splitlines():
        m = RE_ART_LINE.match(ln.strip())
        if m:
            out.add((int(m.group(1)), int(m.group(2) or 0)))
    return out


def blocks_of(doc: dict) -> dict[int, set[tuple[int, int]]]:
    """promulgation number → articles of that block, from a parsed law (`parse_text`)."""
    out: dict[int, set] = {}
    for b in doc.get("buchik") or []:
        n = promulgation_no(b.get("promulgation") or "")
        if n is None:
            continue
        arts = block_articles(b.get("text") or "")
        arts |= {(int(m.group(1)), int(m.group(2) or 0)) for a in b.get("articles") or []
                 for m in [RE_ART_SURFACE.match(a.get("label") or "")] if m}
        out.setdefault(n, set()).update(arts)
    return out


def scan_annotations(lines: Iterator[str] | list[str], law_uid: str, annotations: Callable[[str], list[dict]]
                     ) -> Iterator[tuple[str, dict]]:
    """(target uid, annotation) for every 헌법재판소 annotation line of a law's Markdown. Main text: the article above;
    부칙: the 부칙 article above (`이 조`), or the one the annotation names, else the block, else the law's 부칙."""
    head = re.compile(r"^#{2,6}\s*제(\d+)조(?:의(\d+))?")
    cur = law_uid
    in_buchik, prom, art = False, None, None
    for ln in lines:
        m = head.match(ln)
        if m:
            cur = f"{law_uid}.A{m.group(1)}" + (f"_{m.group(2)}" if m.group(2) else "")
            in_buchik = False
        elif ln.startswith("## 부칙"):
            in_buchik, prom, art = True, None, None
            cur = f"{law_uid}.부칙"
        elif in_buchik:
            s = ln.strip()
            if (b := RE_BLOCK.match(s)):
                prom, art = promulgation_no(b.group(2)), None
                cur = block_uid(law_uid, prom)
            elif (a := RE_ART_LINE.match(s)):
                art = (int(a.group(1)), int(a.group(2) or 0))
                cur = article_uid(law_uid, prom, *art)
        if "헌법" in ln and "[" in ln:
            for c in annotations(ln):
                target = cur
                if in_buchik and (n := RE_NAMED.search(c.get("part") or "")):
                    target = article_uid(law_uid, int(n.group(1)), int(n.group(2)), int(n.group(3) or 0))
                yield target, c


def _name_candidates(name: str) -> list[str]:
    name = name.strip(" 「」")
    out, seen = [], set()
    for n in (name, _SUFFIX.sub("", name), re.sub(r"(?:일부|전부|중)?개정(?:법률|령)$", "", name),
              re.sub(r"(?:일부|전부)?개정(?:법률|령)$|(?:제정|폐지)(?:법률|령)$", "", name)):
        n = n.strip()
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def resolve_ref(text: str, start: int, surface: str, resolve: Callable[[str], str | None], host: list[str],
                blocks: Callable[[str], dict[int, set]], title: Callable[[str], str | None] = lambda lid: None
                ) -> dict | None:
    """A reference "…법률 제N호 X법 일부개정법률 부칙 제M조" → {dst, law_id, law_name, promulgation}, or None when the
    text names no act number, the law is unknown, or the law has no such block or article.
    `host`: the law ids that a bare "법 제N호 부칙" may mean (this law, its parent); `blocks(law_id)`: promulgation → articles."""
    sm = RE_ART_SURFACE.match(surface)
    if not sm:
        return None
    num, branch = int(sm.group(1)), int(sm.group(2) or 0)
    head = text[max(0, start - 110):start]
    m = _BEFORE_B.search(head)
    name = m.group("name") if m else None
    prom = int(m.group(2)) if m else None
    if not m and (m := _BEFORE_A.search(head)):
        name, prom = m.group("name"), int(m.group(1))
    if prom is None:
        return None
    cands: list[tuple[str, str | None]] = []
    if name and name.strip() not in ("", "법"):
        for n in _name_candidates(name):
            lid = resolve(n)
            if lid:
                cands.append((lid, n))
                break
    elif not name or name.strip() in ("", "법"):
        cands = [(h, None) for h in host if h]
    for lid, nm in cands:
        arts = blocks(lid).get(prom)
        if arts is not None and (num, branch) in arts:
            uid = article_uid(ids.law_uid(lid), prom, num, branch)
            # a cite that names no law ("법 제N호 부칙") takes the title of the law whose block was found
            return {"dst": uid, "law_id": lid, "law_name": nm or title(lid), "promulgation": prom}
    return None
