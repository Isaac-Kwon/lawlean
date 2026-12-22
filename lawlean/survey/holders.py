# SPDX-License-Identifier: Apache-2.0
"""FN7: holder-mismatch review candidates. Neighbouring sentences of one article (and of adjacent articles) whose
rights/duties holder differs ("모든 국민은" next to "누구든지"; one 항 naming only 형사피고인 next to a 항 naming
형사피의자 또는 형사피고인) while the two share their subject matter.

Holder = the subject noun phrase of the sentence. A small lexicon names the common holders and groups them in families
(person, accused, foreigner, worker, employer, public body, official, business); where the lexicon finds nothing in an
article that does hold a lexicon holder somewhere, the first subject candidate of `lawlean.nlp.clauses` is the holder
(family `other`). A pair is a candidate when the holder sets differ and the sentences share enough content: the same
article counts as a shared topic (base), shared key nouns/verbs (kiwi lemmas, holder words left out) add to it, and
adjacent articles need shared key terms. Score = holder closeness (same family 1.0, person/accused/foreigner 0.8,
unrelated 0.3, ...) x content x distance. Results are review candidates: a changed holder is often deliberate.
Statistics are split by in force at the corpus pin and not yet in force.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from lawlean.corpus.slots import sentences
from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
EXTRA_INPUTS: tuple = ()

THRESHOLD = 0.30           # candidates below this score are not written
ADJ_MIN_SHARED = 3        # adjacent articles: shared key terms needed (2 when both holders are rights holders: person, accused, foreigner, victim)
ADJ_MIN_JACCARD = 0.10
LOW_TITLES = {"목적", "기본이념", "기본원칙", "정의", "용어의 정의", "목적 등", "기본 이념"}   # down-weighted articles
LOW_FAMILIES = {"public", "official"}   # public ~ public pairs go to low_priority.tsv
MAX_DIST = 4               # slots apart within one group
# ---- lexicon: surface -> (canonical, family) ----
LEX: dict[str, tuple[str, str]] = {
    "모든 국민": ("국민", "person"), "국민": ("국민", "person"), "재외국민": ("재외국민", "person"),
    "어떤 기관이나 개인": ("누구든지", "person"), "어떠한 기관이나 개인": ("누구든지", "person"), "어느 누구": ("누구든지", "person"),
    "누구": ("누구든지", "person"),
    "누구든지": ("누구든지", "person"), "누구나": ("누구든지", "person"), "모든 사람": ("모든 사람", "person"),
    "모든 주민": ("주민", "person"), "주민": ("주민", "person"), "개인": ("개인", "person"),
    "형사피의자": ("형사피의자", "accused"), "형사피고인": ("형사피고인", "accused"),
    "피의자": ("피의자", "accused"), "피고인": ("피고인", "accused"), "피고": ("피고", "accused"),
    "범죄피해자": ("범죄피해자", "victim"), "형사피해자": ("형사피해자", "victim"), "피해자": ("피해자", "victim"),
    "외국인": ("외국인", "foreigner"),
    "근로자": ("근로자", "worker"), "노동자": ("근로자", "worker"), "종업원": ("종업원", "worker"),
    "사용자": ("사용자", "employer"), "사업주": ("사업주", "employer"), "고용주": ("사업주", "employer"),
    "국가": ("국가", "public"), "지방자치단체": ("지방자치단체", "public"), "정부": ("정부", "public"),
    "국가기관": ("국가기관", "public"), "행정기관": ("행정기관", "public"), "공공기관": ("공공기관", "public"),
    "공무원": ("공무원", "official"), "법관": ("법관", "official"), "검사": ("검사", "official"),
    "사업자": ("사업자", "business"), "영업자": ("사업자", "business"),
    "소비자": ("소비자", "consumer"), "이용자": ("이용자", "consumer"),
}
RIGHTS_FAMILIES = {"person", "accused", "foreigner", "victim"}
CLOSE = {frozenset(p): v for p, v in [(("person", "accused"), 0.8), (("person", "foreigner"), 0.8),
                                      (("accused", "foreigner"), 0.5), (("public", "official"), 0.5),
                                      (("worker", "employer"), 0.3), (("business", "consumer"), 0.3),
                                      (("person", "victim"), 0.5), (("accused", "victim"), 0.5)]}
_TERMS = "(?<![가-힣])(?:" + "|".join(sorted((re.escape(k) for k in LEX), key=len, reverse=True)) + ")"
_SEP = r"(?:\s*(?:또는|및|이나|나|과|와|ㆍ|·|,)\s*)"
_PART = r"(?:께서는|께서|으로서는|으로서|로서는|로서|은|는|이|가|도|만)(?=\s|[,，.]|$)"
RE_SUBJ = re.compile(rf"(?P<h>{_TERMS}(?:{_SEP}{_TERMS})*)(?P<p>{_PART}|\s*(?=[,，]|$|\s))")
RE_POSS = re.compile(rf"(?P<h>{_TERMS}(?:{_SEP}{_TERMS})*)의\s*(?:모든\s*)?(?:자유|권리|기본권|권한|의무)")
RE_ITEM = re.compile(rf"({_TERMS})")
RE_PAREN = re.compile(r"\([^()]*\)")
GENERIC_BAD = {"이", "그", "이법", "이 법", "법", "다음", "각", "것", "자", "경우", "때", "바", "수"}
STOP_TERMS = {"경우", "때", "사항", "필요", "이상", "이하", "법률", "규정", "정하", "바", "등", "것", "수", "자", "하", "있", "되", "않",
              "아니", "따르", "의하", "대하", "관하", "위하", "이", "그", "제", "및", "또는", "해당", "기타", "같", "다음", "각", "때문", "한"}


@dataclass(frozen=True)
class Holder:
    terms: frozenset          # canonical lexemes
    families: frozenset
    surface: str
    via: str                  # lexicon | possessive | clauses


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


RE_NEG = re.compile(r"\s*(?:아닌|아니한|아니하는|외의)")
RE_COND_AFTER = re.compile(r"[^.]*?(?:경우|때|면)(?:[에는도]|\s)")
RE_HOMONYM_INSPECT = re.compile(r"검사(?:를|에|의|ㆍ|결과|기관|기준|방법|항목|대상|수수료|신청|비용|원)|(?:정기|수시|안전|자체|품질|성능|확인|사용전)\s*검사")
RE_HOMONYM_USER = re.compile(r"(?:시설|설비|제품|가스|장비|기계|기구|건축물|시스템|서비스|프로그램|컴퓨터|물품|선박|차량)\w*\s*(?:의\s*)?사용자")
RE_LAST_WORD = re.compile(r"([가-힣]+)\s*(?:모든\s*)?$")
RE_PURPOSE_AUDIENCE = re.compile(r"[^.]*?(?:이용|열람|확인|접근|조회|알|볼)[가-힣]*\s*수\s*있도록")
RE_ALSO_SAME = re.compile(r"또한\s*같다|도\s*같다")
RE_CITES_PARA = re.compile(r"제\d+항")
RE_EFFORT = re.compile(r"(?:노력|협력)하여야")
RE_BAN = re.compile(r"아니\s*된다|아니한다|못한다|할\s*수\s*없다")
RE_DUE_CARE = re.compile(r"상당한\s*주의와?\s*감독")
DEF_TITLES = {"정의", "용어의 정의", "정의 등", "용어 정의"}
RE_DEFTERM = re.compile(r"[“\"‘']([^”\"’']{2,20})[”\"’']\s*(?:이?란|은|는|이라\s*함은)")
RE_MUST = re.compile(r"하여야\s*(?:한다|하며|하고)")
RE_EXCLUDE_CLASS = re.compile(r"(?:재외국민|외국인|국민)(?:은|는|을|를|이|가)?\s*제외")
TAG_MULT = {"must_vs_ban": 0.7, "list_subset": 0.7, "class_split": 0.7, "both_defined": 0.8}
RE_DEF_END = re.compile(r"(?:을|를)\s*말한다")


def foreign_before(pre: str) -> bool:
    """True when the word before a 국민 is a state: 외국, 당사국의, 우방국, 국가의, 그 국가의 (not 대한민국)."""
    m = RE_LAST_WORD.search(pre)
    if not m:
        return False
    tok = m.group(1)
    if len(tok) > 1 and tok.endswith("의"):
        tok = tok[:-1]
    if tok.endswith("민국") or tok in ("전국", "우리나라"):
        return False
    return tok.endswith("국") or tok == "국가" or tok.endswith("국가")


def has_topic(pre: str) -> bool:
    """A topic-marked subject (…은/는, not …에는) in `pre`: the main clause already has its subject."""
    if not re.search(r"[은는]\s", pre):
        return False
    from lawlean.nlp.clauses import kiwi
    toks = kiwi().tokenize(pre)
    return any(t.tag == "JX" and t.form in ("은", "는") and not (i and toks[i - 1].tag == "JKB") for i, t in enumerate(toks))
RE_AUDIENCE = re.compile(r"(?:일반|불특정)\s*$")


def _reject(s: str, m, rx_is_subj: bool) -> bool:
    """True when the match is no holder: negated modifier ("X가 아닌 N"), audience ("일반 국민"), subject of a
    conditional clause ("X가 ... 한 경우"), homonym (검사 = inspection, 사용자 = user of a facility)."""
    h = m.group("h")
    pre = s[:m.start()]
    if RE_AUDIENCE.search(pre):
        return True
    if "개인" in h and RE_DUE_CARE.search(s):
        return True                            # 양벌규정: "법인 또는 개인이 … 상당한 주의와 감독"
    if rx_is_subj:
        p = m.group("p").strip()
        rest = s[m.end():]
        if RE_NEG.match(rest):
            return True
        if RE_PURPOSE_AUDIENCE.match(rest) and not p.startswith("께서"):
            return True                        # "누구든지 열람할 수 있도록": the audience of a notice
        if p in ("이", "가") and has_topic(pre):
            return True                        # subordinate subject: the main clause has its own topic
        cm = RE_COND_AFTER.match(rest) if p in ("이", "가") else None
        if cm and len(rest[cm.end():].strip(" .,")) >= 4:
            fams = {LEX[k][1] for k in RE_ITEM.findall(h)}
            main = rest[cm.end():]
            rights = fams <= RIGHTS_FAMILIES
            keep = rights and (re.match(r"\s*(?:다만|단)\s*[,，]", s) or (re.search(r"하여야|아니\s*된다|할\s*수\s*없다", main) and "준용" not in main))
            if not keep:
                return True                    # subject of a conditional clause with more clauses to follow; a rights holder stays in a proviso or when the main clause is its own duty
    if "검사" in h and RE_HOMONYM_INSPECT.search(s):
        return True
    if "사용자" in h and RE_HOMONYM_USER.search(s):
        return True
    return False


def lexicon_holder(sent: str) -> Holder | None:
    """First lexicon holder in the sentence: a subject (term + 은/는/이/가/도 or bare 누구든지) or a possessive
    ("국민의 모든 자유와 권리"). Text inside ( ) is ignored. The whole coordination ("국가나 지방자치단체") is one holder
    set. Rejected: see `_reject`; terms inside longer words; "…국가의 국민" is a foreigner."""
    s = RE_PAREN.sub("", sent)
    best = None
    for rx, via in ((RE_SUBJ, "lexicon"), (RE_POSS, "possessive")):
        for m in rx.finditer(s):
            h = m.group("h")
            if rx is RE_SUBJ and not m.group("p").strip() and "누구든지" not in h and "누구나" not in h:
                continue                       # a bare term without particle is no subject (except 누구든지)
            if _reject(s, m, rx is RE_SUBJ):
                continue
            if best is None or m.start() < best[0]:
                best = (m.start(), h, via, s[:m.start()])
            break
    if not best:
        return None
    start, h, via, _ = best
    can, fam, foreign = set(), set(), False
    for it in RE_ITEM.finditer(h):
        k = it.group(1)
        if k in ("국민", "모든 국민") and foreign_before(s[:start + it.start()]):
            can.add("외국 국민")        # nationals of a foreign state: a kind of 외국인 (closeness 0.6, see `closeness`)
            fam.add("foreigner")
            foreign = True
        else:
            can.add(LEX[k][0])
            fam.add(LEX[k][1])
    return Holder(frozenset(can), frozenset(fam), _norm(h), via + ("/foreign_national" if foreign else ""))


def clause_holder(sent: str) -> Holder | None:
    """First subject candidate of lawlean.nlp.clauses (family `other`), only short noun phrases."""
    from lawlean.nlp import clauses
    try:
        cls = clauses.analyze_sentence(sent)
    except Exception:
        return None
    for c in cls:
        for cand in c["candidates"]:
            if cand["role"] == "subject":
                t = _norm(cand["text"])
                if t and len(t) <= 16 and t not in GENERIC_BAD and not re.search(r"\d", t):
                    return Holder(frozenset([t]), frozenset(["other"]), t, "clauses")
        break
    return None


def _fold(t: frozenset) -> frozenset:
    return frozenset("외국인" if x == "외국 국민" else x for x in t)


def closeness(a: Holder, b: Holder) -> float:
    if a.terms == b.terms:
        return 0.0
    if _fold(a.terms) == _fold(b.terms):
        return 0.6                             # 외국인 vs "…국가의 국민": same class under another name
    common_fam = a.families & b.families
    if common_fam - {"other"}:
        return 0.6 if common_fam <= {"public", "official"} else 1.0
    if common_fam:
        return 0.3
    return max([CLOSE.get(frozenset([x, y]), 0.3) for x in a.families for y in b.families] or [0.3])


def relation(a: Holder, b: Holder) -> str:
    if a.terms == b.terms:
        return "same"
    if a.terms < b.terms:
        return "narrower"
    if b.terms < a.terms:
        return "wider"
    return "differs"


def key_terms(sent: str, holder: Holder | None = None) -> set[str]:
    """Noun/verb lemmas of the sentence (kiwi) without holder words and stop words."""
    from lawlean.nlp.clauses import kiwi
    hs = set(holder.terms) if holder else set()
    hw = set(RE_ITEM.findall(holder.surface)) if holder else set()
    out = set()
    for t in kiwi().tokenize(RE_PAREN.sub(" ", sent)):
        if t.tag in ("NNG", "NNP", "VV", "XR") and len(t.form) >= 2:
            w = t.form if t.tag != "VV" else t.form + "다"
            if t.form in STOP_TERMS or w in hs or w in hw or any(w in h or h in w for h in hw):
                continue
            out.add(w)
    return out


@dataclass
class Slot:
    uid: str                 # unit uid
    si: int                  # sentence index in the unit
    text: str
    group: str               # slots of one group are neighbours
    holder: Holder | None = None
    keys: set | None = field(default=None, repr=False)
    article: str = ""
    title: str = ""
    item: bool = False


def score_pair(a: Slot, b: Slot, dist: int, cross_article: bool, keys: tuple[set, set]) -> tuple[float, dict] | None:
    close = closeness(a.holder, b.holder)
    if close <= 0:
        return None
    shared = keys[0] & keys[1]
    union = keys[0] | keys[1]
    jac = len(shared) / len(union) if union else 0.0
    if cross_article:
        strong = len(shared) >= 2 and (a.holder.families | b.holder.families) <= RIGHTS_FAMILIES   # rights holders: 2 shared terms suffice
        if not ((len(shared) >= ADJ_MIN_SHARED and jac >= ADJ_MIN_JACCARD) or strong):
            return None
        content = min(1.0, len(shared) / 3) * 0.7
    else:
        content = 0.4 + 0.6 * min(1.0, len(shared) / 2)
        if a.uid == b.uid:
            content = min(1.0, content + 0.1)
    d = 1.0 / (1 + 0.15 * (max(dist, 1) - 1))
    sc = close * content * d * (0.7 if cross_article else 1.0)
    fams = a.holder.families | b.holder.families
    if "other" in fams:
        sc *= 0.8
    if not fams <= RIGHTS_FAMILIES:             # person families rank above employer/business/public pairs
        sc *= 0.8 if fams & RIGHTS_FAMILIES else 0.55
    if sc < THRESHOLD:
        return None                            # the threshold is on the content score; the weights below only re-rank
    first = lambda x: x.uid.split(".")[1:2] == ["A1"]
    if a.title in DEF_TITLES or b.title in DEF_TITLES:
        sc *= 0.6                              # definition articles
    elif a.title in LOW_TITLES or b.title in LOW_TITLES or first(a) or first(b):
        sc *= 0.8                              # purpose and basic-principle articles
    if RE_DEF_END.search(a.text) or RE_DEF_END.search(b.text):
        sc *= 0.7                              # chapeau / item of a definition ("… 사람을 말한다")
    tag = ""
    rel = relation(a.holder, b.holder)
    if not cross_article:
        for x, y in ((a, b), (b, a)):
            if "누구든지" in y.holder.terms and "누구든지" not in x.holder.terms and RE_MUST.search(x.text) and RE_BAN.search(y.text):
                tag = "must_vs_ban"
        if not tag and rel in ("narrower", "wider") and max(len(a.holder.terms), len(b.holder.terms)) > 1:
            tag = "list_subset"
    if not tag and (RE_EXCLUDE_CLASS.search(a.text) or RE_EXCLUDE_CLASS.search(b.text)):
        tag = "class_split"
    if tag:
        sc *= TAG_MULT[tag]
    return round(sc, 4), {"closeness": close, "shared": sorted(shared)[:8], "n_shared": len(shared), "jaccard": round(jac, 3), "tag": tag}


def is_proviso(text: str) -> bool:
    return bool(re.match(r"\s*(?:다만|단)\s*[,，]", text))


def low_reason(a: Slot, b: Slot, rel: str) -> str:
    """Why a pair goes to the low-priority table ('' = main list)."""
    fams = a.holder.families | b.holder.families
    if fams <= LOW_FAMILIES:
        return "public"
    if RE_ALSO_SAME.search(a.text) or RE_ALSO_SAME.search(b.text):
        return "also_same"
    if a.uid == b.uid:
        pa, pb = is_proviso(a.text), is_proviso(b.text)
        if pb and not pa and b.holder.terms <= a.holder.terms or pa and not pb and a.holder.terms <= b.holder.terms:
            return "proviso_member"
    if rel == "narrower" and RE_CITES_PARA.search(b.text) or rel == "wider" and RE_CITES_PARA.search(a.text):
        return "union_of_cited"
    for x, y in ((a, b), (b, a)):
        if x.holder.terms <= {"국민"} and RE_EFFORT.search(x.text) and "누구든지" in y.holder.terms and RE_BAN.search(y.text):
            return "effort_vs_ban"
    return ""


def slots_of(units: list[dict], article: str, title: str = "") -> list[Slot]:
    """Sentence slots of one article in reading order. Slots of the article and its 항 form one group; the 호 of
    one 항 (or of one 호) form a group of their own."""
    out = []
    for u in units:
        parts = u["uid"].split(".")
        kind = u["kind"]
        if kind in ("article", "paragraph"):
            grp = article
        else:
            grp = ".".join(parts[:-1])
        for si, s in enumerate(sentences(u.get("text") or "")):
            out.append(Slot(u["uid"], si, s, grp, article=article, title=title, item=kind not in ("article", "paragraph")))
    return out


def find_candidates(units: list[dict], article: str, use_clauses: bool = True, title: str = "") -> tuple[list[dict], list[Slot]]:
    """Candidate pairs within one article (units in reading order; deleted units already dropped)."""
    slots = slots_of(units, article, title)
    for s in slots:
        s.holder = lexicon_holder(s.text)
    for s in slots:                            # items: only a sentence with its own predicate has a holder
        if s.item and s.holder and not re.search(r"다\s*[.)]?\s*$", s.text.strip()):
            s.holder = None
        elif s.item and s.holder and is_proviso(s.text) and not any(o.holder and o.uid == s.uid and not is_proviso(o.text) for o in slots):
            s.holder = None                    # a proviso of an item whose body names no holder
    if use_clauses and any(s.holder for s in slots):
        for s in slots:
            if s.holder is None and s.group == article:
                s.holder = clause_holder(s.text)
    return pairs_in(slots), slots


def _keys(s: Slot) -> set:
    if s.keys is None:
        s.keys = key_terms(s.text, s.holder)
    return s.keys


def pairs_in(slots: list[Slot]) -> list[dict]:
    out = []
    by = defaultdict(list)
    for s in slots:
        if s.holder:
            by[s.group].append(s)
    for grp, ss in by.items():
        for i, a in enumerate(ss):
            for b in ss[i + 1:i + 1 + MAX_DIST]:
                if a.holder.terms == b.holder.terms:
                    continue
                if not (a.holder.families & b.holder.families) and closeness(a.holder, b.holder) < 0.5:
                    continue
                if a.item and b.item and (a.title in DEF_TITLES or RE_DEF_END.search(a.text) and RE_DEF_END.search(b.text)):
                    continue                   # items of a 정의 article define terms, they do not hold rules
                dist = ss.index(b) - i
                r = score_pair(a, b, dist, False, (_keys(a), _keys(b)))
                if r:
                    out.append(_row(a, b, r, False))
    return out


def cross_pairs(a_slots: list[Slot], b_slots: list[Slot]) -> list[dict]:
    out = []
    for a in a_slots:
        if not a.holder or a.group != a.article:
            continue
        for b in b_slots:
            if not b.holder or b.group != b.article or a.holder.terms == b.holder.terms:
                continue
            if closeness(a.holder, b.holder) < 0.5:
                continue
            r = score_pair(a, b, 1, True, (_keys(a), _keys(b)))
            if r:
                out.append(_row(a, b, r, True))
    return out


def _row(a: Slot, b: Slot, r: tuple[float, dict], cross: bool) -> dict:
    sc, d = r
    return {"scope": "adjacent_article" if cross else ("same_unit" if a.uid == b.uid else "same_article"),
            "score": sc, "uid_a": a.uid, "sent_a": a.si + 1, "holder_a": a.holder.surface, "uid_b": b.uid, "sent_b": b.si + 1,
            "holder_b": b.holder.surface, "relation": relation(a.holder, b.holder), "via": f"{a.holder.via}/{b.holder.via}",
            "families": "/".join(sorted(a.holder.families)) + " ~ " + "/".join(sorted(b.holder.families)),
            "tag": d.get("tag", ""), "shared_terms": " ".join(d["shared"]), "n_shared": d["n_shared"], "closeness": d["closeness"],
            "low": bool(lr := low_reason(a, b, relation(a.holder, b.holder))), "low_reason": lr, "text_a": a.text[:160], "text_b": b.text[:160]}


def _num(uid: str) -> tuple[int, int] | None:
    m = re.search(r"\.A(\d+)(?:_(\d+))?$", uid)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else None


def consecutive(prev: str, cur: str) -> bool:
    """Article `cur` directly follows `prev` in the numbering (제5조 -> 제5조의2 -> 제5조의3 -> 제6조): no article skipped."""
    p, c = _num(prev), _num(cur)
    if not p or not c:
        return False
    return c == (p[0], max(p[1] + 1, 2)) or c == (p[0] + 1, 0)


def articles(units_path, laws: dict):
    """(law uid, article uid, title, units of the article in order, without deleted ones)."""
    cur, buf, title = None, [], ""
    for u in common.jsonl(units_path):
        if u.get("deleted") or u.get("law_uid") not in laws or not str(u.get("law_uid", "")).startswith("L"):
            continue
        a = article_of(u["uid"])
        if a != cur:
            if cur:
                yield law_of(cur), cur, title, buf
            cur, buf, title = a, [], ""
        if u["kind"] == "article":
            title = u.get("title") or ""
        if u.get("text"):
            buf.append(u)
    if cur:
        yield law_of(cur), cur, title, buf


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    rows: list[dict] = []
    low_rows: list[dict] = []                 # public ~ public pairs: counted, kept apart
    lstat: dict = defaultdict(Counter)
    hcount: dict = defaultdict(Counter)       # force -> holder surface family counts
    prev = None                              # (law, article slots) of the previous article
    defs: dict = defaultdict(set)             # law -> terms defined in its 정의 articles (cheap in-act lookup)
    n = 0
    for law, art, title, units in articles(ctx.graph / "units.jsonl", laws):
        n += 1
        if n % 2000 == 0:
            ctx.progress("articles", n, 208312, item=art)
        if title in DEF_TITLES:
            for u in units:
                defs[law].update(m.group(1) for m in RE_DEFTERM.finditer(u.get("text") or ""))
        cand, slots = find_candidates(units, art, title=title)
        st = lstat[law]
        st["articles"] += 1
        st["slots_with_holder"] += sum(1 for s in slots if s.holder)
        for s in slots:
            if s.holder:
                hcount[laws[law]["force"]][(s.holder.via, "/".join(sorted(s.holder.families)))] += 1
        if prev and prev[0] == law and consecutive(prev[2], art):
            cand += cross_pairs(prev[1], slots)
        prev = (law, slots, art)
        for r in cand:
            r.update(law=law, article=art, title=title)
        low_rows += [r for r in cand if r["low"]]
        cand = [r for r in cand if not r["low"]]
        rows += cand
        st["candidates"] += len(cand)
        if cand:
            st["articles_flagged"] += 1
            st["top_score_x1000"] = max(st["top_score_x1000"], int(1000 * max(r["score"] for r in cand)))
    for r in rows:                             # both holders defined in the same act's 정의 article: deliberate vocabulary, ranked lower
        ta = RE_ITEM.findall(r["holder_a"]) or [r["holder_a"]]
        tb = RE_ITEM.findall(r["holder_b"]) or [r["holder_b"]]
        d = defs.get(r["law"], ())
        if not r["tag"] and ta and tb and all(t in d for t in ta + tb):
            r["tag"] = "both_defined"
            r["score"] = round(r["score"] * TAG_MULT["both_defined"], 4)
    rows.sort(key=lambda r: (-r["score"], -r["n_shared"], r["uid_a"], r["uid_b"]))
    low_rows.sort(key=lambda r: (-r["score"], -r["n_shared"], r["uid_a"], r["uid_b"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    for r in rows + low_rows:
        r["law_title"] = laws[r["law"]]["title"]
        r["force"] = laws[r["law"]]["force"]
    for i, r in enumerate(low_rows, 1):
        r["rank"] = i
    cols = ["rank", "score", "law", "law_title", "force", "scope", "uid_a", "sent_a", "holder_a", "uid_b", "sent_b", "holder_b",
            "relation", "low_reason", "tag", "families", "closeness", "n_shared", "shared_terms", "via", "title", "text_a", "text_b"]
    common.write_tsv(life.out("candidates.tsv"), cols, rows)
    common.write_tsv(life.out("low_priority.tsv"), cols, low_rows)
    lrows = []
    for u, l in sorted(laws.items()):
        st = lstat.get(u, Counter())
        lrows.append({"uid": u, "title": l["title"], "kind": l["kind"], "ministry": l["ministry"], "force": l["force"],
                      "articles": st["articles"], "slots_with_holder": st["slots_with_holder"], "candidates": st["candidates"],
                      "articles_flagged": st["articles_flagged"], "top_score": st["top_score_x1000"] / 1000})
    common.write_tsv(life.out("law_metrics.holders.tsv"),
                     ["uid", "title", "kind", "ministry", "force", "articles", "slots_with_holder", "candidates", "articles_flagged", "top_score"], lrows)
    tab = []
    for f in (IN_FORCE, LATER):
        sel = [r for r in lrows if r["force"] == f]
        fr = [r for r in rows if r["force"] == f]
        tab.append({"force": f, "laws": len(sel), "laws_with_candidates": sum(1 for r in sel if r["candidates"]),
                    "articles": sum(r["articles"] for r in sel), "articles_flagged": sum(r["articles_flagged"] for r in sel),
                    "candidates": len(fr), "candidates_ge_0.5": sum(1 for r in fr if r["score"] >= 0.5),
                    "same_unit": sum(1 for r in fr if r["scope"] == "same_unit"),
                    "same_article": sum(1 for r in fr if r["scope"] == "same_article"),
                    "adjacent_article": sum(1 for r in fr if r["scope"] == "adjacent_article"),
                    "low_priority": sum(1 for r in low_rows if r["force"] == f)})
    common.write_tsv(life.out("force_split.tsv"), list(tab[0]), tab)
    hrows = [{"force": f, "via": v, "families": fam, "slots": k} for f, c in sorted(hcount.items()) for (v, fam), k in sorted(c.items())]
    common.write_tsv(life.out("holder_counts.tsv"), ["force", "via", "families", "slots"], hrows)
    fam_pairs = Counter((r["force"], ("low:" + r["low_reason"]) if r["low"] else "candidates", r["families"], r["relation"]) for r in rows + low_rows)
    common.write_tsv(life.out("by_family_pair.tsv"), ["force", "table", "families", "relation", "n"],
                     ({"force": f, "table": t, "families": fa, "relation": rl, "n": k} for (f, t, fa, rl), k in sorted(fam_pairs.items())))
    samples = []
    best: dict = {}
    for r in rows:                             # rows are sorted by score: one representative per (article pair, family pair)
        best.setdefault((article_of(r["uid_a"]), article_of(r["uid_b"]), r["families"]), r)
    reps = list(best.values())
    for sc in ("same_unit", "same_article", "adjacent_article"):
        srows = [{"key": f"{r['uid_a']}|{r['uid_b']}", "uid": r["uid_a"], "uid_b": r["uid_b"], "law": r["law_title"], "force": r["force"],
                  "snippet": f"{r['holder_a']} ~ {r['holder_b']} ({r['score']})", "text_a": r["text_a"], "text_b": r["text_b"]}
                 for r in reps if r["scope"] == sc]
        samples += common.merge_judgements(common.sample_rows(srows, "key", ctx.seed), ctx.judged, sc)
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "law", "uid", "uid_b", "force", "snippet", "text_a", "text_b", "verdict", "reason"], samples)
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "threshold": THRESHOLD, "adj_min_shared": ADJ_MIN_SHARED, "adj_min_jaccard": ADJ_MIN_JACCARD, "max_dist": MAX_DIST, "laws": len(laws),
             "force_split": {t["force"]: t for t in tab}, "candidates": len(rows),
             "lexicon_terms": len(LEX), "judged": common.judged_counts(samples),
             "note": "review candidates: a changed holder may be deliberate; holder = lexicon match, else first subject candidate of nlp.clauses"}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"candidates": len(rows), "low_priority": len(low_rows), "sample_representatives": len(reps), "laws_with_candidates": sum(1 for r in lrows if r["candidates"]),
                   "candidates_in_force": tab[0]["candidates"], "candidates_not_yet": tab[1]["candidates"]}
    return stats
