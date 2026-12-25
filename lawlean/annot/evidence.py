# SPDX-License-Identifier: Apache-2.0
"""Independent evidence about the predicate spans of the annotation store: sanction links and stated invalidity.

Contract: docs/contracts/annot-evidence.md. Deterministic; no model is called. Evidence is a feature keyed to
(uid, start, end, text_sha256): it never changes a label, a tier or a reading, and nothing here reads a label.
"""
from __future__ import annotations

import re
from collections import defaultdict

from lawlean.corpus.slots import sentences
from lawlean.extract.refchain import SEP
from lawlean.extract.sanction import UNDER, VIOLATION, _DIRECT
from lawlean.graph.refs import _strip_parens

SCHEMA_ID = "lawlean.annot-evidence/v1"
RULE = "annot_evidence/1"
PENAL = ("형벌", "과태료")          # 벌칙 and 과태료; a 과징금 link is kept but is not counted as a sanction here
LEVELS = {"A": "article", "P": "paragraph", "I": "item", "S": "subitem"}

RE_QUALIFIER = re.compile(r"^\s*(본문|단서|전단|후단)")
RE_CUT = re.compile(r"거나,?\s+(?=(?:같은\s*(?:조|항|법)\s*)?(?:제\d|「))")
RE_ACTOR = re.compile(r"\s*(?:자|사람|법인|경우|때)(?:는|은|에는|에게는|에게)?\s*$")
# a negative verb that closes the description of the person: "…하지 아니한", also before "사업소 밖 배관 보유 사업자"
RE_NEG_END = re.compile(r"(?:지\s*(?:아니|않|못)(?:한|하였던|했던|하는|은|함)?|(?:거부|기피)한|게을리\s*한|아니한|않은)"
                        r"(?:\s+(?:(?![가-힣]*(?:한|던|채)\s)[가-힣ㆍ]+\s+){0,4}[가-힣ㆍ]*(?:자|사람|법인|사업주|경우|때)"
                        r"(?:는|은|에는|에게는|에게)?)?$")
RE_NEG_OR = re.compile(r"지\s*(?:아니|않|못)하거나")
RE_WITHOUT = re.compile(r"지\s*(?:아니하고|않고|아니한\s*채)|(?<!사유 )(?<!이유 )없이(?=\s)")
RE_OR = re.compile(r"(?<!아니)(?<!못)(?:하|되)거나")
RE_BARE = re.compile(r"위반(?:한|하였던|했던|행위를\s*한)\s*(?:자|사람|법인|경우|때)?(?:는|은|에는|에게는|에게)?\s*$")
RE_VOID = re.compile(r"무효(?!(?:의)?\s*(?:심판|확인|등\s*확인|소송|심결|사유|등록))")
RE_NO_EFFECT = re.compile(r"효력(?:이|은|을)\s*(?:없|가지지\s*(?:아니|못|않)|갖지|발생하지|생기지)")
RE_VOID_ACT = re.compile(r"위반|반하|반한|어긋")
RE_VOID_CITE = re.compile(r"(?:제(?P<art>\d+)조(?:의(?P<br>\d+))?(?:제(?P<apara>\d+)항)?|제(?P<para>\d+)항|(?P<prev>전항))")
RE_OTHER_LAW = re.compile(r"(?:」|법|법률|령|규칙)\s*$")
RE_CLAUSE_BREAK = re.compile(r",\s+|(?<=며)\s+")


def level_of(uid: str) -> str:
    return LEVELS.get(uid.rsplit(".", 1)[-1][:1], "other")


def article_of(uid: str) -> str:
    return ".".join(uid.split(".")[:2])


def within(uid: str, outer: str) -> bool:
    return uid == outer or uid.startswith(outer + ".")


def sentence_spans(text: str) -> list[tuple[int, int]]:
    out, at = [], 0
    for s in sentences(text):
        i = text.find(s, at)
        if i < 0:
            continue
        out.append((i, i + len(s)))
        at = i + len(s)
    return out


def sentence_index(spans: list[tuple[int, int]], pos: int) -> int:
    for n, (a, b) in enumerate(spans):
        if a <= pos < b:
            return n
    return 0


# ---------- wording of one citation in a penalty condition ----------

def _locate(plain: str, refs: list[dict]) -> list[tuple[int, int] | None]:
    """Offsets of each cited surface in the condition without parentheticals, in order."""
    out, at = [], 0
    for r in refs:
        s = r.get("surface") or ""
        i = plain.find(s, at)
        if i < 0:
            i = plain.find(s)
        if i < 0 or s == "(range)":
            out.append(out[-1] if out else None)
            continue
        out.append((i, i + len(s)))
        at = i + len(s)
    return out


def _chain_end(plain: str, places: list, n: int) -> int:
    """End of the list of citations that the n-th one belongs to ("제3조, 제5조 또는 제7조")."""
    end = places[n][1]
    for p in places[n + 1:]:
        if p is None or p[0] < end or not SEP.match(plain[end:p[0]]):
            break
        end = p[1]
    return end


def wording(segment: str) -> str:
    """banned_act | failed_duty | act_without_step | mixed | bare_violation | other, from the text after a citation
    up to the next alternative that cites again."""
    body = RE_ACTOR.sub("", segment.strip())
    if RE_BARE.search(segment.strip()):
        return "bare_violation"
    negative_end = bool(RE_NEG_END.search(segment.strip()))
    if negative_end:
        return "mixed" if RE_OR.search(body) else "failed_duty"
    if RE_NEG_OR.search(body):
        return "mixed"
    if RE_WITHOUT.search(body):
        return "act_without_step"
    return "banned_act" if VIOLATION.search(body) else "other"


def citations(record: dict) -> list[dict]:
    """The provisions one sanction record cites as breached: {uid, surface, basis, qualifier, wording}."""
    breach = record.get("breach") or {}
    if record.get("type") != "sanction" or breach.get("status") != "decided":
        return []
    refs = breach["refs"]
    plain = _strip_parens(record.get("condition") or "")
    places = _locate(plain, refs)
    out = []
    for n, (r, p) in enumerate(zip(refs, places)):
        if "." not in (r.get("uid") or ""):      # unresolved, or a law named as a whole: no provision is cited
            continue
        basis, qualifier, segment = breach.get("basis") or "", None, plain
        if p is not None:
            q = RE_QUALIFIER.match(plain[p[1]:])
            qualifier = q.group(1) if q and r.get("surface") != "(range)" else None
            rest = plain[_chain_end(plain, places, n):]
            cut = RE_CUT.search(rest)
            segment = rest[:cut.start() + 2] if cut else rest
            violation = VIOLATION.search(segment)
            if violation and _DIRECT.match(segment[:violation.start()]):
                basis = "direct"
            elif UNDER.match(segment):
                basis = "under"
        out.append({"uid": r["uid"], "surface": r.get("surface"), "basis": basis, "qualifier": qualifier,
                    "wording": wording(segment)})
    return out


# ---------- the index over the unit texts of the cited and labelled laws ----------

class Units:
    """uid -> unit texts of the laws concerned (lawlean.annot.corpus.unit_texts)."""

    def __init__(self, texts: dict[str, list[str]]) -> None:
        self.texts = texts
        self.count: dict[str, int] = defaultdict(int)      # sentences in a unit and everything below it
        for uid, ts in texts.items():
            n = sum(len(sentences(t)) for t in ts)
            parts = uid.split(".")
            for i in range(2, len(parts) + 1):
                self.count[".".join(parts[:i])] += n


class SanctionIndex:
    def __init__(self, records: list[dict]) -> None:
        self.by_uid: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
        self.below: dict[str, list[tuple[dict, dict]]] = defaultdict(list)     # citations of items under a unit
        self.n_citations = 0
        self.cited: set[str] = set()
        for rec in records:
            for c in citations(rec):
                self.n_citations += 1
                self.cited.add(c["uid"])
                self.by_uid[c["uid"]].append((rec, c))
                if level_of(c["uid"]) in ("item", "subitem"):
                    self.below[c["uid"].rsplit(".", 1)[0]].append((rec, c))

    def links(self, uid: str, text: str, span: tuple[int, int], units: Units) -> list[dict]:
        """Sanction links of the predicate at `span` of unit `uid`: the unit or one above it is cited, or the
        sentence introduces a list (다음 각 호) of which an item is cited."""
        spans = sentence_spans(text) or [(0, len(text))]
        index = sentence_index(spans, span[0])
        sentence = text[spans[index][0]:spans[index][1]]
        parts = uid.split(".")
        found = []
        for i in range(len(parts), 1, -1):
            outer = ".".join(parts[:i])
            found += [("exact" if outer == uid else "ancestor", rec, c) for rec, c in self.by_uid.get(outer, ())]
        if "다음 각" in sentence:
            found += [("lead_in", rec, c) for rec, c in self.below.get(uid, ())]
        out, seen = [], set()
        for relation, rec, c in found:
            key = (rec["unit"], c["uid"], c["basis"], c["wording"])
            if key in seen or (relation == "exact" and rec["unit"] == uid):
                continue
            seen.add(key)
            fit = None
            if c["qualifier"] in ("단서", "본문") and relation != "lead_in":
                proviso = sentence.startswith(("다만", "단,"))
                fit = proviso if c["qualifier"] == "단서" else not proviso
            elif c["qualifier"] in ("전단", "후단") and len(spans) > 1 and relation != "lead_in":
                fit = (index == 0) == (c["qualifier"] == "전단")
            out.append({"sanction_unit": rec["unit"], "sanction_head": rec["head"], "category": rec.get("category"),
                        "cited_uid": c["uid"], "surface": c["surface"], "level": level_of(c["uid"]),
                        "relation": relation, "cited_sentences": units.count.get(c["uid"], 0), "basis": c["basis"],
                        "qualifier": c["qualifier"], "qualifier_fit": fit, "wording": c["wording"]})
        out.sort(key=lambda x: (x["sanction_unit"], x["cited_uid"], x["basis"], x["wording"]))
        return out


# ---------- stated invalidity ----------

def _clause(sentence: str, pos: int) -> tuple[int, int]:
    """The comma- or -며-bounded piece of a sentence that holds `pos`."""
    a = 0
    for m in RE_CLAUSE_BREAK.finditer(sentence):
        if m.end() <= pos:
            a = m.end()
        else:
            return a, m.start() + (1 if m.group().startswith(",") else 0)
    return a, len(sentence)


def void_markers(text: str) -> list[dict]:
    """무효 / 효력이 없다 … in a unit text: {form, marker_start, sentence: [a, b], clause: [a, b]} (unit offsets)."""
    out = []
    for a, b in sentence_spans(text):
        sentence = text[a:b]
        for form, rx in (("void", RE_VOID), ("no_effect", RE_NO_EFFECT)):
            for m in rx.finditer(sentence):
                x, y = _clause(sentence, m.start())
                out.append({"form": "may_void" if form == "void" and re.match(r"무효로\s*할\s*수", sentence[m.start():]) else form,
                            "marker_start": a + m.start(), "sentence": [a, b], "clause": [a + x, a + y]})
    return sorted(out, key=lambda v: v["marker_start"])


def cited_by_void(uid: str, sentence: str) -> list[str]:
    """Uids of the same law that a voidness sentence of unit `uid` names as breached ("제1항을 위반한 … 무효")."""
    if not RE_VOID_ACT.search(sentence):
        return []
    plain = _strip_parens(sentence)
    law, art = uid.split(".")[:2]
    para = next((int(p[1:]) for p in uid.split(".")[2:] if p[:1] == "P" and p[1:].isdigit()), None)
    out = []
    for m in RE_VOID_CITE.finditer(plain):
        if RE_OTHER_LAW.search(plain[:m.start()]):
            continue
        if m["art"]:
            target = f"{law}.A{int(m['art'])}" + (f"_{int(m['br'])}" if m["br"] else "")
            target += f".P{int(m['apara'])}" if m["apara"] else ""
        elif m["para"]:
            target = f"{law}.{art}.P{int(m['para'])}"
        elif para and para > 1:
            target = f"{law}.{art}.P{para - 1}"
        else:
            continue
        if target != uid and target not in out:
            out.append(target)
    return out


class VoidIndex:
    """Voidness sentences of the laws concerned, by the units they name as breached."""

    def __init__(self, units: Units) -> None:
        self.cited: dict[str, list[dict]] = defaultdict(list)
        for uid, texts in units.texts.items():
            if not uid.split(".")[1][:1] == "A":
                continue
            for text in texts:
                for v in void_markers(text):
                    sentence = text[v["sentence"][0]:v["sentence"][1]]
                    for target in cited_by_void(uid, sentence):
                        self.cited[target].append({"form": v["form"], "relation": "cited", "unit": uid,
                                                   "clause_text": text[v["clause"][0]:v["clause"][1]],
                                                   "clause": v["clause"], "same_clause": False})

    def features(self, uid: str, text: str, span: tuple[int, int]) -> list[dict]:
        spans = sentence_spans(text) or [(0, len(text))]
        mine = list(spans[sentence_index(spans, span[0])])
        out = [{"form": v["form"], "relation": "same_sentence" if v["sentence"] == mine else "same_unit", "unit": uid,
                "clause_text": text[v["clause"][0]:v["clause"][1]], "clause": v["clause"],
                "same_clause": v["clause"][0] <= span[0] < v["clause"][1]} for v in void_markers(text)]
        parts = uid.split(".")
        for i in range(len(parts), 1, -1):
            out += self.cited.get(".".join(parts[:i]), [])
        return out


# ---------- one row per span ----------

def flags(links: list[dict], void: list[dict]) -> dict:
    """Short form of the two features for rule stages. Links whose 본문/단서/전단/후단 names another sentence are not
    counted. `sanction` counts 벌칙 and 과태료 only."""
    fit = [x for x in links if x["qualifier_fit"] is not False]
    penal = [x for x in fit if x["category"] in PENAL]
    return {"sanction": bool(penal),
            "sanction_direct": any(x["basis"] == "direct" for x in penal),
            "sanction_one_sentence": any(x["cited_sentences"] == 1 and x["relation"] != "lead_in" for x in penal),
            "sanction_levels": sorted({x["level"] for x in penal}),
            "sanction_wording": sorted({x["wording"] for x in penal}),
            "surcharge": any(x["category"] == "과징금" for x in fit),
            "void_sentence": any(v["relation"] == "same_sentence" for v in void),
            "void_cited": any(v["relation"] == "cited" for v in void)}


def drafting_candidate(modality: str, links: list[dict]) -> bool:
    """A "할 수 없다" predicate whose own single-sentence provision is punished as breached: a drafting review
    candidate (off by default; not an error)."""
    return modality == "cannot" and any(
        x["category"] in PENAL and x["cited_sentences"] == 1 and x["relation"] != "lead_in" and x["basis"] == "direct"
        and x["qualifier_fit"] is not False and x["wording"] != "failed_duty" for x in links)


def spans_of(records) -> list[dict]:
    """The distinct spans of the store records, in key order: uid, start, end, text_sha256, modality."""
    out = {}
    for r in records:
        out.setdefault((r["uid"], r["start"], r["end"], r["text_sha256"]), r["modality"])
    return [{"uid": k[0], "start": k[1], "end": k[2], "text_sha256": k[3], "modality": m} for k, m in sorted(out.items())]


def row_of(span: dict, text: str | None, sanctions: SanctionIndex, voids: VoidIndex, units: Units,
           english: dict | None = None, drafting: bool = False) -> dict:
    """The evidence row of one span; `text` None means the unit text no longer matches the hash."""
    if text is None:
        links, void = [], []
    else:
        links = sanctions.links(span["uid"], text, (span["start"], span["end"]), units)
        void = voids.features(span["uid"], text, (span["start"], span["end"]))
    row = {"schema": SCHEMA_ID, "rule": RULE, **span, "text_found": text is not None,
           "flags": flags(links, void), "sanction": links, "void": void, "english": english}
    if drafting:
        row["drafting_candidate"] = drafting_candidate(span["modality"], links)
    return row
