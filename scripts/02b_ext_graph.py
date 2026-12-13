#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 2b: references and defined terms for administrative rules and ordinances.

Input: 01 (laws.jsonl, units.jsonl) + 01b (docs_{corpus}.jsonl, units_{corpus}.jsonl, parsed/).
Output: edges_{corpus}.jsonl, terms_{corpus}.jsonl, term_uses_{corpus}.jsonl,
        unresolved_names_{corpus}.json, graph_{corpus}_report.json
Name resolution order (ordinance names repeat across local governments, so scope matters):
  1) national statutes  2) same municipality → same province → unique nationwide ordinance
  3) same issuing agency → unique nationwide administrative rule. Declared aliases inside a document first.
Usage: python scripts/02b_ext_graph.py --out out --corpus admrule|ordinance

[한국어]
2b단계: 행정규칙 · 자치법규 → 법령 / 같은 코퍼스 참조, 정의어.

입력: 01 (laws.jsonl, units.jsonl) + 01b (docs_{corpus}.jsonl, units_{corpus}.jsonl, parsed/)
출력:
  edges_{corpus}.jsonl     ref / delegation / mutatis / attachment (형식은 edges.jsonl 과 같음)
  terms_{corpus}.jsonl, term_uses_{corpus}.jsonl
  unresolved_names_{corpus}.json, graph_{corpus}_report.json

이름 해소 순서 (자치법규는 같은 이름이 지자체마다 반복되므로 범위가 중요):
  1) 국가 법령 (현행 제목·원본제목)
  2) 같은 지자체(기초) → 같은 광역 → 전국에서 유일한 자치법규
  3) 같은 발령기관 → 전국에서 유일한 행정규칙
약칭: 문서 안 「정식명」(이하 "법"/"영"/"○○법"이라 한다) 선언을 먼저 모아 '법 제N조', '○○법 제N조' 를 해소.

사용: python scripts/02b_ext_graph.py --out out --corpus admrule
      python scripts/02b_ext_graph.py --out out --corpus ordinance
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.platform import log  # noqa: E402

from lawlean.corpus.ids import make_uid, normalize_title  # noqa: E402
from lawlean.graph.refs import Ctx, expand_aliases, iter_definitions, iter_refs, scan_aliases  # noqa: E402


def walk(doc_uid: str, article: dict):
    def rec(node, parts, para, item):
        p = parts + [(node["kind"], node["num"], node["branch"])]
        if node["kind"] == "paragraph":
            para = node["num"]
        if node["kind"] == "item":
            item = (node["num"], node["branch"])
        yield node, p, para, item
        for c in node["children"]:
            yield from rec(c, p, para, item)
    yield from rec(article, [], None, None)


def load_jsonl(p: Path):
    for line in log.lines(p):
        yield json.loads(line)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--corpus", required=True, choices=["admrule", "ordinance"])
    ap.add_argument("--limit", type=int, default=0)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out, corpus = args.out, args.corpus

    # --- 이름 색인 ---
    law_index: dict[str, str] = {}
    for l in sorted(load_jsonl(out / "laws.jsonl"), key=lambda x: (x["status"] == "시행", x["promulgated"], x["n_articles"])):
        law_index[l["title_norm"]] = l["law_id"]
        if l.get("original_title"):
            law_index[normalize_title(l["original_title"])] = l["law_id"]
        if l["kind"] == "헌법":
            law_index["헌법"] = law_index["대한민국헌법"] = l["law_id"]
    gpath = out / "aliases_global.json"
    global_alias = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else {}
    ord_index: dict[str, list[dict]] = defaultdict(list)
    adm_index: dict[str, list[dict]] = defaultdict(list)
    for c, idx in (("ordinance", ord_index), ("admrule", adm_index)):
        p = out / f"docs_{c}.jsonl"
        if p.exists():
            for d in load_jsonl(p):
                idx[d["title_norm"]].append({"uid": d["uid"], "issuer": d.get("issuer"),
                                             "region": d.get("region"), "local": d.get("local")})
    docs = list(load_jsonl(out / f"docs_{corpus}.jsonl"))
    if args.limit:
        docs = docs[: args.limit]

    print("단위 색인 …", flush=True)
    all_units: set[str] = set()
    for f in ("units.jsonl", f"units_{corpus}.jsonl"):
        for line in log.lines(out / f, f"단위 색인 {f}"):
            all_units.add(line[9:line.index('"', 9)])  # '{"uid": "' 다음 값 (빠른 추출)

    unresolved = Counter()
    stats = Counter()

    def make_resolver(doc: dict):
        def resolve(name: str):
            n = normalize_title(name)
            if n in law_index:
                return law_index[n]
            # 전역 약칭 ('보조금법', '국가계약법시행령' → 정식명 + 시행령)
            m_ = re.match(r"^(.*?)(시행령|시행규칙)?$", n)
            base, suf = m_.group(1), m_.group(2) or ""
            if base in global_alias:
                full = normalize_title(global_alias[base] + suf)
                if full in law_index:
                    return law_index[full]
            cands = ord_index.get(n, [])
            if cands:
                for key in ("local", "region"):
                    same = [c for c in cands if doc.get(key) and c[key] == doc.get(key)]
                    if len(same) == 1:
                        return same[0]["uid"]
                if len(cands) == 1:
                    return cands[0]["uid"]
            cands = adm_index.get(n, [])
            if cands:
                same = [c for c in cands if doc.get("issuer") and c["issuer"] == doc.get("issuer")]
                if len(same) == 1:
                    return same[0]["uid"]
                if len(cands) == 1:
                    return cands[0]["uid"]
            unresolved[name] += 1
            return None
        return resolve

    edges_f = (out / f"edges_{corpus}.jsonl").open("w", encoding="utf-8")
    terms_f = (out / f"terms_{corpus}.jsonl").open("w", encoding="utf-8")
    uses_f = (out / f"term_uses_{corpus}.jsonl").open("w", encoding="utf-8")

    for n_doc, d in enumerate(log.track(docs, desc=corpus), 1):
        log.say(2, f"[관계도] {d['uid']} {d['title']}")
        doc = json.loads((out / "parsed" / f"{d['uid']}.json").read_text(encoding="utf-8"))
        resolve = make_resolver(d)
        full = "\n".join(n["text"] for a in doc["articles"] for n, *_ in walk(d["uid"], a))
        aliases = scan_aliases(full)
        word_alias = {}
        for short, longname in aliases.items():
            if short in ("법", "영", "규칙", "시행령", "시행규칙"):
                lid = resolve(longname)
                if lid:
                    word_alias[{"시행령": "영"}.get(short, short)] = lid
        stats["docs_with_alias"] += bool(aliases)
        terms, unit_texts = [], []
        for art in doc["articles"]:
            if art["deleted"]:
                continue
            art_uid = make_uid(d["uid"], [("article", art["num"], art["branch"])])
            for node, parts, para, item in walk(d["uid"], art):
                uid = make_uid(d["uid"], parts)
                text = expand_aliases(node["text"], aliases)
                unit_texts.append((uid, text))
                ctx = Ctx(law_id=d["uid"], parent_law_id=word_alias.get("법"), root_law_id=word_alias.get("법"),
                          article=(art["num"], art["branch"]), paragraph=para, item=item, aliases=word_alias)
                for r in iter_refs(text, ctx, resolve):
                    e = {"src": uid, "kind": r.kind, "via": r.via, "surface": r.surface}
                    if r.kind == "ref":
                        tgt = r.target_uid()
                        e.update(dst=tgt, law_name=r.law_name, ambiguous=r.ambiguous)
                        if tgt and tgt not in all_units and r.parts:
                            e["dst_missing"] = tgt
                            parts_ = list(r.parts)
                            while parts_ and make_uid(r.law_id, parts_) not in all_units:
                                parts_.pop()
                            e["dst"] = make_uid(r.law_id, parts_) if parts_ else make_uid(r.law_id, [])
                            stats["ref_missing_target"] += 1
                        if tgt:
                            tgt_corpus = {"R": "admrule", "O": "ordinance"}.get(tgt[0], "law")
                            stats[f"ref_to_{tgt_corpus}"] += 1
                            stats["ref_internal"] += tgt.split(".")[0] == d["uid"]
                        else:
                            stats["ref_unresolved"] += 1
                    elif r.kind == "delegation":
                        e.update(to=r.extra["to"])
                        stats["delegation"] += 1
                    elif r.kind == "attachment":
                        e.update(dst_law=d["uid"], **r.extra)
                    else:
                        e.update(negated=r.extra.get("negated"))
                    log.say(3, f"  {e['src']} \"{e['surface']}\" → {e.get('dst') or '?'} ({e['kind']})")
                    edges_f.write(json.dumps(e, ensure_ascii=False) + "\n")
                for df in iter_definitions(node["text"]):
                    t = {"id": f"{d['uid']}#{df['term']}", "term": df["term"], "law_uid": d["uid"], "defined_in": uid,
                         "article": art_uid, "form": df["form"], "scope": df["scope_hint"] or ("law" if df["form"] == "main" else "law_after"),
                         "definition_text": node["text"][:600] if df["form"] == "main" else None}
                    terms.append(t)
                    terms_f.write(json.dumps(t, ensure_ascii=False) + "\n")
                    stats["terms"] += 1
        law_terms = {t["term"]: t for t in terms if t["scope"] in ("law", "law_after") and len(t["term"]) >= 2}
        if law_terms:
            pat = re.compile("|".join(re.escape(x) for x in sorted(law_terms, key=len, reverse=True)))
            for uid, text in unit_texts:
                for term in {m.group(0) for m in pat.finditer(text)}:
                    if law_terms[term]["defined_in"] != uid:
                        uses_f.write(json.dumps({"src": uid, "term_id": law_terms[term]["id"]}, ensure_ascii=False) + "\n")
                        stats["term_uses"] += 1
        if n_doc % 20000 == 0:
            print(f"  {n_doc}/{len(docs)}", flush=True)

    edges_f.close(); terms_f.close(); uses_f.close()
    stats["unresolved_name_kinds"] = len(unresolved)
    (out / f"unresolved_names_{corpus}.json").write_text(json.dumps(unresolved.most_common(500), ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"graph_{corpus}_report.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
