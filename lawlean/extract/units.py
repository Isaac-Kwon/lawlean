# SPDX-License-Identifier: Apache-2.0
"""Units of one parsed article, and the reference context of each unit."""
from __future__ import annotations

from dataclasses import dataclass

from lawlean.corpus.ids import make_uid, normalize_title
from lawlean.graph.refs import Ctx, _strip_parens, declared_names, iter_refs


@dataclass
class Unit:
    uid: str
    kind: str
    text: str
    parent: str | None
    paragraph: int | None
    item: tuple[int, int] | None


class Laws:
    """laws.jsonl rows: names to law ids, and the parent statute of a subordinate one."""

    def __init__(self, rows: list[dict]) -> None:
        self.by_uid = {r["uid"]: r for r in rows}
        self.names = {}
        for r in sorted(rows, key=lambda x: (x.get("status") == "시행", x.get("n_articles") or 0)):
            self.names[r["title_norm"]] = r["law_id"]

    def resolve(self, name: str) -> str:
        """Law id of a cited name; an unknown name stays as "X「name」" so that it is not taken for this law."""
        return self.names.get(normalize_title(name)) or f"X「{name}」"


class Article:
    def __init__(self, laws: Laws, law_uid: str, art: dict) -> None:
        self.laws, self.law = laws, law_uid
        row = laws.by_uid.get(law_uid) or {}
        self.law_id = row.get("law_id") or law_uid.lstrip("L")
        self.parent = (laws.by_uid.get(row.get("parent_uid") or "") or {}).get("law_id")
        self.root = (laws.by_uid.get(row.get("law_uid_root") or "") or {}).get("law_id") or self.parent
        self.is_rule = str(row.get("title") or "").endswith("시행규칙")
        self.num = (art["num"], art["branch"])
        self.title = art.get("title") or ""
        self.units: list[Unit] = []
        self.aliases: dict[str, str] = {}
        self._walk(art, [], None, None)
        self.uid = self.units[0].uid
        self.by_uid = {u.uid: u for u in self.units}

    def _walk(self, node: dict, parts: list, para: int | None, item: tuple | None) -> None:
        parts = parts + [(node["kind"], node["num"], node["branch"])]
        if node["kind"] == "paragraph":
            para = node["num"]
        if node["kind"] == "item":
            item = (node["num"], node["branch"])
        uid = make_uid(self.law_id, parts)
        text = (node.get("text") or "").strip()
        for short, full, _ in declared_names(text):
            self.aliases.setdefault(short, self.laws.resolve(full))
        parent = make_uid(self.law_id, parts[:-1]) if len(parts) > 1 else None
        self.units.append(Unit(uid, node["kind"], text, parent, para, item))
        for c in node.get("children") or []:
            self._walk(c, parts, para, item)

    def live(self) -> list[Unit]:
        return [u for u in self.units if u.text and not u.text.startswith("삭제")]

    def children(self, uid: str, kinds=("item",)) -> list[Unit]:
        return [u for u in self.live() if u.parent == uid and u.kind in kinds]

    def subtree_text(self, u: Unit) -> str:
        return " ".join(x.text for x in self.units if x.uid == u.uid or x.uid.startswith(u.uid + "."))

    def refs(self, text: str, u: Unit, articles: list | None = None):
        """(text without parentheticals, [(start, end, Ref)]) of the citations in `text`, read at unit `u`."""
        plain = _strip_parens(text)
        ctx = Ctx(aliases=self.aliases, articles=articles or [], law_id=self.law_id, parent_law_id=self.parent,
                  root_law_id=self.root, article=self.num, paragraph=u.paragraph, item=u.item, is_rule=self.is_rule)
        out = [(r.start, r.start + len(r.surface), r) for r in iter_refs(plain, ctx, self.laws.resolve)
               if r.kind == "ref" and (r.parts or r.via != "relative")]
        return plain, sorted(out, key=lambda x: x[0])
