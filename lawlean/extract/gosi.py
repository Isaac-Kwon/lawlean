# SPDX-License-Identifier: Apache-2.0
"""Delegations to admin rules that law.go.kr lists (cached lsDelegated answers, 위임행정규칙), resolved to the
admrule-kr files. They are their own delegation source and never merged with the edges read from the text."""
from __future__ import annotations

import json
import re
from pathlib import Path

from lawlean.corpus.ids import normalize_title
from lawlean.llmops.lawgo import delegated_links

RULE = "lawgo_admrule/1"
SOURCE = "lawgo_lsDelegated"
EDGES_FILE = "edges_lawgo_admrule.jsonl"
_HEAD = re.compile(r"^(행정규칙일련번호|행정규칙ID|행정규칙명|행정규칙종류):\s*(.*?)\s*$")
_POS = re.compile(r"제(\d+)조(?:의(\d+))?(?:제(\d+)항)?(?:제(\d+)호(?:의(\d+))?)?(?:([가나다라마바사아자차카타파하])목)?")


def head_of(path: Path) -> dict:
    out = {}
    with path.open(encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i and line.startswith("---"):
                break
            m = _HEAD.match(line)
            if m:
                out[m.group(1)] = m.group(2).strip().strip("'\"")
    return out


def admrule_index(heads: list[dict]) -> dict:
    """heads: head_of() of every 본문.md. {serial: head}, {normalised name: {uid: head}}."""
    serials, names = {}, {}
    for h in heads:
        rid = h.get("행정규칙ID") or ("S" + h.get("행정규칙일련번호", ""))
        h = {**h, "uid": f"R{rid}"}
        if h.get("행정규칙일련번호"):
            serials[h["행정규칙일련번호"]] = h
        if h.get("행정규칙명"):
            names.setdefault(normalize_title(h["행정규칙명"]), {})[h["uid"]] = h
    return {"serials": serials, "names": names}


def resolve(row: dict, index: dict) -> dict:
    hit = index["serials"].get(row["serial"])
    if hit:
        return {"dst_law": hit["uid"], "resolved_by": "serial", "target_kind": hit.get("행정규칙종류"),
                "status": "decided", "why": None}
    same = index["names"].get(normalize_title(row["title"])) or {}
    if len(same) == 1:
        h = next(iter(same.values()))
        return {"dst_law": h["uid"], "resolved_by": "name", "target_kind": h.get("행정규칙종류"),
                "status": "decided", "why": None}
    return {"dst_law": None, "resolved_by": None, "target_kind": None, "status": "undecided",
            "candidates": sorted(same) or None,
            "why": "several_admin_rules_of_that_name" if same else "not_in_admrule_corpus"}


def source_unit(law_uid: str, article: str, position: str, units: set[str]) -> tuple[str, str]:
    """(unit uid, "unit" | "article"): the deepest unit of the position that the corpus has."""
    a = f"{law_uid}.A{article}"
    m = _POS.search(position or "")
    if m and f"{law_uid}.A{int(m[1])}" + (f"_{int(m[2])}" if m[2] else "") == a:
        chain = [a]
        if m[3]:
            chain.append(chain[-1] + f".P{int(m[3])}")
        if m[4]:
            chain.append(chain[-1] + f".I{int(m[4])}" + (f"_{int(m[5])}" if m[5] else ""))
        if m[6]:
            chain.append(chain[-1] + f".S{'가나다라마바사아자차카타파하'.index(m[6]) + 1}")
        for x in reversed(chain[1:]):
            if x in units:
                return x, "unit"
    return a, "article"


def _plain(text: str) -> str:
    return re.sub(r"[·.・‧]", "ㆍ", re.sub(r"\s", "", text))


def article_texts(units_jsonl: Path) -> dict[str, dict[str, str]]:
    """{article uid: {unit uid: text}} of a units.jsonl."""
    out: dict[str, dict[str, str]] = {}
    with units_jsonl.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out.setdefault(".".join(r["uid"].split(".")[:2]), {})[r["uid"]] = r.get("text") or ""
    return out


def place(src: str, link: str, texts: dict[str, str]) -> tuple[str, bool]:
    """(unit, the link wording is there): the source unit, else its article when only the article holds it."""
    article = ".".join(src.split(".")[:2])
    want = _plain(link)
    for uid in dict.fromkeys((src, article)):
        if want in _plain(" ".join(t for u, t in texts.items() if u == uid or u.startswith(uid + "."))):
            return uid, True
    return src, False


def edges(cache_file: Path, index: dict, arts: dict[str, dict[str, str]]) -> list[dict]:
    """Edges of one cached answer (file name "<law uid>-<MST>.json")."""
    uid, _, mst = cache_file.stem.partition("-")
    doc = json.loads(cache_file.read_text(encoding="utf-8"))
    out, seen = [], set()
    for row in delegated_links(doc):
        if row["kind"] != "admrule":
            continue
        a = f"{uid}.A{row['article']}"
        texts = arts.get(a) or {}
        src, level = source_unit(uid, row["article"], row["position"], set(texts))
        src, found = place(src, row["link"], texts)
        level = "article" if src == a else level
        key = (src, row["serial"], row["title"])
        if key in seen:
            continue
        seen.add(key)
        r = resolve(row, index)
        if src not in texts:
            r.update(status="undecided", why="source_article_not_in_corpus")
        elif not found:
            r.update(status="undecided", why="link_wording_not_in_article")
        out.append({"type": "admrule_delegation", "by": "rule", "rule": RULE, "source": SOURCE, "kind": "delegation",
                    "via": SOURCE, "src": src, "unit": src, "src_level": level, "law": uid, "mst": int(mst.split("-")[0]),
                    "title": row["title"], "serial": row["serial"], "link": row["link"], **r})
    return out


def write_graph(cache: Path, admrule: Path, graph: Path) -> int:
    """Write <graph>/edges_lawgo_admrule.jsonl beside edges.jsonl; returns the number of edges."""
    index = admrule_index([head_of(p) for p in admrule.rglob("본문.md")])
    arts = article_texts(graph / "units.jsonl")
    n = 0
    with (graph / EDGES_FILE).open("w", encoding="utf-8", newline="\n") as out:
        for f in sorted((cache / "lsDelegated").glob("*.json")):
            for e in edges(f, index, arts):
                out.write(json.dumps(e, ensure_ascii=False) + "\n")
                n += 1
    return n
