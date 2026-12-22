# SPDX-License-Identifier: Apache-2.0
"""Records of the term-relations layer and the scope arithmetic they share.

A scope is a dict ``{"type": "all"|"family"|"law"|"unit", "uid": ...}``: where a term or a relation holds.
``family`` is a law with its decrees and rules (the root law's uid); ``families.tsv`` maps a member law to its root.
"""
from __future__ import annotations

from dataclasses import dataclass, field

KNOWN = ("statutory", "doctrinal", "inferred")          # statuses that count as recorded knowledge, strongest first
OPEN = ("disputed", "unknown")
STATUSES = KNOWN + OPEN
RANK = {s: i for i, s in enumerate(KNOWN)}
TYPES = ("equal", "subset", "overlap", "disjoint", "defined_as", "includes_by_reference", "extended_by_treaty")
MODES = ("at_each_time", "over_time")
SET_TYPES = ("equal", "subset", "disjoint", "overlap")
PERSON_CATS = ("natural_person", "role", "person_any")
CATEGORIES = ("natural_person", "person_any", "role", "public_body", "non_person")
KINDS = ("lexeme", "alias", "phrase")
SOURCE_KINDS = ("definition", "cross_reference", "text", "deeming", "history", "treaty", "reading")
TOP = "누구든지"                                          # the quantifier at the top of the person categories
ALL = {"type": "all", "uid": "*"}


@dataclass(frozen=True)
class Term:
    term_id: str
    surface: tuple[str, ...]
    lemma: str
    sense: str
    kind: str
    category: str
    relative_to: str
    scope_type: str
    scope: str
    scope_law: str
    force_at_pin: str
    base_term: str
    restrictor: str
    defined_in: str
    definition_form: str
    survey_lex: str
    survey_family: str
    base_symbol: str
    gloss_en: str
    note: str
    origin: str

    @property
    def scope_dict(self) -> dict:
        return {"type": self.scope_type or "all", "uid": self.scope or "*"}


@dataclass
class Relation:
    id: str
    type: str | None
    a: str | None
    b: str | None
    status: str
    mode: str | None
    scope: dict
    source: dict
    evidence: str
    strict: bool | None = None
    implies: str | None = None
    modifier: str | None = None
    readings: list = field(default_factory=list)
    note: str = ""
    group: str = ""
    raw: dict = field(default_factory=dict)          # the row as read, for fields this class does not model
    status_seeded: str | None = None                 # the status in the file when a policy changed it

    @property
    def eff_mode(self) -> str:
        return self.mode or "at_each_time"

    @property
    def set_type(self) -> str | None:
        """The set relation the row gives: its own type, or what a definition or cross-reference implies."""
        if self.type in SET_TYPES:
            return self.type
        if self.type in ("defined_as", "includes_by_reference") and self.implies in ("equal", "subset"):
            return self.implies
        return None

    def to_json(self) -> dict:
        d = dict(self.raw)
        d["status"] = self.status
        if self.status_seeded is not None:
            d["status_seeded"] = self.status_seeded
        d["source"] = self.source
        return d


@dataclass(frozen=True)
class Anchor:
    unit_uid: str
    surface: str
    term_ids: tuple[str, ...]
    note: str = ""


@dataclass
class Finding:
    check: str
    severity: str                     # conflict: fails the build; finding: reported
    message: str
    ids: list = field(default_factory=list)

    def to_json(self) -> dict:
        return {"check": self.check, "severity": self.severity, "message": self.message, "ids": self.ids}


def law_of(uid: str) -> str:
    return uid.split(".", 1)[0]


class Scopes:
    """Scope arithmetic. ``families`` maps a member law to the root law of its family."""

    ORDER = {"all": 0, "family": 1, "law": 2, "unit": 3}

    def __init__(self, families: dict[str, str] | None = None) -> None:
        self.families = families or {}

    def root(self, law: str) -> str:
        return self.families.get(law, law)

    def within(self, uid: str, scope: dict) -> bool:
        """Whether the unit (or law) uid lies inside the scope."""
        t = scope["type"]
        if t == "all":
            return True
        law = law_of(uid)
        if t == "law":
            return law == scope["uid"]
        if t == "family":
            return self.root(law) == scope["uid"]
        return uid == scope["uid"] or uid.startswith(scope["uid"] + ".")

    def contains(self, outer: dict, inner: dict) -> bool:
        ot, it = outer["type"], inner["type"]
        if ot == "all":
            return True
        if it == "all":
            return False
        if ot == "family":
            return self.root(inner["uid"] if it in ("family", "law") else law_of(inner["uid"])) == outer["uid"]
        if ot == "law":
            return it in ("law", "unit") and law_of(inner["uid"]) == outer["uid"] and (it == "unit" or inner["uid"] == outer["uid"])
        return it == "unit" and (inner["uid"] == outer["uid"] or inner["uid"].startswith(outer["uid"] + "."))

    def meet(self, s1: dict, s2: dict) -> dict | None:
        """The scope where both hold, or None when they share no unit."""
        if self.contains(s1, s2):
            return s2
        if self.contains(s2, s1):
            return s1
        return None

    def rank(self, s: dict) -> int:
        return self.ORDER[s["type"]]
