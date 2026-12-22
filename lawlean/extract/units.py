# SPDX-License-Identifier: Apache-2.0
"""Units of one parsed article, and the reference context of each unit."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from lawlean.corpus.ids import make_uid, normalize_title
from lawlean.graph.refs import Ctx, _strip_parens, declared_names, iter_refs, treaty_index
from lawlean.graph.refs import RE_TREATY_NAME

TREATIES_HELP = ("treaty records for resolving quoted treaty names in references (LG8d): a records file "
                 "(.json {serial: record} or list, .jsonl) or a law.go.kr cache directory with trty/ and trtyList/; "
                 "default: off, output unchanged / "
                 "인용된 조약명을 해소할 조약 기록: 기록 파일(.json, .jsonl) 또는 trty/, trtyList/ 가 있는 law.go.kr 캐시 폴더. "
                 "기본값은 끔이며, 끄면 출력이 달라지지 않는다")


class _CacheJob:
    """The part of officialcheck Job that treaty_records reads: the cached answers of one target of a cache directory."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def cached(self, target: str, phase: str = ""):
        for p in sorted((self.root / target).glob("*.json")) if (self.root / target).is_dir() else []:
            yield json.loads(p.read_bytes())


def _read_records(path: Path) -> dict[str, dict]:
    if path.is_dir():
        from lawlean.official_parse.treaty import treaty_records
        return treaty_records(_CacheJob(path))
    text = path.read_text(encoding="utf-8")
    rows = [json.loads(x) for x in text.splitlines() if x.strip()] if path.suffix == ".jsonl" else json.loads(text)
    if isinstance(rows, dict):
        rows = [{"serial": k, **v} for k, v in rows.items()]
    return {str(r["serial"]): {**r, "serial": str(r["serial"])} for r in rows}


def treaty_input_hash(path: Path) -> str:
    """sha256 of a records file, or of the files of trty/ and trtyList/ of a cache directory (relative path and bytes, in order)."""
    path = Path(path)
    h = hashlib.sha256()
    if path.is_dir():
        for p in sorted(x for t in ("trty", "trtyList") if (path / t).is_dir() for x in (path / t).glob("*.json")):
            h.update(p.relative_to(path).as_posix().encode() + b"\0" + p.read_bytes())
    else:
        h.update(path.read_bytes())
    return h.hexdigest()


def load_treaties(path: str | Path | None):
    """(treaty index for Ctx.treaties, manifest input row) of a --treaties value; (None, None) when the option is off."""
    if not path:
        return None, None
    path = Path(path)
    records = _read_records(path)
    return treaty_index(records), {"file": str(path), "sha256": treaty_input_hash(path), "type": "treaties", "records": len(records)}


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

    def __init__(self, rows: list[dict], treaties=None) -> None:
        self.treaties = treaties          # LG8d option, off by default: a treaty index (load_treaties), read into Ctx.treaties
        self.by_uid = {r["uid"]: r for r in rows}
        self.names = {}
        for r in sorted(rows, key=lambda x: (x.get("status") == "시행", x.get("n_articles") or 0)):
            self.names[r["title_norm"]] = r["law_id"]

    def resolve(self, name: str) -> str:
        """Law id of a cited name; an unknown name stays as "X「name」" so that it is not taken for this law."""
        return self.names.get(normalize_title(name)) or f"X「{name}」"


    def resolver(self):
        """The name resolver for iter_refs. With a treaty index, a quoted treaty name that the index knows is left unresolved (None), so that the
        reference resolver tags it a treaty (LG8c); every other name resolves as `resolve` does."""
        if self.treaties is None:
            return self.resolve

        def resolve(name: str) -> str | None:
            if normalize_title(name) not in self.names and RE_TREATY_NAME.search(name.strip()) \
                    and self.treaties.resolve(name.strip())[0] != "unresolved":
                return None
            return self.resolve(name)
        return resolve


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
                  root_law_id=self.root, article=self.num, paragraph=u.paragraph, item=u.item, is_rule=self.is_rule,
                  treaties=self.laws.treaties)
        out = [(r.start, r.start + len(r.surface), r) for r in iter_refs(plain, ctx, self.laws.resolver())
               if r.kind == "ref" and (r.parts or r.via != "relative")]
        return plain, sorted(out, key=lambda x: x[0])
