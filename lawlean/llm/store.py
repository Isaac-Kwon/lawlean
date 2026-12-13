# SPDX-License-Identifier: Apache-2.0
"""Read the out/ directory (stage 01–02 outputs) and build LLM input packets per article or precedent.

[한국어]
out/ 디렉터리(01·02 단계 산출물)를 읽어 LLM 입력 묶음(article packet)을 만든다.
"""
from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

from lawlean.corpus.ids import make_uid

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


class Store:
    CORPORA = ("admrule", "ordinance", "precedent")

    def __init__(self, out: Path, laws_filter: set[str] | None = None, docs: dict[str, dict] | None = None) -> None:
        """docs: ready-made index entries (a worker that reads a few laws): the index files are not read."""
        self.out = out
        # 법령 + 행정규칙(R) + 자치법규(O) + 판례(J) 문서를 한 색인에. (옛 판본 L…@MST 는 versions/ 에 따로)
        if docs is not None:
            self.laws = docs
        else:
            self.laws = {l["uid"]: dict(l, corpus="law")
                         for l in map(json.loads, (out / "laws.jsonl").open(encoding="utf-8"))}
            for c in self.CORPORA:
                p = out / f"docs_{c}.jsonl"
                if p.exists():
                    for d in map(json.loads, p.open(encoding="utf-8")):
                        self.laws[d["uid"]] = d
        self.filter = laws_filter
        self._edges: dict[str, list[dict]] | None = None
        self._rev: dict[str, list[dict]] | None = None
        self._terms: dict[str, dict] | None = None
        self._implicit: dict[str, list[dict]] | None = None
        self._uses: dict[str, list[str]] | None = None

    # ---------- 법령 / 조문 ----------
    @lru_cache(maxsize=256)
    def parsed(self, law_uid: str) -> dict[str, Any]:
        p = self.out / "parsed" / f"{law_uid}.json"
        if not p.exists():
            p = self.out / "versions" / "parsed" / f"{law_uid}.json"
        return json.loads(p.read_text(encoding="utf-8"))

    def base(self, law_uid: str) -> str:
        """make_uid 에 넘길 문서 키: 법령은 숫자 법령ID, 나머지는 uid 그대로."""
        d = self.laws.get(law_uid)
        return d["law_id"] if d and d.get("corpus") == "law" else law_uid

    def articles(self, law_uid: str) -> Iterator[tuple[str, dict]]:
        lid = self.base(law_uid)
        for a in self.parsed(law_uid).get("articles", []):
            yield make_uid(lid, [("article", a["num"], a["branch"])]), a

    def unit_text(self, uid: str) -> str | None:
        """임의 단위의 본문 (다른 법령이면 해당 법령 파싱본을 읽는다)."""
        law = uid.split(".")[0]
        if law not in self.laws and "@" not in law:
            return None
        if uid == law:
            return self.laws[law]["title"] if law in self.laws else law
        if law.startswith("J"):  # 판례: H{n}=판시사항, Y{n}=판결요지
            doc = self.parsed(law)
            kind, n = uid.split(".")[1][0], int(uid.split(".")[1][1:])
            for k, t in doc["holdings" if kind == "H" else "summaries"]:
                if k == n:
                    return t
            return None
        try:
            doc = self.parsed(law)
        except FileNotFoundError:
            return None
        lid = self.base(law) if law in self.laws else law
        for a in doc.get("articles", []):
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
        files = [self.out / "edges.jsonl"] + [self.out / f"edges_{c}.jsonl" for c in self.CORPORA]
        for line in (l for f in files if f.exists() for l in f.open(encoding="utf-8")):
            e = json.loads(line)
            src_law = e["src"].split(".")[0]
            dst = e.get("dst") or ""
            if keep is None or src_law in keep:
                self._edges[e["src"]].append(e)
            if dst and (keep is None or dst.split(".")[0] in keep) and e["kind"] in ("ref", "case"):
                self._rev[dst].append(e)
        self._terms = {}
        tfiles = [self.out / "terms.jsonl"] + [self.out / f"terms_{c}.jsonl" for c in self.CORPORA]
        for line in (l for f in tfiles if f.exists() for l in f.open(encoding="utf-8")):
            t = json.loads(line)
            self._terms.setdefault(t["id"], t)
        self._uses = defaultdict(list)
        ufiles = [self.out / "term_uses.jsonl"] + [self.out / f"term_uses_{c}.jsonl" for c in self.CORPORA]
        for line in (l for f in ufiles if f.exists() for l in f.open(encoding="utf-8")):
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
    def implicit_terms(self, art_uid: str) -> list[dict]:
        """Candidates from scripts/03g_implicit_terms.py for one article (empty if not run)."""
        if self._implicit is None:
            self._implicit = {}
            p = self.out / "implicit_terms.jsonl"
            if p.exists():
                for line in p.open(encoding="utf-8"):
                    r = json.loads(line)
                    law = r["article"].split(".")[0]
                    if self.filter is None or law in self.filter:
                        self._implicit.setdefault(r["article"], []).append(r)
        return self._implicit.get(art_uid, [])

    def article_packet(self, law_uid: str, art_uid: str, art: dict, max_ref_chars: int = 220) -> str:
        law = self.laws[law_uid]
        lid = self.base(law_uid)
        label = {"law": "법령", "admrule": "행정규칙", "ordinance": "자치법규"}.get(law.get("corpus", "law"), "문서")
        issuer = f", {law['issuer']}" if law.get("issuer") else ""
        lines = [f"[{label}] {law['title']} ({law_uid}, {law['kind']}{issuer}, 시행 {law.get('effective', '')})"]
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

        imp, seen_t = [], set()
        for r in self.implicit_terms(art_uid):
            if r["term"] not in seen_t:
                seen_t.add(r["term"])
                imp.append(r)
        if imp:
            lines.append("[다른 법령의 정의 후보] 이 조문이 정의·인용 없이 쓴 용어. 후보일 뿐 (맞으면 defs 에 borrowed_from, 아니면 issues 에 '암묵정의 거부: 용어')")
            for r in imp[:10]:
                cs = "; ".join(f"{c['law_title']} {c['target']} ({c['title'][:30]})" for c in r["candidates"][:2])
                lines.append(f"  - {r['term']} [{r['unit']}] → {cs}")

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
        incoming = self.refs_into(art_uid)
        precs = [e for e in incoming if e["src"].startswith("J")]
        if precs:
            lines.append("[판례] 이 조문을 참조조문으로 든 판례 (판시사항 앞부분)")
            for e in precs[:8]:
                h = self.unit_text(e["src"]) if "." in e["src"] else None
                lines.append(f"  - {e['src']} {self.laws.get(e['src'].split('.')[0], {}).get('case_no', '')}"
                             + (f" :: {h[:200]}" if h else ""))
        back = [e for e in incoming if e["src"].split(".")[0] != law_uid and not e["src"].startswith("J")]
        if back:
            lines.append("[역참조] 다른 법령(특히 하위법령)에서 이 조문을 가리키는 곳")
            for e in back[:15]:
                lines.append(f"  - {e['src']} \"{e['surface']}\"")
        return "\n".join(lines)


def precedent_packet(store: "Store", uid: str, max_ref_chars: int = 300) -> str:
    d = store.laws[uid]
    doc = store.parsed(uid)
    lines = [f"[판례] {uid} {d.get('court')} {d.get('decided')} {d.get('case_no')} {d.get('title')} ({d.get('case_type')})"]
    for k, t in doc["holdings"]:
        lines.append(f"  {uid}.H{k} [판시사항 {k}] {t}")
    for k, t in doc["summaries"]:
        lines.append(f"  {uid}.Y{k} [판결요지 {k}] {t[:1500]}")
    refs = [e for e in store.edges_from(uid) if e["kind"] == "ref"]
    if refs:
        lines.append("[참조조문] (판본 포함 해소 결과)")
        for e in refs:
            tgt = store.unit_text(e["dst"]) if e.get("dst") else None
            lines.append(f"  - {e['src']} \"{e['surface']}\" → {e.get('dst') or '미해소'}"
                         + (" ambiguous" if e.get("ambiguous") else "") + (f" :: {tgt[:max_ref_chars]}" if tgt else ""))
    cases = [e for e in store.edges_from(uid) if e["kind"] == "case"]
    if cases:
        lines.append("[참조판례] " + ", ".join(f"{e['case_no']}→{e.get('dst') or '?'}" for e in cases[:10]))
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
