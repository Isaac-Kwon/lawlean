"""out/ 디렉터리(01·02 단계 산출물)를 읽어 LLM 입력 묶음(article packet)을 만든다."""
from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

from .ids import make_uid

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


class Store:
    def __init__(self, out: Path, laws_filter: set[str] | None = None) -> None:
        self.out = out
        self.laws = {l["uid"]: l for l in map(json.loads, (out / "laws.jsonl").open(encoding="utf-8"))}
        self.filter = laws_filter
        self._edges: dict[str, list[dict]] | None = None
        self._rev: dict[str, list[dict]] | None = None
        self._terms: dict[str, dict] | None = None
        self._uses: dict[str, list[str]] | None = None

    # ---------- 법령 / 조문 ----------
    @lru_cache(maxsize=256)
    def parsed(self, law_uid: str) -> dict[str, Any]:
        return json.loads((self.out / "parsed" / f"{law_uid}.json").read_text(encoding="utf-8"))

    def articles(self, law_uid: str) -> Iterator[tuple[str, dict]]:
        lid = self.laws[law_uid]["law_id"]
        for a in self.parsed(law_uid)["articles"]:
            yield make_uid(lid, [("article", a["num"], a["branch"])]), a

    def unit_text(self, uid: str) -> str | None:
        """임의 단위의 본문 (다른 법령이면 해당 법령 파싱본을 읽는다)."""
        law = uid.split(".")[0]
        if law not in self.laws:
            return None
        if uid == law:
            return self.laws[law]["title"]
        lid = self.laws[law]["law_id"]
        for a in self.parsed(law)["articles"]:
            for node, parts in _walk(a):
                if make_uid(lid, parts) == uid:
                    return _render_flat(node)
        return None

    # ---------- 그래프 (선택한 법령만 메모리에 올림) ----------
    def _load_graph(self) -> None:
        if self._edges is not None:
            return
        keep = self.filter
        self._edges, self._rev = defaultdict(list), defaultdict(list)
        for line in (self.out / "edges.jsonl").open(encoding="utf-8"):
            e = json.loads(line)
            src_law = e["src"].split(".")[0]
            dst = e.get("dst") or ""
            if keep is None or src_law in keep:
                self._edges[e["src"]].append(e)
            if dst and (keep is None or dst.split(".")[0] in keep) and e["kind"] == "ref":
                self._rev[dst].append(e)
        self._terms = {}
        for line in (self.out / "terms.jsonl").open(encoding="utf-8"):
            t = json.loads(line)
            self._terms.setdefault(t["id"], t)
        self._uses = defaultdict(list)
        for line in (self.out / "term_uses.jsonl").open(encoding="utf-8"):
            u = json.loads(line)
            if keep is None or u["src"].split(".")[0] in keep:
                self._uses[u["src"]].append(u["term_id"])

    def edges_from(self, prefix: str) -> list[dict]:
        self._load_graph()
        assert self._edges is not None
        return [e for k, v in self._edges.items() if k == prefix or k.startswith(prefix + ".") for e in v]

    def refs_into(self, prefix: str) -> list[dict]:
        self._load_graph()
        assert self._rev is not None
        return [e for k, v in self._rev.items() if k == prefix or k.startswith(prefix + ".") for e in v]

    def terms_used(self, prefix: str) -> list[dict]:
        self._load_graph()
        assert self._uses is not None and self._terms is not None
        ids = {t for k, v in self._uses.items() if k == prefix or k.startswith(prefix + ".") for t in v}
        return [self._terms[i] for i in sorted(ids) if i in self._terms]

    # ---------- LLM 입력 묶음 ----------
    def article_packet(self, law_uid: str, art_uid: str, art: dict, max_ref_chars: int = 220) -> str:
        law = self.laws[law_uid]
        lid = law["law_id"]
        lines = [f"[법령] {law['title']} ({law_uid}, {law['kind']}, 시행 {law['effective']})"]
        path = art.get("path") or {}
        if path:
            lines.append("[위치] " + " > ".join(path.values()))
        lines.append(f"[조문] {art_uid} {art['label']}" + (f"({art['title']})" if art.get("title") else ""))
        for node, parts in _walk(art):
            uid = make_uid(lid, parts)
            depth = len(parts) - 1
            if node["kind"] == "article":
                if node["text"]:
                    lines.append(f"  {uid} {node['text']}")
                continue
            lines.append("  " * (depth + 1) + f"{uid} {_mark(node)} {node['text']}")

        terms = self.terms_used(art_uid)
        if terms:
            lines.append("[정의어] 이 조문에 나오는, 같은 법령에서 정의된 용어")
            for t in terms[:40]:
                body = t.get("definition_text") or "(약칭 정의: " + t["defined_in"] + ")"
                lines.append(f"  - {t['term']} [{t['defined_in']}] {body[:300]}")

        refs = [e for e in self.edges_from(art_uid) if e["kind"] == "ref"]
        if refs:
            lines.append("[참조] 규칙 기반 추출 결과 (틀릴 수 있음: ambiguous=애매)")
            seen = set()
            for e in refs:
                key = (e["surface"], e.get("dst"))
                if key in seen:
                    continue
                seen.add(key)
                dst = e.get("dst")
                tgt = self.unit_text(dst) if dst and not dst.startswith(art_uid) else None
                flag = " ambiguous" if e.get("ambiguous") else ""
                lines.append(f"  - {e['src']} \"{e['surface']}\" → {dst or '미해소:' + str(e.get('law_name'))}{flag}"
                             + (f" :: {tgt[:max_ref_chars]}" if tgt else ""))
        deleg = [e for e in self.edges_from(art_uid) if e["kind"] == "delegation"]
        if deleg:
            lines.append("[위임]")
            for e in deleg:
                lines.append(f"  - {e['src']} \"{e['surface']}\" → {e.get('dst_law') or e.get('candidates') or e['to']}")
        back = [e for e in self.refs_into(art_uid) if e["src"].split(".")[0] != law_uid]
        if back:
            lines.append("[역참조] 다른 법령(특히 하위법령)에서 이 조문을 가리키는 곳")
            for e in back[:15]:
                lines.append(f"  - {e['src']} \"{e['surface']}\"")
        return "\n".join(lines)


def _walk(node: dict, parts: list | None = None):
    p = (parts or []) + [(node["kind"], node["num"], node["branch"])]
    yield node, p
    for c in node["children"]:
        yield from _walk(c, p)


def _mark(node: dict) -> str:
    if node["kind"] == "paragraph":
        return CIRCLED[node["num"] - 1] if node["num"] <= len(CIRCLED) else f"<{node['num']}>"
    if node["kind"] in ("item", "subitem"):
        return node["label"] + "."
    return ""


def _render_flat(node: dict) -> str:
    parts = [node.get("title", ""), node["text"]]
    for c in node["children"]:
        parts.append(_mark(c) + " " + _render_flat(c))
    return " ".join(p for p in parts if p).strip()
