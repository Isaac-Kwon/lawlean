# SPDX-License-Identifier: Apache-2.0
"""What the latest amendment of each law changed: old/new article pairs, classified by rule (LAWGO_ANALYSES B6).

oldAndNew answers hold, for the latest amendment of a law, a list of old and a list of new article texts that line up
by position (신구조문대비표). Each pair is classified:

  unchanged        the same text, or the new side says "(현행과 같음)"
  wording_format   differs only in spaces, punctuation or quotation marks
  numbering_only   differs only in article, paragraph or item numbers (제N조, ①, 1.)
  wording          small change of words; no number, amount, modal or condition word changed
  substantive      anything else that exists on both sides: numbers, amounts, modal or condition words, larger rewrites
  added / deleted  one side is empty, or the new side is a deletion marker

`substantive`, `added` and `deleted` mark the article as one whose symbolic form (sym) must be rerun. The rules are
deliberately cautious: when in doubt a pair is `substantive`. The classes are review candidates, not verdicts.
admrulOldAndNew (B10) uses the same classifier (rule_amend.py).
"""
from __future__ import annotations

import html
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result
from .versions import digits

CLASSES = {
    "substantive": ("a number, amount, modal or condition word changed, or a larger rewrite", "수치·금액·조건어가 바뀌었거나 크게 고침"),
    "added": ("the old side is empty: new text", "구조문이 없는 신설 문구"),
    "deleted": ("the new side is empty or a deletion marker", "신조문이 비었거나 삭제 표시"),
    "wording": ("a small change of words without a changed number or condition word", "수치·조건어 변화 없는 낱말 수정"),
    "numbering_only": ("only article, paragraph or item numbers changed", "조·항·호 번호만 바뀜"),
    "wording_format": ("only spaces, punctuation or quotation marks changed", "띄어쓰기·부호만 바뀜"),
}
CHANGED_SYM = ("substantive", "added", "deleted")
RE_TAG = re.compile(r"</?[A-Za-z][^>]*>")           # markup only: `<삭제>` and `<후단 삭제>` are text
RE_SPACE = re.compile(r"\s+")
RE_UNCHANGED = re.compile(r"^[\s①-⑳㉑-㉟·ㆍ,~∼\-\d.제항호목가나다라마바사아자차카타파하]{0,16}\(?\s*현행과\s*같음\s*\)?[\s.]*$")
RE_DELETED = re.compile(r"^(?:제\d+조(?:의\d+)?\s*)?[\s①-⑳]*[<〈(\[]\s*삭제\s*(?:\d{4}[.\s\d]*)?[>〉)\]]\s*$|^\s*삭제\s*$")
# the own number a text starts with: article heading, paragraph circle, item "1." or "가."; references inside the text are not masked
RE_REF = re.compile(r"^\s*(?:제\d+조(?:의\d+)*|[①-⑳㉑-㉟]|\d+(?:의\d+)*\.|[가-하]\.)")
RE_HEAD = re.compile(r"^[\s①-⑳㉑-㉟]*(제\d+조(?:의\d+)?)")
RE_PUNCT = re.compile(r"[\s·ㆍ,.:;“”\"'‘’「」『』()\[\]<>〈〉《》…~∼-]")
RE_DIGITS = re.compile(r"\d+")
MODAL = re.compile(r"아니|않|없|수\s*있|하여야|해야|금지|제외|이하|이상|초과|미만|또는|및|거나|그리고|다만|경우|때에는|에도")


def clean(text) -> str:
    t = html.unescape(RE_TAG.sub("", str(text or "")))
    return RE_SPACE.sub(" ", t).strip()


def article_label(text: str) -> str:
    m = RE_HEAD.match(text)
    return m[1] if m else ""


def classify(old: str, new: str) -> str:
    """The class of one pair of cleaned texts (see the module doc)."""
    if RE_UNCHANGED.match(new) or old == new:
        return "unchanged"
    if not old:
        return "added" if new and not RE_DELETED.match(new) else "unchanged"
    if not new or RE_DELETED.match(new):
        return "deleted"
    co, cn = RE_PUNCT.sub("", old), RE_PUNCT.sub("", new)
    if co == cn:
        return "wording_format"
    mo, mn = RE_REF.sub("#", old, count=1), RE_REF.sub("#", new, count=1)
    if RE_PUNCT.sub("", mo) == RE_PUNCT.sub("", mn):
        return "numbering_only"
    if Counter(RE_DIGITS.findall(mo)) != Counter(RE_DIGITS.findall(mn)) or Counter(MODAL.findall(co)) != Counter(MODAL.findall(cn)):
        return "substantive"
    ratio = SequenceMatcher(None, co, cn, autojunk=False).ratio() if max(len(co), len(cn)) < 4000 else 0.0
    return "wording" if ratio >= 0.9 else "substantive"


def excerpts(old: str, new: str, width: int = 60) -> tuple[str, str]:
    """The two texts around their first difference."""
    if not old or not new:
        return old[:2 * width], new[:2 * width]
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if max(len(old), len(new)) < 4000 else ():
        if tag != "equal":
            lo = max(0, min(i1, j1) - 20)
            return old[lo:i2 + width - 20], new[lo:j2 + width - 20]
    return old[:2 * width], new[:2 * width]


def pair_lists(doc: dict) -> tuple[list[str], list[str], dict, dict]:
    """(old texts, new texts, old info, new info) of an old-and-new answer; the lists line up by position."""
    body = next(iter(doc.values()), None) if isinstance(doc, dict) and len(doc) == 1 else doc
    if not isinstance(body, dict):
        return [], [], {}, {}

    def texts(key: str) -> list[str]:
        node = body.get(key)
        node = node.get("조문") if isinstance(node, dict) else node
        if isinstance(node, dict):
            node = [node]
        return [clean(x.get("content")) if isinstance(x, dict) else clean(x) for x in node or []]
    o, n = texts("구조문목록"), texts("신조문목록")
    return o, n, body.get("구조문_기본정보") or {}, body.get("신조문_기본정보") or {}


def amendment_content(a, cache: Cache, board: Board, dest: Path, cfg: dict) -> None:
    """Shared body of B6 and B10. `cfg`: stage, title, title_ko, target, list_target, id_key, serial_key, name_key,
    date_key, prefix (uid prefix), partial (the data cut is known to be partial)."""
    scope = Scope(a.laws)
    files = cache.files(cfg["target"], "*.json")
    if not files:
        raise MissingData(f"no cached {cfg['target']} answers in {cache.root}")
    listed = None
    if cache.files(cfg["list_target"], "all*.json"):
        listed = {str(d.get(cfg["list_serial"], "")) for d in cache.list_docs(cfg["list_target"])} - {""}
    board.step(cfg["target"], len(files))
    rows, stats, laws, per_kind = [], Counter(), [], defaultdict(Counter)
    answered: set[str] = set()
    for i, f in enumerate(files):
        board.tick(i + 1, len(files))
        doc = cache.load(f)
        answered.add(f.stem)
        if doc is None:
            stats["unreadable_files"] += 1
            continue
        old, new, oi, ni = pair_lists(doc)
        if not old and not new:
            stats["no_comparison"] += 1
            continue
        raw = str(ni.get(cfg["id_key"]) or oi.get(cfg["id_key"]) or f.stem)
        uid = "L" + raw.zfill(6) if cfg["prefix"] == "L" else cfg["prefix"] + raw.lstrip("0")
        title = str(ni.get(cfg["name_key"]) or oi.get(cfg["name_key"]) or "")
        if not scope.has(uid, str(ni.get(cfg["id_key"], "")), title):
            continue
        stats["amendments"] += 1
        if len(old) != len(new):
            stats["lists_of_unequal_length"] += 1
        label, count = "", Counter()
        for k in range(max(len(old), len(new))):
            o, n = (old[k] if k < len(old) else ""), (new[k] if k < len(new) else "")
            label = article_label(n) or article_label(o) or label
            cls = classify(o, n)
            count[cls] += 1
            stats["pair." + cls] += 1
            if cls == "unchanged":
                continue
            eo, en = excerpts(o, n)
            rows.append({"uid": uid, "title": title, "article": label, "pair": k + 1, "class": cls,
                         "sym_rerun": cls in CHANGED_SYM, "kind": str(ni.get("법종구분") or ni.get("행정규칙종류") or ""),
                         "amendment": str(ni.get("제개정구분명", "")), "effective": digits(ni.get("시행일자")),
                         "promulgated": digits(ni.get(cfg["date_key"])), "serial_new": str(ni.get(cfg["serial_key"], "")),
                         "serial_old": str(oi.get(cfg["serial_key"], "")), "old": eo, "new": en})
        sym = sum(count[c] for c in CHANGED_SYM)
        laws.append({"uid": uid, "title": title, "amendment": str(ni.get("제개정구분명", "")),
                     "effective": digits(ni.get("시행일자")), "pairs": sum(count.values()),
                     **{c: count[c] for c in ("unchanged", *CLASSES)}, "sym_rerun_articles": sym})
        if sym:
            stats["amendments_needing_sym_rerun"] += 1
        per_kind[str(ni.get("제개정구분명", "") or "(none)")].update(count)
        board.peek(rows)
    stats["files"] = len(files)
    if listed is not None:
        stats["listed"] = len(listed)
        stats["listed_with_answer"] = len(listed & answered)
        stats["listed_without_answer"] = len(listed - answered)
        stats["coverage_pct"] = round(100 * len(listed & answered) / max(len(listed), 1), 1)
    order = {c: i for i, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["uid"], r["pair"]))
    kinds = [{"amendment": k, **{c: v[c] for c in ("unchanged", *CLASSES)}} for k, v in sorted(per_kind.items())]
    res = Result(cfg["stage"], cfg["title"], cfg["title_ko"], CLASSES)
    res.step("answers", f"Cached {cfg['target']} answers against the list", f"{cfg['target']} 답변과 목록의 비교",
             [{k: v for k, v in stats.items() if k in ("files", "listed", "listed_with_answer", "listed_without_answer",
                                                      "coverage_pct", "no_comparison", "unreadable_files")}])
    res.step("laws", "Classes per amendment", "개정별 분류 건수", laws)
    res.step("kinds", "Classes per kind of amendment", "개정 종류별 분류 건수", kinds)
    partial = ([f"Partial data: {stats['listed_with_answer']:,} of {stats['listed']:,} listed amendments have an answer "
                f"({stats['coverage_pct']}%); the rest was not fetched or has no comparison. No claim of completeness."]
               if listed is not None else ["The list of amendments is not cached: coverage against it is unknown."])
    emit(res, a, dest, cache, rows,
         [C("uid", "Instrument", "law_id", "법령·규정"), C("title", "Title", "text", "명칭"), C("article", "Article", "text", "조문"),
          C("class", "Class", "text", "분류"), C("sym_rerun", "Rerun sym", "bool", "sym 재실행"),
          C("amendment", "Amendment", "text", "제개정구분"), C("effective", "Effective", "date", "시행일"),
          C("old", "Old text", "text", "구조문"), C("new", "New text", "text", "신조문")],
         dict(sorted(stats.items())),
         [f"Reads the cached {cfg['target']} answers: the old and new article lists of the latest amendment (aligned by position).",
          "Each pair is classified by rule (unchanged, wording_format, numbering_only, wording, substantive, added, deleted);",
          "  the rules are in lawlean/official_net/amend_content.py, deliberately cautious: a doubtful pair is `substantive`.",
          "The article of a row is the last article heading seen in the list (paragraph rows carry it forward); `pair` is the position.",
          "Rows with `sym_rerun` (substantive, added, deleted) are articles whose sym form should be rerun.",
          "Unchanged pairs are counted (`pair.unchanged`) and not written as rows; steps/laws.jsonl has the counts per amendment.",
          *partial],
         {"coverage": {k: stats[k] for k in ("listed", "listed_with_answer", "coverage_pct") if k in stats},
          "partial": bool(cfg.get("partial")) or (listed is not None and stats["listed_without_answer"] > 0)},
         chart={"title": "Pairs by class", "title_ko": "분류별 대비 건수",
                "points": [[c, stats[f"pair.{c}"]] for c in CLASSES]},
         extra={"amend_laws": laws}, scope=scope)
