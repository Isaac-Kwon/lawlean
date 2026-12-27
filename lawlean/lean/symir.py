# SPDX-License-Identifier: Apache-2.0
"""Symbolic IR (sym/SPEC.md) → Lean 4, deterministic.

Formulas use only declared symbols, so every name, arity and variable is checked before any Lean is
written. Grammar (Unicode, whitespace-insensitive):

    f    := ('∀'|'∃') NAME+ '.' f | imp
    imp  := or (('→'|'↔') imp)?
    or   := and ('∨' and)*
    and  := un ('∧' un)*
    un   := '¬' un | '(' f ')' | '⊤' | '⊥' | ('∀'|'∃') … | atom
    atom := NAME '(' arg (',' arg)* ')'
          | '@breach[' ID '](' args ')' | '@unlicensed[' ID '](' args ')' | '@trigger[' ID '](' x ')'
          | '@span[' 기간 비교 '](' a ',' e ')' | '@age[' 나이 비교 '](' x ')' | '@value[' 값 '](' c ')'   (sym/v2)
    arg  := NAME | '{' 값 '}'                                                                      (sym/v2)

Quantities (N1.1, lawlean/lean/quantity.py): a symbol whose name carries a number with its unit (30일이내,
임기3년, 제28조적용제외) is emitted with the number as a typed value (lean/Lawlean/Quantity.lean) instead of as
part of an opaque name; sym/v2 writes values directly as {…} literals in Korean wording.
"""
import copy, json, re
from fractions import Fraction
from collections import Counter, defaultdict

from lawlean.lean import quantity as QT
from lawlean.leangen.header import header_lines

CORE_ROLES = {"행위자": 2, "상대방": 2, "대상": 2, "내용": 2}
# Middle dots inside names (시ㆍ도지사): statutes write U+318D (HANGUL LETTER ARAEA), sometimes U+00B7; answers also
# use look-alikes. All are name characters, and a use spelled with another dot finds the declared name.
MIDDLE_DOTS = "\u00b7\u318d\u119e\u2027\u30fb\uff65\u2022\u2219\u22c5"
_FOLD_DOTS = str.maketrans({c: MIDDLE_DOTS[0] for c in MIDDLE_DOTS})
_TOK = re.compile(r"\s*(?:(@(?:breach|unlicensed|trigger|span|age|value)\[[^\]]+\])|(\{[^{}]+\})"
                  r"|(≠|=|[∀∃¬∧∨→↔⊤⊥().,])|([0-9A-Za-z_가-힣" + MIDDLE_DOTS + r"]+))")
# kinds of symbols whose numbers become values; a def keeps its formula, a delegated or measure symbol its record
QKINDS = {"prim", "ot", "timely", "ext"}
# stems (the name with its value as □) that mean a time span from event a to event e, args (a, e)
_SPAN_AFTER = {"□경과", "경과□", "□지남", "□이지남", "□지난", "□가지남", "□이경과", "□가경과"}
_SPAN_BEFORE_END = {"□미경과"}
_SPAN_BOUNDED = {"□", "기한□", "기간□"}                                # 30일이내, 기한30일이내: the comparison word
_SPAN_WITHIN = {"기한□", "□마다", "□주기", "주기□", "□단위", "매□"}      # deadline / periodic: within the period


class SymError(ValueError):
    pass


# the constructors of Lawlean.Modality (lean/Lawlean/Core.lean)
MODALITIES = {"obligation", "prohibition", "permission", "power", "right", "deeming", "presumption", "constitutive",
              "declaration"}

_LEAN_WORDS = frozenset("""abbrev at attribute axiom by calc class def deriving do else end example exists export extends
finally for forall from fun have hiding if import in inductive infix infixl infixr instance let local macro match mutual
mut namespace noncomputable nofun nomatch notation obtain opaque open partial postfix prefix private protected public
renaming return section set_option show sorry structure suffices syntax theorem then this try catch universe unless
unsafe using variable where with elab lemma Prop Sort Type""".split())
_PLAIN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def part_ident(s):
    """One name component as a Lean identifier: «…» where Lean would not read it as one (Hangul, '-', keywords)."""
    return s if _PLAIN.fullmatch(s) and s not in _LEAN_WORDS and s != "_" else f"«{s}»"


def decl_ident(name):
    return ".".join(part_ident(c) for c in name.split("."))


def var_ident(v):
    """A bound variable. `w` is the world parameter of every generated function, so a variable `w` is renamed.
    A non-ASCII variable (「잔액」) may also be a predicate name, which it would hide: it gets a prime, which no
    predicate name can contain."""
    if v == "w":
        return "w'"
    return part_ident(v) if v.isascii() else f"«{v}'»"


def _uses_atom(tree, name, arity):
    """Does the formula apply `name` with this arity, also as a constant argument (→ ∃ c, name(c) ∧ …)?"""
    if isinstance(tree, tuple) and tree[:1] == ("atom",):
        if tree[1] == name and len(tree[2]) == arity or arity == 1 and name in tree[2]:
            return True
    return isinstance(tree, (tuple, list)) and any(_uses_atom(x, name, arity) for x in tree)


# Norm / sanction / deeming ids are article-relative ("A3.N1"), so an Act and its 시행령 in one group can both
# have an "A3.N1". The full id carries the law UID; the Lean name keeps it for every law but the group's own.
_UID = re.compile(r"[LROJ]\d[^.]*\.")


def full_id(item, group):
    if _UID.match(item["id"]):
        return item["id"]
    src = item.get("src") or ""
    law = src.split(".")[0] if _UID.match(src + ".") else group
    return f"{law}.{item['id']}"


def lean_name(full, group):
    return full[len(group) + 1:] if full.startswith(group + ".") else full


def tokenize(s):
    pos, out = 0, []
    s = s.strip()
    while pos < len(s):
        m = _TOK.match(s, pos)
        if not m or m.end() == pos:
            raise SymError(f"bad token at {pos}: {s[pos:pos+12]!r} in {s!r}")
        out.append(next(g for g in m.groups() if g))
        pos = m.end()
    return out


class Parser:
    def __init__(self, text):
        self.t, self.i, self.text = tokenize(text), 0, text

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def eat(self, tok=None):
        cur = self.peek()
        if cur is None or (tok and cur != tok):
            raise SymError(f"expected {tok or 'token'}, got {cur!r} in {self.text!r}")
        self.i += 1
        return cur

    def _arg(self, name, nested=None):
        a = self.eat()
        if a.startswith("{"):          # sym/v2 value literal
            return a
        if a in ("(", ")", ",", "."):
            raise SymError(f"{name}( 의 인자 자리에 {a!r} — 인자는 변수만 (in {self.text!r})")
        if self.peek() == "(" and nested is not None:     # P(x) used as an argument
            self.eat("(")
            inner_nested = []
            inner = [self._arg(a, inner_nested)]
            while self.peek() == ",":
                self.eat(); inner.append(self._arg(a, inner_nested))
            self.eat(")")
            nested.append(("atom", a, inner))
            nested.extend(inner_nested)
            return inner[-1]
        return a

    def parse(self):
        f = self.formula()
        if self.peek() is not None:
            raise SymError(f"trailing {self.peek()!r} in {self.text!r}")
        return f

    def formula(self):
        if self.peek() in ("∀", "∃"):
            return self.quant()
        return self.imp()

    def quant(self):
        q = self.eat()
        vs = []
        while self.peek() != ".":
            if self.peek() in ("∀", "∃"):       # "∃ f ∃ z . …": the dot closes both
                return (q, vs, self.quant())
            vs.append(self.eat())
        self.eat(".")
        return (q, vs, self.formula())

    def imp(self):
        a = self.disj()
        if self.peek() in ("→", "↔"):
            op = self.eat()
            return (op, a, self.formula())
        return a

    def disj(self):
        xs = [self.conj()]
        while self.peek() == "∨":
            self.eat(); xs.append(self.conj())
        return xs[0] if len(xs) == 1 else ("∨", xs)

    def conj(self):
        xs = [self.un()]
        while self.peek() == "∧":
            self.eat(); xs.append(self.un())
        return xs[0] if len(xs) == 1 else ("∧", xs)

    def un(self):
        p = self.peek()
        if p == "¬":
            self.eat(); return ("¬", self.un())
        if p == "(":
            self.eat(); f = self.formula(); self.eat(")"); return f
        if p in ("⊤", "⊥"):
            return (self.eat(),)
        if p in ("∀", "∃"):
            return self.formula()
        name = self.eat()
        if self.peek() in ("=", "≠"):       # x = y / x ≠ y between bound variables
            op = self.eat()
            return ("eq", op, name, self.eat())
        if self.peek() != "(":
            raise SymError(f"'{name}' 뒤에 ( 가 없다 — 식은 술어(변수,…) 꼴만. 특정 기관·사물은 상수가 아니라 "
                           f"∃ b. {name}(b) ∧ … 처럼 변수와 술어로 (in {self.text!r})")
        self.eat("(")
        nested = []
        args = [self._arg(name, nested)]
        while self.peek() == ",":
            self.eat(); args.append(self._arg(name, nested))
        if self.peek() != ")":
            raise SymError(f"{name}(…) 의 인자에 식·함수가 있다 ({self.peek()!r}) — 인자는 변수만. "
                           f"P(x) 를 인자로 넣지 말고 ∃ y. P(y) ∧ {name}(…, y) 로 (in {self.text!r})")
        self.eat(")")
        if name.startswith("@"):
            kind, ref = name[1:-1].split("[", 1)
            return ("ref", kind, ref, args)
        if nested:     # R(e, P(x)) → R(e, x) ∧ P(x): the nested predicate's last argument is the term
            return ("∧", [("atom", name, args)] + nested + [("fix", "nested_arg")])
        return ("atom", name, args)


def _const(a: str) -> bool:
    """A constant written as an argument: a Korean name or a number (not a {value} literal)."""
    return not a.startswith("{") and bool(re.search(r"[가-힣]", a) or re.fullmatch(r"\d+(\.\d+)?", a))


def _literal(text: str, where: str) -> dict:
    try:
        return QT.literal(text.strip("{}"))
    except ValueError:
        raise SymError(f"{where}: 값 {text!r} 을 읽을 수 없다 — 법령 문구 그대로 하나의 값만 (예: 30일 이내, 3분의 2 이상, "
                       f"5천만원 이하, 18세 미만, 연 1회)")


def lean_type(arity, res="Prop"):
    return "World → " + "".join("Entity → " for _ in range(arity)) + res


def q(s):
    return json.dumps(s, ensure_ascii=False)


# The optional effect slot of a norm or skip entry (prompts/task_sym_effect.md): what the sentence itself does
# (a period, an amount, an end, a transfer, invalidity, a deemed fact), in words of the text. It is read and checked
# here and nowhere else: the Lean emitter does not use it, so an answer without it is emitted exactly as before.
EFFECT_KINDS = ("create", "end", "transfer", "change", "void", "voidable", "valid", "bar", "deemed", "presumed",
                "period", "amount", "exclude", "persist", "incapable")
# `"effect":"none"` with `effect_none` (why) says that a marked sentence states no effect (sym/p5)
EFFECT_UNITS = ("일", "주", "개월", "년", "시간", "원", "%", "비율", "배", "세", "명", "회", "개")
EFFECT_BOUNDS = ("이내", "이전", "이후", "이상", "이하", "초과", "미만", "같음")
_EFFECT_KEYS = ("kind", "what", "span", "value", "anchor", "until", "holder", "unless", "p")
_EFFECT_NUM = re.compile(r"\d+(\.\d+)?(/\d+)?")


def check_effects(entry: dict, text: str | None = None) -> list[str]:
    """Problems of the `effect` list of one norm entry; [] when the entry has none. `text` (the statute text of the
    article, optional) requires `span` and `unless` to be quoted from it; whitespace is not compared."""
    if "effect" not in entry:
        return []
    where, effects = entry.get("slot") or entry.get("id") or "?", entry["effect"]
    if effects == "none":
        why = entry.get("effect_none")
        return [] if isinstance(why, str) and why.strip() else [f'{where}: effect "none" without the reason in effect_none']
    if not isinstance(effects, list):
        return [f"{where}: effect is not a list"]
    squash = (lambda s: re.sub(r"\s", "", s))
    body = squash(text) if text is not None else None
    errs = []
    for i, e in enumerate(effects, 1):
        at = f"{where} effect {i}"
        if not isinstance(e, dict):
            errs.append(f"{at}: not an object")
            continue
        extra = sorted(set(e) - set(_EFFECT_KEYS))
        if extra:
            errs.append(f"{at}: unknown keys {', '.join(extra)}")
        if e.get("kind") not in EFFECT_KINDS:
            errs.append(f"{at}: kind {e.get('kind')!r} is not in the list")
        for k in ("what", "span"):
            if not isinstance(e.get(k), str) or not e[k].strip():
                errs.append(f"{at}: {k} is missing")
        for k in ("anchor", "until", "holder", "unless"):
            if k in e and not isinstance(e[k], str):
                errs.append(f"{at}: {k} is not a string")
        for k in ("span", "unless"):
            if body is not None and isinstance(e.get(k), str) and squash(e[k].strip(" .…")) not in body:
                errs.append(f"{at}: {k} is not quoted from the text")
        if "p" in e and not _probability(e["p"]):
            errs.append(f"{at}: p is not a number from 0 to 1")
        if "value" in e:
            v = e["value"]
            if not isinstance(v, dict) or set(v) - {"num", "unit", "bound"}:
                errs.append(f"{at}: value is not {{num, unit, bound}}")
                continue
            if not _EFFECT_NUM.fullmatch(str(v.get("num", "")).replace(",", "")):
                errs.append(f"{at}: value.num {v.get('num')!r} is not a number")
            if v.get("unit") not in EFFECT_UNITS:
                errs.append(f"{at}: value.unit {v.get('unit')!r} is not in the list")
            if v.get("bound") not in EFFECT_BOUNDS:
                errs.append(f"{at}: value.bound {v.get('bound')!r} is not in the list")
    return errs


# Penalties of a sanction entry (sym/p6): one item per kind of sanction, instead of `cap`. The Lean emitter is unchanged:
# `cap_of_penalties` gives it the money bounds it has a place for; custody terms keep coming from the rule records
# (`SanctionB.ceilings`), and the other kinds stay in the JSON. A levy-procedure sentence is `levy`, not a penalty.
PENALTY_MONEY = ("벌금", "과료", "과태료", "과징금", "이행강제금", "추징")
PENALTY_CUSTODY = ("징역", "금고", "구류")
PENALTY_KINDS = PENALTY_MONEY + PENALTY_CUSTODY + ("사형", "무기징역", "무기금고", "몰수", "자격상실", "자격정지", "취소",
                                                   "정지", "폐쇄", "기타")
PENALTY_UNITS = ("원", "배", "년", "개월", "일")
SET_BY = ("decree", "ref", "unstated")
COMBINE = ("or", "may_both", "both")
PENALTY_PER = ("일", "월", "년", "회", "건", "명", "대", "개", "톤", "제곱미터", "킬로그램")
_PENALTY_KEYS = ("kind", "max", "min", "unit", "ratio", "of", "set_by", "ref", "when",
                 "per", "times", "plus", "review",          # sym/p7: what keeps an amount from being a total cap
                 "exact", "higher_of",                      # sym/p7: a fixed amount; "A와 B 중 높은 금액"
                 "min_ratio", "min_unit")                    # the lower end of a range


def check_penalties(entry: dict) -> list[str]:
    """Problems of `penalties` and `combine`, or of `levy`, of one sanction entry."""
    where = f"sanctions {entry.get('id')}"
    if "levy" in entry:
        levy = entry["levy"]
        if not isinstance(levy, dict) or not str(levy.get("by") or "").strip():
            return [f"{where}: levy 는 {{\"by\": 근거(대통령령 등 또는 unstated)}}"]
        miss = [f for f in ("id", "imposer") if not entry.get(f)]
        if entry.get("penalties") or entry.get("cap"):
            miss.append("levy 항목에는 penalties·cap 을 쓰지 않음")
        return [f"{where}: {', '.join(miss)}"] if miss else []
    items = entry.get("penalties")
    errs = []
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0
    if "aggravate" in entry:                     # sym/p9: "형의 2분의 1까지 가중" is not a penalty item of its own
        a = entry["aggravate"]
        by = a.get("ratio") if isinstance(a, dict) else None
        ok = isinstance(a, dict) and set(a) <= {"ratio", "times", "upto", "of"} and ("ratio" in a) != ("times" in a) \
            and (("ratio" not in a) or isinstance(by, list) and len(by) == 2 and all(num(x) for x in by) and by[1] != 0) \
            and (("times" not in a) or num(a["times"])) and isinstance(a.get("upto"), bool) \
            and isinstance(a.get("of"), str) and bool(a["of"].strip())
        if not ok:
            errs.append(f'{where}: aggravate 는 {{"ratio":[1,2] 또는 "times":2, "upto":true|false, "of":"원문"}}')
        if not items:
            return errs
    if not isinstance(items, list) or not items:
        return errs + [f"{where}: penalties 가 없거나 비었다 (제재 종류마다 한 항목)"]
    for i, p in enumerate(items, 1):
        at = f"{where} penalties {i}"
        if not isinstance(p, dict) or p.get("kind") not in PENALTY_KINDS:
            errs.append(f"{at}: kind 가 목록에 없다")
            continue
        extra = sorted(set(p) - set(_PENALTY_KEYS))
        if extra:
            errs.append(f"{at}: 모르는 칸 {', '.join(extra)}")
        for k in ("max", "min"):
            if k in p and not num(p[k]):
                errs.append(f"{at}: {k} 는 숫자")
        if ("max" in p or "min" in p) and p.get("unit") not in PENALTY_UNITS:
            errs.append(f"{at}: max·min 에는 unit (원·배·년·개월·일)")
        r = p.get("ratio")
        if "ratio" in p and not (isinstance(r, list) and len(r) == 2 and all(num(x) for x in r) and r[1]):
            errs.append(f"{at}: ratio 는 [분자, 분모]")
        if "ratio" in p and p.get("unit") == "배":
            errs.append(f"{at}: 배수는 max·min 과 unit 배 로만 쓴다 (ratio 와 unit 배 를 함께 쓰지 않는다)")
        low = p.get("min_ratio")
        if "min_ratio" in p and not (isinstance(low, list) and len(low) == 2 and all(num(x) for x in low) and low[1]):
            errs.append(f"{at}: min_ratio 는 [분자, 분모]")
        if "min_unit" in p and p["min_unit"] not in PENALTY_UNITS:
            errs.append(f"{at}: min_unit 은 원·배·년·개월·일")
        if "per" in p and p["per"] not in PENALTY_PER:
            errs.append(f"{at}: per 는 {'·'.join(PENALTY_PER)}")
        for k in ("times", "plus", "review"):
            if k in p and not (isinstance(p[k], str) and p[k].strip()):
                errs.append(f"{at}: {k} 는 비어 있지 않은 글")
        if "exact" in p and not isinstance(p["exact"], bool):
            errs.append(f"{at}: exact 는 true")
        h = p.get("higher_of")
        if "higher_of" in p and not (isinstance(h, list) and len(h) >= 2 and all(
                isinstance(q, dict) and set(q) <= {"max", "min", "unit", "ratio", "of"}
                and any(k in q for k in ("max", "ratio", "of")) and all(num(q[k]) for k in ("max", "min") if k in q) for q in h)):
            errs.append(f"{at}: higher_of 는 max·unit 또는 of 를 가진 항목 둘 이상")
        if "set_by" in p and p["set_by"] not in SET_BY:
            errs.append(f"{at}: set_by 는 decree·ref·unstated")
        if p.get("set_by") == "ref" and not p.get("ref"):
            errs.append(f"{at}: set_by ref 에는 ref 에 그 ID")
        if p["kind"] in PENALTY_MONEY[:5] + PENALTY_CUSTODY and not any(k in p for k in ("max", "min", "ratio", "set_by", "higher_of")):
            errs.append(f"{at}: 금액·기간이 없으면 set_by 를 쓴다")
    # items of one kind told apart by `when` are cases of one penalty, not two penalties to combine
    cases = [(p.get("kind"), str(p.get("when") or "")) for p in items if isinstance(p, dict)]
    several = len({k for k, _ in cases}) > 1 or len(set(cases)) < len(cases)
    if len(items) > 1 and several and entry.get("combine") not in COMBINE:
        errs.append(f"{where}: 제재가 둘 이상이면 combine (or·may_both·both)")
    return errs


def _left_out_of_cap(p: dict) -> bool:
    return any(p.get(k) for k in ("per", "times", "plus", "review"))


def _bounds(p: dict, vocab: dict) -> list[dict]:
    """[{"won": …}] and [{"ratio": …, "of": …}] of one amount; a multiple of a declared measure is a ratio."""
    out = []
    top = p.get("max")
    if p.get("unit") == "원" and isinstance(top, (int, float)):
        out.append({"won": int(top)})
    ratio = p.get("ratio")
    if not ratio and p.get("unit") == "배" and isinstance(top, (int, float)):
        f = Fraction(str(top))
        ratio = [f.numerator, f.denominator]
    elif not ratio and top is None and p.get("of"):
        ratio = [1, 1]
    if ratio and (vocab.get(p.get("of")) or {}).get("kind") == "measure":
        out.append({"ratio": ratio, "of": p["of"]})
    return out


def _higher_bounds(p: dict, vocab: dict) -> list[dict] | None:
    """The bounds of a higher-of ceiling, None when a part cannot be said (then there is no cap at all)."""
    parts = [_bounds(q, vocab) for q in p.get("higher_of") or [] if isinstance(q, dict)]
    return [b[0] for b in parts] if parts and all(parts) else None


def cap_of_penalties(entry: dict, vocab: dict) -> list[dict]:
    """The `cap` list the emitter reads, from `penalties`: stated money maxima, and ratios or multiples of a declared
    measure. What it cannot express is left out (no bound). An amount per day or per occasion, or one with a part added,
    is not a total cap and is left out too (`penalty_notes` says so in the Lean file), as is every amount of a kind with
    an item marked for review. An amount without `when` beside cases with `when` holds where none of them does."""
    items = [p for p in entry.get("penalties") or [] if isinstance(p, dict) and p.get("kind") in PENALTY_MONEY]
    held = {p["kind"] for p in items if p.get("review")}
    out = []
    for p in items:
        if p["kind"] in held or _left_out_of_cap(p):
            continue
        others = [q["when"] for q in items if q["kind"] == p["kind"] and q.get("when") not in (None, "", "⊤")]
        when = {"when": p.get("when") or " ∧ ".join(f"¬({w})" for w in others) or "⊤"}
        if "higher_of" in p:
            either = _higher_bounds(p, vocab)
            if either:
                out.append(dict(when, any=either))
            continue
        for bound in _bounds(p, vocab) if "max" in p or "ratio" in p else []:
            out.append(dict(when, **bound, **({"exact": True} if p.get("exact") else {})))
    return out


def penalty_notes(entry: dict, vocab: dict | None = None) -> list[str]:
    """The lines a SanctionB's comment carries for what its `capOk` leaves out."""
    items = [p for p in entry.get("penalties") or [] if isinstance(p, dict)]
    held = {p.get("kind") for p in items if p.get("review")}
    out = []
    for p in items:
        if not (_left_out_of_cap(p) or (p.get("kind") in held and p.get("kind") in PENALTY_MONEY)):
            continue
        amount = " ".join(f"{p[k]}{p.get('unit', '')}" for k in ("min", "max") if k in p)
        if "ratio" in p:
            amount = f"{p.get('of', '')} × {p['ratio'][0]}/{p['ratio'][1]}".strip()
        why = [f"1{p['per']}당" if p.get("per") else "", f"횟수 {p['times']}" if p.get("times") else "",
               f"더해지는 것: {p['plus']}" if p.get("plus") else "", f"검토 필요: {p['review']}" if p.get("review") else ""]
        out.append(f"상한에서 뺌 (총액 상한이 아님): {p.get('kind')} {amount} — {', '.join(w for w in why if w) or '같은 종류에 검토 항목'}")
    for p in items:
        if "higher_of" in p and vocab is not None and not _higher_bounds(p, vocab):
            out.append(f"상한에서 뺌: {p.get('kind')} 중 높은 금액 — 한쪽을 식으로 쓸 수 없음")
    a = entry.get("aggravate")
    if isinstance(a, dict):
        by = f"{a['ratio'][0]}/{a['ratio'][1]}" if isinstance(a.get("ratio"), list) else f"{a.get('times')}배"
        out.append(f"가중: {a.get('of', '')} 의 {by}{'까지' if a.get('upto') else ''} (상한에 넣지 않음)")
    if entry.get("review"):
        out.append(f"검토 필요: {entry['review']}")
    return [line.replace("-/", "- /").replace("/-", "/ -").replace("\n", " ") for line in out]


# Other readings of a slot (prompts/task_sym_alts.md): `p` on the entry, `alts` beside it. The first reading is the
# answer; an alt is checked as a norm of its own and dropped when it fails, so it never rejects the answer.
ALT_KINDS = ("obligation", "prohibition", "permission", "power", "right", "deeming", "presumption", "constitutive",
             "declaration")
ALT_SKIPS = ("delegation", "sanction", "deeming", "definition", "mutatis")
ALT_FIELDS = ("vars", "subject", "cond", "act", "exempt")


def _probability(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1


def check_alts(entry: dict, vocab: list[dict], law: str) -> tuple[list[dict], list[str]]:
    """(the alts of one norm or skip entry that hold, the problems of the others and of `p`). `entry` as in a sym doc
    (`id`, `src`); an alt of a norm takes over every field it does not give."""
    where, alts = entry.get("slot") or entry.get("id") or "?", entry.get("alts")
    errs = [] if _probability(entry.get("p")) else [f"{where}: p is missing or not a number from 0 to 1"]
    if alts is None:
        return [], errs
    if not isinstance(alts, list):
        return [], errs + [f"{where}: alts is not a list"]
    kept: list[dict] = []
    total = entry["p"] if _probability(entry.get("p")) else 0.0
    for i, a in enumerate(alts, 1):
        at = f"{where} alt {i}"
        if not isinstance(a, dict) or not _probability(a.get("p")):
            errs.append(f"{at}: not an object with p from 0 to 1")
            continue
        if len(kept) == 2:
            errs.append(f"{at}: more than two")
            continue
        if total + a["p"] > 1 + 1e-6:
            errs.append(f"{at}: the p of the readings add to more than 1")
            continue
        if a.get("skip"):
            if a["skip"] not in ALT_SKIPS or a["skip"] == entry.get("skip"):
                errs.append(f"{at}: skip {a['skip']!r} is not another reading")
                continue
        else:
            base = {} if entry.get("skip") else {k: entry[k] for k in ("kind", *ALT_FIELDS) if k in entry}
            merged = base | {k: a[k] for k in ("kind", *ALT_FIELDS) if k in a}
            if merged.get("kind") not in ALT_KINDS:
                errs.append(f"{at}: kind {merged.get('kind')!r} is not in the list")
                continue
            if not entry.get("skip") and merged == base:
                errs.append(f"{at}: does not differ from the first reading")
                continue
            if not all(merged.get(f) for f in ("subject", "cond", "act")):
                errs.append(f"{at}: subject, cond and act are needed")
                continue
            merged.setdefault("vars", [])
            norm = merged | {"id": entry.get("id") or "A0.N0", "src": entry.get("src") or law, "slot": entry.get("slot")}
            try:
                to_lean({"law": law, "vocab": copy.deepcopy(vocab), "norms": [norm], "sanctions": [], "deemings": []},
                        allow_dangling=True, autofix=True)
            except (SymError, KeyError, TypeError, ValueError, AttributeError) as e:
                errs.append(f"{at}: {str(e)[:120]}")
                continue
        total += a["p"]
        kept.append(a)
    return kept, errs


class Emitter:
    def __init__(self, doc, allow_dangling=False, autofix=False, quantities=True, uids=None, laws=None,
                 ceilings=None, texts=None):
        self.doc = doc
        # quantities (N1.1): numbers in symbol names become typed values. `uids` (a set of unit uids) lets article
        # references in names become Uid values, checked to exist; without it they keep their names. `laws` resolves
        # a statute name before a reference (default: laws.jsonl). `ceilings`: sanction src → [(sort, value)] read
        # by rule from the statute text (lawlean.extract.sanction records), written to SanctionB.ceilings.
        # `texts` (unit uid → statute text, optional): a name's reference that the text of its unit cites only as
        # another statute's article keeps its name (ref_other_law) instead of becoming the citing statute's Uid.
        self.quantities = quantities
        self.uids = uids
        self.texts = texts or {}
        self.laws_fn = laws if laws is not None else (QT.law_resolver() if quantities else None)
        self.ceilings = ceilings or {}
        self.qparsed: dict = {}
        self.qdecls: dict = {}                 # (stem, n values, arity) -> [Lean name, source names]
        self.qkept: set = set()                # typed names that kept their name at some use
        self.quses: list = []                  # one record per use of a name with digits
        self.qcount: Counter = Counter()
        self.qsanctions: list = []
        self.owner_src = None
        # autofix: mechanical repairs instead of errors — an undeclared predicate becomes an opaque primitive with
        # the arity of its use; a constant argument C becomes (∃ c, C(c) ∧ …); shadowed binders are allowed (Lean
        # scoping). Counted in stats() so a run reports how much was repaired.
        self.autofix = autofix
        self.auto: dict = {}
        self.fixes: Counter = Counter()
        self._fresh = 0
        self.allow_dangling = allow_dangling   # refs to norms/sanctions not in this doc → opaque stand-ins
        self.dangling = {}                     # lean name → (kind, ref, arity)
        self.law = doc["law"]
        self.vocab = {v["name"]: v for v in doc["vocab"]}
        self.dotted = {v["name"].translate(_FOLD_DOTS): v["name"] for v in doc["vocab"]}
        self.norms = {full_id(n, self.law): n for n in doc.get("norms", [])}
        self.sanctions = {full_id(s, self.law): s for s in doc.get("sanctions", [])}
        self.owner_law = self.law
        self.uses = defaultdict(set)          # symbol -> set of owners (norm/def ids)
        self.owner = None
        self.skipped = set()                  # id() of norms whose kind is not a Modality
        for n in doc.get("norms", []):
            if n.get("kind") not in MODALITIES:
                if not autofix:
                    raise SymError(f"{n['id']}: kind {n.get('kind')!r} is not one of {sorted(MODALITIES)}")
                self.fixes["bad_kind"] += 1
                self.skipped.add(id(n))
                self.norms.pop(full_id(n, self.law), None)
        # Lean declaration names; an id used twice (a norm and a sanction of one article, …) gets a suffix
        self.names, taken = {}, set()
        for item in [x for k in ("norms", "sanctions", "deemings") for x in doc.get(k) or []]:
            if id(item) in self.skipped:
                continue
            base = lean_name(full_id(item, self.law), self.law)
            name, i = base, 1
            while name in taken:
                i += 1
                name = f"{base}_{i}"
            if i > 1:
                self.fixes["duplicate_id"] += 1
            taken.add(name)
            self.names[id(item)] = decl_ident(name)
        # inside `def A5.N3`, a predicate «N1» would resolve to the item A5.N1, and a predicate «x» to the variable
        # x: such predicates get a prime
        self.clash = {c.strip("«»") for n in self.names.values() for c in n.split(".")[1:]}
        self.clash |= {v for n in doc.get("norms", []) for v in n.get("vars") or [] if v.isascii()}   # others: var_ident
        # a definition that cannot be written as a Lean def stays an opaque primitive
        for v in list(self.vocab.values()):
            if v["kind"] != "def":
                continue
            bad = None
            if len(v["params"]) != v["arity"]:
                bad = f"{len(v['params'])} params for arity {v['arity']}"
            elif _uses_atom(Parser(v["def"]).parse(), v["name"], v["arity"]):
                bad = "refers to itself"
            if bad:
                if not autofix:
                    raise SymError(f"definition {v['name']}: {bad}")
                self.fixes["def_degraded"] += 1
                self.vocab[v["name"]] = {**v, "kind": "prim"}
        self.declared = list(self.vocab.values())      # one declaration per name

    def resolve(self, table, ref):
        """Full id of `ref` in `table`: a full ref as is; else the owner's law, the group law, a unique other one."""
        if _UID.match(ref):
            return ref if ref in table else None
        for law in (self.owner_law, self.law):
            if f"{law}.{ref}" in table:
                return f"{law}.{ref}"
        other = [k for k in table if k.split(".", 1)[1] == ref]
        return other[0] if len(other) == 1 else None

    def refname(self, table, full):
        """Lean name to write in the current declaration (the full id where a same-law name would shadow it)."""
        short = lean_name(full, self.law)
        shadowed = self.owner_law != self.law and short != full and f"{self.owner_law}.{short}" in table
        return decl_ident(full) if shadowed else self.names[id(table[full])]

    def own(self, item):
        self.owner = item["id"]
        self.owner_law = full_id(item, self.law).split(".")[0]
        self.owner_src = item.get("src") or full_id(item, self.law)
        return self.names.get(id(item)) or decl_ident(lean_name(full_id(item, self.law), self.law))

    # ---- formulas ----
    def f(self, node, scope):
        k = node[0]
        if k in ("⊤", "⊥"):
            return "True" if k == "⊤" else "False"
        if k == "¬":
            return f"¬ {self.f(node[1], scope)}"
        if k in ("∧", "∨"):
            parts = [x for x in node[1] if x[0] != "fix"]
            if len(parts) != len(node[1]):
                if not self.autofix:
                    raise SymError(f"{self.owner}: 인자에 식·함수가 있다 — 인자는 변수만. P(x) 를 인자로 넣지 말고 ∃ y. P(y) ∧ R(…, y) 로")
                self.fixes["nested_arg"] += 1
            return "(" + f" {k} ".join(self.f(x, scope) for x in parts) + ")"
        if k in ("→", "↔"):
            return f"({self.f(node[1], scope)} {k} {self.f(node[2], scope)})"
        if k in ("∀", "∃"):
            vs = node[1]
            for v in vs:
                if v in scope:
                    if not self.autofix:
                        raise SymError(f"{self.owner}: variable {v} shadows")
                    self.fixes["shadow"] += 1
                if not (v[0].isalpha() or v[0] == "_"):      # "∃ 5 명 …": not a variable name
                    if not self.autofix:
                        raise SymError(f"{self.owner}: '{v}' 는 변수 이름이 아니다")
                    self.fixes["odd_binder"] += 1
            return f"({k} {' '.join(map(var_ident, vs))} : Entity, {self.f(node[2], scope | set(vs))})"
        if k == "eq":
            _, op, a, b = node
            for v in (a, b):
                if v not in scope:
                    raise SymError(f"{self.owner}: '{v}' 는 묶인 변수가 아니다 — = 는 변수끼리만 (상수는 술어로: ∃ b. {v}(b) ∧ …)")
            return f"({var_ident(a)} {op} {var_ident(b)})"
        if k == "atom" and self.autofix and any(a not in scope and _const(a) for a in node[2]):
            _, name, args = node
            for i, a in enumerate(args):
                if a not in scope and _const(a):
                    self._fresh += 1
                    c = f"auto{self._fresh}"
                    self.fixes["constant_arg"] += 1
                    inner = ("atom", name, args[:i] + [c] + args[i + 1:])
                    pred = a if re.search(r"[가-힣]", a) else f"수{a}"     # a number 30 → ∃ c, 수30(c) ∧ …
                    return self.f(("∃", [c], ("∧", [("atom", pred, [c]), inner])), scope)
        if k == "atom":
            _, name, args = node
            if name not in self.vocab:
                name = self.dotted.setdefault(name.translate(_FOLD_DOTS), name)
            for a in args:
                if a not in scope and not a.startswith("{"):
                    hint = (" — 상수를 인자로 쓸 수 없다: ∃ b. " + a + "(b) ∧ " + name + "(…, b) 처럼 변수와 술어로"
                            if re.search(r"[가-힣]", a) or len(a) > 2 else " — vars 나 ∀/∃ 로 묶을 것")
                    raise SymError(f"{self.owner}: free variable {a} in {name}{hint}")
            self.uses[name].add(self.owner)
            if any(a.startswith("{") for a in args):
                return self._valued_atom(name, args)
            if self.quantities and name not in CORE_ROLES:
                lean = self._quantity_atom(name, args)
                if lean is not None:
                    return lean
            argv = " ".join(map(var_ident, args))
            if name in CORE_ROLES:
                self._arity(name, args, CORE_ROLES[name])
                return f"Sym.«{name}» w {argv}"
            v = self.vocab.get(name)
            if not v and self.autofix:
                v = {"name": name, "arity": len(args), "kind": "prim", "auto": True}
                self.vocab[name] = self.auto[name] = v
                self.fixes["auto_declared"] += 1
            if not v:
                raise SymError(f"{self.owner}: undeclared symbol {name} — 어휘 목록에 있는 이름을 쓰거나 vocab 에 새로 선언")
            # Sym.timely relates two events, whatever arity was declared
            odd_timely = v["kind"] == "timely" and len(args) != 2
            if odd_timely and not self.autofix:
                raise SymError(f"{self.owner}: timely 술어 {name} 는 인자 2개")
            if self.autofix and (odd_timely or len(args) != v["arity"] and v["kind"] in ("prim", "def", "ot")):
                # same name used with another arity → a separate opaque predicate «name/n» (reported in stats);
                # an open-texture term stays open-texture when the new arity allows it (≤ 2)
                vn = f"{name}/{len(args)}"
                self.fixes["arity_variant"] += 1
                if v["kind"] == "ot" and 1 <= len(args) <= 2:   # open texture: same phrase, other arity, no opaque
                    fn = "OT.evaluative" if len(args) == 1 else "Sym.evaluative2"
                    return f"({fn} {q(v.get('phrase', name))} {q(v.get('src', self.law))} w {argv})"
                if vn not in self.vocab:
                    self.vocab[vn] = self.auto[vn] = {"name": vn, "arity": len(args), "kind": "prim", "auto": True}
                return f"(«{self.lv(vn)}» w {argv})"
            if not (self.autofix and v["kind"] == "timely"):     # there: always 2 arguments by now
                self._arity(name, args, v["arity"])
            kind = v["kind"]
            if kind == "ot":
                fn = "OT.evaluative" if v["arity"] == 1 else "Sym.evaluative2"
                if v["arity"] > 2:
                    raise SymError(f"{name}: ot arity ≤ 2")
                return f"({fn} {q(v.get('phrase', name))} {q(v.get('src', self.law))} w {argv})"
            if kind == "timely":
                return f"(Sym.timely {q(v.get('phrase', name))} {q(v.get('src', self.law))} w {argv})"
            if kind == "measure":
                raise SymError(f"{name} is a measure (Nat), not a predicate")
            return f"(«{self.lv(name)}» w {argv})"
        if k == "ref":
            _, kind, ref, args = node
            for a in args:
                if a not in scope:
                    raise SymError(f"{self.owner}: free variable {a} in @{kind}")
            if kind in ("span", "age", "value"):
                return self._builtin_value(kind, ref, args)
            self.uses["@" + ref].add(self.owner)
            if kind in ("breach", "unlicensed"):
                full = self.resolve(self.norms, ref)
                n = self.norms.get(full)
                if not n and self.allow_dangling:
                    nm = f"미형식화.{kind}.{ref.replace('.', '_')}"
                    if self.dangling.get(nm, (0, 0, len(args)))[2] != len(args):   # the same ref with two arities
                        nm = f"{nm}/{len(args)}"
                    self.dangling[nm] = (kind, ref, len(args))
                    return f"(«{nm}» w {' '.join(map(var_ident, args))})"
                if not n:
                    raise SymError(f"@{kind}[{ref}] unknown norm")
                if len(args) != len(n["vars"]):
                    raise SymError(f"@{kind}[{ref}] needs {len(n['vars'])} args")
                fn = "violatedBy" if kind == "breach" else "unlicensed"
                return f"(Sym.NormB.{fn} {self.refname(self.norms, full)} w ({', '.join(map(var_ident, args))}))"
            if kind == "trigger":
                full = self.resolve(self.sanctions, ref)
                if not full and self.allow_dangling and len(args) == 1:
                    nm = f"미형식화.trigger.{ref.replace('.', '_')}"
                    self.dangling[nm] = (kind, ref, 1)
                    return f"(«{nm}» w {var_ident(args[0])})"
                if not full or len(args) != 1:
                    raise SymError(f"@trigger[{ref}] unknown sanction or arity")
                return f"({self.refname(self.sanctions, full)}.trigger w {var_ident(args[0])})"
        raise SymError(f"bad node {node}")

    def lv(self, name):
        """Lean name of a vocabulary symbol."""
        return f"{name}'" if name in self.clash else name

    # ---- quantities (N1.1) ----
    def qparse(self, name):
        p = self.qparsed.get(name)
        if p is None:
            p = self.qparsed[name] = QT.parse_name(name, self.laws_fn)
        return p

    def q_deferred(self, v) -> bool:
        """A vocabulary entry whose uses become values: declared only if some use keeps the name."""
        return (self.quantities and v["kind"] in QKINDS and not v.get("values")
                and self.qparse(v["name"]).status == "typed")

    def _quantity_atom(self, name, args):
        """Lean for a use of a symbol whose name carries a number, or None to keep the name (counted)."""
        p = self.qparse(name)
        if p.status == "none":
            return None
        v = self.vocab.get(name)
        rec = {"owner": self.owner, "src": self.owner_src, "name": name, "kind": v["kind"] if v else "undeclared",
               "arity": len(args), "status": p.status}
        if p.status != "typed":                      # ordinal (제3자), index (사유2), unparsed
            if p.reason:
                rec["reason"] = p.reason
            return self._qkeep(rec, p.status)
        if v is not None and (v["kind"] not in QKINDS or v.get("values")):
            return self._qkeep(rec, "kept_kind")
        vals = []
        for m in p.values:
            if m.kind == "ref":
                uid = QT.resolve_ref(m.ref, self.owner_src or "", self.uids) if self.uids is not None else None
                if uid is not None and self._cited_elsewhere(m.ref):
                    rec["ref"] = {k: x for k, x in m.ref.items() if x is not None}
                    self.qkept.add(name)
                    return self._qkeep(rec, "ref_other_law")
                if uid is None:
                    rec["ref"] = {k: x for k, x in m.ref.items() if x is not None}
                    self.qkept.add(name)
                    return self._qkeep(rec, "ref_unresolved" if self.uids is not None else "ref_unchecked")
                vals.append({"t": "ref", "uid": uid})
            else:
                vals.append(m.value)
        lean, how = self._q_lean(p.stem, vals, args, name)
        rec.update(status="typed", stem=p.stem, values=vals, how=how)
        self.qcount["typed"] += 1
        self.qcount["typed_" + how] += 1
        self.quses.append(rec)
        return lean

    def _cited_elsewhere(self, spec):
        """The unit's statute text (or its nearest ancestor's) cites this reference only for another statute."""
        if not self.texts or spec.get("law") or not self.owner_src:
            return False
        uid = self.owner_src
        while uid and not self.texts.get(uid):
            uid = uid.rpartition(".")[0]
        own = self.owner_src.split(".")[0]
        return bool(uid) and QT.other_law_only(spec, self.texts[uid], self.laws_fn, own)

    def _qkeep(self, rec, status):
        rec["status"] = status
        self.qcount[status] += 1
        self.quses.append(rec)
        return None

    def _span_text_ok(self, stem, v) -> bool:
        """Does the statute text of the unit agree with a name-only span (N일 이내/이상)? The plain emitter has no
        text, so it keeps the name's reading; `TypedEmitter` checks."""
        return True

    def _q_lean(self, stem, vals, args, name):
        """(Lean, how): a meaning from Quantity.lean when the stem has one, else a predicate over the values."""
        argv = " ".join(map(var_ident, args))
        if len(vals) == 1:
            v = vals[0]
            base, cmp = QT.strip_bound(v), (v["cmp"] if v["t"] == "bound" else None)
            if base["t"] == "period" and len(args) == 2:
                span = (cmp if stem in _SPAN_BOUNDED and cmp else
                        "le" if stem in _SPAN_WITHIN and not cmp else
                        "ge" if stem in _SPAN_AFTER and not cmp else
                        "lt" if stem in _SPAN_BEFORE_END and not cmp else None)
                if span and span != "eq" and stem in _SPAN_BOUNDED and cmp and not self._span_text_ok(stem, v):
                    span = None                  # the statute text does not say it: the plain atom below
                if span and span != "eq":
                    return f"(Quantity.span .{span} ({QT.lean_period(base)}) w {argv})", "span"
            if stem == QT.SLOT and len(args) == 1:
                if base["t"] == "age":
                    return f"(Quantity.ageIs .{cmp or 'eq'} {base['years']} w {argv})", "age"
                return f"(Quantity.denotes w {argv} {QT.lean_value(v)})", "denotes"
            if stem == "□도달" and base["t"] == "age" and not cmp and len(args) == 1:
                return f"(Quantity.ageIs .ge {base['years']} w {argv})", "age"
        key = (stem, len(vals), len(args))
        if key not in self.qdecls:
            taken = {d[0] for d in self.qdecls.values()}
            nm = stem if stem not in taken else f"{stem}/{len(vals)}.{len(args)}"
            self.qdecls[key] = [nm, []]
        if name not in self.qdecls[key][1]:
            self.qdecls[key][1].append(name)
        vs = " ".join(QT.lean_value(x) for x in vals)
        return f"(«{self.qdecls[key][0]}» {vs} w {argv})", "generic"

    def _valued_atom(self, name, args):
        """sym/v2: NAME(x, {값}) — a symbol declared with `values: k` takes k values beside its entity arguments."""
        vals = [_literal(a, f"{self.owner}: {name}") for a in args if a.startswith("{")]
        ents = [a for a in args if not a.startswith("{")]
        v = self.vocab.get(name)
        if not v or v.get("values") != len(vals) or v["arity"] != len(ents):
            if not self.autofix:
                raise SymError(f"{self.owner}: {name} 에 값 {len(vals)}개·인자 {len(ents)}개 — vocab 에 "
                               f'"arity": {len(ents)}, "values": {len(vals)} 로 선언')
            self.fixes["value_slots"] += 1
            key = (f"{name}□", len(vals), len(ents))
            if key not in self.qdecls:
                self.qdecls[key] = [f"{name}□" + ("" if len(vals) == 1 else f"/{len(vals)}.{len(ents)}"), [name]]
            target = self.qdecls[key][0]
        else:
            target = self.lv(name)
        self.qcount["v2_values"] += len(vals)
        vs = " ".join(QT.lean_value(x) for x in vals)
        return f"(«{target}» {vs} w {' '.join(map(var_ident, ents))})"

    def _builtin_value(self, kind, text, args):
        """sym/v2 built-ins: @span[30일 이내](a, e), @age[18세 미만](x), @value[3년](c)."""
        v = _literal(text, f"{self.owner}: @{kind}")
        base, cmp = QT.strip_bound(v), (v["cmp"] if v["t"] == "bound" else None)
        need = {"span": 2, "age": 1, "value": 1}[kind]
        if len(args) != need:
            raise SymError(f"{self.owner}: @{kind}[…] 는 인자 {need}개")
        argv = " ".join(map(var_ident, args))
        self.qcount["v2_values"] += 1
        if kind == "span":
            if base["t"] != "period" or cmp in (None, "eq"):
                raise SymError(f"{self.owner}: @span[{text}] 는 기간과 비교 (예: 30일 이내, 5년 경과)")
            return f"(Quantity.span .{cmp} ({QT.lean_period(base)}) w {argv})"
        if kind == "age":
            if base["t"] != "age":
                raise SymError(f"{self.owner}: @age[{text}] 는 나이 (예: 18세 미만)")
            return f"(Quantity.ageIs .{cmp or 'eq'} {base['years']} w {argv})"
        return f"(Quantity.denotes w {argv} {QT.lean_value(v)})"

    def _check_caps(self, s, ceil):
        """Do the model's won caps match the amounts the rule read from the statute? (a review signal)"""
        model = sorted({c["won"] for c in s.get("cap") or [] if "won" in c})
        rule = sorted({QT.strip_bound(v)["won"] for _, v in ceil if QT.strip_bound(v)["t"] == "money"})
        status = ("no_model_cap" if not model else "no_rule_amount" if not rule
                  else "agree" if set(model) <= set(rule) else "differ")
        self.qcount["ceilings_" + status] += 1
        self.qsanctions.append({"id": s["id"], "src": s.get("src"), "model_won": model, "rule_won": rule,
                                "status": status, "ceilings": [[k, v] for k, v in ceil]})

    def _ceilings(self, s):
        """[(sort, value)] of a sanction: sym/v2 `ceilings` wording, else the rule records for its source unit."""
        if s.get("ceilings"):
            out = []
            for text in s["ceilings"]:
                ms = [m for m in QT.parse_text(text) if m.kind == "value"]
                if len(ms) != 1:
                    raise SymError(f"{s['id']}: ceiling {text!r} — 값 하나와 형벌·과태료 종류 (예: 3년 이하의 징역)")
                sort = re.search(r"징역|금고|벌금|과태료|과징금|구류|과료|자격정지", text)
                out.append((sort.group(0) if sort else s.get("sort", ""), ms[0].value))
            return out
        src = s.get("src") or ""
        while src and src not in self.ceilings and "." in src:
            src = src.rsplit(".", 1)[0]
        return self.ceilings.get(src, [])

    def _arity(self, name, args, n):
        if len(args) != n:
            v = self.vocab.get(name) or {}
            raise SymError(f"{self.owner}: {name} takes {n} args, got {len(args)} — 선언: {name}({n})"
                           + (f" {v.get('gloss')}" if v.get("gloss") else "")
                           + f". 인자 수를 맞추거나, 뜻이 다르면 다른 이름으로 새로 선언")

    def _free(self, node, scope):
        """Unbound variable-looking names (latin, ≤ 3 chars) in a parse tree."""
        k = node[0]
        if k in ("∀", "∃"):
            return self._free(node[2], scope | set(node[1]))
        if k == "atom":
            return {a for a in node[2] if a not in scope and re.fullmatch(r"[a-z][a-z0-9_]{0,2}", a)}
        if k == "eq":
            return {a for a in node[2:4] if a not in scope and re.fullmatch(r"[a-z][a-z0-9_]{0,2}", a)}
        if k == "ref":
            return {a for a in node[3] if a not in scope and re.fullmatch(r"[a-z][a-z0-9_]{0,2}", a)}
        out = set()
        for x in node[1:]:
            if isinstance(x, tuple):
                out |= self._free(x, scope)
            elif isinstance(x, list):
                for y in x:
                    if isinstance(y, tuple):
                        out |= self._free(y, scope)
        return out

    def formula(self, text, vars_):
        """Lean body of one formula with `vars_` bound, as the declarations use it."""
        tree = Parser(text).parse()
        if self.autofix:            # implicit existential closure: unbound short variables (e, j, e2 …) → ∃ at the top
            free = sorted(self._free(tree, set(vars_)))
            if free:
                self.fixes["implicit_exists"] += 1
                tree = ("∃", free, tree)
        return self.f(tree, set(vars_))

    def lam(self, text, vars_, curried=False):
        """Norm fields take one tuple κ = (x, i, …); vocabulary defs are curried (World → Entity → … → Prop)."""
        body = self.formula(text, vars_)
        idents = [var_ident(v) for v in vars_]
        pat = " ".join(idents) if curried or len(idents) == 1 else "(" + ", ".join(idents) + ")"
        return f"fun w {pat} => {body}"

    # ---- sections ----
    def laws(self):
        """Group law first, then every other law a norm, sanction or deeming comes from."""
        items = [x for k in ("norms", "sanctions", "deemings") for x in self.doc.get(k) or []]
        return [self.law] + sorted({full_id(x, self.law).split(".")[0] for x in items} - {self.law})

    @staticmethod
    def _open_lines(item: dict) -> str:
        """Doc-comment lines for quoted qualifiers: the declaration does not say them."""
        clean = lambda s: str(s).replace("-/", "- /").replace("/-", "/ -").replace("\n", " ")
        return "".join(f"\n    미형식화({clean(q.get('type'))}): {clean(q.get('quote'))} — 이 선언은 이 말을 담지 않는다"
                       for q in item.get("qualifiers") or [] if isinstance(q, dict))

    def emit(self):
        out = header_lines(self.laws()) + ["import Lawlean.Sym", "", "set_option linter.unusedVariables false", "",
               f"/-! 자동 생성: lawlean/lean/symir.py ← {self.doc.get('name', self.law)}",
               "    생성 후 lake build 로 확인. 축(role/class)은 주석으로만 — Lean 의미는 아래 식에서 나온다. -/", "",
               f"namespace Lawlean.Sym.L{self.law.lstrip('L')}", "open Lawlean Lawlean.Sym", ""]
        out.append("/-! ## vocabulary -/")
        dangling_at = len(out)
        defs = [v for v in self.declared if v["kind"] == "def"]
        deferred = []
        for v in self.declared:
            if v["kind"] == "def":
                continue
            if self.q_deferred(v):         # its uses carry the number as a value; declared below only if kept
                deferred.append(v)
                continue
            out += self._vocab_decl(v)
        out.append("")
        for v in self._topo(defs):
            self.owner, self.owner_law, self.owner_src = "def:" + v["name"], self.law, v.get("src")
            out.append(f"/-- 정의 {v.get('src')}{(' — ' + v['note']) if v.get('note') else ''} -/")
            out.append(f"def «{self.lv(v['name'])}» : {lean_type(v['arity'])} :=")
            out.append(f"  {self.lam(v['def'], v['params'], curried=True)}")
        out.append("")

        out.append("/-! ## norms -/")
        for n in self.doc.get("norms", []):
            if id(n) in self.skipped:
                out.append(f"-- skipped {n.get('src')} {n['id']}: kind {q(n.get('kind'))} is not a Modality")
                out.append("")
                continue
            name = self.own(n)
            vs = n["vars"]
            kappa = " × ".join(["Entity"] * len(vs)) or "Unit"
            ax = n.get("axes", {})
            out.append(f"/-- {n['src']} {n.get('slot', '')} · vars ({', '.join(vs)}) · axes "
                       + " ".join(f"{k}={v}" for k, v in ax.items())
                       + (f"\n    {n['note']}" if n.get("note") else "") + self._open_lines(n) + " -/")
            out.append(f"def {name} : NormB ({kappa}) :=")
            out.append(f"  {{ src := {q(n['src'])}")
            out.append(f"    kind := .{n['kind']}")
            for fld in ("subject", "cond", "act", "exempt", "alt"):
                if n.get(fld):
                    out.append(f"    {fld} := {self.lam(n[fld], vs)}")
            if n.get("overrides"):
                out.append(f"    overrides := [{', '.join(q(o) for o in n['overrides'])}]")
            out[-1] += " }"
            out.append("")

        out.append("/-! ## sanctions -/")
        for s in self.doc.get("sanctions", []):
            name = self.own(s)
            caps = []
            for c in s["cap"]:
                lhs = self.f(Parser(c.get("when", "⊤")).parse(), {"x"})
                sides = []
                for c in c.get("any") or [c]:
                    op = "=" if c.get("exact") else "≤"
                    if "won" in c:
                        sides.append(f"m {op} {c['won']}")
                        continue
                    num, den = c["ratio"]
                    of, mv = c["of"], self.vocab.get(c["of"], {})
                    if mv.get("kind") != "measure":
                        raise SymError(f"{s['id']}: cap of {c['of']} must be a measure")
                    self.uses[of].add(self.owner)
                    if mv["arity"] != 1:          # the cap is a quantity of the violator alone
                        if not self.autofix:
                            raise SymError(f"{s['id']}: cap measure {of} must take 1 argument")
                        of = f"{of}/1"
                        self.fixes["arity_variant"] += 1
                        self.vocab[of] = self.auto[of] = {"name": of, "arity": 1, "kind": "measure", "auto": True}
                    sides.append(f"m * {den} {op} {num} * «{self.lv(of)}» w x")
                caps.append(f"({lhs} → {' ∨ '.join(sides)})")
            out.append(f"/-- {s['src']} {s['sort']} ({'필수' if s['mandatory'] else '재량'}, {s['imposer']})"
                       + (f"\n    {s['trigger_note']}" if s.get("trigger_note") else "")
                       + "".join(f"\n    {line}" for line in penalty_notes(s, self.vocab)) + self._open_lines(s) + " -/")
            out.append(f"def {name} : SanctionB :=")
            out.append(f"  {{ src := {q(s['src'])}, sort := {q(s['sort'])}, imposer := {q(s['imposer'])}, mandatory := {str(s['mandatory']).lower()}")
            out.append(f"    subject := {self.lam(s['subject'], ['x'])}")
            out.append(f"    trigger := {self.lam(s['trigger'], ['x'])}")
            out.append(f"    capOk := fun w x m => {' ∧ '.join(caps) or 'True'}")   # no cap stated → no bound
            out.append(f"    violates := [{', '.join(q(v) for v in s.get('violates', []))}]")
            ceil = self._ceilings(s) if self.quantities else []
            if ceil:
                out.append(f"    ceilings := [{', '.join(f'({q(k)}, {QT.lean_value(v)})' for k, v in ceil)}]")
                self._check_caps(s, ceil)
            out[-1] += " }"
            out.append("")

        out.append("/-! ## deemings -/")
        for d in self.doc.get("deemings", []):
            name = self.own(d)
            sc = d.get("scope", {})
            said = [f"{label}: {d[k]}" for k, label in (("when", "요건"), ("to", "대상"))
                    if isinstance(d.get(k), str) and d[k].strip() not in ("", "none")]
            said += [f"풀지 못한 범위: {r}" for r in sc.get("ranges") or []]
            out.append(f"/-- {d['src']}: … 은(는) 범위 안에서 «{d['as']}» 로 본다. 쓰는 쪽: `{name}.extend ctx penal «{d['as']}»`"
                       + "".join("\n    " + x.replace("-/", "- /").replace("/-", "/ -").replace("\n", " ") for x in said)
                       + self._open_lines(d) + " -/")
            out.append(f"def {name} : Deeming :=")
            fields = [f"src := {q(d['src'])}", f"who := {self.lam(d['who'], ['x'])}"]
            if sc.get("uids"):
                fields.append(f"scopeUids := [{', '.join(q(u) for u in sc['uids'])}]")
            if sc.get("allPenal"):
                fields.append("scopeAllPenal := true")
            out.append("  { " + "\n    ".join(fields) + " }")
            self.uses[d["as"]].add(self.owner)
            out.append("")

        if self.doc.get("checks"):
            out.append("/-! ## checks (사람이 쓴 회귀 정리: 벌칙 연결 등) -/")
            for c in self.doc["checks"]:
                self.owner, self.owner_law, self.owner_src = c["id"], self.law, None
                st = Parser(c["statement"]).parse()
                out.append(f"/-- {c.get('note', '')} -/")
                out.append(f"theorem check.{c['id']} : ∀ w : World, {self.f(st, set())} :=")
                out.append(f"  {c['proof']}")
                out.append("")
        out.append(f"end Lawlean.Sym.L{self.law.lstrip('L')}")
        qlines = self._qdecl_lines(deferred)
        if qlines:
            out[dangling_at:dangling_at] = qlines
        if self.auto:
            out[dangling_at:dangling_at] = ["/-- 자동 선언 (식에 쓰였으나 vocab 에 없던 술어; 인자 수는 쓰임에서) -/"] + \
                [f"opaque «{self.lv(nm)}» : {lean_type(v['arity'], 'Nat' if v['kind'] == 'measure' else 'Prop')}"
                 for nm, v in sorted(self.auto.items())]
        if self.dangling:
            decl = ["/-- 아직 형식화하지 않은 규범·벌칙을 가리키는 자리표시자 (그 조문을 형식화하면 대체) -/"]
            decl += [f"opaque «{nm}» : {lean_type(ar)}  -- @{k}[{ref}]" for nm, (k, ref, ar) in sorted(self.dangling.items())]
            out[dangling_at:dangling_at] = decl
        return "\n".join(out) + "\n"

    def _vocab_decl(self, v):
        res = "Nat" if v["kind"] == "measure" else "Prop"
        tag = {"prim": "primitive", "delegated": f"위임({v.get('instrument')})", "ext": f"다른 법령: {v.get('see')}",
               "ot": "불확정 개념", "timely": "시간 불확정 개념", "measure": "수량"}[v["kind"]]
        gloss = f" — {v['gloss']}" if v.get("gloss") else ""
        if v["kind"] in ("ot", "timely"):
            return [f"-- «{v['name']}» : {tag} {q(v.get('phrase'))} @ {v.get('src')}{gloss}"]
        vt = "Quantity.Value → " * (v.get("values") or 0)
        out = [f"/-- {v.get('src', '')} [{tag}]{gloss} -/",
               f"opaque «{self.lv(v['name'])}» : {vt}{lean_type(v['arity'], res)}"]
        if v["kind"] == "delegated":
            out.append(f"def «{self.lv(v['name'])}».delegated : Delegated Unit :=")
            out.append(f"  {{ src := {q(v.get('src', ''))}, instrument := {q(v.get('instrument', ''))}, what := {q(v.get('what', ''))} }}")
        return out

    def _qdecl_lines(self, deferred):
        """Declarations of the value predicates (stems) and of typed names some use kept."""
        out = []
        if self.qdecls:
            out.append("/-- 값을 받는 술어 (N1.1): 이름 속 수·기간·금액·조문은 Quantity.Value 인자로 -/")
            for (stem, nv, ar), (nm, names) in sorted(self.qdecls.items(), key=lambda kv: kv[1][0]):
                out.append(f"opaque «{nm}» : {'Quantity.Value → ' * nv}{lean_type(ar)}  -- ← {', '.join(names[:6])}"
                           + (" …" if len(names) > 6 else ""))
        for v in deferred:
            if v["name"] in self.qkept:
                out += self._vocab_decl(v)
        return out

    def _topo(self, defs):
        names = {v["name"] for v in defs}
        deps = {v["name"]: {t for t in tokenize(v["def"]) if t in names and t != v["name"]} for v in defs}
        done, order = set(), []

        def visit(n, stack=()):
            if n in done:
                return
            if n in stack:
                raise SymError(f"definition cycle: {' → '.join(stack + (n,))}")
            for d in deps[n]:
                visit(d, stack + (n,))
            done.add(n)
            order.append(next(v for v in defs if v["name"] == n))
        for v in defs:
            visit(v["name"])
        return order

    def stats(self):
        owners_norm = lambda s: {o for o in self.uses[s] if not str(o).startswith("def:")}
        used = {s for s in self.uses if not s.startswith("@")}
        shared = {s for s in used if len(owners_norm(s) | {o for o in self.uses[s] if str(o).startswith("def:")}) >= 2}
        kinds = Counter(self.vocab[s]["kind"] if s in self.vocab else "core" for s in used)
        out = {"symbols_used": len(used), "shared_by_2plus": len(shared), "by_kind": dict(kinds),
                "norms": len(self.doc.get("norms", [])), "sanctions": len(self.doc.get("sanctions", [])),
                "deemings": len(self.doc.get("deemings", [])),
                "unused_vocab": sorted(set(self.vocab) - used),
                "quantities": dict(self.qcount)}
        open_ = [x["id"] for k in ("norms", "sanctions", "deemings") for x in self.doc.get(k) or [] if x.get("qualifiers")]
        if open_:                                      # only then: the declarations that do not say all their text does
            out["openly_incomplete"] = open_
        slotted = [n for n in self.doc.get("norms", []) if "effect" in n]
        if slotted:                                    # only then: stats of answers without the slot are unchanged
            out["effects"] = {"norms": len(slotted), "errors": [e for n in slotted for e in check_effects(n)]}
        return out


def to_lean(doc, allow_dangling=False, autofix=False, **quantity_args):
    """(Lean text, stats). quantity_args: quantities, uids, laws, ceilings (see Emitter)."""
    e = Emitter(doc, allow_dangling, autofix, **quantity_args)
    text = e.emit()
    st = e.stats()
    st["autofix"] = dict(e.fixes)
    return text, st
