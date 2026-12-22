# SPDX-License-Identifier: Apache-2.0
"""IR statements -> validated article records, with every check recorded as an issue (never raised mid-way).

Checks (names follow schemas/codes_unit.v1.json): `coverage`, `source_literal`, `xref`, `other` (IR syntax, names,
vocabulary, safety of `formal` blocks).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import irparse
from .irparse import IRFile, split_fields
from .unitlist import CODES, CodeUnits

FORMS = ["declaration", "right", "protection", "stateDuty", "endeavour", "personDuty", "guarantee", "prohibition",
         "delegation", "effect", "limitation", "power", "obligation", "permission", "definition", "deeming",
         "presumption", "procedure", "sanction", "constitutive", "container"]
RESERVATIONS = ["none", "asStatuteProvides", "byStatute"]
XREF_KINDS = {"준용": "applyMutatis", "예외": "exception", "특칙": "special", "위임": "delegation", "대항": "opposability"}
XREF_EN = {"applyMutatis": "준용", "exception": "예외", "special": "특칙", "delegation": "위임", "opposability": "대항"}
CANDIDATE_KINDS = ["tension", "gap", "drafting", "other"]
NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
ID_RE = re.compile(r"^(L[0-9]+\.)?A[0-9]+(_[0-9]+)?(\.P[0-9]+)?(\.I[0-9]+(_[0-9]+)?)?(\.S[0-9]+(_[0-9]+)?)?$")
# Words that may not appear in `formal` code (outside strings, comments): the build never accepts them.
FORBIDDEN = re.compile(r"\b(sorry|admit|axiom|unsafe|implemented_by|extern|import|namespace|end|section|macro|elab|"
                       r"syntax|run_cmd|native_decide|opaque_ref|initialize)\b|#eval|#exit|set_option")


@dataclass
class Issue:
    check: str            # coverage | source_literal | xref | other
    severity: str         # error | warn
    where: str
    msg: str
    article: str = ""

    def line(self) -> str:
        return f"{self.severity.upper():5} [{self.check}] {self.where}: {self.msg}"


@dataclass
class UnitIR:
    uid: str
    form: str
    holder: str | None
    reservation: str


@dataclass
class ArticleIR:
    uid: str
    short: str
    name: str
    src: str                       # file:line
    units: list[UnitIR] = field(default_factory=list)
    readings: list[tuple[str, str]] = field(default_factory=list)       # (part, text)
    assumptions: list[dict] = field(default_factory=list)               # name, claim, basis, alternative
    questions: list[str] = field(default_factory=list)
    xrefs: list[dict] = field(default_factory=list)                      # kind(ko), target(full), note, pending
    candidates: list[dict] = field(default_factory=list)
    hooks: list[dict] = field(default_factory=list)
    formal: str = ""
    notes: list[str] = field(default_factory=list)
    repairs: list[dict] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


def subject_classes(lean_root: Path) -> list[str]:
    """Constructors of `SubjectClass`, read from Foundation/Subject.lean (the single source)."""
    p = lean_root / "Foundation" / "Subject.lean"
    t = p.read_text(encoding="utf-8")
    m = re.search(r"inductive SubjectClass where\n(.*?)deriving", t, re.S)
    return re.findall(r"\|\s*(\w+)", m.group(1)) if m else []


def strip_lean(code: str) -> str:
    """Remove string literals and comments so that the safety and language checks see identifiers only."""
    code = re.sub(r"/-.*?-/", " ", code, flags=re.S)
    code = re.sub(r"--[^\n]*", " ", code)
    code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
    return code


def build_article(a: irparse.ArticleStmt, ir: IRFile, cu: CodeUnits, classes: list[str], pending_ok: bool = True) -> ArticleIR:
    uid = cu.full(a.short)
    art = ArticleIR(uid, a.short, a.name, f"{Path(ir.path).name}:{a.line}")
    bad = lambda sev, check, msg, line=None: art.issues.append(  # noqa: E731
        Issue(check, sev, f"{Path(ir.path).name}:{line or a.line} {a.short}", msg, uid))
    if not NAME_RE.match(a.name):
        bad("error", "other", f"declaration name `{a.name}` is not an English UpperCamel identifier")
    row = cu.by_id.get(uid)
    if row is None or row["kind"] != "article":
        bad("error", "coverage", f"{uid} is not an article of {cu.code} in the unit listing")
        return art
    if row["deleted"]:
        bad("error", "coverage", f"{uid} is deleted (삭제): deleted articles are listed, not interpreted")
        return art
    sub = {r["unit_id"]: r for r in cu.subtree(uid)}
    seen: set[str] = set()
    for at in a.attrs:
        f = split_fields(at.value)
        k = at.key
        if k == "unit":
            if len(f) < 2:
                bad("error", "other", "unit needs `<id> | <form> [| holder=.. reservation=..]`", at.line)
                continue
            u = cu.full(f[0]) if ID_RE.match(f[0]) else f[0]
            if u not in sub:
                bad("error", "coverage", f"unit {f[0]} is not inside {uid}", at.line)
                continue
            if sub[u]["deleted"]:
                bad("error", "coverage", f"unit {f[0]} is deleted: listed, not interpreted", at.line)
                continue
            if u in seen:
                bad("error", "coverage", f"unit {f[0]} is given twice", at.line)
                continue
            seen.add(u)
            if f[1] not in FORMS:
                bad("error", "other", f"unknown form `{f[1]}` (allowed: {', '.join(FORMS)})", at.line)
            holder, resv = None, "none"
            for kv in (f[2].split() if len(f) > 2 else []):
                key, _, val = kv.partition("=")
                if key == "holder" and val in classes:
                    holder = val
                elif key == "reservation" and val in RESERVATIONS:
                    resv = val
                else:
                    bad("error", "other", f"bad attribute `{kv}` (holder: {', '.join(classes[:4])}..; reservation: {', '.join(RESERVATIONS)})", at.line)
            art.units.append(UnitIR(u, f[1], holder, resv))
        elif k == "reading":
            if len(f) < 2 or not at.value.split("|", 1)[1].strip():
                bad("error", "other", "reading needs `<part or -> | text`", at.line)
                continue
            part = f[0]
            if part != "-":
                u = cu.full(f"{a.short}.{part}") if not ID_RE.match(part) or not part.startswith("A") else cu.full(part)
                if u not in sub:
                    bad("error", "other", f"reading part `{part}` is not a unit of {uid}", at.line)
            art.readings.append(("" if part == "-" else part, at.value.split("|", 1)[1].strip()))
        elif k == "assumption":
            if len(f) < 3 or not f[1] or not f[2]:
                bad("error", "other", "assumption needs `Name | claim | basis [| alternative]`", at.line)
                continue
            if not NAME_RE.match(f[0]):
                bad("error", "other", f"assumption name `{f[0]}` is not an English UpperCamel identifier", at.line)
            if any(x["name"] == f[0] for x in art.assumptions):
                bad("error", "other", f"assumption `{f[0]}` named twice in the article", at.line)
            art.assumptions.append({"name": f[0], "claim": f[1], "basis": f[2], "alternative": f[3] if len(f) > 3 else ""})
        elif k == "question":
            if at.value.strip():
                art.questions.append(at.value.strip())
        elif k == "xref":
            if len(f) < 2:
                bad("error", "xref", "xref needs `<준용|예외|특칙|위임|대항> | <target> [| note]`", at.line)
                continue
            kind = XREF_KINDS.get(f[0]) or (f[0] if f[0] in XREF_EN else None)
            if kind is None:
                bad("error", "xref", f"unknown xref kind `{f[0]}`", at.line)
                continue
            if not ID_RE.match(f[1]):
                bad("error", "xref", f"target `{f[1]}` is not a unit id", at.line)
                continue
            art.xrefs.append({"kind": kind, "target": f[1], "note": f[2] if len(f) > 2 else "", "line": at.line})
        elif k == "candidate":
            if len(f) < 2 or f[0] not in CANDIDATE_KINDS or not f[1]:
                bad("error", "other", f"candidate needs `<{'|'.join(CANDIDATE_KINDS)}> | text [| related ids]`", at.line)
                continue
            if re.search(r"\b(error|errors|mistake|wrong)\b|오류|잘못", f[1], re.I):
                bad("warn", "other", "candidate wording: findings are review candidates, not errors", at.line)
            rel = [cu.full(x) for x in f[2].replace(",", " ").split()] if len(f) > 2 else []
            art.candidates.append({"kind": f[0], "text": f[1], "related": rel})
        elif k == "precedent":
            if len(f) < 2 or not f[0] or not f[1]:
                bad("error", "other", "precedent needs `term | what a decision would settle`", at.line)
                continue
            art.hooks.append({"term": f[0], "settles": f[1]})
        elif k == "formal":
            art.formal += (("\n" if art.formal else "") + at.value.strip("\n"))
        elif k == "note":
            art.notes.append(at.value.strip())
    # coverage inside the article: every text-bearing live unit must be given
    for u, r in sub.items():
        if r["deleted"] or u in seen or not r["text"].strip():
            continue
        bad("error", "coverage", f"unit {cu.short(u)} has text but no `unit:` line")
    if not art.readings:
        bad("error", "other", "no reading: every article needs at least one `reading:` (no silent reading)")
    if art.formal:
        code = strip_lean(art.formal)
        for m in FORBIDDEN.finditer(code):
            bad("error", "other", f"`formal` may not contain `{m.group(0)}`")
        if re.search(r"[\u3131-\u318e\uac00-\ud7a3]", code):
            bad("error", "other", "`formal` has Korean identifiers: use the English names of the vocabulary registry")
    return art
