# SPDX-License-Identifier: Apache-2.0
"""Two Lean versions of one symbol group, from a sym document (sym/SPEC.md).

pure    the declarations only: no comments (except the header block naming law and corpus pin) and ASCII
        Lean-style identifiers (Revised Romanization; shared thematic roles have English aliases in Sym.lean).
human   derived from pure by substitution: identifiers back to the «Korean terms», plus `--|` comment lines
        (law name, source unit, the sentence before and after clause splitting, one note per slot).
`human_to_pure` reverses the derivation exactly. `conversion.json` is the <<term>> ↔ identifier table and
`index.json` maps declarations to articles and line ranges (docs/contracts/export.md). Files of a group go to
laws/<sym_group>/lean/.

  python -m lawlean.leangen.emit --sym sym/examples/L011357.sym.json [--out DIR]   # default: out/runs/<run_id>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lawlean.corpus.slots import clauses, sentences
from lawlean.lean.quantity import SLOT
from lawlean.lean.symir import Emitter as _PlainEmitter, full_id, tokenize

from .header import header_lines, law_meta
from .typed import TypedEmitter as Emitter
from .source import article_of, chain, load_units, units_path

CORE_IDENTS = {"행위자": "Actor", "상대방": "Recipient", "대상": "Object", "내용": "Content"}
RESERVED = {"World", "Entity", "Prop", "Type", "Sort", "Nat", "True", "False", "Sym", "OT", "NormB", "SanctionB",
            "Deeming", "Delegated", "Unit", "Lawlean", "String", "Uid", "Pred", "Rel", "Norm", "Modality"}
MARK = "--| "
_CHO = "g kk n d tt r m b pp s ss _ j jj ch k t p h".split()
_JUNG = "a ae ya yae eo e yeo ye o wa wae oe yo u wo we wi yu eu ui i".split()
_JONG = "_ k k k n n n t l k m l l l p l m p p t t ng t t k t p t".split()
_STR_OR = r'"(?:\\.|[^"\\])*"'
_GUILLEMET = re.compile(rf"{_STR_OR}|«([^»]*)»")
_WORD = re.compile(rf"{_STR_OR}|[A-Za-z_][A-Za-z0-9_']*")
_COMMENT = re.compile(rf"{_STR_OR}|/-|--[^\n]*")


def romanize(text: str) -> str:
    out = []
    for word in re.split(r"[^0-9A-Za-z가-힣]+", text):
        r = ""
        for ch in word:
            n = ord(ch) - 0xAC00
            if 0 <= n < 11172:
                r += (_CHO[n // 588] + _JUNG[n % 588 // 28] + _JONG[n % 28]).replace("_", "")
            else:
                r += ch
        out.append(r[:1].upper() + r[1:])
    s = "".join(out)
    return s if s[:1].isalpha() else "T" + s


def identifiers(terms) -> dict[str, str]:
    """term → unique ASCII identifier; deterministic (terms are taken in code point order)."""
    out, used = {}, set(RESERVED) | set(CORE_IDENTS.values())
    for term in sorted(set(terms)):
        if term in CORE_IDENTS:
            out[term] = CORE_IDENTS[term]
            continue
        base = ident = romanize(term.replace(SLOT, " Q "))      # 임기□ → ImgiQ: the slot of a value
        n = 2
        while ident in used:
            ident, n = f"{base}_{n}", n + 1
        used.add(ident)
        out[term] = ident
    return out


def strip_comments(lean: str) -> str:
    """Remove `--` and nested `/- -/` comments (not inside strings), then collapse blank lines."""
    out, i = [], 0
    while True:
        m = _COMMENT.search(lean, i)
        if not m:
            out.append(lean[i:])
            break
        tok = m.group()
        if tok.startswith('"'):
            out.append(lean[i:m.end()])
            i = m.end()
            continue
        out.append(lean[i:m.start()])
        i = m.end()
        if tok == "/-":
            depth = 1
            while depth:
                n = re.compile(r"/-|-/").search(lean, i)
                if not n:
                    raise ValueError("unterminated block comment")
                depth += 1 if n.group() == "/-" else -1
                i = n.end()
    text = "\n".join(line.rstrip() for line in "".join(out).split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip("\n") + "\n"


def to_ascii(lean: str, ident: dict[str, str]) -> str:
    return _GUILLEMET.sub(lambda m: ident[m[1]] if m[1] is not None else m[0], lean)


def to_korean(lean: str, term: dict[str, str]) -> str:
    return _WORD.sub(lambda m: f"«{term[m[0]]}»" if m[0] in term else m[0], lean)


def table(conversion: dict) -> dict[str, str]:
    """conversion.json → identifier → term."""
    return {e["ident"]: e["term"][2:-2] for e in conversion["entries"]}


def human_to_pure(human: str, conversion: dict) -> str:
    kept = "".join(l for l in human.splitlines(True) if not l.lstrip().startswith(MARK.strip()))
    return to_ascii(kept, {t: i for i, t in table(conversion).items()})


# ---- comments of the human version ----
def _one(text: str) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def _source_notes(units: dict, src: str) -> list[str]:
    out = [f"원문 {u['label_ko']}: {_one(u['text'])}" for u in chain(units, src) if u.get("text")]
    unit = units.get(src)
    if unit and unit.get("text"):
        parts = [c for s in sentences(unit["text"]) for c in clauses(s)]
        if len(parts) > 1:
            out.append("문장 분리 전: " + _one(unit["text"]))
            out += [f"문장 분리 후 {n}: {_one(p)}" for n, p in enumerate(parts, 1)]
    return out


class _Notes:
    """Comment lines per declaration name and per (declaration, field)."""

    def __init__(self, doc: dict, units: dict):
        self.vocab = {v["name"]: v for v in doc["vocab"]}
        self.units = units
        self.decl: dict[str, list[str]] = {}
        self.field: dict[tuple[str, str], str] = {}
        self.meta: dict[str, dict] = {}

    def symbols(self, formula: str) -> str:
        seen = []
        for tok in tokenize(formula):
            v = self.vocab.get(tok)
            if v and tok not in seen:
                seen.append(tok)
        return ", ".join(f"{s} ({_one(g)})" if (g := self.vocab[s].get("gloss") or self.vocab[s].get("phrase")) else s
                         for s in seen) or "-"

    def add(self, name: str, src: str, head: str, extra=(), norm_id: str = ""):
        law = law_meta(src.split(".")[0])["name"]
        self.decl[name] = [f"{law} · {src} · {head}", *extra, *_source_notes(self.units, src)]
        self.meta[name] = {"article": article_of(src), **({"norm_id": norm_id} if norm_id else {})}


def _collect_notes(doc: dict, em: _PlainEmitter, units: dict) -> _Notes:
    notes = _Notes(doc, units)
    labels = {"subject": "주체", "cond": "조건", "act": "행위", "exempt": "면제", "alt": "대체 이행",
              "trigger": "부과 요건", "who": "간주 대상"}
    items = [("norms", n, f"규범 {n.get('slot', '')} ({n.get('kind')})") for n in doc.get("norms", [])]
    items += [("sanctions", s, f"{s.get('sort')} ({'필수' if s.get('mandatory') else '재량'}, {s.get('imposer')})")
              for s in doc.get("sanctions", [])]
    items += [("deemings", d, f"간주 «{d.get('as')}»") for d in doc.get("deemings", [])]
    for _, x, head in items:
        name = em.own(x).replace("«", "").replace("»", "")
        extra = [_one(x[k]) for k in ("note", "trigger_note") if x.get(k)]
        notes.add(name, full_id(x, em.law) if not x.get("src") else x["src"], head, extra, x["id"])
        for key, label in labels.items():
            if x.get(key):
                notes.field[name, key] = f"{label}: {notes.symbols(x[key])}"
    for v in doc["vocab"]:
        if v["kind"] == "def" and v.get("src"):
            notes.add(v["name"], v["src"], f"정의 «{v['name']}»")
    return notes


_DECL = re.compile(r"^(?:def|opaque|theorem) (\S+)")


def _decl_name(line: str, term: dict[str, str]) -> str | None:
    m = _DECL.match(line)
    if not m:
        return None
    return term.get(m[1]) or ".".join(term.get(c, c) for c in m[1].split("."))


def _annotate(korean: str, notes: _Notes) -> str:
    out, cur = [], None
    for line in korean.split("\n"):
        m = _DECL.match(line)
        if m:
            cur = m[1].replace("«", "").replace("»", "")
            out += [MARK + t for t in notes.decl.get(cur, [])]
        elif not line.startswith(" "):
            cur = None
        f = re.match(r"(\s+)(\w+) :=", line)
        if f and (cur, f[2]) in notes.field:
            out.append(f[1] + MARK + notes.field[cur, f[2]])
        out.append(line)
    return "\n".join(out)


def _ranges(text: str, term: dict[str, str]) -> dict[str, tuple[int, int]]:
    """declaration name → 1-based inclusive line range, including its comment lines."""
    out, lines, i = {}, text.split("\n"), 0
    while i < len(lines):
        name = _decl_name(lines[i].replace("«", "").replace("»", ""), term)
        if name:
            start = i
            while start and lines[start - 1].startswith(MARK.strip()):
                start -= 1
            end = i
            while end + 1 < len(lines) and lines[end + 1].startswith(" "):
                end += 1
            out[name] = (start + 1, end + 1)
            i = end
        i += 1
    return out


def emit_group(doc: dict, units: dict | None = None, autofix: bool = False, emitter: type = Emitter,
               quantity_args: dict | None = None) -> dict:
    """{'group', 'pure', 'human', 'conversion', 'index', 'quantities'} for one sym document. Article references in
    symbol names become Uid values when the units of the laws are known (checked to exist)."""
    items = [x for k in ("norms", "sanctions", "deemings") for x in doc.get(k) or []]
    laws = [doc["law"]] + sorted({full_id(x, doc["law"]).split(".")[0] for x in items} - {doc["law"]})
    units = load_units(laws) if units is None else units
    texts = {u: r["text"] for u, r in (units or {}).items() if r.get("text")}
    em = emitter(doc, autofix=autofix, uids=set(units) if units else None, texts=texts,
                 **(quantity_args or {}))
    generated = em.emit()
    laws = em.laws()
    code = strip_comments(generated)
    ident = identifiers(m[1] for m in _GUILLEMET.finditer(code) if m[1] is not None)
    term = {i: t for t, i in ident.items()}
    pure = "\n".join(header_lines(laws)) + "\n" + to_ascii(code, ident)
    conversion = {"schema": "lawlean.conversion/v1",
                  "entries": [{"ident": ident[t], "term": f"<<{t}>>"} for t in sorted(ident)]}
    notes = _collect_notes(doc, em, units)
    human = _annotate(to_korean(pure, term), notes)
    if human_to_pure(human, conversion) != pure:
        raise ValueError("human version does not reverse to the pure version")

    base = f"laws/{doc['law']}/lean/"
    ns = f"Lawlean.Sym.L{doc['law'].lstrip('L')}."
    rp, rh = _ranges(pure, term), _ranges(human, term)
    decls = [{"name": ns + name, **meta,
              "pure": {"file": base + "pure.lean", "start": rp[name][0], "end": rp[name][1]},
              "human": {"file": base + "human.lean", "start": rh[name][0], "end": rh[name][1]}}
             for name, meta in sorted(notes.meta.items()) if name in rp]
    by_owner = getattr(em, "by_owner", {})
    for d in decls:
        if by_owner.get(d.get("norm_id")):
            d["fixes"] = dict(sorted(by_owner[d["norm_id"]].items()))
    return {"group": doc["law"], "pure": pure, "human": human, "conversion": conversion,
            "index": {"schema": "lawlean.lean_index/v1", "decls": decls},
            "quantities": {"schema": "lawlean.quantities/v1", "counts": dict(getattr(em, "qcount", {})),
                           "uses": getattr(em, "quses", []), "sanctions": getattr(em, "qsanctions", [])}}


def write_group(res: dict, out: Path) -> list[tuple[Path, str]]:
    from .runmeta import write_text
    base = out / "laws" / res["group"] / "lean"
    js = lambda o: json.dumps(o, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    return [(write_text(base / "pure.lean", res["pure"]), "lean_pure"),
            (write_text(base / "human.lean", res["human"]), "lean_human"),
            (write_text(base / "conversion.json", js(res["conversion"])), "lean_conversion"),
            (write_text(base / "index.json", js(res["index"])), "lean_index")]


def main(argv=None) -> int:
    from .runmeta import Run
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sym", required=True, nargs="+", help="sym document(s), one per symbol group")
    ap.add_argument("--out", help="run directory (default: out/runs/<run_id>)")
    ap.add_argument("--autofix", action="store_true")
    a = ap.parse_args(argv)
    run = Run("lean_emit", a.out)
    outputs, inputs = [], [Path(p) for p in a.sym]
    for p in inputs:
        res = emit_group(json.loads(p.read_text(encoding="utf-8")), autofix=a.autofix)
        outputs += write_group(res, run.dir)
    if units_path():
        inputs.append(units_path())
    run.finish(inputs, outputs, {"autofix": a.autofix}, {"unit": "law", "total": len(a.sym), "ok": len(a.sym)})
    print(run.dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
