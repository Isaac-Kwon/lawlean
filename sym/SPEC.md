# Symbolic IR (sym) — v0 draft

**Goal:** an IR detailed enough that Lean follows *mechanically* (`lawlean/lean/symir.py`, no LLM in the last step).
The v3 axes (role / to_class / obj_class / tgt_class) stay as classification for analysis and QA. They do not
carry Lean semantics; only the formulas below do.

Worked example: [`examples/L011357.sym.json`](examples/L011357.sym.json) (개인정보 보호법 제2조·제15조①·제34조①·
제64조의2①·제69조·제75조②17호) → `lean/Lawlean/Examples/SymPIPA.lean`. The Lean target is `lean/Lawlean/Sym.lean`.

```
python3 scripts/gold_to_lean.py --sym sym/examples/L011357.sym.json --out lean/Lawlean/Examples/SymPIPA.lean --stats
```

The generated example builds with Lean v4.36.0 (`cd lean && lake build`, 1c4085a), including the regression theorem. Re-run it after regenerating.

## 1. Why (what the v3 IR could not give)

`scripts/gold_to_lean.py` on the v3 gold produced 777 opaque predicates for 429 norms. Each phrase became one
predicate, and most were used once. The result was well-formed Lean in which nothing could be proved. What
was missing:

| gap | v3 | sym |
|---|---|---|
| who/whom/what of an act | one string ("지체 없이 해당 정보주체에게 항목을 알림") | event `e` + shared roles `행위자(e,x) 상대방(e,y) 대상(e,o) 내용(e,c)` |
| defined terms | text | `def` symbols linked to 제2조 (`개인정보처리자`, `정보주체`, `처리` …), used by every norm |
| "해당 정보주체", "모든 …" | text | variables and quantifiers (`∀ y. 정보주체(y,i) → …`) |
| exceptions | one `exc` list | `exempt` (면제), `alt` (대체 이행), condition-level `¬ …` (단서 inside one 호) |
| sanctions | text conditions | trigger formula over `@breach[N]` / `@unlicensed[N]` of the punished norm, plus a numeric cap |
| deeming | `kind=deeming` with no meaning | `Deeming` with `who` and scope (`uids` or `allPenal`) |

## 2. File format

```jsonc
{ "law": "L011357",
  "vocab": [ {"name": "정보주체", "arity": 2, "kind": "def", "params": ["y","i"], "def": "…", "src": "L011357.A2.I3"} … ],
  "norms": [ {"id": "A34.P1.I1", "src": "…", "slot": "N1", "kind": "obligation", "vars": ["x","i","k","a"],
              "subject": "…", "cond": "…", "act": "…", "exempt": "…", "alt": "…", "axes": {…}} ],
  "sanctions": [ {"id", "src", "sort": "과징금|과태료|형벌", "imposer", "mandatory", "subject", "trigger",
                  "cap": [{"when": f, "won": n} | {"when": f, "ratio": [3,100], "of": measure}], "violates"} ],
  "deemings":  [ {"id", "src", "as": "공무원", "who": f(x), "scope": {"uids": [...]} | {"allPenal": true}} ],
  "checks":    [ {"id", "statement": f, "proof": "<Lean tactic>"} ] }
```

**vocab kinds:**
- `prim`: opaque, for human review.
- `def`: a formula over `params`, ordered topologically; cycles are rejected.
- `delegated`: opaque plus a `Delegated` record, replaced when the 시행령 is formalized.
- `ot`: open texture, mapped to `OT.evaluative` / `Sym.evaluative2`.
- `timely`: `Sym.timely`, the gap between two events against an `OT.threshold`.
- `measure`: `World → Entity → Nat`.
- `ext`: a term defined in another law, a 03g candidate.

**Core roles:** `행위자 상대방 대상 내용` are shared by all laws and declared in `Sym.lean`.

**Norm variables:** `vars[0]` is the addressee. The other variables are those the condition introduces and the act reuses. The Lean type is `NormB (Entity × …)`.

**Formula grammar** (see `lawlean/lean/symir.py`): `∀/∃ v… . f`, `→ ↔ ∨ ∧ ¬`, `⊤ ⊥`, `Name(v, …)`, `@breach[ID](…)`,
`@unlicensed[ID](…)`, `@trigger[ID](x)`. The parser rejects undeclared symbols, wrong arity, free variables and
shadowing. These are the automatic error signals for model output.

## 3. Semantics (Sym.lean)

- `applies = subject ∧ cond ∧ ¬exempt`; `fulfilled = act ∨ alt`.
- obligation `violatedBy = applies ∧ ¬fulfilled`; prohibition `violatedBy = applies ∧ act`.
- `unlicensed = subject ∧ act ∧ ¬(cond ∧ ¬exempt)`. This covers "허가 규범을 위반하여" (제64조의2①1호 → 제15조①).
- `SanctionB.capOk w x m` holds when the amount m is within the cap. A ratio cap is written without division: `m*100 ≤ 3*전체매출액`.
- `Deeming.extend ctx penal p` widens p to `who` only when `ctx` (the provision being applied) is in scope.

The example includes one regression theorem: a breach of 제34조①1호 triggers 제75조②17호. Its proof is
`⟨i, k, a, Or.inl h⟩`. This is the kind of statement the v3 output could not express.

## 4. Open design choices

1. **Sorts:** we use one-sorted `Entity` with sort predicates, versus typed Lean sorts (Person / Info / Event). One-sorted keeps cross-law conflict checks simple; typed sorts catch more errors.
2. **Events and roles:** we use a neo-Davidsonian design with 4 fixed roles, versus n-ary verbs (`알리다(x,y,c)`). Events let 15조②, 20조, 34조① share `알림`. Open: whether to add roles such as 목적, 수단 and 시점.
3. **Norm-to-norm conditions:** 15조① "수집 목적 범위에서 이용" really means "lawfully collected". Should `cond` be allowed `@licensed[A15.P1.N1]`? The example simplifies this to "수집한".
4. **Implicit bindings:** in 34조①, the processor is the one processing `i`, and 해당 정보주체 = the subjects of `i`. These are not in the text. Proposal: mark them `implicit: true` so a human confirms them.
5. **Lexicon scope:** verbs and roles (알림, 동의, 수집, 공무원) go in a global lexicon; defined terms go per law and are linked through 03g. This needs a naming rule.
6. **Who writes sym:**
   - Option A: an LLM writes formulas directly, with the parser as schema and retry.
   - Option B: two steps, v3 IR then sym.
   - Output is roughly 3–5× longer than v3 compact.
   - Proposal: Opus writes the gold sym for a few articles first, then measure the local models with the parser's error rate as a metric.
7. **Not yet modelled:**
   - 준용 (mutatis, `제26조제8항에 따라 준용`)
   - agency ("스스로 또는 다른 사람을 통하여")
   - 가명정보
   - multi-호 sanctions in full
   - ranges such as "3년이 경과하기 전에"
8. **Axes as checks:** `tgt_class` could be checked against the sort of the `대상/내용` argument. `role=sanction_criminal` defines `Deeming.allPenal` scope, which is the one place an axis has semantics.
