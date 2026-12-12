"""What collect_lawgo_all.py collects from the law.go.kr Open API (guide: open.law.go.kr/LSO/openApi/guideList.do).

Field and parameter names follow the public guide pages; --probe checks them against live answers.
Not collected: case law (판례, 헌재결정례: excluded), mobile variants (same data as HTML), custom (맞춤형) lists (filtered
views of the same data), article-only lookups (eflawjosub, lawjosub, per-article lsJoHstInf and joRltLstrm: subsets or
inverses of what is collected) and the query-driven search engines (aiSearch, aiRltLs).

Stages run in order (most likely to change or be needed first). Kinds:
  list       paged lawSearch; `variants` are separate parameter sets
  body       one lawService request per id found in the answers of the list `source`
  delegated  bodies of the instruments that statutes delegate to (serials in the lsDelegated cache, plus list rows
             whose name is a delegation target); stored with the other bodies of the same directory
  law        one request per current statute (from lawList)
  term       one request per term name found in the list `source`
  days       lawSearch once per day since `since`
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
    where: tuple = ()               # body: keep rows whose field contains the value: ((field, value),)
    only: str = ""                  # law: law kind filter
    since: str = ""
    shard: bool = False             # body directories with very many files are split by the last two digits

    @property
    def folder(self) -> str:
        return self.dir or self.name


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
MINISTRIES = ("moel molit mof mois me kcs moe msit mpva mnd mafra mcst moj mohw motie mogef mofa mss mou moleg mfds "
              "mpm kma khs rda npa dapa mma kfs nfa oka pps kdca kostat kipo kcg naacc").split()
LIST_ONLY_MINISTRIES = ("moef", "nts")


def specs() -> list[Spec]:
    s: list[Spec] = []
    admrul_id, ordin_id, school_id = "행정규칙일련번호", "자치법규일련번호", "행정규칙일련번호"
    # ── stage 1: current statute list and what may disappear
    s += [_list("lawList", 1, "law", "법령일련번호", 57),
          _list("delHst", 1, "delHst", (), 40, variants=(("-knd1", {"knd": "1"}), ("-knd2", {"knd": "2"}),
                                                         ("-knd3", {"knd": "3"}), ("-knd13", {"knd": "13"}))),
          _list("lsAbrv", 1, "lsAbrv", (), 3)]
    # ── stage 2: the delegation structure (which provision delegates to which instrument), before any full text.
    # Answers already cached are not asked again; those that are missing (new versions, earlier failures) are.
    s += [_list("lnkLsOrdJo", 2, "lnkLsOrdJo", (), 1500), _list("lnkLs", 2, "lnkLs", (), 100),
          _list("lnkOrd", 2, "lnkOrd", (), 1500), _list("drlaw", 2, "drlaw", (), 1, fmt="HTML"),
          Spec("lsDelegated", "law", 2, "lsDelegated", id_param="MST", est=50),
          Spec("lsStmd", "law", 2, "lsStmd", id_param="MST", est=50),
          Spec("thdCmpDeleg", "law", 2, "thdCmp", id_param="MST", params={"knd": "2"}, only="법률", est=20),
          Spec("thdCmpCite", "law", 2, "thdCmp", id_param="MST", params={"knd": "1"}, only="법률", est=20),
          Spec("lsRlt", "law", 2, "lsRlt", id_param="ID", est=50),
          _list("thdCmpList", 2, "thdCmp", "삼단비교일련번호", 20),
          _list("lsStmdList", 2, "lsStmd", "법령일련번호", 57)]
    # ── stage 3: current lists (also resolve delegation targets by name) and appendix metadata
    s += [_list("admrulList", 3, "admrul", admrul_id, 250, params={"nw": "1"}),
          _list("ordinList", 3, "ordin", ordin_id, 1600, params={"nw": "1"}),
          _list("schoolList", 3, "school", school_id, 500, params={"nw": "1"}),
          _list("eflawList", 3, "eflaw", "법령일련번호", 1700),
          _list("licbyl", 3, "licbyl", "별표일련번호", 700),
          _list("admbyl", 3, "admbyl", "별표일련번호", 1000),
          _list("ordinbyl", 3, "ordinbyl", "별표일련번호", 3000)]
    # ── stage 4: full texts: current statutes, then the instruments statutes delegate to, then what is not yet in force
    s += [Spec("law", "law", 4, "law", id_param="MST", est=5600),
          Spec("admrulDelegated", "delegated", 4, "admrul", dir="admrul", source="admrulList",
               id_fields=(admrul_id,), id_param="ID", est=12300, shard=True),
          Spec("ordinDelegated", "delegated", 4, "ordin", dir="ordin", source="ordinList",
               id_fields=(ordin_id,), id_param="MST", est=64500, shard=True),
          Spec("schoolDelegated", "delegated", 4, "school", dir="school", source="schoolList",
               id_fields=(school_id,), id_param="ID", est=2700, shard=True),
          Spec("admrulDelegatedByName", "delegated", 4, "admrul", dir="admrul", source="admrulList",
               id_fields=(admrul_id,), id_param="ID", est=2000, shard=True),
          Spec("ordinDelegatedByName", "delegated", 4, "ordin", dir="ordin", source="ordinList",
               id_fields=(ordin_id,), id_param="MST", est=8000, shard=True),
          Spec("eflawPending", "body", 4, "eflaw", dir="eflaw", source="eflawList", id_fields=("법령일련번호", "시행일자"),
               id_param="MST", est=500, where=(("현행연혁코드", "예정"),))]
    # ── stage 5: the rest of the current administrative rules, ordinances, institution rules
    s += [_body("admrul", 5, "admrul", "admrulList", admrul_id, 12000, shard=True),
          _body("ordin", 5, "ordin", "ordinList", ordin_id, 90000, "MST", shard=True),
          _body("school", 5, "school", "schoolList", school_id, 40000, shard=True)]
    # ── stage 6: comparisons, English, treaties, terms
    _pair(s, "oldAndNew", 6, "oldAndNew", "신구법일련번호", 60, 5000, "MST")
    _pair(s, "admrulOldAndNew", 6, "admrulOldAndNew", "신구법일련번호", 100, 8000)
    _pair(s, "elaw", 6, "elaw", "법령일련번호", 40, 3500, "MST")
    _pair(s, "trty", 6, "trty", "조약일련번호", 40, 3600)
    _pair(s, "oneview", 6, "oneview", "법령일련번호", 3, 300, "MST")
    s += [_list("ordinfd", 6, "ordinfd", (), 1),
          _list("lstrmList", 6, "lstrm", "법령용어명", 700), _list("lstrmAI", 6, "lstrmAI", (), 700),
          _list("dlytrmList", 6, "dlytrm", "일상용어명", 100)]
    for name, target, src, field_, n in (("lstrm", "lstrm", "lstrmList", "법령용어명", 60000),
                                         ("lstrmRlt", "lstrmRlt", "lstrmList", "법령용어명", 60000),
                                         ("lstrmRltJo", "lstrmRltJo", "lstrmList", "법령용어명", 60000),
                                         ("dlytrmRlt", "dlytrmRlt", "dlytrmList", "일상용어명", 8000)):
        s.append(Spec(name, "term", 7, target, source=src, id_fields=(field_,), id_param="query", est=n))
    # ── stage 8: appendix and form files (delegated instruments' first)
    s.append(Spec("files", "files", 8, sources=("admbyl", "licbyl", "ordinbyl", "admrul"), est=200000))
    # ── stage 9: interpretations and decisions
    _pair(s, "expc", 9, "expc", "법령해석례일련번호", 90, 8600)
    for m in (*MINISTRIES, *LIST_ONLY_MINISTRIES):
        if m in LIST_ONLY_MINISTRIES:
            s.append(_list(m + "CgmExpcList", 9, m + "CgmExpc", "법령해석일련번호", 100))
        else:
            _pair(s, m + "CgmExpc", 9, m + "CgmExpc", "법령해석일련번호", 30, 2000)
    for name, target, idf in COMMITTEES:
        _pair(s, name, 9, target, idf, 40, 3000)
    _pair(s, "decc", 9, "decc", "행정심판재결례일련번호", 400, 36000)
    for t in ("acr", "adap", "kmst", "tt"):
        _pair(s, t + "SpecialDecc", 9, t + "SpecialDecc", "특별행정심판재결례일련번호", 200, 15000)
    _pair(s, "baiPvcs", 9, "baiPvcs", "감사원사전컨설팅의견서일련번호", 10, 600)
    # ── stage 11: history
    s += [_list("admrulHistList", 11, "admrul", admrul_id, 1500, params={"nw": "2"}),
          _list("ordinHistList", 11, "ordin", ordin_id, 5000, params={"nw": "2"}),
          _list("schoolHistList", 11, "school", school_id, 1000, params={"nw": "2"}),
          _body("eflawHist", 12, "eflaw", "eflawList", ("법령일련번호", "시행일자"), 150000, "MST", dir="eflaw"),
          Spec("lsJoHstInf", "law", 12, "lsJoHstInf", id_param="ID", est=8000),
          Spec("lsHistory", "law", 12, "lsHistory", id_param="MST", fmt="HTML", est=5600),
          Spec("lsHstInf", "days", 12, "lsHstInf", since="2000-01-01", est=9900),
          _body("admrulHist", 13, "admrul", "admrulHistList", admrul_id, 120000, dir="admrul", shard=True),
          _body("ordinHist", 13, "ordin", "ordinHistList", ordin_id, 400000, "MST", dir="ordin", shard=True),
          _body("schoolHist", 13, "school", "schoolHistList", school_id, 80000, dir="school", shard=True)]
    return sorted(s, key=lambda x: x.stage)
