# SPDX-License-Identifier: Apache-2.0
"""References inside one law, which law.go.kr does not link: an independent deterministic check of every edge and
a second pass for reference-like text with no edge. Flags and candidates are review candidates, not errors."""
from __future__ import annotations

import re
from collections import Counter

from lawlean.verify import core

LIST_WORD = r"(?:\s*(?:,|ㆍ|및|또는|와|과|이나|나|부터|까지|내지))"
UNIT_TAIL = r"(?:제\d+[항호](?:의\d+)?|[" + core.MOK + r"]목)*"
# a citation list that opens with another law, ending where the checked reference starts
RE_OTHER_LAW_LIST = re.compile(
    r"(?:「(?P<name>[^」]+)」|(?<![가-힣」)\"”])(?P<word>[법영])(?=\s))\s*(?:제\d+[편장절관]\s*)*"
    r"(?:제\d+조(?:의\d+)?" + UNIT_TAIL + LIST_WORD + r"+\s*)*"
    r"(?:제\d+조(?:의\d+)?" + UNIT_TAIL + LIST_WORD + r"*\s*)$")
RE_JUST_AFTER_ARTICLE = re.compile(r"제(\d+)조(?:의(\d+))?(?:제\d+항)?\s*$")
RE_ART_MENTION = re.compile(r"제(\d+)조(?:의(\d+))?|(?<![가-힣])이\s*조(?![가-힣])")

# reference-like text, for the second pass. One match per written reference; the parts are one chain.
RE_CANDIDATE = re.compile(
    r"(?P<art>제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호(?:의\d+)?)?)"
    r"|(?P<para>제\d+항(?:제\d+호(?:의\d+)?)?)"
    r"|(?P<item>제\d+호(?:의\d+)?)"
    r"|(?P<relative>(?<![가-힣])전\d?(?:조|항|호)(?=제|의|에|[\s,ㆍ.)]))"
    r"|(?P<same>같은\s*[조항호목](?![가-힣])(?!\s*제))"
    r"|(?P<mok>(?<![가-힣])[" + core.MOK + r"]목(?=부터|까지|의|에|\s|[,ㆍ.)]|및|$))")
RE_NOT_ARTICLE = re.compile(r"(?:별지|별표[\s\d의]*(?:제\d+호)?|법률|[가-힣]령|규칙|고시|훈령|예규|조약|협정|협약|표|번호)\s*$")


def article_flow(units: list) -> list[str]:
    """Article numbers of the law in document order."""
    return list(dict.fromkeys(core.article_of(u) for u, _, _ in units if core.article_of(u)))


def expected_relative(e: dict, src: str, order: list[str]) -> str | None:
    """The article 전조 / 전N조 points at by position: the N-th article before the source one, branches counted."""
    m = re.match(r"전(\d?)조", e["surface"])
    a = core.article_of(src)
    if not m or a not in order:
        return None
    i = order.index(a) - int(m.group(1) or 1)
    return order[i] if i >= 0 else ""


def check_edge(e: dict, text: str, src: str, order: list[str], exists: dict) -> list[str]:
    flags = []
    dst, law = e["dst"], core.law_of(src)
    start = e["start"]
    before = text[:start]
    via = e["via"].split("+")[0]
    if e.get("dst_missing"):
        miss = e["dst_missing"]
        a = core.article_of(miss)
        if f"{law}.A{a}" not in exists:
            flags.append("target_missing:article")
        elif miss.count(".") > 1:
            flags.append("target_missing:unit_inside_article")
        else:
            flags.append("target_missing:other")
    elif exists.get(dst):
        flags.append("target_deleted")
    if e["surface"].startswith("전"):
        want = expected_relative(e, src, order)
        if want is not None and core.article_of(dst) != want:
            flags.append("relative_article")
    if re.match(r"이\s*(?:법|영|규칙)", e["surface"]) and (
            before[-1:] in (")", "]", "”", "’", "」") or re.search(r'\S"$', before)):
        flags.append("particle_read_as_this_law")
    if e["surface"].startswith("같은") and e["surface"][:4].replace(" ", "").startswith("같은조"):
        found = list(RE_ART_MENTION.finditer(core.strip_parens(before)))
        if not found:
            flags.append("anaphor_without_antecedent")
        else:
            m = found[-1]
            want = core.article_of(src) if not m.group(1) else m.group(1) + (f"_{m.group(2)}" if m.group(2) else "")
            if core.article_of(dst) != want:
                flags.append("anaphor_article")
    if via in ("internal", "same_article", "same_paragraph"):
        flat = core.strip_parens(before)
        m = RE_OTHER_LAW_LIST.search(flat)
        if m and e["surface"].startswith("제"):
            flags.append("list_of_another_law")
        if not e["surface"].startswith(("제", "같은", "전")):
            pass
        elif re.match(r"제\d+[항호]", e["surface"]):
            m = RE_JUST_AFTER_ARTICLE.search(flat)
            if m and core.article_of(dst) != m.group(1) + (f"_{m.group(2)}" if m.group(2) else ""):
                flags.append("unit_of_the_article_just_named")
    return flags


RE_IN_TABLE_LIST = re.compile(r"(?:별표|별지)[^.。「」]{0,80}(?:,|ㆍ|및|또는|부터|까지|와|과|목)\s*$")


def candidate_kind(m: re.Match, text: str) -> str:
    kind = m.lastgroup
    head = text[max(0, m.start() - 14):m.start()]
    if kind in ("item", "mok") and RE_IN_TABLE_LIST.search(text[max(0, m.start() - 100):m.start()]):
        return "not_a_unit:form_table_or_number"
    if RE_NOT_ARTICLE.search(head) and not (kind == "art" and re.search(r"(?:령|규칙)\s*$", head)) or text.startswith("서식", m.end()) or text[m.end():m.end() + 3].strip() == "서식":
        return "not_a_unit:form_table_or_number"
    if kind == "item" and re.search(r"(?:법률|령|규칙|고시|훈령)\s*$", head):
        return "not_a_unit:form_table_or_number"
    return kind


def check(payload: dict, exists: dict) -> dict:
    """{"edges": n, "ok": n, "flags": Counter, "flagged": [...], "candidates": Counter, "missed": [...],
    "range_interior": n, "by_via": Counter}"""
    units, refs = payload["units"], payload["refs"]
    law = payload["law"]
    order = article_flow(units)
    res = {"edges": 0, "cross_edges": 0, "ok": 0, "flags": Counter(), "flagged": [], "candidates": Counter(),
           "missed": [], "range_interior": 0, "range_edges": 0, "by_via": Counter(), "mentions": 0, "covered": 0, "not_unit": 0}
    for uid, text, deleted in units:
        edges = sorted(refs.get(uid, []), key=lambda e: e["start"])
        prev = None
        for e in edges:
            if not e.get("dst"):
                continue
            if core.law_of(e["dst"]) != law:
                res["cross_edges"] += 1
                prev = e
                continue
            res["edges"] += 1
            res["by_via"][e["via"]] += 1
            flags = check_edge(e, text, uid, order, exists)
            if e.get("range_end") and prev and prev.get("dst") and core.law_of(prev["dst"]) == law:
                a, b = core.article_of(prev["dst"]), core.article_of(e["dst"])
                res["range_edges"] += 1
                if a != b and a in order and b in order:
                    res["range_interior"] += max(0, order.index(b) - order.index(a) - 1)
            prev = e
            res["ok"] += not flags
            for f in flags:
                res["flags"][f] += 1
                res["flagged"].append({"src": uid, "dst": e.get("dst_missing") or e["dst"], "flag": f,
                                       "surface": e["surface"], "via": e["via"], "start": e["start"],
                                       "text": core.snippet(text, e["start"], e["start"] + len(e["surface"]))})
        if deleted or not core.article_of(uid):
            continue                                    # 02 reads live articles only
        for m in RE_CANDIDATE.finditer(text):
            res["mentions"] += 1
            if core.covering(edges, m.start(), m.end()):
                res["covered"] += 1
                continue
            if core.covering(payload.get("nonref", {}).get(uid, []), m.start(), m.end()):
                res["not_unit"] += 1          # 02 saw it and decided it cites no unit (annex row, treaty …)
                continue
            kind = candidate_kind(m, text)
            res["candidates"][kind] += 1
            res["missed"].append({"src": uid, "kind": kind, "surface": m.group(0), "start": m.start(),
                                  "text": core.snippet(text, m.start(), m.end())})
    return res
