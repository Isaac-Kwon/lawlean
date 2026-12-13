# SPDX-License-Identifier: Apache-2.0
"""The lines of the generated Lean where each symbol is declared and used (export.md §5, lean/index.json
`symbols`). Read off the emitter's result with its own conversion table, so it follows whatever identifiers the
emitter writes: `pure.lean` spells a symbol with the table's identifier, `human.lean` with «term»."""
from __future__ import annotations

import re

_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|«([^»]*)»|[\w\']+')
_FIELD = re.compile(r"\s*(\w+) :=")
_DECLARES = re.compile(r"(?:noncomputable )?(?:opaque|def|abbrev|structure|axiom) (?:«([^»]*)»|([\w']+))")


def _code(lines: list[str], first: int, last: int) -> list[tuple[int, str]]:
    """(1-based line number, text) of the code lines in the range, block and line comments left out."""
    out, depth = [], 0
    for n in range(first, last + 1):
        line = lines[n - 1]
        depth += line.count("/-")
        if not depth and line.strip() and not line.lstrip().startswith("--"):
            out.append((n, line))
        depth = max(0, depth - line.count("-/"))
    return out


def symbols(result: dict, quoted: dict[str, str], typed: dict[str, set] | None = None) -> dict[str, dict]:
    """term -> {"decl": "<pure line> <human line>", "uses": ["<item> <field> <pure line> <human line>", …]}.

    One string per place, so the indented index stays small; the field is "-" when the line starts none. `item` is
    the norm, sanction or deeming id (or the definition's name); `quoted` maps the phrase of an
    open-textured symbol, which the code quotes instead of naming, to its name. `typed` maps a symbol name whose
    number became a value to the (item, Lean expression) written for it: the code no longer spells that name, so its
    lines are those holding the expression, and its declaration that of the predicate over values, if any."""
    idents = {e["ident"]: e["term"][2:-2] for e in result["conversion"]["entries"]}
    pure, human = result["pure"].split("\n"), result["human"].split("\n")

    def declarations(lines: list[str]) -> dict[str, int]:
        out: dict[str, int] = {}
        for n, line in enumerate(lines, 1):
            m = _DECLARES.match(line)
            if m:
                term = m[1] if m[1] is not None else idents.get(m[2])
                if term is not None:
                    out.setdefault(term, n)
        return out

    in_pure, in_human = declarations(pure), declarations(human)
    out: dict[str, dict] = {t: {"decl": f"{in_pure[t]} {in_human[t]}", "uses": []}
                            for t in sorted(in_pure) if t in in_human and t in set(idents.values())}
    written: dict[str, list] = {}  # item -> [(expression, name)]
    for name, places in sorted((typed or {}).items()):
        for owner, expression in sorted(places):
            written.setdefault(owner.removeprefix("def:"), []).append((expression, name))
            stem = expression.startswith("(«") and expression[2:].partition("»")[0]
            if stem and stem in in_pure and stem in in_human:
                out.setdefault(name, {"uses": []})["decl"] = f"{in_pure[stem]} {in_human[stem]}"
    for d in result["index"]["decls"]:
        a = _code(pure, d["pure"]["start"], d["pure"]["end"])
        b = _code(human, d["human"]["start"], d["human"]["end"])
        if len(a) != len(b):
            continue  # the two versions do not pair line by line: say nothing rather than point wrong
        item = d.get("norm_id") or d["name"].rpartition(".")[2]
        for (n, line), (m, readable) in zip(a[1:], b[1:]):  # the first line is the declaration's own head
            found = {name for expression, name in written.get(item, ()) if expression in readable}
            for tok in _TOKEN.finditer(line):
                text = tok.group()
                if text.startswith('"'):
                    term = quoted.get(text[1:-1])
                else:
                    term = tok[1] if tok[1] is not None else idents.get(text)
                if term is not None:
                    found.add(term)
            field = _FIELD.match(line)
            for term in sorted(found):
                out.setdefault(term, {"uses": []})["uses"].append(f"{item} {field[1] if field else '-'} {n} {m}")
    return {t: out[t] for t in sorted(out)}
