# SPDX-License-Identifier: Apache-2.0
"""Article citations of annex rows ("법 제108조제1항제1호", "영 제16조 별표 2") resolved against the pinned units.

The prefix names the instrument: 법 is the act the annex's decree or rule rests on, 영 the decree, 규칙 the rule, 「name」
another law by title. No prefix reads the annex's own instrument first and then those above it. A citation that cannot be
resolved is not a candidate; one that resolves to a law of the corpus but to no live unit is (broken_citation)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from lawlean.llmops import lawgo

PREFIX = r"(?P<pre>「[^」]{1,60}」|｢[^｣]{1,60}｣|(?:이\s?|같은\s?)?(?:시행령|시행규칙|법률|법|영|규칙)(?=\s*제\s*\d))"
CITE = re.compile(rf"(?:{PREFIX}\s*)?제\s*(?P<art>\d+)\s*조(?:\s*의\s*(?P<br>\d+))?"
                  r"(?:\s*제\s*(?P<para>\d+)\s*항)?(?:\s*제\s*(?P<item>\d+)\s*호(?:\s*의\s*(?P<ib>\d+))?)?")
ACT, DECREE = "act", "decree"


@dataclass
class Cite:
    surface: str
    pre: str
    art: int
    branch: int
    para: int
    item: int
    item_branch: int


def parse(text: str) -> list[Cite]:
    """The citations of a cell; a prefix carries over to the citations after it ("법 제5조 및 제6조")."""
    out, carry = [], ""
    for m in CITE.finditer(text or ""):
        raw = m["pre"] or ""
        pre = (raw if raw.startswith(("「", "｢")) else re.sub(r"\s|이|같은", "", raw)) or carry
        if m["pre"]:
            carry = pre
        out.append(Cite(m.group(0).strip(), pre, int(m["art"]), int(m["br"] or 0), int(m["para"] or 0), int(m["item"] or 0),
                        int(m["ib"] or 0)))
    return out


def level(kind: str) -> str:
    return ACT if kind in ("법률", "헌법") else DECREE if kind == "대통령령" else "rule"


class Resolver:
    def __init__(self, laws: dict[str, dict], units: Path | None = None) -> None:
        self.laws = laws
        self.by_title = {lawgo.norm_title(l.get("title", "")): u for u, l in laws.items()}
        self.units: set[str] = set()
        self.deleted: set[str] = set()
        self.with_units: set[str] = set()          # laws that have units at all: some pinned laws have none (parse gaps)
        if units is not None:
            self.load(units)

    def load(self, path: Path) -> None:
        import json
        with Path(path).open(encoding="utf-8") as fh:
            for line in fh:
                if '"kind": "' not in line:
                    continue
                u = json.loads(line)
                if u.get("kind") in ("article", "paragraph", "item"):
                    self.with_units.add(u["uid"].split(".")[0])
                    (self.deleted if u.get("deleted") else self.units).add(u["uid"])
                    if u.get("deleted"):
                        self.units.discard(u["uid"])

    def chain(self, uid: str) -> list[str]:
        out, seen = [], set()
        while uid and uid in self.laws and uid not in seen:
            seen.add(uid)
            out.append(uid)
            uid = self.laws[uid].get("parent_uid")
        return out

    def uid_of(self, law: str, c: Cite) -> str:
        return f"{law}.A{c.art}" + (f"_{c.branch}" if c.branch else "")

    def full_uid(self, law: str, c: Cite) -> str:
        """The uid of the finest unit the citation names that exists in the corpus (article, paragraph, item)."""
        art = self.uid_of(law, c)
        item = f"I{c.item}" + (f"_{c.item_branch}" if c.item_branch else "") if c.item else ""
        options = [f"{art}.P{c.para}" + (f".{item}" if item else "")] if c.para else []
        if item and not c.para:
            options += [f"{art}.P1.{item}", f"{art}.{item}"]
        if item and c.para == 1:
            options.append(f"{art}.{item}")
        if c.para:
            options.append(f"{art}.P{c.para}")
        return next((o for o in options if o in self.units), art)

    def exists(self, law: str, c: Cite) -> str:
        """ok | no_such_paragraph | no_such_item | deleted_article | missing_article | unresolved:law_has_no_units."""
        if law not in self.with_units:
            return "unresolved:law_has_no_units"
        art = self.uid_of(law, c)
        if art in self.deleted:
            return "deleted_article"
        if art not in self.units:
            return "missing_article"
        base = art + (f".P{c.para}" if c.para else "")
        if c.para and base not in self.units:
            return "no_such_paragraph"
        if c.item:
            item = f"I{c.item}" + (f"_{c.item_branch}" if c.item_branch else "")
            if f"{base}.{item}" in self.units or (not c.para and f"{art}.P1.{item}" in self.units) \
                    or (c.para == 1 and f"{art}.{item}" in self.units):
                return "ok"
            return "no_such_item"
        return "ok"

    def resolve(self, own: str, c: Cite) -> tuple[str | None, str]:
        """(law uid, status): status ok, a missing-unit status, or unresolved:<why>."""
        chain = self.chain(own)
        if not chain:
            return None, "unresolved:annex_law_not_in_corpus"
        if c.pre.startswith(("「", "｢")):
            law = self.by_title.get(lawgo.norm_title(c.pre.strip("「」｢｣")))
            if law is None:
                return None, "unresolved:law_not_in_corpus"
            return law, self.exists(law, c)
        want = {"법": ACT, "법률": ACT, "영": DECREE, "시행령": DECREE, "규칙": "rule", "시행규칙": "rule"}.get(c.pre)
        if c.pre and want is None:
            return None, "unresolved:prefix"
        if want:
            law = next((u for u in chain if level(self.laws[u].get("kind", "")) == want), None)
            if law is None:
                return None, f"unresolved:no_{want}_above"
            return law, self.exists(law, c)
        results = [(u, self.exists(u, c)) for u in chain]
        return next(((u, s) for u, s in results if s == "ok"), results[0])
