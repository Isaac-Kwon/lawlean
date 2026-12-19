# SPDX-License-Identifier: Apache-2.0
"""A Korean reading of every declaration of a Lean file (generated or hand-written), with its source text.

Readable kinds: NormB / Norm, definitions over Pred (`def x : Pred := fun w x => …` and aliases), SanctionB, Deeming,
Delegated, `opaque` (a primitive concept the statute does not define). Every other kind is listed as unreadable:
theorem, example, structure, inductive, instance, abbrev, axiom, class, and a `def` of another type.
The reading follows the Lean, also where the Lean is wrong; it never adds wording.
"""
from __future__ import annotations

import re

from lawlean.leangen import backtranslate as B
from lawlean.leangen.emit import strip_comments

from . import quantity as Q
from .particles import has_final, wa

KINDS = ("norm", "definition", "alias", "sanction", "deeming", "delegation", "primitive")
_HEAD = re.compile(r"(?m)^(def|opaque|theorem|lemma|abbrev|structure|inductive|instance|example|axiom|class)\b")
_LAW = re.compile(r'@\[law "([^"]+)"\]')


def _blocks(text: str):
    """(kind keyword, header line, full text, comment lines, doc comment) per top-level declaration."""
    lines = text.split("\n")
    heads = [i for i, l in enumerate(lines) if _HEAD.match(l)]
    for n, i in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        body = [lines[i]]
        for l in lines[i + 1:end]:
            if l and not l[0].isspace():
                break
            body.append(l)
        before, j = [], i - 1
        while j >= 0 and (lines[j].startswith("--|") or lines[j].strip() == ""):
            if lines[j].strip():
                before.insert(0, lines[j][3:].strip())
            elif before:
                break
            j -= 1
        doc = ""
        if j >= 0 and lines[j].rstrip().endswith("-/"):
            k = j
            while k >= 0 and not lines[k].lstrip().startswith("/--"):
                k -= 1
            doc = " ".join(l.strip() for l in lines[k:j + 1]).removeprefix("/--").removesuffix("-/").strip() if k >= 0 else ""
        yield _HEAD.match(lines[i])[1], lines[i], "\n".join(body).rstrip(), before, doc


def _name(head: str) -> str:
    m = re.match(r"\w+\s+(«[^»]*»(?:\.«[^»]*»)*|[^\s:]+)", head)
    return B._bare(m[1]) if m else head


def _source(doc: str, before: list[str], body: str, units: dict | None) -> tuple[str, str]:
    """(source uid or '', source text if recoverable)."""
    m = _LAW.search(doc) or re.search(r'src := "([^"]+)"', body)
    uid = m[1] if m else ""
    notes = [b for b in before if b.startswith("원문")]
    if notes:
        return uid, " / ".join(notes)
    if units and uid in units and units[uid].get("text"):
        return uid, re.sub(r"\s+", " ", units[uid]["text"]).strip()
    return uid, _LAW.sub("", doc).strip()


def _reading(kw: str, head: str, body: str, lexicon) -> tuple[str, str, list[str]]:
    """(kind label, Korean reading, unreadable reasons)."""
    name = _name(head)
    if kw == "opaque":
        return "primitive", f"「{name}」은(는) 법령이 정의하지 않은 기본 개념으로 둠", []
    if kw != "def":
        return "unreadable", "", [f"{kw}"]
    typ = re.match(r"def\s+\S+\s*:\s*(.*?)\s*:=", body.replace("\n", " "))
    typ = typ[1] if typ else ""
    typ = re.sub(r"^(?:Lawlean\.)?(?:Sym\.)?", "", typ)
    if re.match(r"(NormB\b|Norm$)", typ):
        norms = B.parse_lean(body + "\n")
        if not norms:
            return "unreadable", "", ["norm declaration not recognised"]
        bt = B.back_translate(norms[0], lexicon)
        return "norm", bt["text"], bt["unreadable"]
    if typ == "SanctionB":
        return "sanction", _sanction(body), []
    if typ == "Deeming":
        return "deeming", _deeming(body), []
    if typ.startswith("Delegated"):
        ins = re.search(r'instrument := "([^"]*)"', body)
        what = re.search(r'what := "([^"]*)"', body)
        return "delegation", f"{(ins[1] if ins else '하위 법령')}으로 정하는 사항에 위임함: {what[1] if what else ''}".strip(), []
    if typ == "Pred" or typ.endswith("Prop"):
        alias = re.match(r"def\s+\S+\s*:\s*Pred\s*:=\s*(«[^»]*»|\S+)\s*$", body.strip())
        if alias:
            return "alias", f"「{name}」은(는) " + wa(f"「{B._bare(alias[1])}」") + " 같음", []
        f = re.search(r":=\s*(fun w (?:\([^)]*\)|\S+) =>.*)", Q.compact(strip_comments(body)), re.S)
        if not f:
            return "unreadable", "", ["definition body not recognised"]
        m = re.match(r"fun w (\([^)]*\)|\S+) =>(.*)", f[1], re.S)
        parser = B._Expr(m[2])
        try:
            tree = parser.expr()
            if parser.peek() is not None:
                raise ValueError("trailing tokens")
        except (ValueError, IndexError) as exc:
            return "unreadable", "", [f"definition: {exc}"]
        norm = {"name": name, "src": "", "kind": "definition", "vars": re.findall(r"[^\s(),]+", m[1]),
                "fields": {"cond": B._expand(tree, {})}}
        n = B._Norm(norm, lexicon)
        return "definition", f"「{name}」{'이란' if has_final(name) else '란'} {n.say(tree)}", n.unreadable
    return "unreadable", "", [f"def of type {typ or '?'}"]


def _sanction(body: str) -> str:
    g = lambda k: (re.search(rf'{k} := "([^"]*)"', body) or [0, ""])[1]
    mand = re.search(r"mandatory := (true|false)", body)
    caps = [f"{k} {Q.value_ko(v)}" for k, v in re.findall(r'\("([^"]*)",\s*(VAL\[[^\n]*?\])\)', Q.compact(body))]
    text = f"{g('imposer')}이 {g('sort')}을 " + ("반드시 부과함" if mand and mand[1] == "true" else "부과할 수 있음")
    return text + (f" (상한: {', '.join(caps)})" if caps else "")


def _deeming(body: str) -> str:
    scope = [Q.uid_ko(u) for u in re.findall(r'"([^"]+)"', (re.search(r"scopeUids := \[([^\]]*)\]", body) or [0, ""])[1])]
    penal = "scopeAllPenal := true" in body
    where = ", ".join(scope + (["모든 법률의 벌칙 조문"] if penal else []))
    return f"{where}을 적용할 때에 한하여 간주 대상으로 봄" if where else "범위가 지정되지 않은 간주"


def read_declarations(text: str, units: dict | None = None, lexicon: dict | None = None) -> list[dict]:
    out = []
    for kw, head, body, before, doc in _blocks(text):
        kind, ko, why = _reading(kw, head, body, lexicon)
        uid, src_text = _source(doc, before, body, units)
        out.append({"name": _name(head), "decl": kw, "kind": kind, "src": uid, "source_text": src_text,
                    "reading_ko": re.sub(r"\s+", " ", ko).strip(), "unreadable": why})
    return out


def kind_table(rows: list[dict]) -> dict[str, dict]:
    """{kind: {'declarations': n, 'unreadable': n}}: how much of a file could be read."""
    out: dict[str, dict] = {}
    for r in rows:
        k = r["kind"] if r["kind"] != "unreadable" else f"unreadable:{r['decl']}"
        e = out.setdefault(k, {"declarations": 0, "with_unreadable_part": 0})
        e["declarations"] += 1
        e["with_unreadable_part"] += bool(r["unreadable"]) and r["kind"] != "unreadable"
    return dict(sorted(out.items()))


def norm_readings(result: dict, lexicon: dict | None = None) -> dict[str, str]:
    """norm id → Korean reading for one `emit_group` result (pure Lean + conversion + index)."""
    from lawlean.leangen.emit import table, to_korean
    text = to_korean(result["pure"], table(result["conversion"]))
    by_name = {}
    for d in result["index"]["decls"]:
        if d.get("norm_id"):
            by_name[d["name"]] = d["norm_id"]
    out = {}
    for norm in B.parse_lean(text):
        nid = next((i for n, i in by_name.items() if n.endswith("." + norm["name"])), None)
        if nid:
            out[nid] = B.back_translate(norm, lexicon)["text"]
    return out
