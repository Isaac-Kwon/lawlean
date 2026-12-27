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
                  "cap": [{"when": f, "won": n} | {"when": f, "ratio": [3,100], "of": measure}], "violates",
                  "ceilings": ["3년 이하의 징역", "3천만원 이하의 벌금"]} ],          // v2, §5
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

A vocab entry may carry `"values": k` (v2, §5): the symbol takes k typed values besides its `arity` entity arguments.

**Core roles:** `행위자 상대방 대상 내용` are shared by all laws and declared in `Sym.lean`.

**Norm variables:** `vars[0]` is the addressee. The other variables are those the condition introduces and the act reuses. The Lean type is `NormB (Entity × …)`.

**Formula grammar** (see `lawlean/lean/symir.py`): `∀/∃ v… . f`, `→ ↔ ∨ ∧ ¬`, `⊤ ⊥`, `Name(v, …)`, `@breach[ID](…)`,
`@unlicensed[ID](…)`, `@trigger[ID](x)`. The parser rejects undeclared symbols, wrong arity, free variables and
shadowing. These are the automatic error signals for model output. sym/v2 adds values (§5): `Name(x, {3년})`,
`@span[30일 이내](a, e)`, `@age[18세 미만](x)`, `@value[1천만원](c)`.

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
   - ~~ranges such as "3년이 경과하기 전에"~~: `@span[3년 미만](a, e)` in v2 (§5)
8. **Axes as checks:** `tgt_class` could be checked against the sort of the `대상/내용` argument. `role=sanction_criminal` defines `Deeming.allPenal` scope, which is the one place an axis has semantics.

## 5. Quantities (N1.1): typed values, sym/v2

Models wrote numbers into symbol names (`30일이내`, `임기3년`, `징역2년이하`, `제28조적용제외`), which became opaque
Lean names such as `T30irinae` or `T16semiman`: nothing about the number could be checked. Numbers are now typed
values (`lean/Lawlean/Quantity.lean`, Lean core only, no Lake dependency); `lawlean/lean/quantity.py` reads them
deterministically from Korean wording and from v1 names.

### 5.1 Values

| Korean | value (JSON in reports) | Lean `Quantity.Value` |
|---|---|---|
| 30일, 3개월, 1년 6개월, 2주, 48시간 | `{"t":"period","days":30}` … | `.period { years := 1, months := 6 }` |
| 18세 | `{"t":"age","years":18}` | `.age 18` (만 나이) |
| 3천만원, 1억5천만원 | `{"t":"money","won":30000000}` | `.money 30000000` |
| 5명, 2회, 3건, 1개소 | `{"t":"count","n":5,"unit":"명"}` | `.count 5 "명"` |
| 100분의 5, 3분의 2, 5퍼센트, 과반수 | `{"t":"ratio","num":5,"den":100}` (as written) | `.ratio (mkRat 5 100)` (exact `Rat`) |
| 1.5배 | `{"t":"times","num":15,"den":10}` | `.times (mkRat 15 10)` |
| 연 1회, 반기 1회 | `{"t":"freq","n":1,"per":{…}}` | `.freq 1 { years := 1 }` |
| 300제곱미터, 5km, 20톤 | `{"t":"amount","num":300,"den":1,"unit":"㎡"}` | `.amount (mkRat 300 1) "㎡"` |
| 3월 31일, 3월 말 | `{"t":"day","month":3,"day":31}` (말 = 0) | `.dayOfYear 3 31` |
| 2027년 12월 31일 | `{"t":"date",…}` | `.date ⟨2027, 12, 31⟩` |
| 제28조, 제1항, 정부조직법 제18조 | `{"t":"ref","uid":"L011357.A28"}` | `.ref "L011357.A28"` |
| 이내·이하·까지 / 미만 / 이상 / 초과·넘는 | `{"t":"bound","cmp":"le","v":…}` | `.bound .le …` (`.lt` `.ge` `.gt`) |

- Ratios are exact rationals, never floats or strings. Ratios compare by value (`5/100 = 1/20`).
- Calendar units are not converted: `1년`, `12개월` and `365일` are three different values. They meet only on the
  calendar, `Date.addPeriod`, which reckons as 민법 제157조·제160조 (first day not counted; a month ends on the
  corresponding day, or the month's last day). Hour and minute periods run from the moment (제156조). Named
  readings, not modelled: periods counted from the day itself ("그 날부터"), extension over holidays (제161조).
- Meanings: `Quantity.span c p w a e` — event e, measured from event a, stands in relation c to the end of period
  p (`.le` 이내, `.ge` 경과, `.lt` before it has run); `Quantity.ageIs c n w x` — the age of x; `Quantity.denotes w c v`
  — entity c stands for value v. `time` and `age` are opaque facts of the world.
- Not values: ordinals and terms (제3자, 제1심, 제2종, 5급, 2차), numbers that only tell two names apart (사유2),
  a bare number without unit. `1주` is a week only when a period word follows (else a share); `3월 이내` (older
  statutes) is three months; `2024년` is a calendar year, not a period; won only after 원, or in names after a
  money word with 억/만 (`벌금7천만`); a foreign currency is never won.

### 5.2 Re-emitting v1 documents (no model rerun)

`symir.Emitter` (default `quantities=True`) reads every symbol name with digits (`quantity.parse_name`):

| name | becomes |
|---|---|
| `30일이내(a, e)`, `기한30일이내(a, e)` | `Quantity.span .le { days := 30 } w a e` |
| `5년경과(a, e)` / `2년미경과(a, e)` / `5년마다(a, e)` | `span .ge …` / `span .lt …` / `span .le …` (periodic: next event within) |
| `18세미만(x)`, `만65세이상(x)` | `Quantity.ageIs .lt 18 w x` |
| `3년(c)` | `Quantity.denotes w c (.period { years := 3 })` |
| `임기3년(x)`, `징역2년이하(x)`, `재적위원3분의2찬성(e)` | a predicate over values: `«임기□» (.period { years := 3 }) w x` |
| `제28조적용제외(x)`, `제1항위반(e)` | `«□적용제외» (.ref "L011357.A28") w x` |

- The stem (the name with each value as □) is one predicate per group (`«임기□»` serves 임기2년, 임기3년, 임기4년), so
  the value is an argument that a check can read and compare across norms and laws.
- An article reference is resolved where it is used: `제1항` in a norm of 제15조제2항 is `L….A15.P1`; a reference to
  another statute needs its name before the number (`정부조직법18조`) and resolves through laws.jsonl. A resolved Uid
  must exist in units.jsonl; otherwise, or without a unit list, the name is kept. When the statute text of the unit
  is known and cites that article only for another statute (`「산지관리법」 제14조ㆍ제25조제1항` behind a name
  `제25조제1항`), the name is kept too (`ref_other_law`): the model dropped the statute name.
- Kinds converted: `prim`, `ot`, `timely`, `ext`. A `def` keeps its formula (its body is converted), `delegated` and
  `measure` keep their records.
- Kept and counted: ordinals, trailing indexes, names whose digits are not understood (`형법129to132적용`,
  `별표5해당`), unresolved references. Nothing is guessed: the old name stays and the use is listed.
- Sanctions get `ceilings : List (String × Quantity.Value)` (법정형/상한 with the sanction word), from the rule
  records of `lawlean.extract.sanction` (sanctions.jsonl of extract_rules), compared with the model's `won` caps.
- `emit_group` returns `quantities` (counts, one record per use, sanction checks); `scripts/quantities.py` runs the
  whole corpus, checks the values against the article text and elaborates a sample.

### 5.3 sym/v2 grammar (for the next model run)

```
arg  := VAR | '{' 값 '}'                       값 = statute wording of exactly one value: 3년, 30일 이내, 3분의 2 이상,
atom := … | '@span[' 기간 비교 '](' a ',' e ')'      5천만원 이하, 18세 미만, 연 1회, 100분의 5, 1.5배, 제28조
          | '@age[' 나이 비교 '](' x ')'
          | '@value[' 값 '](' c ')'
```

- `Name(x, {3년})`: the vocab entry declares `"values": 1` (`"arity"` counts entity arguments only); Lean
  `«임기» : Quantity.Value → World → Entity → Prop`.
- `@span[30일 이내](a, e)`, `@span[5년 경과](a, e)`, `@span[3년 미만](a, e)` ("경과하기 전"); the comparison word is
  required. `@age[18세 미만](x)`. `@value[1천만원](c)` for a constant.
- Sanctions: `"ceilings": ["3년 이하의 징역", "3천만원 이하의 벌금"]` (wording; one value per entry).
- A literal that does not read as exactly one value is a parse error (the retry signal). A symbol name with a
  number and unit is still accepted from v1 answers and converted as in §5.2; v2 prompts ask for values instead.
- To do with the next model run (not now): prompt text (`prompts/task_sym.md`), examples, and a check that every
  value occurs in its source article (as `scripts/quantities.py` does for v1).

## 6. Optional effect slot (`prompts/task_sym_effect.md`)

A norm entry, or a skip entry, may carry `"effect": [{"kind", "what", "span", "value"?, "anchor"?, "holder"?,
"unless"?}]`: what the sentence itself does, in words of the statute. `value` is `{"num", "unit", "bound"}`.

- Kinds: create, end, transfer, change, void, voidable, valid, bar, deemed, presumed, period, amount, exclude.
- Absent or `[]` when the sentence states none. Answers without the slot are read and emitted as before.
- Checked by `symir.check_effects(entry, text)` (closed lists, number form, `span` and `unless` quoted from the text).
  Problems are reported (`stats["effects"]`, and by `scripts/ir_prompt_trial.py score`); they do not reject an answer.
- The Lean emitter does not read the slot. It is not yet connected to `lean/Lawlean/Effect.lean`.
- Not covered by the slot: powers (the kind already says it), definitions and classification, priority, the content of
  incorporated rules (준용), computation expressions (formulas, brackets, rounding, sums, table lookup), links to other
  articles, doctrinal attributes, counterparties.
- Trial of 2026-12-27 (28 articles, small model): 52 items, kind, span and value right in all; holder often missing;
  no item on `skip:deeming` entries; no kind for "does not lapse" or "is not suspended".

## 7. Slots added by splitting (`corpus.slots.article_slots(..., split=True)`)

A predicate joined by a modal connective without a comma, and a "may" in a proviso, get slots of their own with a letter
after the number (`N3b`). Every other id is that of the unsplit segmentation, so an old `N3` is the new `N3`; where a
clause was cut, the old answer for `N3` covered what is now `N3` and `N3b`. Readers of stored answers choose the
segmentation from the ids the answer uses. New sym runs split; stored runs are read unsplit.

## 8. Other readings and certainty (`prompts/task_sym_alts.md`, optional)

Per entry `p` and up to two `alts`; `choices` (scope, items, holder, term) where the text leaves a point open; per norm
`fit` and `weak`; per article `refs` for references the rules did not settle. The first reading is the answer: an alt is
checked as a norm (`symir.check_alts`) and dropped when it fails; other bad figures are dropped and counted
(`llmops/certainty.py`). The export and the Lean output use the first reading only. `p` and `fit` are a model's ordering,
not calibrated probabilities until measured.
