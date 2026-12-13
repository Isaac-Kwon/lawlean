# SPDX-License-Identifier: Apache-2.0
"""What collect_lawgo_all.py collects from the law.go.kr Open API (guide: open.law.go.kr/LSO/openApi/guideList.do).

Field and parameter names follow the public guide pages and were checked against a --probe of every target
(2026-12-12). Not verified by an answer yet (probe again): eflawPendingList, lsJoHstInf by month, lstrm by
trmSeqs, lstrmRlt by MST, lstrmRltJo with a knowledge-base term. est values are request
counts derived from the totals of that probe where a list reports one; the others are guesses.
Not collected: case law (판례, 헌재결정례: excluded), mobile variants (same data as HTML), custom (맞춤형) lists (filtered
views of the same data), article-only lookups (eflawjosub, lawjosub, per-article lsJoHstInf and joRltLstrm: subsets or
inverses of what is collected) and the query-driven search engines (aiSearch, aiRltLs). Also left out: lsHistory
(a search by law name answering HTML; eflawList holds every version of every law) and ordinfd (answers {}; the
parameters it needs are not known).

Stages run in order (most likely to change or be needed first). Kinds:
  list       paged lawSearch; `variants` are separate parameter sets
  body       one lawService request per id found in the answers of the list `source`
  delegated  bodies of the instruments that statutes delegate to (serials in the lsDelegated cache, plus list rows
             whose name is a delegation target); stored with the other bodies of the same directory
  law        one request per current statute (from lawList)
  term       one request per term found in the list `source`: id_param "query" asks by name; "MST" takes the number
             from a link field of the row; "trmSeqs" takes the row's term ids
  days       lawSearch once per day since `since`
  months     lawSearch once per complete month since `since` (fromRegDt, toRegDt)
  files      appendix and form files linked from the rows of the directories in `sources`
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Spec:
    name: str                       # --targets name
    kind: str
    stage: int
    target: str = ""                # API target
    dir: str = ""                   # directory under the cache (default: name)
    source: str = ""                # list spec the ids come from
    sources: tuple = ()             # files: list specs holding the links
    id_fields: tuple = ()           # row field(s) with the id
    id_param: str = "ID"
    params: dict = field(default_factory=dict)
    variants: tuple = (("", {}),)   # (file suffix, extra parameters)
    fmt: str = "JSON"
    est: int = 0                    # rough request count before the source list is known (a guess, not measured)
    only: str = ""                  # law: law kind filter
    since: str = ""
    shard: bool = False             # body directories with very many files are split by the last two digits

    @property
    def folder(self) -> str:
        return self.dir or self.name


# (short label, what the stage gets) for the dashboard
STAGES = {
    1: ("current lists", "list of current statutes, official English names, versions not yet in force, deletions, "
                         "abbreviations"),
    2: ("delegation", "delegation structure: which provision delegates to which rule, statute-ordinance links, "
                      "three-way comparisons, related statutes"),
    3: ("lists", "current lists of administrative rules, ordinances, institution rules, legal terms, every statute "
                 "version, appendices"),
    4: ("key texts", "full texts: versions not yet in force, English texts, delegated rules and ordinances, "
                     "legal terms"),
    5: ("other texts", "full texts of the other current administrative rules, ordinances and institution rules"),
    6: ("comparisons", "lists of old/new comparisons and treaties, one-view, term knowledge base, everyday terms"),
    7: ("comparison texts", "full texts of the old/new comparisons and treaties"),
    9: ("interpretations", "lists of interpretations: legislation office, ministries, audit consulting"),
    10: ("interp. texts", "full texts of those interpretations"),
    11: ("files", "appendix and form files (those of delegated rules first), history lists of rules and ordinances"),
    12: ("statute history", "past statute versions, article and statute change history"),
    13: ("past rules", "past versions of administrative rules, ordinances and institution rules"),
    14: ("term relations", "relations between legal terms, everyday terms and articles (very many requests)"),
}


def _list(name, stage, target, id_fields=(), est=1, **kw):
    return Spec(name, "list", stage, target, id_fields=_t(id_fields), est=est, **kw)


def _body(name, stage, target, source, id_fields, est, id_param="ID", **kw):
    return Spec(name, "body", stage, target, source=source, id_fields=_t(id_fields), id_param=id_param, est=est, **kw)


def _t(v):
    return (v,) if isinstance(v, str) else tuple(v)


def _pair(out, name, stage, target, id_fields, pages, items, id_param="ID", **kw):
    out.append(_list(name + "List", stage, target, id_fields, pages, dir=name + "List"))
    out.append(_body(name, stage + 1, target, name + "List", id_fields, items, id_param, **kw))


# 행정 decisions and ministry interpretations: (spec name, API target, id field, has a body service)
_ID = "결정문일련번호"
COMMITTEES = tuple((t, t, _ID) for t in ("ppc", "eiac", "ecc", "ftc", "acr", "nlrc", "kcc", "iaciac", "oclt", "fsc",
                                          "sfc", "nhrck"))
# (ministry, rows its list reported on 2026-12-12; only used for estimates)
MINISTRIES = (("moel", 9636), ("molit", 5961), ("mof", 1027), ("mois", 4189), ("me", 2371), ("kcs", 1261),
              ("moe", 312), ("msit", 445), ("mpva", 700), ("mnd", 569), ("mafra", 373), ("mcst", 50), ("moj", 385),
              ("mohw", 1421), ("motie", 941), ("mogef", 95), ("mofa", 64), ("mss", 10), ("mou", 115), ("moleg", 39),
              ("mfds", 5308), ("mpm", 154), ("kma", 93), ("khs", 818), ("rda", 117), ("npa", 740), ("dapa", 723),
              ("mma", 116), ("kfs", 1411), ("nfa", 808), ("oka", 3), ("pps", 953), ("kdca", 4), ("kostat", 7),
              ("kipo", 1013), ("kcg", 22), ("naacc", 39))
LIST_ONLY_MINISTRIES = (("moef", 2340), ("nts", 136715))


def _pages(rows: int) -> int:
    return max(1, (rows + 99) // 100)


def specs() -> list[Spec]:
    s: list[Spec] = []
    admrul_id, ordin_id, school_id = "행정규칙일련번호", "자치법규일련번호", "행정규칙일련번호"
    # ── stage 1: what changes or disappears: current statutes, official English names, versions not yet in force
    s += [_list("lawList", 1, "law", "법령일련번호", 57),
          _list("elawList", 1, "elaw", "법령일련번호", 33),            # rows carry 법령명영문
          _list("eflawPendingList", 1, "eflaw", ("법령일련번호", "시행일자"), 10, params={"nw": "2"}),
          _list("delHst", 1, "delHst", (), 40, variants=(("-knd1", {"knd": "1"}), ("-knd2", {"knd": "2"}),
                                                         ("-knd3", {"knd": "3"}), ("-knd13", {"knd": "13"}))),
          _list("lsAbrv", 1, "lsAbrv", (), 1)]
    # ── stage 2: the delegation structure (which provision delegates to which instrument), before any full text.
    # Answers already cached are not asked again; those that are missing (new versions, earlier failures) are.
    s += [_list("lnkLsOrdJo", 2, "lnkLsOrdJo", (), 3964), _list("lnkLs", 2, "lnkLs", (), 8),
          _list("lnkOrd", 2, "lnkOrd", (), 649), _list("drlaw", 2, "drlaw", (), 1, fmt="HTML"),
          Spec("lsDelegated", "law", 2, "lsDelegated", id_param="MST", est=5643),
          Spec("lsStmd", "law", 2, "lsStmd", id_param="MST", est=5643),
          Spec("thdCmpDeleg", "law", 2, "thdCmp", id_param="MST", params={"knd": "2"}, only="법률", est=1700),
          Spec("thdCmpCite", "law", 2, "thdCmp", id_param="MST", params={"knd": "1"}, only="법률", est=1700),
          Spec("lsRlt", "law", 2, "lsRlt", id_param="ID", est=5643),
          _list("thdCmpList", 2, "thdCmp", "삼단비교일련번호", 57),
          _list("lsStmdList", 2, "lsStmd", "법령일련번호", 57)]
    # ── stage 3: current lists (also resolve delegation targets by name), legal terms, appendix metadata
    s += [_list("admrulList", 3, "admrul", admrul_id, 244, params={"nw": "1"}),
          _list("ordinList", 3, "ordin", ordin_id, 1624, params={"nw": "1"}),
          _list("schoolList", 3, "school", school_id, 58, params={"nw": "1"}),
          _list("lstrmList", 3, "lstrm", "법령용어명", 732),
          _list("eflawList", 3, "eflaw", ("법령일련번호", "시행일자"), 1702),
          _list("licbyl", 3, "licbyl", "별표일련번호", 402),
          _list("admbyl", 3, "admbyl", "별표일련번호", 850),
          _list("ordinbyl", 3, "ordinbyl", "별표일련번호", 2852)]
    # ── stage 4: full texts: current statutes, what is not yet in force, English, delegated instruments, terms
    s += [Spec("law", "law", 4, "law", id_param="MST", est=5643),
          _body("eflawPending", 4, "eflaw", "eflawPendingList", ("법령일련번호", "시행일자"), 500, "MST", dir="eflaw"),
          _body("elaw", 4, "elaw", "elawList", "법령일련번호", 3299, "MST"),
          Spec("admrulDelegated", "delegated", 4, "admrul", dir="admrul", source="admrulList",
               id_fields=(admrul_id,), id_param="ID", est=12319, shard=True),
          Spec("ordinDelegated", "delegated", 4, "ordin", dir="ordin", source="ordinList",
               id_fields=(ordin_id,), id_param="MST", est=64491, shard=True),
          Spec("schoolDelegated", "delegated", 4, "school", dir="school", source="schoolList",
               id_fields=(school_id,), id_param="ID", est=2657, shard=True),
          Spec("admrulDelegatedByName", "delegated", 4, "admrul", dir="admrul", source="admrulList",
               id_fields=(admrul_id,), id_param="ID", est=2000, shard=True),
          Spec("ordinDelegatedByName", "delegated", 4, "ordin", dir="ordin", source="ordinList",
               id_fields=(ordin_id,), id_param="MST", est=8000, shard=True),
          Spec("lstrm", "term", 4, "lstrm", source="lstrmList", id_fields=("법령용어ID",), id_param="trmSeqs",
               est=73127)]
    # ── stage 5: the rest of the current administrative rules, ordinances, institution rules
    s += [_body("admrul", 5, "admrul", "admrulList", admrul_id, 12000, shard=True),
          _body("ordin", 5, "ordin", "ordinList", ordin_id, 90000, "MST", shard=True),
          _body("school", 5, "school", "schoolList", school_id, 3000, shard=True)]
    # ── stage 6: comparisons, treaties, one-view, term knowledge base
    _pair(s, "oldAndNew", 6, "oldAndNew", "신구법일련번호", 57, 5643, "MST")
    _pair(s, "admrulOldAndNew", 6, "admrulOldAndNew", "신구법일련번호", 244, 24390)
    _pair(s, "trty", 6, "trty", "조약일련번호", 37, 3619)
    s += [_list("oneviewList", 6, "oneview", "법령일련번호", 2),
          _list("lstrmAI", 6, "lstrmAI", "법령용어명", 1464),
          _list("dlytrmList", 6, "dlytrm", "일상용어명", 2228)]
    # ── stage 9: interpretations (court cases, committee decisions and administrative appeals are excluded: owner)
    _pair(s, "expc", 9, "expc", "법령해석례일련번호", 90, 8998)
    for m, n in (*MINISTRIES, *LIST_ONLY_MINISTRIES):
        if (m, n) in LIST_ONLY_MINISTRIES:
            s.append(_list(m + "CgmExpcList", 9, m + "CgmExpc", "법령해석일련번호", _pages(n)))
        else:
            _pair(s, m + "CgmExpc", 9, m + "CgmExpc", "법령해석일련번호", _pages(n), n)
    _pair(s, "baiPvcs", 9, "baiPvcs", "감사원사전컨설팅의견서일련번호", 4, 376)
    # ── stage 11: appendix and form files (delegated instruments' first), then history lists
    s += [Spec("files", "files", 11, sources=("admbyl", "licbyl", "ordinbyl", "admrul", "school"), est=450000),
          _list("admrulHistList", 11, "admrul", admrul_id, 1520, params={"nw": "2"}),
          _list("ordinHistList", 11, "ordin", ordin_id, 8900, params={"nw": "2"}),
          _list("schoolHistList", 11, "school", school_id, 166, params={"nw": "2"}),
          _body("eflawHist", 12, "eflaw", "eflawList", ("법령일련번호", "시행일자"), 170000, "MST", dir="eflaw"),
          Spec("lsJoHstInf", "months", 12, "lsJoHstInf", since="2000-01-01", est=600),
          Spec("lsHstInf", "days", 12, "lsHstInf", since="2000-01-01", est=9900),
          _body("admrulHist", 13, "admrul", "admrulHistList", admrul_id, 127000, dir="admrul", shard=True),
          _body("ordinHist", 13, "ordin", "ordinHistList", ordin_id, 727000, "MST", dir="ordin", shard=True),
          _body("schoolHist", 13, "school", "schoolHistList", school_id, 11000, dir="school", shard=True)]
    # ── stage 14: term relations (very many requests; --targets fetches them earlier)
    for name, src, field_, param, n in (("lstrmRlt", "lstrmAI", "용어간관계링크", "MST", 146378),
                                        ("lstrmRltJo", "lstrmAI", "법령용어명", "query", 146378),
                                        ("dlytrmRlt", "dlytrmList", "일상용어명", "query", 222757)):
        s.append(Spec(name, "term", 14, name, source=src, id_fields=(field_,), id_param=param, est=n))
    return sorted(s, key=lambda x: x.stage)
