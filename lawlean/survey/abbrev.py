# SPDX-License-Identifier: Apache-2.0
"""PA4: in-law abbreviation and definition consistency.

Definitions are found with the graph's own patterns (`lawlean.graph.refs.iter_definitions`): `(이하 "X"라 한다)`
(abbreviation, form abbr) and `"X"란 ...` (defined term, form main). Five kinds of candidates, all within one law:

  used_before_defined   X stands alone in the text before its abbreviation is declared (same unit before the
                        declaration, or an earlier unit; for a declaration limited by "이 조에서" etc. only the same article)
  before_definition_article  the same, but every earlier use is in 제1조 (purpose) or cites the declaring article by number, or the
                        declaration is in a 정의 article:
                        normal drafting, listed apart from used_before_defined
  full_after_defined    the full form F written directly before the declaration is used again after it, where the
                        abbreviation X would do
  abbr_never_used       X does not occur again after its declaration, not even inside a longer word and ignoring spaces (within its scope)
  term_never_used       a term defined with "X"란 in a 정의 article does not occur in any other unit of the law
                        (definitions that only specify a phrase of the parent law, "법 제N조에서 "…"란", and phrases
                        "대통령령으로 정하는 …" are skipped; spaces and Hanja glosses ignored; a 시행령 or 시행규칙 may use it: another law is out of scope)

"Stands alone": X is not inside a longer Hangul word, and is followed by nothing or by a particle (PARTICLES).
Abbreviations shorter than two characters (법, 영 ...) are skipped: they match inside ordinary words and carry no
signal. F is the Hangul/digit token written directly before "(이하" (or the name inside 「」), at least three
characters, not equal to X, not contained in X, containing X (X is a shortening of F), and not an item of a
coordinated list; the name-protection clause "F ... 또는 이와 유사한 명칭" does not count; the occurrence of X that
lies within DEFINIENS (80) characters before "(이하" belongs to the phrase being abbreviated and does not count as
a use; occurrences inside a 「law name」 do not count either. Declarations with several names ("A" 또는 "B"라 한다) give the last name only.
Units are read in file order (document order) and deleted units are skipped.
"""
from __future__ import annotations

import bisect
import functools
import re
from pathlib import Path
from collections import Counter, defaultdict

from lawlean.graph.refs import iter_definitions

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

GRAPH_FILES = ("units.jsonl",)
RULE_FILES: tuple = ()
KINDS = ("used_before_defined", "before_definition_article", "full_after_defined", "abbr_never_used", "term_never_used")
# case particles and copulas that may follow a noun (reason: Korean attaches them to the word without a space)
PARTICLES = ("이", "가", "은", "는", "을", "를", "의", "에", "와", "과", "도", "로", "으로", "에서", "에게", "에는", "에도", "이나",
             "나", "만", "이라", "라", "인", "이며", "이고", "이거나", "란", "이란", "에서는", "에서의", "부터", "까지", "보다", "과의", "와의",
             "으로서", "로서", "이다", "이면", "이어야", "에서도", "에게는", "에만", "이라고", "라고", "등", "등의", "등은", "등이", "등을", "임", "임을", "임이", "임에", "임은", "일", "이었", "이었던")
_PART = sorted(PARTICLES, key=len, reverse=True)
RE_FULL = re.compile(r"(?:「(?P<corner>[^」]{1,60})」|(?P<tok>[가-힣A-Za-z0-9ㆍ·]{3,40}))\s*$")
DEFINIENS = 80          # an occurrence this close before "(이하" belongs to the phrase being abbreviated
RE_HANJA = re.compile(r"\([一-鿿\s]+\)")
RE_QUOTED_PARENT = re.compile(r"(?:에서|본문에서|단서에서|전단에서|후단에서)\s*$")
RE_DELEG_TERM = re.compile(r"(?:대통령령|[가-힣]+부령|총리령|조례|규칙)(?:으로|로)\s*정하는")
STOPLIST_FILE = Path(__file__).resolve().parents[2] / "vocab" / "abbrev_stoplist.tsv"
EXTRA_INPUTS = ("vocab/abbrev_stoplist.tsv",)
SHORT = 2          # reason: two-character words (시가, 사건, 뒷문 is three: stoplist) are ordinary nouns the judge found used in other senses before a definition
RE_SENT_BREAK = re.compile(r"[.\n]")
RE_LAW_NAME_BEFORE = re.compile(r"「[^」]{2,60}」")
RE_DEF_END = re.compile(r"라\s*한다\)")
HANGUL = lambda c: "가" <= c <= "힣"


# scope-limited declarations the graph pattern does not read: "(이하 이 조 및 제5조에서 "X"라 한다)", "(이하 이 항에서만 ...)", "(이하 이 조에 한정하여 ...)"
RE_SCOPE_WIDE = re.compile(r"^\(이하\s*(?P<s>이\s*(?:조|항|호|목)(?:\s*(?:및|와|과|,|ㆍ)\s*(?:이\s*)?제\d+[조항호](?:의\d+)?(?:제\d+[항호])?)*)\s*(?:에서(?:는|만)?|에\s*한정하여|내에서)")
# the name-protection clause: "X라는 명칭을 사용하지 못한다", "X 또는 이와 유사한 명칭": the word is quoted as a protected name, not used as the defined term
RE_NAME_PROT = re.compile(r"^(?:이?라는|이?라고\s*하는)?\s*(?:명칭|상호|문자)|^\s*(?:또는|이나|나|과|와|및)\s*(?:이와|그와)\s*(?:유사|비슷)한\s*(?:명칭|상호|문자)")


def scope_of(t: str, start: int, hint: str | None) -> str | None:
    """Scope of an abbreviation declared at t[start:]: the graph's hint, or one of the wider wordings (이 조 및 제5조에서, 이 조에 한정하여)."""
    if hint:
        return hint
    m = RE_SCOPE_WIDE.match(t[start:start + 80])
    if not m:
        return None
    return {"조": "article", "항": "paragraph", "호": "item", "목": "subitem"}[re.sub(r"\s", "", m.group("s"))[1]]


def name_protection_at(text: str, x: str, i: int) -> bool:
    """The occurrence of x at i sits in a name-protection clause ("x라는 명칭을 사용하지 못한다", "x 또는 이와 유사한 명칭")."""
    return bool(RE_NAME_PROT.match(text[i + len(x):i + len(x) + 24]))


def standalone_at(text: str, x: str, i: int) -> bool:
    if i > 0 and (HANGUL(text[i - 1]) or text[i - 1] in "\"“”'"):
        return False
    j = i + len(x)
    if j >= len(text) or not HANGUL(text[j]):
        return True
    tail = text[j:j + 4]
    for p in _PART:
        if tail.startswith(p):
            k = j + len(p)
            if k >= len(text) or not HANGUL(text[k]):
                return True
    return False


def in_corner(text: str, i: int) -> bool:
    """True when position i lies inside a 「law name」."""
    a = text.rfind("「", 0, i)
    return a != -1 and text.find("」", a, i) == -1


def find_standalone(text: str, x: str, lo: int, hi: int, names: bool = False) -> list[int]:
    """Positions of X standing alone in text[lo:hi]; `names` also drops those inside a 「law name」."""
    out, i = [], text.find(x, lo, hi)
    while i != -1:
        if standalone_at(text, x, i) and not (names and in_corner(text, i)):
            out.append(i)
        i = text.find(x, i + 1, hi)
    return out


class LawText:
    """The live units of one law joined with newlines; offsets map back to units."""

    def __init__(self, units: list[dict]) -> None:
        self.units = units
        self.starts, parts, pos = [], [], 0
        for u in units:
            self.starts.append(pos)
            parts.append(u["text"])
            pos += len(u["text"]) + 1
        self.text = "\n".join(parts)

    def unit_at(self, off: int) -> int:
        return bisect.bisect_right(self.starts, off) - 1

    def article_span(self, idx: int) -> tuple[int, int]:
        a = article_of(self.units[idx]["uid"])
        lo = idx
        while lo > 0 and article_of(self.units[lo - 1]["uid"]) == a:
            lo -= 1
        hi = idx
        while hi + 1 < len(self.units) and article_of(self.units[hi + 1]["uid"]) == a:
            hi += 1
        end = self.starts[hi] + len(self.units[hi]["text"])
        return self.starts[lo], end


def _cite_of(art: str) -> str:
    """"L000160.A15_5" -> "제15조의5": how another article names the declaring article."""
    n = art.rsplit(".A", 1)[-1]
    a, _, b = n.partition("_")
    return f"제{a}조" + (f"의{b}" if b else "")


@functools.lru_cache(maxsize=1)
def load_stoplist(path: Path = STOPLIST_FILE) -> dict[str, str]:
    """term -> reason."""
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    head = lines[0].split("\t")
    return {r["term"]: r["reason"] for r in (dict(zip(head, ln.split("\t"))) for ln in lines[1:])}


def _sentence_before(text: str, p: int) -> str:
    """The part of the sentence (or unit) that lies before offset p."""
    m = None
    for m in RE_SENT_BREAK.finditer(text, max(0, p - 300), p):
        pass
    return text[(m.end() if m else max(0, p - 300)):p]


def _cites(text: str, p: int, cite: str) -> bool:
    """The occurrence at p is introduced by a reference to the declaring article by number ("제15조의5제1항에 따른 X"): the citation
    stands anywhere before it in the same sentence."""
    w = _sentence_before(text, p)
    for m in re.finditer(re.escape(cite), w):
        if not w[m.end():m.end() + 1].isdigit():
            return True
    return False


RE_NUM_CITE = re.compile(r"제\d+[조항호](?:의\d+)?")


def _numeric_cite(text: str, p: int) -> bool:
    """An article number stands before the occurrence in its sentence ("제8조제1항에 따른 승인을 받은 X"): the term names what the cited article provides, so the use is a citation, not a use before definition."""
    return bool(RE_NUM_CITE.search(_sentence_before(text, p)))


def _other_law_term(text: str, p: int) -> bool:
    """The occurrence follows a 「law name」 in its sentence: it is a term of that other law ("「국가공무원법」 제78조에 따른 징계사유")."""
    return bool(RE_LAW_NAME_BEFORE.search(_sentence_before(text, p)))


def snippet(lt: LawText, off: int, n: int = 40) -> str:
    return lt.text[max(0, off - n):off + n].replace("\n", " / ")


def analyse_law(law: dict, units: list[dict], stop: dict[str, str] | None = None) -> list[dict]:
    stop = load_stoplist() if stop is None else stop
    lt = LawText(units)
    items = []
    nospace = None
    for idx, u in enumerate(units):
        t = u["text"]
        base = lt.starts[idx]
        for d in iter_definitions(t):
            if d["form"] == "abbr":
                x = d["term"]
                if len(x) < 2:
                    continue
                m = RE_DEF_END.search(t, d["start"])
                end = base + (m.end() if m else d["start"] + 1)
                start = base + d["start"]
                pre = t[:d["start"]].rstrip()
                fm = RE_FULL.search(pre)
                full = (fm.group("corner") or fm.group("tok")) if fm else ""
                if len(full) < 3 or full == x:
                    full = ""
                lead = pre[:fm.start()].rstrip() if fm else ""
                if full and (x.replace(" ", "") not in full.replace(" ", "") or full in x or lead.endswith((",", "ㆍ", "및", "또는", "과", "와", "·"))):
                    full = ""              # X extends F ("특허출원" in "외국어특허출원"), or F is one item of a list
                hint = scope_of(t, d["start"], d["scope_hint"])
                limited = hint in ("article", "paragraph", "item", "subitem")
                lo, hi = lt.article_span(idx) if limited else (0, len(lt.text))
                art = article_of(u["uid"])
                rec = {"law_uid": law["uid"], "uid": u["uid"], "article": art, "term": x, "full_form": full,
                       "scope": hint or "law"}
                # an occurrence that ends at the "(이하" is the phrase being abbreviated, not a use
                before = [p for p in find_standalone(lt.text, x, lo, start, names=True) if start - p > DEFINIENS]
                if len(x.replace(" ", "")) <= SHORT and not full:
                    before = []          # a two-character short form with no full form is an ordinary noun (시가, 사건): see SHORT
                elif x in stop:
                    before = []                      # an ordinary noun (STOPLIST): the earlier use is not the defined term
                else:
                    before = [p for p in before if not _other_law_term(lt.text, p) and not name_protection_at(lt.text, x, p)]    # a term of another law named just before it; a protected name is no use of the term
                if before:
                    j = lt.unit_at(before[0])
                    # normal drafting: the purpose article (제1조) or any earlier article naming a term that a
                    # 정의 article declares later; reported apart so that the remaining kind is the less expected case
                    cite = _cite_of(art)
                    normal = "정의" in (u.get("_title") or "") or all(
                        article_of(units[lt.unit_at(p)]["uid"]).endswith(".A1") or _cites(lt.text, p, cite) or _numeric_cite(lt.text, p) for p in before[:1])   # the first earlier use decides: later plain uses follow a citation
                    items.append({**rec, "kind": "before_definition_article" if normal else "used_before_defined",
                                  "n_hits": len(before),
                                  "evidence_uid": units[j]["uid"], "evidence": snippet(lt, before[0])})
                # "never used" is the strict negative: X does not occur at all (even inside a longer word) after the declaration
                if x.replace(" ", "") not in lt.text[end:hi].replace(" ", ""):
                    items.append({**rec, "kind": "abbr_never_used", "n_hits": 0, "evidence_uid": "", "evidence": ""})
                if full and not full.endswith(("법", "령", "규칙", "조례")):      # a full form that is a law name is not a phrase to abbreviate
                    fa = [q for q in find_standalone(lt.text, full, end, hi)
                          if "이와 유사한 명칭" not in lt.text[q:q + len(full) + 60]]   # name-protection clause
                    if fa:
                        j = lt.unit_at(fa[0])
                        items.append({**rec, "kind": "full_after_defined", "n_hits": len(fa),
                                      "evidence_uid": units[j]["uid"], "evidence": snippet(lt, fa[0])})
            else:   # main definition: only in an article titled 정의
                if "정의" not in (u.get("_title") or ""):
                    continue
                if RE_QUOTED_PARENT.search(t[:d["start"]]) or RE_DELEG_TERM.search(d["term"]):
                    continue          # 법 제N조에서 "…"란: a phrase of the parent law is being specified, not a term of this law
                x = RE_HANJA.sub("", d["term"]).replace(" ", "")      # "진동(振動)" is written 진동 in the text
                if len(x) < 2:
                    continue
                if nospace is None:
                    nospace = [v["text"].replace(" ", "") for v in units]
                used = next((k for k, tx in enumerate(nospace) if k != idx and x in tx), None)
                if used is None:
                    items.append({"law_uid": law["uid"], "uid": u["uid"], "article": article_of(u["uid"]),
                                  "term": d["term"], "full_form": "", "scope": "law", "kind": "term_never_used",
                                  "n_hits": 0, "evidence_uid": "", "evidence": ""})
    return items


def iter_laws(ctx: Ctx, laws: dict):
    """(law, [live units with `_title` of their article]) in file order."""
    cur, buf, titles = None, [], {}
    n = 0
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        lu = law_of(u["uid"])
        if lu != cur:
            if cur is not None and cur in laws:
                yield laws[cur], buf
            cur, buf, titles = lu, [], {}
        a = article_of(u["uid"])
        if u["kind"] == "article":
            titles[a] = u.get("title") or ""
        if u.get("deleted") or not (u.get("text") or "").strip():
            continue
        buf.append({"uid": u["uid"], "text": u["text"], "kind": u["kind"], "_title": titles.get(a, "")})
    if cur is not None and cur in laws:
        yield laws[cur], buf


def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    items: list[dict] = []
    defs = Counter()
    for law, units in iter_laws(ctx, laws):
        its = analyse_law(law, units)
        for it in its:
            it["force"] = law["force"]
            it["ministry"] = law["ministry"]
            it["law"] = law["title"]
        items += its
        defs[law["uid"]] = len(units)
    items.sort(key=lambda r: (r["kind"], r["uid"], r["term"]))
    cols = ["kind", "law_uid", "law", "uid", "article", "term", "full_form", "scope", "force", "ministry", "n_hits",
            "evidence_uid", "evidence"]
    common.write_tsv(life.out("items.tsv"), cols, items)

    bylaw: dict = defaultdict(Counter)
    for it in items:
        bylaw[it["law_uid"]][it["kind"]] += 1
    lrows = [{"uid": u, "title": l["title"], "kind": l["kind"], "ministry": l["ministry"], "force": l["force"],
              **{k: bylaw[u].get(k, 0) for k in KINDS}, "total": sum(bylaw[u].values())} for u, l in sorted(laws.items())]
    common.write_tsv(life.out("law_metrics.abbrev.tsv"), ["uid", "title", "kind", "ministry", "force", *KINDS, "total"], lrows)

    # 30-row seeded sample per kind; judgements come from --judgements
    samples = []
    for k in KINDS:
        rows = [{**r, "key": f"{r['uid']}|{r['term']}"} for r in items if r["kind"] == k]
        samples += common.merge_judgements(common.sample_rows(rows, "key", ctx.seed), ctx.judged, k)
    common.write_tsv(life.out("samples.tsv"), ["group", "key", "law", "uid", "article", "term", "full_form", "force", "evidence_uid",
                                                "evidence", "verdict", "reason"], samples)

    by_force = {k: {f: sum(1 for r in items if r["kind"] == k and r["force"] == f) for f in (IN_FORCE, LATER)} for k in KINDS}
    by_min: dict = defaultdict(Counter)
    for r in items:
        by_min[r["ministry"] or "(none)"][r["kind"]] += 1
    common.write_tsv(life.out("by_ministry.tsv"), ["ministry", *KINDS], ({"ministry": m, **c} for m, c in sorted(by_min.items())))
    stats = {"seed": ctx.seed, "pinned_at": ctx.pinned_at, "counts": dict(Counter(r["kind"] for r in items)),
             "by_force": by_force, "laws_with_items": sum(1 for r in lrows if r["total"]),
             "laws_by_force": dict(Counter(l["force"] for l in laws.values())),
             "judged": common.judged_counts(samples),
             "limits": "abbreviations of one character are skipped; only the last name of a multi-name declaration is read"}
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"items": len(items), **stats["counts"]}
    return stats
