# SPDX-License-Identifier: Apache-2.0
"""Exact unit lister of the six basic codes at the corpus pin (F6.1).

Units are 조, 항, 호, 목 as the corpus parser (`lawlean.corpus.parse`) sees them, with ids from `lawlean.corpus.ids`
(`L001706.A14_2.P1.I2.S3`). Per unit: normalized text, its sha256, the deleted flag, the 편/장/절 path, the 부칙 future
tag (`future:<date>`, see `futures.py`) and the amendment marks. The text of a unit is its own text (children are
separate units); an article also has `subtree_sha256` over its whole text (the unit a later interpretation covers).

[한국어]
여섯 기본법의 단위(조·항·호·목)를 핀 시점 그대로 나열한다. 단위 id 는 corpus/ids.py, 본문은 corpus/parse.py 기준이다.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from lawlean.corpus import buchik as _buchik  # noqa: F401  (id scheme of 부칙 blocks: L<id>.B<no>)
from lawlean.corpus import ids, parse

from . import futures

# code name -> path below <legalize-kr>/kr
CODES: dict[str, str] = {
    "헌법": "대한민국헌법/헌법.md",
    "민법": "민법/법률.md",
    "상법": "상법/법률.md",
    "형법": "형법/법률.md",
    "민사소송법": "민사소송법/법률.md",
    "형사소송법": "형사소송법/법률.md",
}
# ASCII keys for the command line and file names (Lean module names follow PLAN_F6 later)
ASCII: dict[str, str] = {"헌법": "constitution", "민법": "civil", "상법": "commercial", "형법": "criminal",
                         "민사소송법": "civil_procedure", "형사소송법": "criminal_procedure"}
KIND_NAME = {"article": "article", "paragraph": "paragraph", "item": "item", "subitem": "subitem"}


def normalize(text: str) -> str:
    """NFC, whitespace collapsed, ends stripped. The text a hash is taken from."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text or "")).strip()


def sha256_text(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


@dataclass
class CodeUnits:
    code: str
    law_id: str
    file: Path
    file_sha256: str
    meta: dict
    units: list[dict]
    buchik: list[dict]
    rules: list[dict]
    pin_date: str


def _walk(node: dict, law_id: str, parent_parts: list, parent_id: str, article_id: str, base: dict, order: list,
          tags: dict, out: list[dict]) -> None:
    parts = parent_parts + [(node["kind"], node["num"], node["branch"])]
    uid = ids.make_uid(law_id, parts)
    own = normalize(node["text"])
    sub = [own]

    def gather(n: dict) -> None:
        for c in n["children"]:
            sub.append(normalize(c["text"]))
            gather(c)
    gather(node)
    ft = tags.get(id(node))
    row = {
        "unit_id": uid, "code": base["code"], "kind": node["kind"], "label": node["label"],
        "label_ko": _label_ko(node, parent_parts), "parent_id": parent_id or None, "article_id": article_id or uid,
        "title": node["title"] if node["kind"] == "article" else "",
        "path": base["path"], "order": len(order), "text": own, "text_sha256": sha256_text(own),
        "deleted": bool(node["deleted"]), "amendment_text": bool(node.get("amendment_text")),
        "marks": list(node["tags"]), "children": [],
        "future_tag": f"future:{ft['date']}" if ft else None,
        "future_basis": ft["basis"] if ft else None, "future_block": ft["block"] if ft else None,
    }
    if node["kind"] == "article":
        row["subtree_sha256"] = hashlib.sha256("\n".join(sub).encode("utf-8")).hexdigest()
    order.append(uid)
    out.append(row)
    for c in node["children"]:
        _walk(c, law_id, parts, uid, article_id or uid, base, order, tags, out)
    row["children"] = [r["unit_id"] for r in out if r["parent_id"] == uid]


def _label_ko(node: dict, parent_parts: list) -> str:
    return ids.label_ko(node["kind"], node["num"], node["branch"])


def path_str(path: dict) -> list[str]:
    return [path[k] for k in "편장절관" if k in path]


def load_code(code: str, repo: Path, pin_date: str) -> CodeUnits:
    """Units of one code from `<repo>/kr/...`. `repo` is the legalize-kr checkout (the caller verified its pin)."""
    f = repo / "kr" / CODES[code]
    raw = f.read_bytes()
    doc = parse.parse_text(raw.decode("utf-8"))
    law_id = ids.law_uid(str(doc["meta"]["법령ID"]))
    rules = futures.future_rules(doc["buchik"], code)
    out: list[dict] = []
    order: list[str] = []
    for a in doc["articles"]:
        tags = futures.tag_article(a, rules, pin_date)
        base = {"code": code, "path": path_str(a.get("path") or {})}
        _walk(a, law_id, [], "", "", base, order, tags, out)
    return CodeUnits(code, law_id, f, hashlib.sha256(raw).hexdigest(), doc["meta"], out, doc["buchik"], rules, pin_date)


def counts(units: list[dict]) -> dict:
    """Exact counts: per kind total, deleted, live, future; articles whose own or inner units are future."""
    c: dict = {}
    for k in ("article", "paragraph", "item", "subitem"):
        us = [u for u in units if u["kind"] == k]
        c[k] = {"total": len(us), "deleted": sum(u["deleted"] for u in us), "live": sum(not u["deleted"] for u in us),
                "future": sum(bool(u["future_tag"]) for u in us)}
    arts = {u["unit_id"]: u for u in units if u["kind"] == "article"}
    fut_arts = {u["article_id"] for u in units if u["future_tag"] and not u["deleted"]}
    c["live_articles_with_future"] = sum(1 for a in fut_arts if a in arts and not arts[a]["deleted"])
    c["live_articles_amending_other_law"] = sum(1 for u in arts.values() if u["amendment_text"] and not u["deleted"])
    c["units"] = len(units)
    c["chars"] = sum(len(u["text"]) for u in units)
    return c


def iter_codes(names: list[str] | None = None) -> Iterator[str]:
    for n in names or list(CODES):
        if n not in CODES:
            raise KeyError(f"unknown code {n}; known: {', '.join(CODES)}")
        yield n
