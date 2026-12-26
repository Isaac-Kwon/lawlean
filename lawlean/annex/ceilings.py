# SPDX-License-Identifier: Apache-2.0
"""The statutory maximum an annex names by article ("법 제60조제1항에 따른 과태료 금액의 상한"), read from the pinned Act.

No model is called. The rule is refuse rather than guess, and every value carries the sentence it was read from.

1. The reference is parsed with the graph's extractor (lawlean/graph/refs.py). "법" is the Act the annex's decree or
   rule rests on: the Act it declares (「…」(이하 "법"이라 한다)), else the Act its title names (stage 01). "영" is the
   decree of a rule. 「name」 is another law by title. A reference that names no law word is not one of a statute.
2. Each named provision is read at the pin: the unit and the units below it, and where they state no maximum, the
   paragraph or article around it. A sentence on the same kind of penalty with an amount, a ratio or a period that
   none of the patterns reads makes the whole reference unread: a second maximum may stand there.
3. Several different maxima are kept per provision; `choose` takes one only by the legal basis an annex row names.
   A maximum relative to turnover or another amount stays a formula and is never turned into a number.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction

from lawlean.corpus.ids import make_uid, normalize_title
from lawlean.graph import refs

from . import amounts, citations
from .values import fmt

MONEY = ("과태료", "과징금", "이행강제금")
PERIOD = "기간"
# the longest suspension the Act behind a sanction annex allows, by the legal basis of a row
SANCTION = "처분기간"
REF_DATE = "2026-12-09"                 # the corpus pin date: a later effective date is a future version

# why a reference is not resolved; the report counts by these
REASONS = {
    "no_law_word": "the reference names no law (a provision inside the annex, or an unsupported form)",
    "not_parsed": "the reference is not read as a statute provision",
    "no_parent_act": "the Act meant by 법 is not known",
    "act_without_articles": "the law meant has no articles at the pin (repealed or not parsed)",
    "conflicting_parent": "the declared Act and the title of the decree point to different laws",
    "law_not_in_corpus": "a named law is not in the corpus",
    "no_such_provision": "the law at the pin has no such live provision",
    "no_maximum": "a named provision states no maximum of this kind",
    "unread_sentence": "a sentence on this penalty holds a number no pattern reads",
    "kind_unclear": "the annex sentence does not say which kind of maximum is meant",
    "split_ceiling": "the sentence sets a maximum of its own for each of several cases",
    "no_limit": "the article read lets the suspension be imposed and states no maximum",
    "not_a_sanction": "the ceiling is not of a 과태료, 과징금, 이행강제금 or a suspension period",
}


class Unresolved(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{REASONS[code]}{': ' + detail if detail else ''}")
        self.code = code


# ---- what kind of maximum an annex rule means -----------------------------------------------------------------
_PERIOD_WORDS = re.compile(r"정지|기간|제한|금지|처분 ?기준|효력")
_NOT_SANCTION = re.compile(r"수수료|한도액(?!.*과태료)|본인부담|포상금")


def kinds_of(obj: str, source: str, title_class: str) -> list[str]:
    """The kinds ("과태료" …, "기간") a cap on `obj` in the sentence `source` can mean."""
    obj = obj or ""
    if re.search(r"수수료|본인부담|월 ?한도액|포상금", obj + (source if not obj else "")):
        raise Unresolved("not_a_sanction", obj)
    out = [k for k in MONEY if k in obj]
    if "1일당" in obj and "이행강제금" in source:
        out = ["이행강제금"]
    if _PERIOD_WORDS.search(obj):
        out.append(PERIOD)
    if not out:                                          # "", "총액", "그 상한", "heaviest standard"
        by_class = {"fine": "과태료", "surcharge": "과징금", "sanction": PERIOD}.get(title_class)
        named = [k for k in MONEY if k in source]
        if "자격정지" in source or "영업정지" in source or "업무정지" in source:
            named.append(PERIOD)
        out = named if len(named) == 1 else [by_class] if by_class else []
    if not out:
        raise Unresolved("kind_unclear", obj or source[:60])
    return out


# ---- the laws --------------------------------------------------------------------------------------------------
def quoted_names(ref: str) -> list[str]:
    """The normalized titles of the laws a reference names in 「」."""
    return [normalize_title(x) for x in re.findall(r"「([^」]+)」", ref)]


def _law_of(uid: str) -> str:
    return uid.split(".")[0]


class Statutes:
    """Laws (stage 01 laws.jsonl) and the units of those that are asked for (units.jsonl)."""

    def __init__(self, laws: dict[str, dict], units: list[dict] = ()) -> None:
        self.laws = laws
        # titles are not unique: repealed namesakes and pre-1948 laws of the same name are in the corpus
        self.by_title: dict[str, list[str]] = {}
        self.by_dir: dict[str, list[str]] = {}
        for u, l in laws.items():
            self.by_title.setdefault(normalize_title(l.get("title", "")), []).append(u)
            self.by_dir.setdefault(l.get("dir") or u, []).append(u)
        self.units: dict[str, dict] = {}
        self.order: dict[str, list[str]] = {}
        self.loaded: set[str] = set()
        for u in units:
            self.add(u)

    def add(self, u: dict) -> None:
        self.units[u["uid"]] = u
        self.order.setdefault(_law_of(u["uid"]), []).append(u["uid"])
        self.loaded.add(_law_of(u["uid"]))

    def load_units(self, path, wanted: set[str]) -> None:
        wanted = wanted - self.loaded
        if not wanted:
            return
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith('{"uid": "') and line[9:line.find('"', 9)].split(".")[0] not in wanted:
                    continue
                u = json.loads(line)
                if _law_of(u["uid"]) in wanted:
                    self.add(u)
        self.loaded |= wanted

    # ---- which law a word means
    def declared(self, uid: str, word: str) -> set[str]:
        """The full names `uid` declares as `word` for the whole law."""
        out = set()
        for x in self.order.get(uid, []):
            u = self.units[x]
            if "이하" in u.get("text", "") and not u.get("amendment_text"):
                out |= {normalize_title(full) for short, full, scope in refs.declared_scopes(u["text"])
                        if short == word and not scope}
        return out

    def current(self, uids: list[str]) -> list[str]:
        """Those that are Korean instruments with articles (an empty shell of a repealed namesake is none)."""
        return [u for u in uids if not self.laws[u].get("kind", "").startswith(("조선", "군정"))
                and self.laws[u].get("n_units", 1)]

    def titled(self, name: str) -> str | None:
        """The one current law of that title; None when there is none."""
        all_ = self.by_title.get(normalize_title(name), [])
        got = self.current(all_)
        if len(got) > 1:
            raise Unresolved("no_parent_act", f"{len(got)} laws are titled {name}")
        return got[0] if got else None

    def title_parents(self, uid: str, kind: str) -> list[str]:
        """The laws of `kind` whose title the title of `uid` is built on (the rule of stage 01, all namesakes)."""
        name = self.laws[uid].get("parent_title")
        if not name:
            return []
        names = [name + " 시행령", name]
        return [u for n in names for u in self.current(self.by_title.get(normalize_title(n), []))
                if citations.level(self.laws[u].get("kind", "")) == kind]

    def above(self, uid: str, word: str) -> str:
        """The law "법" (the Act) or "영" (the decree) means in the annex of `uid`: the law of that level filed beside it
        in the corpus, which has to agree with what the law declares; without one, the declared law, then the title."""
        kind = citations.ACT if word == "법" else citations.DECREE
        law = self.laws.get(uid)
        if law is None:
            raise Unresolved("no_parent_act", f"{uid} is not in laws.jsonl")
        if citations.level(law.get("kind", "")) in (kind, citations.ACT):
            raise Unresolved("no_parent_act", f"\"{word}\" in an annex of a {law.get('kind')}")
        declared = self.declared(uid, word)
        if len(declared) > 1:
            raise Unresolved("no_parent_act", f"\"{word}\" is declared for {len(declared)} laws")
        name = next(iter(declared), None)
        beside = [u for u in self.current(self.by_dir.get(law.get("dir") or uid, []))
                  if citations.level(self.laws[u].get("kind", "")) == kind]
        by_title = self.title_parents(uid, kind)
        empty = [u for u in self.by_dir.get(law.get("dir") or uid, []) if u not in beside
                 and citations.level(self.laws[u].get("kind", "")) == kind and not self.laws[u].get("n_units", 1)]
        if empty and not beside:                        # never fall back to a namesake of the law that is filed here
            raise Unresolved("act_without_articles", self.laws[empty[0]]["title"])
        if len(beside) > 1:
            beside = [u for u in beside if u in by_title]
            if len(beside) != 1:
                raise Unresolved("no_parent_act", f"several laws of that level are filed with {law.get('title')}")
        if beside:
            got = beside[0]
            if name and normalize_title(self.laws[got]["title"]) != name:
                raise Unresolved("conflicting_parent", f"{name} is declared, {self.laws[got]['title']} is filed beside")
            return got
        if name:
            got = self.titled(name)
            if got is None:
                raise Unresolved("law_not_in_corpus", name)
            if by_title and got not in by_title:
                raise Unresolved("conflicting_parent", f"{self.laws[got]['title']} / {self.laws[by_title[0]]['title']}")
            return got
        if len(by_title) != 1:
            raise Unresolved("no_parent_act", law.get("title", uid))
        return by_title[0]

    # ---- the units a reference names
    def live(self, uid: str) -> bool:
        u = self.units.get(uid)
        return u is not None and not u.get("deleted")

    def unit_uid(self, law: str, parts: list[tuple[str, int, int]]) -> str | None:
        """The uid of `parts` in `law`, with the unnumbered paragraph of an article filled in or left out."""
        law_id = law[1:]
        options = [parts]
        kinds = [p[0] for p in parts]
        if "paragraph" not in kinds and len(parts) > 1:
            options.append([parts[0], ("paragraph", 1, 0), *parts[1:]])
        if len(parts) > 2 and parts[1] == ("paragraph", 1, 0):
            options.append([parts[0], *parts[2:]])
        return next((x for x in (make_uid(law_id, o) for o in options) if self.live(x)), None)

    def below(self, uid: str) -> list[str]:
        return [x for x in self.order.get(_law_of(uid), []) if (x == uid or x.startswith(uid + ".")) and self.live(x)]


# ---- the reference ---------------------------------------------------------------------------------------------
_PORTION = re.compile(r"(본문|단서)")


def _expand(st: Statutes, law: str, first: list, last: list) -> list[list]:
    """The provisions of "제a … 부터 제b … 까지": both ends at the same level, everything live between them."""
    if len(first) != len(last) or first[:-1] != last[:-1] or first[-1][0] != last[-1][0]:
        raise Unresolved("not_parsed", "a range whose ends are of different levels")
    kind, a, ab = first[-1]
    _, b, bb = last[-1]
    if (a, ab) >= (b, bb):
        raise Unresolved("not_parsed", "a range that runs backwards")
    prefix = make_uid(law[1:], first[:-1])
    letter = {"article": "A", "paragraph": "P", "item": "I", "subitem": "S"}[kind]
    out = []
    pat = re.compile(re.escape(prefix) + r"\." + letter + r"(\d+)(?:_(\d+))?$")
    for x in st.order.get(law, []):
        m = pat.match(x)
        if m and (a, ab) <= (int(m[1]), int(m[2] or 0)) <= (b, bb) and st.live(x):
            out.append([*first[:-1], (kind, int(m[1]), int(m[2] or 0))])
    return out


def provisions(st: Statutes, annex_law: str, ref: str) -> list[tuple[str, str, str]]:
    """[(law uid, unit uid, "" | "본문" | "단서")] of the reference text `ref` written in an annex of `annex_law`."""
    law = st.laws.get(annex_law)
    if law is None:
        raise Unresolved("no_parent_act", f"{annex_law} is not in laws.jsonl")
    words = {w for w in ("법", "영") if re.search(rf"(?<![가-힣」]){w}\s*제", ref)}
    aliases = {w: st.above(annex_law, w)[1:] for w in sorted(words)}
    lid = annex_law[1:]
    ctx = refs.Ctx(law_id=lid, parent_law_id=aliases.get("법"), root_law_id=aliases.get("법"), article=(0, 0),
                   aliases=aliases)
    missed: list[str] = []

    def by_name(name: str) -> str | None:
        got = st.titled(name)
        if got is None:
            missed.append(name)
        return got[1:] if got else None

    found = list(refs.iter_refs(ref, ctx, by_name))
    if any(r.kind == "nonref" for r in found):
        raise Unresolved("not_parsed", ref)
    found = [r for r in found if r.kind == "ref"]
    if not found:
        raise Unresolved("no_law_word", ref)
    out: list[tuple[str, str, str]] = []
    previous: tuple[str, list] | None = None
    for i, r in enumerate(found):
        via = r.via.split("+")[0]
        if r.law_id is None:
            if missed:
                raise Unresolved("law_not_in_corpus", ", ".join(missed))
            raise Unresolved("no_law_word", ref)
        if via not in ("parent", "ext", "same_law", "alias", "this", "same_article", "same_paragraph") \
                or r.ambiguous:
            raise Unresolved("no_law_word", ref)
        if via == "this" and citations.level(law.get("kind", "")) != citations.ACT:
            raise Unresolved("not_parsed", f"\"이 …\" in an annex that is not of an Act: {ref}")
        if not r.parts or r.parts[0][0] != "article":
            raise Unresolved("not_parsed", ref)
        target = f"L{r.law_id}"
        end = found[i + 1].start if i + 1 < len(found) else len(ref)
        portions = set(_PORTION.findall(ref[r.start:end]))
        portion = portions.pop() if len(portions) == 1 else ""
        if r.range_end:
            if previous is None or previous[0] != target:
                raise Unresolved("not_parsed", "a range over two laws")
            for parts in _expand(st, target, previous[1], r.parts)[1:]:
                uid = st.unit_uid(target, parts)
                if uid:
                    out.append((target, uid, portion))
        uid = st.unit_uid(target, r.parts)
        if uid is None:
            raise Unresolved("no_such_provision", f"{st.laws[target]['title']} {r.surface}")
        if not r.range_end:
            out.append((target, uid, portion))
        elif (target, uid, portion) not in out:
            out.append((target, uid, portion))
        previous = (target, r.parts)
    return list(dict.fromkeys(out))


# ---- the maxima of a provision ---------------------------------------------------------------------------------
_SENTENCE = re.compile(r"(?<=다\.)\s+|(?<=다\)\.)\s+")
_PROVISO = re.compile(r"^(?:다만|단)\b")
_LISTED = re.compile(r"\s?(?:이하|이내),")          # the first of coordinated maxima: "1억원 이하, …에게는 …"
# after an amount: it is the maximum of the penalty named next, or the sentence says nothing may exceed it
_BOUND_NAMED = re.compile(r"\s?(?:\([^()]{0,40}\))?\s?(?:이하|이내)의\s?(?:[가-힣]{0,12}\s)??(?P<kind>과태료|과징금|이행강제금|벌금|과료)")
_BOUND_RANGE = re.compile(r"\s?(?:\([^()]{0,40}\))?\s?(?:(?:을|를)\s?(?:초과하지|넘지)\s?(?:아니하는|않는|못하는)\s?(?:범위|금액)"
                          r"|(?:(?:이하|이내)의\s?|의\s?)범위\s?(?:\([^()]{0,40}\))?\s?(?:안|내)?(?:에서|의)"
                          r"|(?:이하|이내)에서|(?:이하|이내)에 해당하는 (?:금액|과태료|과징금)|(?:을|를)\s?(?:초과할|넘을) 수 없)")
# an amount that is a threshold of the case, not the maximum of a penalty
_THRESHOLD = re.compile(r"\s?(?:이상|미만|초과(?!할|하지)|(?:이하)?(?:인|일)\s|이하(?:인|일)|이하의 (?!과태료|과징금|이행강제금|벌금)"
                        r"(?=[가-힣]*(?:업|자|법인|기업|사업|공사|시설|건)))")
_RATIO = re.compile(r"(?:(?P<whole>100|1천|1,000|1000|1만)\s?분의\s?(?P<part>\d+(?:\.\d+)?)|(?P<times>\d+(?:\.\d+)?)\s?배"
                    r"|(?P<percent>\d+(?:\.\d+)?)\s?(?:퍼센트|%))")
_RATIO_MAX = re.compile(r"(?:에 해당하는 (?:금액|액))?\s?(?:을|를)?\s?(?:이하|이내|초과하지|넘지|의 범위|를 곱한|을 곱한|곱한|범위|에 상당하는"
                        r"|에 해당|의 금액)")
_RATIO_OF = re.compile(r"((?:[가-힣ㆍ·]+ ){0,3}[가-힣ㆍ·]*(?:액|가액|수입|비용|금액|이익|가격|대금|사업비|공사비|부과금))(?:\([^()]*\))?\s?(?:의|에)\s?$")
_SPAN = re.compile(r"(?P<n>\d+)\s?(?P<u>년|개월|월|일)\s?(?=(?:이내|이하|을 초과|를 초과|의 범위))")
_SPAN_MAX = re.compile(r"(?:(?:이내|이하)(?:의)?|(?:을|를)\s?초과하지 (?:아니하는|않는)|(?=의 범위))\s?"
                       r"(?:(?:의\s)?(?:기간|범위)|(?:[가-힣]{0,8}\s?)?(?:정지|제한))")
_STOP = re.compile(r"정지|제한|금지")
_MONTH = {"월": "개월"}                  # "6월 이내의 기간": the older wording of months
# a bounded period of any wording: where an article has one, it is not said that it sets no maximum
_ANY_SPAN = re.compile(r"\d+\s?(?:년|개월|월|주|일)\s?(?:간)?\s?(?:이내|이하|을 초과|를 초과|을 넘|를 넘|의 범위)")
_PERIOD_OF = re.compile(r"(?:정지|제한|금지)\s?기간은\s?$")


def sentences(text: str, portion: str) -> list[str]:
    got: list[str] = []
    for x in (x.strip() for x in _SENTENCE.split(" ".join((text or "").split())) if x.strip()):
        if got and got[-1].count("(") > got[-1].count(")"):          # "…(… 말한다. 이하 같다)의 정지": one sentence
            got[-1] += " " + x
        else:
            got.append(x)
    if portion == "본문":
        return [x for x in got if not _PROVISO.match(x)]
    if portion == "단서":
        return [x for x in got if _PROVISO.match(x)]
    return got


def read_sentence(s: str, kind: str, about: bool) -> tuple[list[dict], bool]:
    """(maxima of `kind` the sentence states, whether it holds a number on `kind` that is not read).
    `about`: the head of the list the sentence stands in names the kind, so the sentence speaks of it too."""
    out: list[dict] = []
    unread = False
    if kind == PERIOD:
        for m in _SPAN.finditer(s):
            tail = s[m.end():]
            bound = _SPAN_MAX.match(tail)
            if bound and _STOP.search(tail[:160]):
                out.append({"value": m["n"], "unit": _MONTH.get(m["u"], m["u"])})
            elif bound and _PERIOD_OF.search(s[:m.start()]):
                out.append({"value": m["n"], "unit": _MONTH.get(m["u"], m["u"])})
            elif _STOP.search(s) and not re.match(r"(?:이내|이하)(?:에|의 (?:징역|금고|벌금))", tail):
                unread = True
        return out, unread
    named = kind in s
    for a in amounts.parse_won(s):
        tail = s[a.start + len(a.surface):]
        m = _BOUND_NAMED.match(tail)
        if m:
            if m["kind"] == kind:
                out.append({"value": str(a.won), "unit": "원"})
            continue
        if not (named or about):
            continue
        if _LISTED.match(tail) and any(x["kind"] == kind for x in _BOUND_NAMED.finditer(s, a.end)):
            out.append({"value": str(a.won), "unit": "원"})
            continue
        if _BOUND_RANGE.match(tail) or about and not named and a.bound in ("이하", "이내") \
                and not _THRESHOLD.match(tail):
            out.append({"value": str(a.won), "unit": "원"})
        elif not _THRESHOLD.match(tail):
            unread = True
    if named or about:
        for m in _RATIO.finditer(s):
            if not _RATIO_MAX.match(s, m.end()):
                if re.match(r"\s?(?:이상|미만|초과(?!하지))", s[m.end():]):
                    continue
                unread = True
                continue
            whole = m["whole"]
            factor = (Fraction(m["part"]) / int(whole.replace("1천", "1000").replace("1만", "10000").replace(",", ""))
                      if whole else Fraction(m["times"]) if m["times"] else Fraction(m["percent"]) / 100)
            of = _RATIO_OF.search(s[:m.start()])
            out.append({"value": None, "unit": None,
                        "formula": {"of": " ".join(of[1].split()) if of else None, "factor": fmt(factor),
                                    "surface": m.group(0)}})
    if not out and re.search(rf"(?:(?:해당|상당)하는|액의)\s?{kind}|(?:금액|액)(?:을|를) {kind}(?:으)?로|{kind}에 처", s):
        unread = True
    return out, unread


def _head_names(st: Statutes, uid: str, kind: str) -> bool:
    """An item or sub-item of a unit whose own text names the kind of penalty."""
    u = st.units[uid]
    while u.get("kind") in ("item", "subitem"):
        u = st.units.get(u.get("parent") or "")
        if u is None:
            return False
        if kind in u.get("text", ""):
            return True
    return False


def _read_units(st: Statutes, uids: list[str], kind: str, portion: str) -> tuple[list[dict], list[tuple[str, str]]]:
    found: list[dict] = []
    unread: list[tuple[str, str]] = []
    for x in uids:
        u = st.units[x]
        if u.get("amendment_text"):
            continue
        about = _head_names(st, x, kind)
        for s in sentences(u.get("text", ""), portion if u.get("kind") in ("article", "paragraph") else ""):
            got, bad = read_sentence(s, kind, about)
            found += [{"uid": x, "sentence": s, **g} for g in got]
            if bad:
                unread.append((x, s))
    return found, unread


def maxima(st: Statutes, uid: str, kind: str, portion: str) -> list[dict]:
    """The maxima of `kind` that the provision `uid` states: its own units, else the paragraph or article around it."""
    at = uid
    while True:
        found, unread = _read_units(st, st.below(at) if at == uid else [at], kind, portion if at == uid else "")
        if unread:
            raise Unresolved("unread_sentence", f"{unread[0][0]}: {unread[0][1][:160]}")
        if found:
            return found
        u = st.units[at]
        if u.get("kind") not in ("item", "subitem"):
            break
        at = u.get("parent")
        if not at or not st.live(at):
            break
    raise Unresolved("no_maximum", f"{st.units[uid].get('label_ko', uid)}")


def _identity(c: dict) -> str:
    return json.dumps([c["value"], c["unit"], c.get("formula", {}).get("factor"), c.get("formula", {}).get("of")],
                      ensure_ascii=False)


def look_up(st: Statutes, annex_law: str, ref: str, kind: str) -> dict:
    """The row of one (annex law, reference, kind): status resolved | formula | per_provision | refused."""
    row = {"ref": ref, "kind": kind, "status": "refused", "reason": None, "reason_code": None, "value": None,
           "unit": None, "formula": None, "uid": [], "sentence": None, "candidates": [], "act": [], "doubts": []}
    try:
        got = provisions(st, annex_law, ref)
        row["uid"] = [u for _, u, _ in got]
        laws = list(dict.fromkeys(law for law, _, _ in got))
        row["act"] = [{"uid": x, "title": st.laws[x]["title"], "mst": st.laws[x].get("mst"),
                       "effective": st.laws[x].get("effective")} for x in laws]
        row["doubts"] = date_doubts(st.laws[annex_law], [st.laws[x] for x in laws])
        found: list[dict] = []
        for _, uid, portion in got:
            found += [{**c, "provision": uid} for c in maxima(st, uid, kind, portion)]
    except Unresolved as e:
        row.update(reason=str(e), reason_code=e.code)
        return row
    row["candidates"] = list({(c["provision"], c["uid"], _identity(c)): c for c in found}.values())
    if len({_identity(c) for c in row["candidates"]}) == 1:
        c = row["candidates"][0]
        row.update(status="formula" if c.get("formula") else "resolved", value=c["value"], unit=c["unit"],
                   formula=c.get("formula"), sentence=c["sentence"])
    else:
        row["status"] = "per_provision"
    return row


def split_between_cases(source: str, ref: str) -> bool:
    """"A의 경우 법 제18조에 따른 상한을, B의 경우 법 제21조에 따른 상한을 각각": `ref` is only one of them."""
    rest = source.replace(ref, "")
    return "각각" in source and bool(re.search(r"(?:법|영)\s*제\s*\d+\s*조", rest))


def date_doubts(annex_law: dict, acts: list[dict], date: str = REF_DATE) -> list[str]:
    """Versions of different dates: the Act or the decree at the pin is not in force at the pin date."""
    out = []
    mine = annex_law.get("effective") or ""
    for a in acts:
        theirs = a.get("effective") or ""
        if theirs > date:
            out.append(f"the text of {a['title']} at the pin takes effect on {theirs}, after {date}"
                       + (f"; the annex is of {mine}" if mine else ""))
        elif mine > date:
            out.append(f"the annex is of a version that takes effect on {mine}, after {date}; "
                       f"the text of {a['title']} is of {theirs}")
        elif not theirs or not mine:
            out.append(f"an effective date is not known ({a['title']}: {theirs or 'none'}; annex: {mine or 'none'})")
    return out


# ---- the choice by the legal basis of an annex row -------------------------------------------------------------
def related(a: str, b: str) -> bool:
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def basis_uids(st: Statutes, annex_law: str, text: str) -> list[str]:
    """The provisions a 근거 법조문 cell names; none when it cannot be read in full."""
    try:
        return [u for _, u, _ in provisions(st, annex_law, " ".join(text.split()))]
    except Unresolved:
        return []


def text_key(text: str) -> str:
    return "".join(text.split())


_BASIS_HEADER = re.compile(r"근거|법조문|근거 ?법령")


def basis_cells(table: dict, header: re.Pattern = _BASIS_HEADER) -> list[dict]:
    """The cells of the columns that name the legal basis of a row (근거 법조문)."""
    return [c for c in table.get("cells", []) if c.get("role") != "header"
            and any(header.search(x) for x in c.get("columns") or []) and c.get("literal", "").strip()]


def basis_of(record: dict, values: list[dict], header: re.Pattern = _BASIS_HEADER) -> list[str] | None:
    """The legal-basis texts of the rows whose value cells are `values`; None when one of them shows none. A row
    without its own takes that of the row of the item it is numbered under (its `row_key`)."""
    wanted = {id(v) for v in values}

    def holds(v) -> bool:
        """A cell's value, or one inside it (the value of one case, one measure of several)."""
        if not isinstance(v, dict):
            return False
        parts = [x.get("result") for x in v.get("cases") or []] + (v.get("measures") or []) + (v.get("options") or [])
        return id(v) in wanted or any(holds(x) for x in parts)
    out: list[str] = []
    for tb in record.get("tables", []):
        named = None
        for c in tb.get("cells", []):
            if c.get("role") != "value" or not holds(c.get("value")):
                continue
            named = basis_cells(tb, header) if named is None else named

            def at(row: int, part=None) -> list[str]:
                return [x["literal"] for x in named if x["r"] <= row < x["r"] + x.get("rs", 1)
                        and x.get("part") in (None, part)]
            got = at(c["r"], c.get("part"))
            for label in reversed(c.get("row_key") or []):
                if got:
                    break
                above = [k["r"] for k in tb["cells"] if k.get("role") == "key" and k["r"] < c["r"]
                         and k.get("literal") == label]
                got = at(max(above)) if above else []
            if not got:
                return None
            out += got
    return list(dict.fromkeys(out)) or None


def maxima_of(row: dict) -> set[str]:
    """The maxima of a row, whatever provision states them."""
    return {_identity(c) for c in row.get("candidates", [])}


def choose(row: dict, basis: list[str]) -> dict | None:
    """The one maximum of a per_provision row for the provisions of the annex row's legal basis, else None."""
    if not basis:
        return None
    picked = []
    for uid in basis:
        fit = [c for c in row["candidates"] if related(uid, c["uid"])]          # by the unit that states it
        if not fit:
            return None
        picked += fit
    return picked[0] if len({_identity(c) for c in picked}) == 1 else None


# ---- the longest suspension behind a sanction annex ------------------------------------------------------------
# a sentence that lets the authority suspend ("6개월 이내의 기간을 정하여 업무의 정지를 명할 수 있다")
_GRANTS = re.compile(r"정지.{0,80}?(?:명(?:할|하거나|하여야|한다|해야)|처분(?:을 )?(?:할|하여야|하거나|한다)|할 수 (?:있|없)|시킬)")


_INCORPORATES = re.compile(r"에 관하여는 (?P<what>제\s?\d+\s?조[^.]*?)(?:을|를) 준용한다\.")


def _granted(st: Statutes, uid: str, portion: str) -> list[dict]:
    """The maxima of the sentences of `uid` that grant a suspension. A provision that only takes over others ("…에
    관하여는 제40조의3제4항 및 제5항을 준용한다") has those of the provisions it names, unless it rewords them."""
    try:
        mine = [c for c in maxima(st, uid, PERIOD, portion) if _GRANTS.search(c["sentence"])]
    except Unresolved as e:
        if e.code != "no_maximum":
            raise
        mine = []
    if mine:
        return mine
    text = " ".join(st.units[uid].get("text", "").split())
    if (m := _INCORPORATES.search(text)) and "본다" not in text:
        title = st.laws[_law_of(uid)]["title"]
        for _, other, part in provisions(st, _law_of(uid), f"「{title}」 {m['what']}"):
            if _law_of(other) == _law_of(uid) and other != uid:
                try:
                    mine += [c for c in maxima(st, other, PERIOD, part) if _GRANTS.search(c["sentence"])]
                except Unresolved as e:
                    if e.code != "no_maximum":
                        raise
        if mine:
            return mine
    # the whole article: a limit may stand in another paragraph of it
    parts = uid.split(".")
    texts = [" ".join(st.units[x].get("text", "").split()) for x in st.below(".".join(parts[:2]))]
    bare = any(_GRANTS.search(s) for t in texts for s in sentences(t, "")) and not any(map(_ANY_SPAN.search, texts))
    raise Unresolved("no_limit" if bare else "no_maximum", st.units[uid].get("label_ko", uid))


def suspension_maxima(st: Statutes, annex_law: str, text: str) -> dict:
    """The row of the Act's maximum for the sanction provision(s) a 근거 법조문 cell cites. Only provisions of the Act
    count (a decree cited beside it states no maximum of its own), only a sentence that grants a suspension, and every
    cited provision has to state the same one."""
    row = {"ref": text_key(text), "kind": SANCTION, "status": "refused", "reason": None, "reason_code": None,
           "value": None, "unit": None, "formula": None, "uid": [], "sentence": None, "candidates": [], "act": [],
           "doubts": []}
    try:
        got = [(law, uid, portion) for law, uid, portion in provisions(st, annex_law, " ".join(text.split()))
               if citations.level(st.laws[law].get("kind", "")) == citations.ACT]
        if not got:
            raise Unresolved("no_law_word", f"no provision of an Act in {text}")
        row["uid"] = [u for _, u, _ in got]
        laws = list(dict.fromkeys(law for law, _, _ in got))
        row["act"] = [{"uid": x, "title": st.laws[x]["title"], "mst": st.laws[x].get("mst"),
                       "effective": st.laws[x].get("effective")} for x in laws]
        row["doubts"] = date_doubts(st.laws[annex_law], [st.laws[x] for x in laws])
        found: list[dict] = []
        bare: list[Unresolved] = []
        for _, uid, portion in got:
            try:
                found += [{**c, "provision": uid} for c in _granted(st, uid, portion)]
            except Unresolved as e:
                if e.code != "no_limit":
                    raise
                bare.append(e)
        if bare:            # "no maximum" only when no cited provision states one; else the row is not read
            raise bare[0] if not found else Unresolved("no_maximum", "some cited provisions state one and some none")
    except Unresolved as e:
        row.update(reason=str(e), reason_code=e.code)
        return row
    row["candidates"] = list({(c["provision"], c["uid"], _identity(c)): c for c in found}.values())
    if len({_identity(c) for c in row["candidates"]}) == 1:
        c = row["candidates"][0]
        row.update(status="resolved", value=c["value"], unit=c["unit"], sentence=c["sentence"])
    else:
        row["status"] = "per_provision"
    return row
