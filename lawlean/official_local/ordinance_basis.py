# SPDX-License-Identifier: Apache-2.0
"""Ordinance articles that impose duties or penalties without a statute article behind them (LAWGO_ANALYSES N5b).

지방자치법 제28조 단서: an ordinance needs a basis in a statute (법률의 위임) to restrict rights, impose duties or set
penalties on residents; 제34조 allows fines (과태료) up to 1,000만원 for violating an ordinance. For each article of the pinned
ordinances (조례) this stage finds penalty or duty wording and asks whether the article has a basis in the data in
hand: an official link (lnkLsOrdJo, to the article or to the ordinance as a whole) or a statute named in the article text
(「…」). An article with the wording and neither is a review candidate, not a verdict: the basis may sit in another article
of the ordinance, in a statute the text does not name, or in the general power of 제34조.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.official_net.common import Scope as PinScope
from lawlean.official_net.delegation import WHOLE, ordinance_links

from .common import (C, Board, Cache, MissingData, Result, Scope, bar, emit, read_jsonl, read_lines, share, split_uid, uid_of)

CLASSES = {
    "penalty_criminal_no_basis": ("wording of criminal penalties (벌금, 징역, 과료, 구류) and no link or statute named",
                                  "벌금·징역 등 형벌 문구가 있고 연결·인용된 법령이 없음"),
    "penalty_fine_no_basis": ("wording of fines or charges (과태료, 과징금, 이행강제금) and no link or statute named",
                              "과태료·과징금·이행강제금 문구가 있고 연결·인용된 법령이 없음"),
    "penalty_basis_local_autonomy_only": ("penalty wording; the only statute named is 지방자치법, no official link",
                                          "벌칙 문구가 있고 인용된 법령이 지방자치법뿐이며 연결이 없음"),
    "duty_no_basis": ("a duty on someone other than the local government (하여야 한다, 아니 된다) and no link or statute named",
                      "지자체 밖의 주체에게 의무를 지우는 문구가 있고 연결·인용된 법령이 없음"),
}
RE_CRIMINAL_WORD = re.compile(r"벌금|징역|과료|구류|몰수")
RE_FINE_WORD = re.compile(r"과태료|과징금|이행강제금|벌칙")
# a penalty that is set or imposed: the term, then 부과·징수·처한다 (not 부과받은), or an article titled by it
RE_PENALTY_OP = re.compile(r"(?:과태료|과징금|이행강제금|벌금|징역|과료|구류)[을를에]?\s*(?:[^.。]{0,14}?)(?:부과(?!받)|징수|처한다|처하며|처할\s*수|물린다|물릴\s*수)")
RE_PENALTY_TITLE = re.compile(r"벌칙|과태료|과징금|이행강제금")
RE_NOT_IMPOSING = re.compile(r"위임|위탁")                   # an article that hands a power on does not impose
RE_DUTY = re.compile(r"하여야\s*한다|해야\s*한다|하여서는\s*아니\s*된다|해서는\s*아니\s*된다|아니\s*된다|안\s*된다|하여야\s*하며")
RE_NAMED = re.compile(r"「([^」]{2,80})」")
RE_SHORT_STATUTE = re.compile(r"[가-힣]{0,20}(?:법|법률|령)(?:\s*시행령|\s*시행규칙)?\s*제\d+조|관계\s*법령|(?:법|영|법률|법령|규칙)에\s*따라|법령에서\s*정하는")
RE_LOCAL_ONLY = re.compile(r"^지방자치법(?:\s*시행령)?$")
RE_SUBJECT = re.compile(r"(누구든지|누구도)|([^\s,.:;()「」]{1,20}?)(?:은|는)\s")
# who the duty falls on: residents and private parties, not the local government's bodies (수탁자, a party to a contract, is left out)
RE_PRIVATE = re.compile(r"누구든지|누구도|주민|시민|군민|도민|구민|사업자|사업주|영업자|영업주|운영자|소유자|점유자|관리자|관리주체|이용자|사용자|"
                        r"건축주|시공자|판매자|제조자|신청인|신청자|대표자|입주자|임차인|업소|업체|영업소|운전자|종사자|보유자")
SENT = re.compile(r"(?<=다\.)\s+|\n")
TEXT_CHARS = 380


def statute_names(text: str) -> list[str]:
    """Statutes named in the text: 「…」 without ordinances, rules of the government and its orders."""
    out = []
    for name in RE_NAMED.findall(text):
        name = name.strip()
        if "조례" in name or re.search(r"(훈령|예규|고시|지침|조례안)$", name):
            continue
        out.append(name)
    return out


def duty_sentences(text: str) -> list[tuple[str, str]]:
    """[(subject, sentence)] of the sentences with a duty verb whose subject is a resident or a private party."""
    out = []
    for sent in SENT.split(text):
        if not RE_DUTY.search(sent):
            continue
        body = sent.strip()
        m = RE_SUBJECT.search(body[:80])
        if not m:
            continue
        subject = m[1] or m[2]
        if RE_PRIVATE.search(subject) and not re.search(r"수탁|위탁", subject):
            out.append((subject, body))
    return out


def penalty_terms(title: str, text: str) -> tuple[list[str], list[str]]:
    """(criminal terms, fine terms) when the article sets or imposes a penalty; empty lists when it only mentions one."""
    if RE_NOT_IMPOSING.search(title):
        return [], []
    operative = bool(RE_PENALTY_OP.search(text)) or bool(RE_PENALTY_TITLE.search(title))
    if not operative:
        return [], []
    return sorted(set(RE_CRIMINAL_WORD.findall(text))), sorted(set(RE_FINE_WORD.findall(title + " " + text)))


def has_text_basis(text: str, named: list[str]) -> str:
    """'' or how the text itself points at a statute: a named statute (「…」), a short form (법 제N조) or a general reference."""
    if any(not RE_LOCAL_ONLY.match(n) for n in named):
        return "names_statute"
    return "general_reference" if RE_SHORT_STATUTE.search(text) else ""


def classify_article(title: str, text: str, basis: str) -> dict | None:
    """The candidate class of one article, or None. `basis` is '' (none), 'link_article', 'link_whole'; a statute named or pointed
    at in the text counts as a basis too. Returns {class, terms, subject, excerpt, named}."""
    named = statute_names(title + " " + text)
    criminal, fine = penalty_terms(title, text)
    if criminal or fine:
        if basis or has_text_basis(text, named):
            return None
        terms = sorted(set(criminal + fine))
        cls = ("penalty_basis_local_autonomy_only" if named else "penalty_criminal_no_basis" if criminal
               else "penalty_fine_no_basis")
        m = RE_PENALTY_OP.search(text) or re.search("|".join(map(re.escape, terms)), text)
        pos = m.start() if m else 0
        start = max(0, pos - 80)
        return {"class": cls, "terms": terms, "subject": "", "named": sorted(set(named)),
                "excerpt": text[start:start + TEXT_CHARS]}
    if basis or has_text_basis(text, named):
        return None
    duties = duty_sentences(text)
    if duties:
        return {"class": "duty_no_basis", "terms": [], "subject": duties[0][0], "named": [], "excerpt": duties[0][1][:TEXT_CHARS]}
    return None


def wording_kind(title: str, text: str) -> str:
    """The wording an article has, whatever its basis: criminal, fine, duty or ''."""
    criminal, fine = penalty_terms(title, text)
    if criminal:
        return "criminal"
    if fine:
        return "fine"
    return "duty" if duty_sentences(text) else ""


def ordinance_basis(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("docs_ordinance")
    docs = {}
    for d in read_jsonl(a.units / "docs_ordinance.jsonl", cache):
        if d.get("kind") == "조례" and scope.has(d.get("uid"), d.get("title")):
            docs[d["uid"]] = d
    if not docs:
        raise MissingData(f"no ordinances (조례) in docs_ordinance.jsonl of {a.units}")
    board.step("lnkLsOrdJo")
    links = ordinance_links(cache, board, PinScope(None, {}))
    linked: dict[str, set[str]] = defaultdict(set)
    for x in links:
        linked[x["ordinance"]].add(x["ordinance_article"])
    board.step("units_ordinance")
    rows: list[dict] = []
    count: Counter = Counter()
    per_gov: dict[str, Counter] = defaultdict(Counter)
    state = {"key": None, "title": "", "texts": []}

    def flush() -> None:
        key = state["key"]
        if key is None:
            return
        uid_doc, art = key
        d = docs[uid_doc]
        gov = str(d.get("issuer") or "(none)")
        text = "\n".join(state["texts"])
        base = re.sub(r"_\d+$", "", uid_doc)
        arts = linked.get(base, set())
        basis = "link_article" if art in arts else "link_whole" if WHOLE in arts else ""
        count["articles"] += 1
        per_gov[gov]["articles"] += 1
        wording = wording_kind(state["title"], text)
        if wording:
            count["with_wording"] += 1
            count[f"wording_{wording}"] += 1
            count[f"basis_{basis or 'none'}"] += 1 if wording != "duty" else 0
            per_gov[gov]["with_wording"] += 1
        hit = classify_article(state["title"], text, basis)
        if hit:
            row = {"uid": f"{uid_doc}.A{art}", "ordinance": uid_doc, "title": d.get("title", ""), "government": gov,
                   "article_title": state["title"], "basis": basis or "none", **hit}
            rows.append(row)
            count[hit["class"]] += 1
            per_gov[gov][hit["class"]] += 1
            per_gov[gov]["candidates"] += 1
            board.peek(rows, {k: count[k] for k in CLASSES if count[k]})

    n = 0
    for n, line in enumerate(read_lines(a.units / "units_ordinance.jsonl", cache), 1):
        if n % 100000 == 0:
            board.tick(n)
        uid = uid_of(line)
        doc, art = split_uid(uid)
        if doc not in docs or not art.startswith("A"):
            continue
        u = json.loads(line)
        if u.get("deleted"):
            continue
        key = (doc, art[1:])
        if key != state["key"]:
            flush()
            state.update(key=key, title="", texts=[])
        if u.get("kind") == "article":
            state["title"] = str(u.get("title") or "")
        if u.get("text"):
            state["texts"].append(str(u["text"]))
    flush()
    order = {c: k for k, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["government"], r["uid"]))
    gov_rows = sorted(({"government": g, "articles": c["articles"], "with_wording": c["with_wording"],
                        "candidates": c["candidates"], **{k: c[k] for k in CLASSES},
                        "candidates_per_1000_articles": round(1000 * c["candidates"] / c["articles"], 2) if c["articles"] else 0.0}
                       for g, c in per_gov.items()), key=lambda r: (-r["candidates"], r["government"]))
    linked_docs = sum(1 for u in docs if re.sub(r"_\d+$", "", u) in linked)
    coverage = {"ordinances": len(docs), "units_read": n, "articles": count["articles"], "link_rows": len(links),
                "ordinances_with_a_link": linked_docs, "share_ordinances_with_a_link": share(linked_docs, len(docs))}
    res = Result("official_local_ordinance_basis", "Ordinance articles without a statutory basis in the data",
                 "법령 근거가 보이지 않는 조례 조문", CLASSES, None)
    res.step("links", "lnkLsOrdJo: statute article to ordinance article", "연결 목록: 법령 조문과 조례 조문",
             [], {"link_rows": len(links), "ordinances_linked": len(linked)})
    res.step("articles", "Articles read from the pinned ordinances", "고정된 조례에서 읽은 조문", [],
             {k: count[k] for k in ("articles", "with_wording", "wording_criminal", "wording_fine", "wording_duty") if count[k]})
    res.step("candidates", "Candidates per class", "분류별 후보", rows, {k: count[k] for k in CLASSES if count[k]})
    res.step("per_government", "Candidates per government", "지자체별 후보", gov_rows, {"governments": len(gov_rows)})
    emit(res, a, dest, cache, rows,
         [C("uid", "Ordinance article", "text", "조례 조문"), C("title", "Ordinance", "text", "조례"),
          C("government", "Government", "text", "지자체"), C("article_title", "Article", "text", "조문 제목"),
          C("class", "Class", "text", "분류"), C("terms", "Terms", "text", "문구"), C("excerpt", "Text", "text", "본문")],
         {**{f"coverage.{k}": v for k, v in coverage.items() if isinstance(v, (int, float))},
          "candidates": len(rows), "articles_with_wording": count["with_wording"],
          "governments": len(gov_rows), "governments_with_candidates": sum(1 for r in gov_rows if r["candidates"])},
         ["Input: docs_ordinance.jsonl and units_ordinance.jsonl of stage 01b (the pinned ordinance-kr), only kind 조례; the cached lnkLsOrdJo answers. Sizes and hashes are in snapshot.jsonl.",
          "Article text: the article, its paragraphs and items as one text. Penalty wording: 벌금·징역·과료·구류·몰수 (criminal) or 과태료·과징금·이행강제금·벌칙 (fine or charge).",
          "Duty wording: 하여야 한다, 해야 한다, 아니 된다, 안 된다 in a sentence whose subject (first word before 은/는, or 누구든지) is not a local government body",
          "  (시장, 군수, 구청장, 교육감, 위원회, 공무원 …); an article whose sentences have no readable subject gives no duty row.",
          "Basis in the data: lnkLsOrdJo links the ordinance to a statute at the article or the whole ordinance (`basis` link_article / link_whole), or the article",
          "  text names a statute in 「…」 (ordinances, 훈령, 예규, 고시 left out). Without either the article is a candidate.",
          "  Penalty wording that names only 지방자치법 is its own class: 제34조 lets an ordinance set fines up to 1,000만원 without a delegation.",
          "Reason for the question: 지방자치법 제28조 단서 (a statute's delegation is needed to restrict rights, impose duties or set penalties).",
          "The links are the part of law.go.kr's linking that was collected; a missing link is not a missing basis. The basis may be in another article",
          "  of the ordinance, in a statute without a named title, or in a general power. Duty wording is a reading of sentences, with false positives",
          "  (an obligation of a facility, a contract party or a committee member). Cross-check `excerpt` before judging.",
          "governments.jsonl: per government the articles read, those with the wording and the candidates per class."],
         {"coverage": coverage},
         chart={"title": "Candidates by class", "title_ko": "분류별 후보 수", "points": [[k, count[k]] for k in CLASSES if count[k]]},
         extra={"governments": gov_rows},
         charts=[bar("by_government", "Candidates per government (top 30)", "지자체별 후보(상위 30)",
                     [[r["government"], r["candidates"]] for r in gov_rows[:30]])],
         scope=scope)
