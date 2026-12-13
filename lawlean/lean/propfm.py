# SPDX-License-Identifier: Apache-2.0
"""Propositional skeletons of sym formulas (mirror of `Lawlean.Check.Fm` in lean/Lawlean/Check.lean).

Every atom `P(x, y)`, every reference `@breach[N](x)`, every equality and every quantified subformula becomes a
propositional variable; identical text → identical variable. A model of the real formula gives a truth value to
each of those, so **an unsatisfiable skeleton means an unsatisfiable formula** (sound for "dead condition",
"impossible duty"). A satisfiable skeleton proves nothing.

Two abstractions:
  full   atoms keep their arguments, quantified parts are alpha-normalised (one norm at a time)
  names  atoms keep only the predicate name (for comparing two norms whose variables differ, N4/N5)

Skeleton = nested tuples: ("tt",) ("ff",) ("atom", i) ("neg", a) ("and", a, b) ("or", a, b) ("imp", a, b) ("iff", a, b)

기호 IR 식을 명제 골격으로 줄인다. 골격이 충족 불가능하면 원래 식도 충족 불가능하다 (반대는 성립하지 않음).
"""
from __future__ import annotations

from lawlean.lean.symir import Parser

MAX_WIDTH = 16          # Lean Fm.maxWidth
TT, FF = ("tt",), ("ff",)


class Atoms:
    def __init__(self) -> None:
        self.index: dict[str, int] = {}

    def __call__(self, key: str) -> tuple:
        if key not in self.index:
            self.index[key] = len(self.index)
        return ("atom", self.index[key])


def parse(text: str | None):
    if not text or not str(text).strip():
        return None
    return Parser(str(text)).parse()


def canon(node, ren: dict | None = None, names: bool = False, depth: list | None = None) -> str:
    """Canonical text with bound variables renamed in order (b0, b1 …) and free variables through `ren`."""
    ren = dict(ren or {})
    depth = depth if depth is not None else [0]
    k = node[0]
    if k in ("⊤", "⊥"):
        return k
    if k == "¬":
        return "¬" + canon(node[1], ren, names, depth)
    if k in ("∧", "∨"):
        parts = [canon(x, ren, names, depth) for x in node[1] if x[0] != "fix"]
        return "(" + f" {k} ".join(parts) + ")"
    if k in ("→", "↔"):
        return f"({canon(node[1], ren, names, depth)} {k} {canon(node[2], ren, names, depth)})"
    if k in ("∀", "∃"):
        for v in node[1]:
            ren[v] = f"b{depth[0]}"
            depth[0] += 1
        return f"{k}{','.join(ren[v] for v in node[1])}.{canon(node[2], ren, names, depth)}"
    if k == "eq":
        _, op, a, b = node
        return op if names else f"{ren.get(a, a)}{op}{ren.get(b, b)}"
    if k == "atom":
        _, name, args = node
        return name if names else f"{name}({','.join(ren.get(a, a) for a in args)})"
    if k == "ref":
        _, kind, ref, args = node
        return f"@{kind}[{ref}]" if names else f"@{kind}[{ref}]({','.join(ren.get(a, a) for a in args)})"
    raise ValueError(f"bad node {node!r}")


def skel(node, atoms: Atoms, names: bool = False, ren: dict | None = None) -> tuple:
    if node is None:
        return FF
    k = node[0]
    if k == "⊤":
        return TT
    if k == "⊥":
        return FF
    if k == "¬":
        return ("neg", skel(node[1], atoms, names, ren))
    if k in ("∧", "∨"):
        parts = [skel(x, atoms, names, ren) for x in node[1] if x[0] != "fix"]
        op = "and" if k == "∧" else "or"
        out = parts[0]
        for p in parts[1:]:
            out = (op, out, p)
        return out
    if k in ("→", "↔"):
        return ("imp" if k == "→" else "iff", skel(node[1], atoms, names, ren), skel(node[2], atoms, names, ren))
    if k in ("∀", "∃"):
        # the body on its own table: unsatisfiable body → ∃ is ⊥; valid body → ∀ is ⊤; otherwise one variable
        body = skel(node[2], Atoms(), names)
        if k == "∃" and not sat(body):
            return FF
        if k == "∀" and valid(body):
            return TT
        return atoms(canon(node, ren, names))
    if k == "eq":
        _, op, a, b = node
        if names:
            x = atoms("=")
            return x if op == "=" else ("neg", x)
        r = ren or {}
        a, b = r.get(a, a), r.get(b, b)
        if a == b:
            return TT if op == "=" else FF
        x = atoms("=".join(sorted((a, b))))
        return x if op == "=" else ("neg", x)
    return atoms(canon(node, ren, names))


def evaluate(f: tuple, v) -> bool:
    k = f[0]
    if k == "tt":
        return True
    if k == "ff":
        return False
    if k == "atom":
        return v(f[1])
    if k == "neg":
        return not evaluate(f[1], v)
    a, b = evaluate(f[1], v), None
    if k == "and":
        return a and evaluate(f[2], v)
    if k == "or":
        return a or evaluate(f[2], v)
    b = evaluate(f[2], v)
    return (not a) or b if k == "imp" else a == b


def width(f: tuple) -> int:
    k = f[0]
    if k in ("tt", "ff"):
        return 0
    if k == "atom":
        return f[1] + 1
    return max(width(x) for x in f[1:])


def sat(f: tuple) -> bool:
    """Same contract as Lean `Fm.sat`: wider than MAX_WIDTH → True (not decided)."""
    n = width(f)
    if n > MAX_WIDTH:
        return True
    return any(evaluate(f, lambda i, m=m: bool(m >> i & 1)) for m in range(2 ** n))


def valid(f: tuple) -> bool:
    return not sat(("neg", f))


def compact(*fs: tuple) -> list[tuple]:
    """Renumber the atoms used by `fs` to 0..k-1 (shared numbering), so `width` = number of distinct atoms."""
    used: dict[int, int] = {}

    def walk(f):
        if f[0] == "atom":
            used.setdefault(f[1], len(used))
        for x in f[1:]:
            if isinstance(x, tuple):
                walk(x)

    def ren(f):
        if f[0] == "atom":
            return ("atom", used[f[1]])
        return (f[0],) + tuple(ren(x) if isinstance(x, tuple) else x for x in f[1:])
    for f in fs:
        walk(f)
    return [ren(f) for f in fs]


def to_lean(f: tuple) -> str:
    k = f[0]
    if k in ("tt", "ff"):
        return f".{k}"
    if k == "atom":
        return f"(.atom {f[1]})"
    if k == "neg":
        return f"(.neg {to_lean(f[1])})"
    return f"(.{k} {to_lean(f[1])} {to_lean(f[2])})"
