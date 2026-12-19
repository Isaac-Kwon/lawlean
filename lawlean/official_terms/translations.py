# SPDX-License-Identifier: Apache-2.0
"""The same legal term translated differently across English versions (N10).

Where an English law defines its terms in numbered items (`2. The term "X" means ...`), the item pairs with the same item of
the Korean definition article of the pin (`terms.jsonl`, `defined_in` of the form `.A2.P1.I3`). One Korean term then has an
English rendering per law; renderings are grouped by the Korean term, and the official dictionary (`lstrm`) says which Korean
terms are official legal terms.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo
from lawlean.platform import view

from ..official_net.article_dates import Scope
from ..official_net.common import Result
from .common import Board, Cache, MissingData, article_uid, as_items, emit, english_latest, norm_term, pinned

C = view.col
STATUTE_DICT = "011402"
CLASSES = {
    "variants": ("one Korean term has two or more different English renderings across laws",
                 "한 용어의 영어 표기가 법령마다 둘 이상"),
    "number_only": ("the renderings differ only in singular and plural", "영어 표기가 단수·복수만 다름"),
    "consistent": ("two or more laws, one English rendering", "둘 이상의 법령에서 영어 표기가 같음"),
    "single": ("only one law pairs with it (counted, not listed)", "한 법령에서만 짝지어짐(건수만)"),
}
RE_KO = re.compile(r"\.A(\d+(?:_\d+)?)(?:\.P(\d+)(?:_\d+)?)?\.I(\d+(?:_\d+)?)$")
RE_EN = re.compile(r"(?<![\w.])(\d{1,3}(?:-\d{1,2})?)\.\s*(?:The\s+terms?\s+)?[\"“‘]([^\"”’]{2,80})[\"”’]")
RE_PARA = re.compile(r"\((\d{1,2})\)")


def english_defs(text: str) -> list[tuple[int | None, str, str]]:
    """[(paragraph, item "3" or "3_2", English term)] of the numbered definitions of an English article."""
    marks = [(m.start(), int(m.group(1))) for m in RE_PARA.finditer(text)]
    out = []
    for m in RE_EN.finditer(text):
        para = None
        for pos, n in marks:
            if pos < m.start():
                para = n
        out.append((para, m.group(1).replace("-", "_"), " ".join(m.group(2).split())))
    return out


def en_key(term: str) -> str:
    t = re.sub(r"\s+", " ", term.casefold()).strip()
    return t[4:] if t.startswith("the ") else t


def stem(key: str) -> str:
    """The comparison key without a plural ending of its last word (water sources = water source)."""
    words = key.split()
    if words:
        w = words[-1]
        words[-1] = w[:-3] + "y" if w.endswith("ies") and len(w) > 4 else w[:-2] if w.endswith(("ses", "xes", "ches", "shes")) \
            else w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 3 else w
    return " ".join(words)


def official_names(cache: Cache, board: Board) -> set[str] | None:
    """Korean names of the statute dictionary (lstrm, 011402); None when lstrm was not collected."""
    files = cache.files("lstrm", "*.json")
    if not files:
        return None
    board.step("lstrm", len(files))
    names: set[str] = set()
    for i, f in enumerate(files):
        doc = cache.load(f)
        s = (doc or {}).get("LsTrmService")
        if isinstance(s, dict):
            codes = s.get("법령용어코드")
            nm = s.get("법령용어명_한글")
            codes, nm = (codes if isinstance(codes, list) else [codes]), (nm if isinstance(nm, list) else [nm])
            names.update(norm_term(n) for c, n in zip(codes, nm) if c == STATUTE_DICT and n)
        board.tick(i + 1, len(files))
    return names


def translations(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    laws, _ = pinned(a.units)
    graph = Path(getattr(a, "graph", None) or a.units)
    board.step("elaw")
    english = english_latest(cache, board, laws, lambda u: scope.has(u, laws[u]["title"]))
    if not english:
        raise MissingData("no English law of the selection")
    ko_defs: dict[tuple[str, str], dict[tuple, str]] = defaultdict(dict)    # (law, article uid) -> {(para, item): term}
    board.step("terms.jsonl")
    for r in lawgo.jsonl(graph / "terms.jsonl"):
        if r.get("law_uid") in english and r.get("form") == "main":
            m = RE_KO.search(str(r.get("defined_in", "")))
            if m:
                ko_defs[(r["law_uid"], r["article"])][(int(m.group(2) or 1), m.group(3))] = r["term"]
    official = official_names(cache, board)
    board.step("pair", len(english))
    stats: Counter = Counter()
    pairs: list[dict] = []
    group: dict[str, dict] = {}
    for i, (uid, ev) in enumerate(sorted(english.items())):
        stats["english_laws"] += 1
        for jo in ev["jos"]:
            art = article_uid(uid, jo.get("joNo"), jo.get("joBrNo"))
            kd = ko_defs.get((uid, art))
            found = english_defs(str(jo.get("joCts", "")))
            if found:
                stats["english_definitions"] += len(found)
            if not kd:
                continue
            stats["korean_definitions_in_english_laws"] += len(kd)
            for para, item, en in found:
                ko = kd.get((para or 1, item))
                if not ko:
                    stats["english_definitions_unpaired"] += 1
                    continue
                stats["paired"] += 1
                pairs.append({"law": uid, "title": laws[uid]["title"], "article": art, "item": f"{para or 1}.{item}",
                              "korean": ko, "english": en})
                g = group.setdefault(norm_term(ko), {"ko": Counter(), "en": defaultdict(Counter), "laws": {}})
                g["ko"][ko] += 1
                g["en"][en_key(en)][en] += 1
                g["laws"].setdefault(en_key(en), set()).add(uid)
        board.tick(i + 1, len(english))
    rows: list[dict] = []
    for key, g in sorted(group.items()):
        all_laws = set().union(*g["laws"].values())
        cls = ("number_only" if len({stem(k) for k in g["en"]}) == 1 else "variants") if len(g["en"]) >= 2 else "consistent" if len(all_laws) >= 2 else "single"
        stats[cls] += 1
        if cls == "single":
            continue
        variants = sorted(({"english": c.most_common(1)[0][0], "laws": len(g["laws"][k])} for k, c in g["en"].items()),
                          key=lambda v: (-v["laws"], v["english"]))
        rows.append({"term": g["ko"].most_common(1)[0][0], "class": cls, "n_laws": len(all_laws), "n_variants": len(variants),
                     "variants": variants, "english": "; ".join(f"{v['english']} ({v['laws']})" for v in variants[:6]),
                     "in_lstrm": None if official is None else key in official,
                     "example_laws": sorted(all_laws)[:5]})
    order = list(CLASSES)
    rows.sort(key=lambda r: (order.index(r["class"]), -r["n_variants"], -r["n_laws"], r["term"]))
    paired_rate = stats["paired"] / stats["korean_definitions_in_english_laws"] if stats["korean_definitions_in_english_laws"] else None
    official_rows = [r for r in rows if r["in_lstrm"]]
    counts = {**dict(stats), "terms_paired": len(group), "pair_rate_of_korean_definitions": None if paired_rate is None else round(paired_rate, 4),
              "lstrm_names": None if official is None else len(official),
              "variants_in_lstrm": sum(r["class"] == "variants" for r in official_rows),
              "number_only_in_lstrm": sum(r["class"] == "number_only" for r in official_rows),
              "consistent_in_lstrm": sum(r["class"] == "consistent" for r in official_rows)}
    res = Result("official_term_translations", "English renderings of the same legal term", "같은 법령용어의 영어 번역 차이", CLASSES)
    res.step("pairs", "Korean definition items paired with the numbered English definitions", "한글 정의 호와 영문 정의 항목의 짝", pairs,
             {"paired": stats["paired"]})
    res.step("terms", "Renderings grouped by the Korean term", "한글 용어별 번역 묶음", rows, {"terms": len(group), "listed": len(rows)})
    cols = [C("term", "Korean term", "text", "한글 용어"), C("class", "Class", "text", "분류"),
            C("n_laws", "Laws", "int", "법령 수"), C("n_variants", "Renderings", "int", "번역 수"),
            C("english", "English renderings (laws)", "text", "영어 표기(법령 수)"), C("in_lstrm", "In lstrm", "bool", "법령용어사전 수록")]
    emit(res, a, dest, cache, rows, cols, counts,
         ["English side: the newest cached elaw body of each law (elawList picks it by promulgation); numbered definitions "
          "`N. The term \"X\" means` are read with the paragraph marker `(n)` before them.",
          "Korean side: `terms.jsonl` main definitions whose unit id ends in `.A<article>[.P<paragraph>].I<item>`; a Korean and an English definition "
          "pair when article, paragraph and item numbers agree.",
          "Renderings are compared case-insensitively without a leading `the`; plural and spelling variants therefore count as variants.",
          "`in_lstrm`: the Korean name is in the statute dictionary (lstrm 011402), i.e. an official legal term.",
          "Caveats: the English text may translate an older Korean promulgation (see official-english-lag), so an item number can drift; "
          "different renderings can be right when the sense differs. Rows are review candidates, not errors."],
         {}, chart={"title": "Korean terms by consistency of their English rendering", "title_ko": "영어 표기 일관성별 한글 용어 수",
                    "points": [[c, stats[c]] for c in CLASSES]},
         extra={"pairs": pairs[:200000]}, scope=scope)
