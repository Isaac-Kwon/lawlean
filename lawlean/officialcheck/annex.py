# SPDX-License-Identifier: Apache-2.0
"""F1: references to 별표 and 별지 서식 numbers that law.go.kr's annex lists do not have (licbyl, admbyl, ordinbyl).

The lists describe the current version of each instrument, so every row says whether the list is of the same version
(일련번호) as the pinned text."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict

from lawlean.corpus.ids import normalize_title
from lawlean.graph.lawgo_links import head_fields
from lawlean.platform import view

from .job import Job, law_uid, records, title_norm

RE_REF = re.compile(r"별표\s*(?P<t>\d{1,3})(?:의(?P<tb>\d{1,3}))?(?!\d)|"
                    r"별지\s*(?:제\s*)?(?P<f>\d{1,4})\s*호(?:의\s*(?P<fb>\d{1,3}))?")
# what may stand between a document's name and the annex reference: provisions of it, and then perhaps "에 따른"
CITE = (r"(?:(?:제\d+(?:편|장|절|조|항|호)(?:의\d+)?|[가-하]목|각\s*호|본문|단서|전단|후단|\([^()]{0,40}\))\s*"
        r"(?:(?:및|,|ㆍ|와|과|부터|까지)\s*)*)*(?P<by>(?:의\s*규정)?에\s*(?:따른|의한)\s*)?(?:의\s*)?[\[(<“‘\x22']?\s*$")
SUB = r"\s*(?P<sub>(?:시행령|시행규칙)\s*)?"
RE_NAMED = re.compile(r"「(?P<name>[^」]+)」\s*(?:\([^()]*\)\s*)?" + SUB + CITE)
RE_SAME = re.compile(r"(?<![가-힣])(?:같은|동)\s*(?P<word>법|영|규칙|조례)" + SUB + CITE)
RE_WORD = re.compile(r"(?<![가-힣ㆍ·])(?P<this>이\s+)?(?P<word>[가-힣ㆍ·]*?(?:법률|법|영|령|규칙|규정|직제|지침|요령|훈령|예규|고시|세칙|요강|조례))\s*" + CITE)
RE_LIST_GAP = re.compile(r"^(?:\s|,|ㆍ|및|또는|과|와|부터|까지|내지|의|제\d+(?:조|항|호)(?:의\d+)?|[가-하]목|\([^()「」]*\))*$")
# a statute named without 「」, right before a provision or annex: `중소기업기본법 제2조`
RE_BARE_NAME = re.compile(r"(?<![가-힣])(?<!같은 )(?<!같은)(?<!이 )(?<!동 )(?P<run>(?:[가-힣ㆍ·]+ ){0,7}[가-힣ㆍ·]*?(?:법률|법))"
                          r"(?=\s*(?:제\d+조|\[?\s*별표|시행령|시행규칙|\(이하))")
RE_QUOTED = re.compile(r"「([^」]+)」")
SAME_REACH = 500          # "같은 법" names the law mentioned within this many characters before it

TABLE, FORM, OTHER = "table", "form", "other"
KIND_GROUP = {"별표": TABLE, "서식": FORM, "별지": FORM, "양식": FORM}
CANDIDATES = ("missing_number", "missing_branch", "deleted_annex")           # the list shows other numbers
WEAK = ("listed_as_other_kind", "no_list_for_kind", "no_annex_list")        # nothing comparable is listed
UNCHECKED = ("target_unresolved", "only_unnumbered_annex", "list_not_numbered")
CORPORA = {"law": ("units.jsonl", None, None),
           "admrule": ("units_admrule.jsonl", "docs_admrule.jsonl", "행정규칙일련번호"),
           "ordinance": ("units_ordinance.jsonl", "docs_ordinance.jsonl", "자치법규일련번호")}


def number_of(code: str) -> tuple[int, int] | None:
    """`000102` -> (1, 2): four digits of the number, two of the branch."""
    return (int(code[:4]), int(code[4:])) if len(code) == 6 and code.isdigit() else None


# An ordinance list row numbers the upload within the instrument (별표번호) and calls nearly everything 서식: the annex's own
# kind and number are only in its title, e.g. `[별표 1의2]`, `(별지 제3호서식)`, `별지 제1호~제6호서식`.
CLOSE = r"[\]】)〕］>」』]"
OPEN = r"[\[(【〔［<「『]"
RE_LABEL = re.compile(rf"(?:(?P<t>별표)|(?P<f>별지(?:\s*서식)?)|서식)(?:\s*{CLOSE}\s*(?=제)|[\s_.]*(?:{OPEN}\s*)?)"
                      r"(?:(?:제\s*)?(?P<n>\d{1,4})(?!\d|\s*년)(?:-(?P<h>\d{1,3}))?(?:\s*호)?(?:\s*서식)?(?:\s*의\s*(?P<b>\d{1,3}))?)?")
RE_BARE_FORM = re.compile(r"제\s*(?P<n>\d{1,4})(?:-(?P<h>\d{1,3}))?\s*호(?:\s*의\s*(?P<b>\d{1,3}))?\s*서식")
RE_MORE = re.compile(rf"(?:\s*호)?(?:\s*의\s*\d+)?(?:\s*서식)?\s*(?:{CLOSE}\s*)?(?P<sep>~|∼|～|〜|-|–|부터|내지|,|ㆍ|·|및)\s*"
                     rf"(?:{OPEN}\s*)?(?:(?:별표|별지)\s*)?(?:서식\s*)?(?:제\s*)?(?P<n>\d{{1,4}})(?!\d|\s*년)")


def title_entries(title: str, declared: str) -> tuple[set, bool, set]:
    """((kind, number, branch) the title names, titled 삭제, kinds for which it may be an annex of an unstated number)."""
    title = re.sub(r"별\s+(?=[표지])", "별", title or "").strip()
    found, unnumbered, first_end = set(), set(), None
    for m in RE_LABEL.finditer(title):
        kind = TABLE if m["t"] else FORM
        first_end = m.end() if first_end is None else first_end
        if m["n"]:
            n = int(m["n"])
            found.add((kind, n, int(m["b"] or m["h"] or 0)))
        else:
            if m["t"] or m["f"]:
                unnumbered.add(kind)
            n = None
        if m["h"] and n is not None and n < int(m["h"]):      # `1-3` may be branch 3 of 1 or the numbers 1 to 3
            found.update((kind, i, 0) for i in range(n, int(m["h"]) + 1))
        end = m.end()
        while more := RE_MORE.match(title, end):              # ranges and enumerations: 1~9, 1, 2
            last = int(more["n"])
            if more["sep"] not in (",", "ㆍ", "·", "및") and n is not None and n < last <= n + 300:
                found.update((kind, i, 0) for i in range(n, last))
            found.add((kind, last, 0))
            n, end = last, more.end()
        if re.match(rf"(?:\s*호)?(?:\s*서식)?\s*외(?![가-힣])", title[end:]):   # "... and others"
            unnumbered.add(kind)
    found.update((FORM, int(m["n"]), int(m["b"] or m["h"] or 0)) for m in RE_BARE_FORM.finditer(title))
    rest = title[first_end or 0:].lstrip(" \t]】)〕］>-_.:")
    deleted = rest.startswith("삭제")
    if re.search(r"(?<![가-힣])외(?:\s*\d+\s*[건종개]?)?[\s\]】)〕］>]*$", title):      # `[별표 1 선서문] 외`
        unnumbered |= {k for k, _, _ in found} or {TABLE, FORM}
    if not found and not unnumbered and not deleted:          # no label at all
        unnumbered = {KIND_GROUP[declared]} if declared in ("별표", "별지") else {TABLE, FORM}
    return found, deleted, unnumbered


class Lists:
    """instrument uid -> serial -> {(kind group, number, branch): deleted}."""

    def __init__(self) -> None:
        self.by: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(dict))

    def add(self, uid: str, serial: str, row: dict) -> None:
        n = number_of(str(row.get("별표번호") or ""))
        if n is None:
            return
        key = (KIND_GROUP.get(row.get("별표종류"), OTHER), *n)
        gone = str(row.get("별표명") or "").lstrip().startswith("삭제")
        entries = self.by[uid][str(serial)]
        entries[key] = entries.get(key, True) and gone

    def add_titled(self, uid: str, serial: str, row: dict) -> None:
        """A row whose 별표번호 is not the annex number (ordinances): read the title instead.

        `("?" + kind, 0, 0)` marks that the list holds an entry which may be any number of that kind."""
        found, gone, unnumbered = title_entries(str(row.get("별표명") or ""), str(row.get("별표종류") or ""))
        entries = self.by[uid][str(serial)]
        for key in found:
            entries[key] = entries.get(key, True) and gone
        for kind in unnumbered:
            entries[(kind, 0, 0)] = False
            entries[("?" + kind, 0, 0)] = False

    def of(self, uid: str, serial: str) -> tuple[dict, str]:
        """(entries, "same" when the list is of this serial, "differs" for another one, "" without a list)."""
        got = self.by.get(uid)
        if not got:
            return {}, ""
        if serial in got:
            return got[serial], "same"
        merged: dict = {}
        for s in sorted(got):
            merged.update(got[s])
        return merged, "differs" if serial else "unknown"


def classify(entries: dict, kind: str, n: int, b: int) -> str:
    if not entries:
        return "no_annex_list"
    if (kind, n, b) in entries:
        return "deleted_annex" if entries[(kind, n, b)] else "found"
    same = {k[1:] for k in entries if k[0] == kind}
    if ("?" + kind, 0, 0) in entries:
        return "only_unnumbered_annex" if same == {(0, 0)} else "list_not_numbered"
    if any(k[1:] == (n, b) for k in entries):
        return "listed_as_other_kind"
    if not same:
        return "no_list_for_kind"
    if same == {(0, 0)}:
        return "only_unnumbered_annex"
    return "missing_branch" if any(k[0] == n for k in same) else "missing_number"


class Targets:
    """Which statute a qualifier before a reference names."""

    def __init__(self, laws: dict[str, dict]) -> None:
        self.laws = laws
        self.titles = {title_norm(d): u for u, d in laws.items()}
        self.children: dict[str, list[str]] = defaultdict(list)
        for u, d in laws.items():
            if d.get("parent_uid") in laws:
                self.children[d["parent_uid"]].append(u)

    def root(self, uid: str) -> str:
        seen = set()
        while self.laws[uid].get("parent_uid") in self.laws and uid not in seen:
            seen.add(uid)
            uid = self.laws[uid]["parent_uid"]
        return uid

    def decree(self, uid: str) -> str | None:
        if self.laws[uid].get("kind") == "대통령령":
            return uid
        root = self.root(uid)
        ds = [u for u in self.children[root] if self.laws[u].get("kind") == "대통령령"]
        named = self.titles.get(normalize_title(self.laws[root]["title"] + " 시행령"))
        return named if named in ds else ds[0] if len(ds) == 1 else None

    def title(self, name: str, sub: str | None) -> str | None:
        return self.titles.get(normalize_title(name + (" " + sub.strip() if sub else "")))

    def antecedent(self, text: str, pos: int) -> str | None:
        """The statute `같은 법` at `pos` refers to: the nearest one named before it, in 「」 or bare, within SAME_REACH.

        When the nearest mention is a bare name that is not a known title, nothing is returned (the target stays
        unresolved) instead of reaching back to an earlier, different statute."""
        lo = max(0, pos - SAME_REACH)
        best_end, best = -1, None
        for m in RE_QUOTED.finditer(text, lo, pos):
            best_end, best = m.end(), m[1]
        for m in RE_BARE_NAME.finditer(text, lo, pos):
            if m.end() <= best_end:
                continue
            words = m["run"].split(" ")
            best_end = m.end()
            best = next((" ".join(words[i:]) for i in range(len(words))
                         if normalize_title(" ".join(words[i:])) in self.titles), "")
        return best or None

    def of(self, text: str, start: int, own: str, statute: bool) -> tuple[str | None, str, str | None]:
        """(target uid or None, how it was told: own | named | same | word, another document it may belong to).

        In "「X」 제3조에 따른 별표 1" the annex may be X's or this document's: the target is this document and X is the other."""
        before = text[max(0, start - 160):start]
        target, how, by = own, "own", False
        if m := RE_NAMED.search(before):
            target, how, by = self.title(m["name"], m["sub"]), "named", bool(m["by"])
        elif m := RE_SAME.search(before):
            how, by, target = "same", bool(m["by"]), None
            name = self.antecedent(text, start - len(before) + m.start())
            if name:
                word = m["word"]
                if word == "영" and not name.endswith("령"):
                    name += " 시행령"
                elif word == "규칙" and not name.endswith("규칙"):
                    name += " 시행규칙"
                target = self.title(name, m["sub"])
        elif (m := RE_WORD.search(before)) and not m["this"]:
            word, how, by = m["word"], "word", bool(m["by"])
            if word == "법" and statute and own in self.laws:
                target = self.root(own)
            elif word == "영" and statute and own in self.laws:
                target = self.decree(own)
            else:                                   # a short or bare name: only a full statute title is followed
                target = self.title(word, None)
        if by and target != own:
            return own, "own", target
        return target, how, None


def references(text: str, targets: Targets, own: str, statute: bool):
    """(surface, kind, number, branch, target, how, other target) of every numbered annex reference of a unit text."""
    last_end, last = -1, (None, "", None)
    for m in RE_REF.finditer(text):
        kind = TABLE if m["t"] else FORM
        n = int(m["t"] or m["f"])
        b = int((m["tb"] if m["t"] else m["fb"]) or 0)
        between = text[last_end:m.start()] if last_end >= 0 else None
        if between is not None and RE_LIST_GAP.match(re.sub(r"^\s*(?:서식|양식)", "", between)):
            target = last                                 # 「X」 별표 1 및 별표 2
        else:
            target = targets.of(text, m.start(), own, statute)
        last_end, last = m.end(), target
        yield (m[0], kind, n, b, *target)


def read_lists(job: Job) -> dict[str, Lists]:
    lists = {c: Lists() for c in CORPORA}
    for doc in job.cached("licbyl"):
        for r in records(doc, "별표번호"):
            if r.get("관련법령ID"):
                lists["law"].add(law_uid(r["관련법령ID"]), r.get("관련법령일련번호", ""), r)
    for doc in job.cached("admbyl"):
        for r in records(doc, "별표번호"):
            if r.get("관련법령ID"):
                lists["admrule"].add("R" + str(r["관련법령ID"]), r.get("관련행정규칙일련번호", ""), r)
    of_serial = {}
    for doc in job.cached("ordinList"):
        for r in records(doc, "자치법규ID"):
            of_serial[str(r.get("자치법규일련번호", ""))] = "O" + str(r["자치법규ID"])
    for doc in job.cached("ordinbyl"):
        for r in records(doc, "별표명"):
            serial = str(r.get("관련자치법규일련번호") or "")
            if serial:
                lists["ordinance"].add_titled(of_serial.get(serial, "S" + serial), serial, r)
    return lists


def annex_units(job: Job, name: str, phase: str):
    """Units of a corpus whose text mentions an annex (the other lines are not parsed)."""
    with (job.graph / name).open(encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if i % 5000 == 0:
                job.tick(phase, i)
            if "별표" in line or "별지" in line:
                yield json.loads(line)


def serial_of(job: Job, corpus: str, doc: dict | None, field: str) -> str:
    """The 일련번호 of a pinned rule or ordinance, from the front matter of its file (empty when it cannot be read)."""
    if not doc or not doc.get("file"):
        return ""
    path = job.data / f"{corpus}-kr" / doc["file"]
    if not path.is_file():
        return ""
    with path.open(encoding="utf-8", errors="replace") as fh:
        return head_fields(fh.read(4000), (field,)).get(field, "")


def _read_docs(job: Job, name: str) -> dict[str, dict]:
    if not (job.graph / name).is_file():
        return {}
    with (job.graph / name).open(encoding="utf-8") as fh:
        return {d["uid"]: d for d in map(json.loads, fh)}


def annex_refs(job: Job) -> None:
    job.snapshot(("licbyl", "admbyl", "ordinbyl", "ordinList"), required=("licbyl",))
    laws = job.laws()
    targets = Targets(laws)
    lists = read_lists(job)
    job.step("lists", "Official annex lists per instrument", "문서별 공식 별표 목록",
             {f"{c}_with_a_list": len(v.by) for c, v in lists.items()})
    docs_of = {c: _read_docs(job, f) for c, (_, f, _) in CORPORA.items() if f}
    only = job.selected(laws, {u: d for v in docs_of.values() for u, d in v.items()})

    def look(corpus: str, docs: dict, serials: dict, target: str | None, kind: str, n: int, b: int):
        """(entries of the target's lists, list version, class)."""
        if target is None:
            return {}, "", "target_unresolved"
        if target in laws:
            entries, version = lists["law"].of(target, str(laws[target].get("mst", "")))
        else:
            if target not in serials:
                serials[target] = serial_of(job, corpus, docs.get(target), CORPORA[corpus][2])
            entries, version = lists[corpus].of(target, serials[target])
        return entries, version, classify(entries, kind, n, b)

    stats: Counter = Counter()
    rows, unchecked, scanned = [], [], []
    for corpus, (units_file, docs_file, serial_field) in CORPORA.items():
        if not (job.graph / units_file).is_file():
            stats[f"{corpus}.corpus_not_given"] = 1
            continue
        docs = docs_of.get(corpus, {})
        if corpus != "law" and (not lists[corpus].by or (only is not None and not only & docs.keys())):
            continue
        scanned.append(corpus)
        serials: dict[str, str] = {}
        seen = set()
        for u in annex_units(job, units_file, f"read {corpus} units"):
            uid, own = u["uid"], u["uid"].split(".")[0]
            if only is not None and own not in only:
                continue
            for surface, kind, n, b, target, how, other in references(u.get("text", ""), targets, own, corpus == "law"):
                if (uid, surface, target) in seen:
                    continue
                seen.add((uid, surface, target))
                entries, version, cls = look(corpus, docs, serials, target, kind, n, b)
                if cls != "found" and other is not None and look(corpus, docs, serials, other, kind, n, b)[2] == "found":
                    cls = "found"
                stats[f"{corpus}.references"] += 1
                stats[f"{corpus}.{cls}"] += 1
                if cls == "found":
                    continue
                row = {"uid": uid, "corpus": corpus, "class": cls, "surface": surface, "kind": kind,
                       "number": f"{n}의{b}" if b else str(n), "target": target or "",
                       "target_law": target if target in laws else "", "told_by": how, "list_version": version,
                       "listed": _listed(entries, kind)}
                (unchecked if cls in UNCHECKED else rows).append(row)
    rows.sort(key=lambda r: ((CANDIDATES + WEAK).index(r["class"]), r["list_version"] != "same", r["corpus"], r["uid"],
                             r["surface"]))
    by_class = dict(sorted(Counter(r["class"] for r in rows).items()))
    by_version = dict(sorted(Counter(r["list_version"] or "no_list" for r in rows).items()))
    strong = sum(r["class"] in CANDIDATES for r in rows)
    o_un = job.table("unchecked.jsonl", unchecked, intermediate=True)
    o_rows = job.table("rows.jsonl", rows)
    job.step("check", "Check each numbered reference against the lists", "번호가 있는 참조를 목록과 대조",
             {"references": sum(v for k, v in stats.items() if k.endswith(".references")), "candidates": strong,
              "without_a_comparable_list": len(rows) - strong, "not_checkable": len(unchecked), **by_class}, [o_un, o_rows])
    counts = {"references": sum(v for k, v in stats.items() if k.endswith(".references")),
              "found": sum(v for k, v in stats.items() if k.endswith(".found")), "candidates": strong,
              "without_a_comparable_list": len(rows) - strong,
              "not_checkable": len(unchecked), "class": by_class, "list_version": by_version,
              "by_corpus": dict(sorted(stats.items()))}
    cols = [view.col("uid", "Citing unit", "unit_id" if scanned == ["law"] else "text", "인용한 단위"),
            view.col("corpus", "Corpus", "text", "말뭉치"), view.col("class", "Class", "text", "분류"),
            view.col("surface", "Reference", "text", "인용 문구"), view.col("target", "Target", "text", "대상 문서"),
            view.col("target_law", "Target law", "law_id", "대상 법령"),
            view.col("list_version", "List version", "text", "목록의 버전"),
            view.col("listed", "Numbers listed", "text", "목록에 있는 번호")]
    job.finish("official_annex_refs", "Annex references without a listed annex", "목록에 없는 별표와 서식 인용",
               METHOD, counts, [(o_rows, "References to check", "확인할 인용", cols, rows),
                                (o_un, "Not checkable", "확인할 수 없는 인용", cols, unchecked)],
               meta={"corpora": scanned})


def _listed(entries: dict, kind: str) -> str:
    ns = sorted(k[1:] for k in entries if k[0] == kind and k[1:] != (0, 0))
    out = ", ".join(f"{n}의{b}" if b else str(n) for n, b in ns[:30])
    return out + (f", +{len(ns) - 30}" if len(ns) > 30 else "")


METHOD = """# Annex references (F1)

Numbered references `별표 N[의M]` and `별지 제N호[의M]` in unit texts are checked against law.go.kr's annex lists
(`licbyl` for statutes, `admbyl` for administrative rules, `ordinbyl` with `ordinList` for ordinances). The target is the
document itself, or the one named before the reference (「...」, 같은 법/영, 법, 영, a full statute title). Where the text
reads "... 제N조에 따른 별표", the annex may be this document's or the named one's: it counts as found when either lists it.

- `missing_number`, `missing_branch`: the list of the target has other numbers of this kind, not this one.
- `deleted_annex`: the listed entry is titled 삭제.
The three classes above are the `candidates` count. The next ones are listed too, but there is nothing comparable in the
official list, which may simply not carry the annex, so they are weaker:

- `listed_as_other_kind`: the number exists only as a form for a table reference, or the reverse.
- `no_list_for_kind`, `no_annex_list`: the target has no entry of this kind, or none at all.
- `target_unresolved`, `only_unnumbered_annex`, `list_not_numbered`: not checkable (unchecked.jsonl).

Ordinance lists differ from the others: `별표번호` there is the upload's sequence number within the ordinance and `별표종류`
is mostly 서식 whatever the annex is, so the kind and number are read from the title (`별표명`), ranges included. Where a
title of the list states no number, or ends in 외 ("and others"), a number that no title states may be that entry:
`only_unnumbered_annex` or `list_not_numbered`, never a candidate.

`list_version`: `same` when the list is of the same 일련번호 as the pinned text; `differs` when law.go.kr lists another
version, so the row may only reflect an amendment; `unknown` when the pinned serial could not be read.

Caveats: rows are review candidates, not errors. Unnumbered references (별표, 별지 서식) are not checked. Annexes of
forms and tables are compared by number only, not by content. References in 부칙 are not in the unit texts."""
