# SPDX-License-Identifier: Apache-2.0
"""Lean → plain Korean, by templates (no model), and a comparison with the statute text.

Reads Lean declarations of type NormB or Norm: generated files (pure with its conversion.json, or human) and
hand-written ones. Per norm it reports

  recall           share of the source nouns (Kiwi) that appear anywhere in the back-translation
  missing_objects  objects (을/를) of the source clause that the back-translated *act* does not mention;
                   a clause without an object takes the one of an earlier clause of its sentence

Both are review signals, not verdicts: templates paraphrase, and an object can be left out on purpose.

  python -m lawlean.leangen.backtranslate --lean FILE [FILE …] [--conversion conversion.json] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lawlean.nlp.clauses import analyze, kiwi

from .emit import strip_comments, table, to_korean
from .korean import particles as P
from .korean import quantity as Q
from .source import chain, load_units

ROLES = {"행위자": "actor", "상대방": "to", "대상": "obj", "내용": "content"}
MODAL = {"obligation": "하여야 한다", "prohibition": "하여서는 아니 된다", "permission": "할 수 있다",
         "power": "할 수 있다", "right": "할 권리를 가진다"}
GENERIC_OBJECTS = {"사항"}          # "다음 각 호의 사항을": the item text says which
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[∀∃¬∧∨→↔(),:=≠]|(?:«[^»]*»|[^\s«»"∀∃¬∧∨→↔(),:=≠])+')


# ---- Lean text → declarations ----
class _Expr:
    def __init__(self, text: str):
        self.t, self.i = _TOKEN.findall(text), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def eat(self, tok=None):
        cur = self.peek()
        if cur is None or (tok and cur != tok):
            raise ValueError(f"expected {tok or 'a token'}, got {cur!r}")
        self.i += 1
        return cur

    def expr(self):
        if self.peek() in ("∀", "∃"):
            q, names = self.eat(), []
            while self.peek() not in (":", ","):
                names.append(self.eat())
            if self.peek() == ":":
                self.eat(); self.eat()
            self.eat(",")
            return (q, names, self.expr())
        a = self.join("∨", lambda: self.join("∧", self.unary))
        if self.peek() in ("→", "↔"):
            return (self.eat(), a, self.expr())
        return a

    def join(self, op, sub):
        xs = [sub()]
        while self.peek() == op:
            self.eat(); xs.append(sub())
        return xs[0] if len(xs) == 1 else (op, xs)

    def unary(self):
        p = self.peek()
        if p == "¬":
            self.eat()
            return ("¬", self.unary())
        if p in ("∀", "∃"):
            return self.expr()
        if p == "(":
            self.eat(); f = self.expr(); self.eat(")")
            return f
        head = self.eat()
        if head in ("True", "False"):
            return ("⊤",) if head == "True" else ("⊥",)
        if self.peek() in ("=", "≠"):
            return ("eq", self.eat(), head, self.eat())
        args = []
        while self.peek() not in (None, ")", "∧", "∨", "→", "↔", ",", "="):
            if self.peek() == "(":          # tuple argument of NormB.violatedBy / unlicensed
                self.eat()
                while self.peek() != ")":
                    a = self.eat()
                    if a != ",":
                        args.append(a)
                self.eat(")")
            else:
                args.append(self.eat())
        return _atom(head, args)


def _bare(name: str) -> str:
    return name.replace("«", "").replace("»", "")


def _atom(head: str, args: list[str]):
    name = _bare(head)
    if name.endswith(("NormB.violatedBy", "NormB.unlicensed")):
        return ("ref", name.rsplit(".", 1)[1], args[0], args[2:])
    if name.endswith(".trigger"):
        return ("ref", "trigger", name[:-8], args[1:])
    if name == "Quantity.span":
        return ("qspan", args[0].lstrip("."), args[1], args[3:])
    if name == "Quantity.lead":
        return ("qlead", args[0], args[2:])
    if name == "Quantity.shareIs":
        return ("qshare", args[0].lstrip("."), args[1].lstrip("."), args[2], args[3], args[5:])
    if name == "Quantity.ageIs":
        return ("qage", args[0].lstrip("."), args[1], args[3:])
    if name == "Quantity.denotes":
        return ("qval", args[2], args[1])
    if name in ("OT.evaluative", "Sym.evaluative2"):
        return ("ot", args[0].strip('"'), args[3:])
    if name in ("Sym.timely", "OT.timely"):
        return ("timely", args[0].strip('"'), args[3:])
    name = name.removeprefix("Sym.")
    return ("atom", name, args[1:] if args[:1] == ["w"] else args)


def parse_lean(text: str) -> list[dict]:
    """NormB / Norm declarations: {name, src, kind, vars, fields: {subject, cond, act, exempt, alt}}."""
    text = Q.compact(strip_comments(re.sub(r"(?m)^[ \t]*--[^\n]*\n", "", text)))   # no blank line inside a declaration
    alias = {_bare(a): _bare(b) for a, b in re.findall(r"^def (\S+) : Pred := («[^»]*»)\s*$", text, re.M)}
    out = []
    for m in re.finditer(r"^def (\S+) : (?:(?:Lawlean\.)?(?:Sym\.)?NormB\b[^\n]*|Norm) :=\n((?:[ \t]+\S[^\n]*(?:\n|$))+)", text, re.M):
        body = m[2].strip().removeprefix("{").removesuffix("}")
        parts = re.split(r"(?:^|\n)\s*(src|kind|tier|subject|cond|act|exempt|exc|alt|overrides|excRefs|jurisdiction) := ",
                         " " + body.strip())
        fields = dict(zip(parts[1::2], (p.strip() for p in parts[2::2])))
        norm = {"name": _bare(m[1]), "src": fields.get("src", '""').strip('"'),
                "kind": fields.get("kind", ".declaration").lstrip("."), "vars": [], "fields": {}}
        norm["overrides"] = re.findall(r'"([^"]+)"', fields.get("overrides", ""))
        for key in ("subject", "cond", "act", "exempt", "exc", "alt"):
            value = fields.get(key)
            if not value:
                continue
            f = re.match(r"fun w (\([^)]*\)|\S+) =>(.*)", value, re.S)
            if f:
                names = re.findall(r"[^\s(),]+", f[1])
                parser = _Expr(f[2])
                try:
                    tree = parser.expr()
                    if parser.peek() is not None:
                        raise ValueError(f"trailing {parser.peek()!r}")
                except (ValueError, IndexError) as exc:        # keep the norm; mark the field
                    tree = ("unreadable", f"{key}: {exc}")
            else:                           # a bare predicate, applied to the subject
                names, tree = ["x"], ("atom", _bare(value), ["x"])
            norm["vars"] = norm["vars"] or names
            norm["fields"]["exempt" if key == "exc" else key] = _expand(tree, alias)
        out.append(norm)
    return out


def _expand(t, alias):
    if isinstance(t, tuple) and t[0] == "unreadable":
        return t
    if isinstance(t, tuple) and t[0] == "atom":
        name = t[1]
        while name in alias:
            name = alias[name]
        return ("atom", name, t[2])
    if isinstance(t, tuple):
        return tuple(_expand(x, alias) if isinstance(x, (tuple, list)) else x for x in t)
    return [_expand(x, alias) if isinstance(x, (tuple, list)) else x for x in t]


# ---- declarations → Korean ----
josa = P.josa


def _walk(t):
    if isinstance(t, tuple):
        yield t
    if isinstance(t, (tuple, list)):
        for x in t:
            if isinstance(x, (tuple, list)):
                yield from _walk(x)


class _Norm:
    def __init__(self, norm: dict, lexicon: dict | None = None):
        self.norm = norm
        self.lex = lexicon or {}
        self.unreadable: list[str] = []
        atoms = [a for f in norm["fields"].values() for a in _walk(f) if a[0] == "atom"]
        self.events = {a[2][0] for a in atoms if a[1] in ROLES and a[2]}
        self.noun: dict[str, str] = {}
        for unary in (True, False):         # sort predicates first, then relations naming their first argument
            for _, name, args in atoms:
                if name not in ROLES and args and (len(args) == 1) == unary and args[0] not in self.events:
                    self.noun.setdefault(args[0], name)

    def mark(self, why: str) -> str:
        """A construct this reading cannot verbalise: marked in the text, never paraphrased."""
        self.unreadable.append(why)
        return f"⟦읽을 수 없음: {why}⟧"

    def word(self, name: str) -> str:
        return self.lex.get(name, name)

    def var(self, v: str) -> str:
        return self.word(self.noun[v]) if v in self.noun else "그것"

    def event(self, e: str, atoms: list, ending: str) -> str:
        """One event variable with its roles, as a clause ending in `ending` ("" → "함")."""
        verb, roles, rest = "행위", {}, []
        for _, name, args in (a for a in atoms if a[0] == "atom"):
            if name in ROLES and args[0] == e:
                roles.setdefault(ROLES[name], self.var(args[1]) if args[1] not in self.events else "그 사건")
            elif args == [e]:
                verb = self.word(name)
            elif e in args:
                rest.append(f"{name}: {', '.join(self.var(a) for a in args if a != e)}")
        words = []
        if "actor" in roles:
            words.append(josa(roles["actor"], "이", "가"))
        if "to" in roles:
            words.append(roles["to"] + "에게")
        words += [josa(roles[k], "을", "를") for k in ("obj", "content") if k in roles]
        light = verb.endswith(("림", "조치", "행위"))           # "알림을 하여야", but "수집하여야"
        words.append(f"{josa(verb, '을', '를')} {ending or '함'}" if light else verb + (ending or "함"))
        return " ".join(words) + (f" ({'; '.join(rest)})" if rest else "")

    def say(self, t, ending: str = "") -> str:
        """Formula → Korean. `ending` is the modal ending for the event of an act."""
        k = t[0]
        if k in ("∀", "∃"):
            body, names = t[2], t[1]
            while body[0] == k:
                names, body = names + body[1], body[2]
            events = [v for v in names if v in self.events]
            if k == "∀" and body[0] == "→":
                cond = [a for a in _walk(body[1]) if a[0] == "atom"]
                who = " ".join(self.var(v) for v in names) or (self.word(cond[0][1]) if cond else "대상")
                return f"모든 {who}에 대하여 {self.say(body[2], ending)}"
            if k == "∃" and events:
                atoms = list(body[1]) if body[0] == "∧" else [body]
                about = lambda a: a[0] == "atom" and any(e in a[2] for e in events) or a[0] == "timely"
                said = []
                for a in atoms:
                    if a[0] == "timely":
                        said.append(a[1])
                    elif not about(a) and not (a[0] == "atom" and len(a[2]) == 1):
                        said.append(self.say(a))
                said += [self.event(e, atoms, ending if i == len(events) - 1 else "")
                         for i, e in enumerate(events)]
                return " ".join(said)
            return self.say(body, ending)
        if k == "∧":
            xs = list(t[1])
            parts = []
            # events that are norm variables (not bound by ∃): "…가 …을 인지함"
            free = [x[2][0] for x in xs if x[0] == "atom" and x[1] in ROLES and x[2][0] in self.events]
            for e in dict.fromkeys(free):
                mine = [x for x in xs if x[0] == "atom" and x[2] and x[2][0] == e]
                xs = [x for x in xs if x not in mine]
                parts.append(self.event(e, mine, ""))
            # the modal ending goes to the event of the conjunction; without one it follows the whole
            last = max((i for i, x in enumerate(xs) if x[0] == "∃"), default=None)
            parts += [self.say(x, ending if i == last else "") for i, x in enumerate(xs)
                      if not (x[0] == "atom" and len(x[2]) == 1 and self.noun.get(x[2][0]) == x[1])]
            text = " 및 ".join(p for p in parts if p)
            return text + (" " + ending if ending and last is None else "")
        if k == "∨":
            items = [self.say(x, ending) or "해당" for x in t[1]]
            if len(items) > 2 or any(x[0] in ("∧", "∨", "∃", "∀") for x in t[1]):
                return "다음 각 호의 어느 하나(" + "; ".join(f"{n}. {x}" for n, x in enumerate(items, 1)) + ")"
            return "(" + " 또는 ".join(items) + ")"
        if k == "¬":
            inner = t[1]
            if inner[0] == "atom" and len(inner[2]) == 1:
                return self.word(inner[1]) + "에 해당하지 아니함"
            return f"다음에 해당하지 아니함({self.say(inner)})"
        if k == "→":
            return f"{self.say(t[1])}인 경우 {self.say(t[2], ending)}"
        if k == "↔":
            return f"{self.say(t[1])}인 경우에 한하여 {self.say(t[2], ending)}"
        if k == "qspan":
            return "그 사건으로부터 " + (Q.value_ko("VAL[period|" + t[2] + "]") if t[2].startswith("PERIOD")
                                   else t[2]) + {"le": " 이내", "lt": " 미만", "ge": " 경과 후", "gt": " 넘게 경과한 후",
                                                 "eq": " 후"}.get(t[1], "")
        if k == "qlead":
            return "그 사건 " + (Q.value_ko("VAL[period|" + t[1] + "]") if t[1].startswith("PERIOD") else t[1]) + " 전까지"
        if k == "qshare":
            word = {"enrolled": "재적", "present": "출석"}.get(t[2], t[2])
            return f"{word} 구성원 {t[4]}분의 {t[3]}" + {"ge": " 이상", "le": " 이하", "lt": " 미만", "gt": " 초과"}.get(t[1], "")
        if k == "qage":
            return f"만 {t[2]}세 " + Q.CMP.get(t[1], "") if t[1] != "eq" else f"만 {t[2]}세"
        if k == "qval":
            return f"{josa(self.var(t[2]), '은', '는')} {Q.value_ko(t[1])}임"
        if k == "unreadable":
            return self.mark(t[1])
        if k == "⊤":
            return ""
        if k == "⊥":
            return "해당 없음"
        if k == "eq":
            return f"{self.var(t[2])}와 {self.var(t[3])}가 {'같음' if t[1] == '=' else '다름'}"
        if k == "ot":
            return f"「{t[1]}」에 해당함"
        if k == "timely":
            return t[1]
        if k == "ref":
            return {"violatedBy": f"{t[2]} 위반", "unlicensed": f"{t[2]} 의 근거 없는 행위",
                    "trigger": f"{t[2]} 의 부과 요건"}[t[1]]
        name, args = t[1], t[2]
        if len(args) == 1:
            if ending:                      # act given as a bare predicate of the subject: no object at all
                return self.word(name) + ending
            raw, name = name, self.word(name)
            return josa(self.var(args[0]), "이", "가") + f" {name}에 해당함" if self.noun.get(args[0]) != raw else name
        if len(args) == 2 and self.noun.get(args[0]) == name:
            return f"{josa(self.var(args[0]), '은', '는')} {self.var(args[1])}의 {self.word(name)}임"
        if len(args) == 2:
            return f"{josa(self.var(args[0]), '이', '가')} {self.var(args[1])}에 대하여 「{self.word(name)}」에 해당함"
        return f"「{self.word(name)}」({', '.join(self.var(a) for a in args)})"

    def render(self) -> dict:
        f, kind = self.norm["fields"], self.norm["kind"]
        subject = f.get("subject", ("⊤",))
        who = self.word(subject[1]) if subject[0] == "atom" else self.say(subject) or "누구든지"
        act = self.say(f["act"], MODAL.get(kind, "함")) if "act" in f else ""
        cond = self.say(f["cond"]) if "cond" in f else ""
        out = {"subject": who, "cond": cond, "act": act}
        lst = cond.startswith("다음 각 호의 어느 하나(")
        text = josa(who, "은", "는") + ((f" {cond}에 해당하는 경우" if lst else f" ({cond})인 경우") if cond else "") + f" {act}."
        if self.norm.get("overrides"):
            out["overrides"] = [Q.uid_ko(u) for u in self.norm["overrides"]]
            text += f" 이 규정은 {', '.join(out['overrides'])}에 우선하여 적용된다."
        if f.get("exempt", ("⊥",))[0] != "⊥":
            out["exempt"] = self.say(f["exempt"])
            text += f" 다만, {out['exempt']} 인 경우에는 그러하지 아니하다."
        if f.get("alt", ("⊥",))[0] != "⊥":
            out["alt"] = self.say(f["alt"], "함")
            text += f" 다음으로 갈음할 수 있다: {out['alt']}."
        out["text"] = re.sub(r"\s+", " ", text)
        out["unreadable"] = list(self.unreadable)
        return out


def back_translate(norm: dict, lexicon: dict | None = None) -> dict:
    return _Norm(norm, lexicon).render()


# ---- comparison with the source ----
def nouns(text: str) -> list[str]:
    out = []
    for t in kiwi().tokenize(re.sub(r"\([^()]*\)", "", text)):
        if t.tag in ("NNG", "NNP") and t.form not in out and t.form not in ("경우", "각", "호", "때"):
            out.append(t.form)
    return out


def _verbs(tree) -> set[str]:
    return {a[1] for a in _walk(tree) if a[0] == "atom" and len(a[2]) == 1}


def source_objects(units: dict, src: str, act) -> list[str]:
    """Head nouns of the objects of the source clause this act formalises."""
    unit = units.get(src)
    if not unit:
        return []
    item = unit if unit.get("kind") in ("item", "subitem") else None
    text = units[unit["parent"]]["text"] if item and unit.get("parent") in units else unit["text"]
    cls = analyze(text)
    if not cls:
        return []
    verbs = _verbs(act)

    def matches(cl):
        p = cl["predicate"]
        return bool(p) and any(p["noun"] and (v.startswith(p["noun"]) or p["noun"].startswith(v))
                               or not p["noun"] and v[:1] == p["lemma"][:1] for v in verbs)

    chosen = next((i for i, cl in enumerate(cls) if matches(cl)), len(cls) - 1)
    for cl in cls[:chosen + 1][::-1]:
        if cl["s"] != cls[chosen]["s"]:
            break
        heads = [text[c["head_start"]:c["end"]].split()[-1] for c in cl["candidates"] if c["role"] == "object"]
        if heads:
            if item:                        # "… 다음 각 호의 사항을": the object is what the item names
                heads = [nouns(item["text"])[-1] if h in GENERIC_OBJECTS and nouns(item["text"]) else h
                         for h in heads]
            return heads
    return []


def compare(norm: dict, units: dict, lexicon: dict | None = None) -> dict:
    """Recall and missing objects of one norm; with a lexicon the reading, and so the recall, uses its words."""
    bt = back_translate(norm, lexicon)
    texts = [u["text"] for u in chain(units, norm["src"]) if u.get("text")]
    # the article's own 호 carry the grounds listed by "다음 각 호"
    texts += [u["text"] for k, u in sorted(units.items()) if k.startswith(norm["src"] + ".") and u.get("text")]
    expected = nouns(" ".join(texts))
    flat = lambda s: re.sub(r"\s+", "", s)
    found = [n for n in expected if n in flat(bt["text"])]
    # the actor's noun may contain the object's ("개인정보처리자" ⊃ "개인정보"): it does not count
    act = flat(bt["act"] + bt.get("alt", "")).replace(flat(bt["subject"]), "")
    objects = source_objects(units, norm["src"], norm["fields"].get("act", ("⊤",)))
    return {"norm": norm["name"], "src": norm["src"], "back": bt["text"], "unreadable": bt["unreadable"],
            "recall": [len(found), len(expected)], "missing_words": [n for n in expected if n not in found],
            "source_objects": objects, "missing_objects": [o for o in objects if flat(o) not in act]}


def report(files: list[tuple[str, list[dict]]]) -> str:
    out = ["# Lean back-translation pilot", "",
           "Template-based. Recall and missing objects point at places to review; they are not verdicts.", ""]
    for name, rows in files:
        num, den = sum(r["recall"][0] for r in rows), sum(r["recall"][1] for r in rows)
        out += [f"## {name}", "", f"{len(rows)} norms; content-word recall {num}/{den}; "
                f"{sum(bool(r['missing_objects']) for r in rows)} norms with a missing object.", ""]
        for r in rows:
            out += [f"### {r['norm']} ({r['src']})", "", f"- back: {r['back']}",
                    f"- recall: {r['recall'][0]}/{r['recall'][1]}; not found: {', '.join(r['missing_words']) or '-'}",
                    f"- source objects: {', '.join(r['source_objects']) or '-'}; missing in the act: "
                    f"{', '.join(r['missing_objects']) or '-'}", ""]
    return "\n".join(out)


def compare_file(path: Path, conversion: dict | None = None, units: dict | None = None,
                 lexicon: dict | None = None) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if conversion:
        text = to_korean(text, table(conversion))
    norms = parse_lean(text)
    if units is None:
        units = load_units(sorted({n["src"].split(".")[0] for n in norms}))
    return [compare(n, units, lexicon) for n in norms]


def main(argv=None) -> int:
    from .runmeta import Run, write_text
    from .source import units_path
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lean", required=True, nargs="+")
    ap.add_argument("--conversion", help="conversion.json of a pure.lean input")
    ap.add_argument("--out", help="run directory (default: out/runs/<run_id>)")
    a = ap.parse_args(argv)
    if not units_path():
        print("no units.jsonl (set LAWLEAN_UNITS)", file=sys.stderr)
        return 2
    conversion = json.loads(Path(a.conversion).read_text(encoding="utf-8")) if a.conversion else None
    run = Run("lean_backtranslate", a.out)
    files = [(p, compare_file(Path(p), conversion)) for p in a.lean]
    rows = [{"file": Path(p).name, **r} for p, rs in files for r in rs]
    outputs = [(write_text(run.dir / "backtranslation.jsonl",
                           "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)), "backtranslation"),
               (write_text(run.dir / "report.md", report([(Path(p).name, rs) for p, rs in files])), "report")]
    run.finish([Path(p) for p in a.lean] + [units_path()], outputs, {"conversion": a.conversion},
               {"unit": "row", "total": len(rows), "ok": len(rows)})
    print(run.dir)
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
