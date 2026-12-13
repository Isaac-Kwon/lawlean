# 개인정보 보호법 (L011357) — reference formalization

The whole Personal Information Protection Act as a hand-written intermediate representation (IR),
generated into Lean 4 modules that build with lake. Every article (의N articles and 벌칙 included) is
represented. Each addendum unit (부칙) has a recorded status. The Enforcement Decree is not covered.

Text: the pinned legalize-kr corpus (`430ea6e8`), 법령MST 289415 (공포 2026-09-08, 시행 2027-03-09).
The pinned text is the version in force from 2027-03-09. 제32조의2제1항 단서 and 제75조제2항제15호
start on 2027-07-01 (부칙 제21445호).

## Layout

| Path | What |
|---|---|
| `pipa/src/vocab.pipa` | the shared vocabulary: nouns, events, relations, open-texture words, delegations |
| `pipa/src/ch01.pipa` … `ch10.pipa` | one file per chapter (제3장 split into `ch03a`, `ch03b`); new words at the top of each file |
| `pipa/src/buchik.pipa` | status of every addendum unit |
| `scripts/pipa_build.py` | validates the IR and generates everything below |
| `lean/Lawlean/PIPA/Framework.lean` | hand-written: registry records, `PenaltySpec`, numeric helpers, `NormB.restrictTo` |
| `lean/Lawlean/PIPA/Checks.lean` | hand-written theorems: overrides, scope exclusions, sanction links, penalty ranges |
| `lean/Lawlean/PIPA/Conflicts.lean`, `CreditInfo.lean` | hand-written: conflict candidates closed in Lean (outcome table in `lean/Lawlean/PIPA/README.md`) |
| `lean/Lawlean/PIPA/{Source,Vocab,Terms,Ch01..Ch10,Registry}.lean` | generated |
| `pipa/build/L011357.pipa.json` | the IR as data: elements, formulas, relations, vocabulary, addenda |
| `pipa/build/coverage.json` | per unit: which element represents it, or why not |
| `pipa/build/text_and_formula.md` | each unit's text next to its formulas |
| `pipa/REVIEW.md` | review sheet for a legal reviewer |
| `tests/pipa/test_pipa.py` | source text, coverage, generated files up to date, no `sorry`/`axiom`, sanction links, lake build |

## Build and test

```
PYTHONUTF8=1 python scripts/pipa_build.py            # regenerate (prints the coverage summary)
PYTHONUTF8=1 python scripts/pipa_build.py --check    # fail if outputs are stale or any unit is unaccounted
PYTHONUTF8=1 python scripts/pipa_build.py --dry --range A58-A64_2   # validate only, report a range
PYTHONUTF8=1 python scripts/pipa_build.py --stats    # vocabulary statistics
cd lean && lake build Lawlean.PIPA
PYTHONUTF8=1 python -m pytest tests/pipa             # LAWLEAN_SKIP_LAKE=1 skips the lake build
```

The generator needs the pinned corpus at `<workspace>/data/legalize-kr` and refuses any other commit.

## Coverage

| | count |
|---|---|
| units (조·항·호·목) | 1022: 904 represented, 18 deleted (삭제), 100 containers (no text of their own; all children accounted), 0 not represented, 0 unaccounted |
| articles | 131: 129 full, 2 deleted |
| elements | 1140: 472 norms, 566 definitions, 87 sanctions, 10 deemings, 5 named assumptions |
| relations between provisions | 73 (notwithstanding, mutatis, exclusion, subsidiarity, crossException, equivalence) |
| vocabulary | 1122 PIPA words, plus Base and Foundation symbols reused (never redeclared) |
| addenda | 54 units, all with a status |

## The IR

A `.pipa` file is a list of statements. A statement starts at column 0. Its attributes follow on
indented `key: value` lines. An indented line without a key continues the previous value. `#` starts
a comment line.

Vocabulary (one meaning per word for the whole Act; the generator rejects a second declaration and
any word that already exists in `Base` or `Foundation`):

```
noun 개인정보처리자 …            event 수집 …              rel 귀속/2 a belongs to b …
ot 필요/2 "필요한" …             timely 지체없이 "지체 없이" …
lean 십일이내/2 `fun w a e => Lawlean.PIPA.withinDays 10 w a e` …
ext 국세강제징수/1 "국세징수법 (강제징수)" …
deleg 대통령령63조/1 @A63.P1.I3 대통령령 "그 밖에 … 대통령령으로 정하는 경우"
measure 매출액/1 the total turnover of x
vdef 처리목적(e p) …
  : 목적(p) ∧ 목적의(e,p)
```

Elements (`@` gives the statute units an element represents; `@A62.P3.I1..3` is a range):

```
def NAME(params) @units          : body
norm NAME obligation|prohibition|permission|power|right|constitutive|declaration|… @units
  vars: x i e
  subject: … cond: … act: … exempt: … alt: …
sanction NAME 형벌|과태료|과징금|몰수추징 @units
  subject: …(x)   trigger: …(x)   penalty: prison 5 fine 50000000 [joint]
  cap: ratio 3/100 of 매출액 when …   cap: won 2000000000 when …   imposer: …   mandatory: yes|no
deeming NAME @units   who: …(x)   as: SYMBOL   scope: allPenal | L011357 | L001692.A129 …
assume NAME @units    claim: …   basis: …   contested: yes|no
relation KIND SOURCE -> TARGET, … @units   encoded: …   note: …
consequence NAME EFFECT @units   for: all-duties | NAME …
skip @units reason
addendum B21445.A1 STATUS | note                 (buchik.pipa only)
```

Each element can carry `reading:` (an interpretation chosen where the text allows more than one),
`note:`, `question:` (open for a reviewer) and `finding:` (a review candidate). These go into the Lean
docstrings, the JSON and `REVIEW.md`.

Formulas use the sym grammar (`∀ ∃ ¬ ∧ ∨ → ↔ =`, lowercase latin variables). Events are
neo-Davidsonian, with the roles 행위자, 대상, 상대방 and 내용. Two macros are available:
`V[e; actor, object, recipient, content]` names the event, and `!V[actor, …]` introduces a fresh one.
`_` skips a role. Other references:

- `A15.P1.ground(x,i,c)` cites another element.
- `@breach[A23.P1](x,i,e)` and `@unlicensed[A15.P1.collect](x,i,c)` link a sanction to the norm it enforces.
- `@trigger[A70.I1](p)` cites another sanction's trigger.
- `§A64_2(r)` cites a provision as an entity.

Open-texture words (`ot`) are keyed to the unit that uses them, so "필요한" in 제15조 and "필요한" in
제58조 stay distinct judgments. A `vdef` may not contain one.

## Design choices

- **One vocabulary.** Subjects, acts, objects, conditions, exceptions and modifiers are separate words
  joined by roles and relations, and no predicate stands for a whole clause. In total 1769 symbols are
  used, and 631 of them in more than one article.
- **Structure stays visible.** A proviso (다만) becomes `exempt`, `alt` or a separate norm. 각 호 become
  one definition per item, or a disjunction whose units list the items. 준용 and deemings are
  `Deeming` records with a scope. "…에도 불구하고" and cross-references are `relation` records, and
  their effect lives in a named formula field.
- **Implied duties are written and marked.** Some sanctions cite a provision that only grants a power.
  Examples: "제63조제1항에 따른 자료제출 요구에 … 거부", "제64조제1항에 따른 시정조치 명령에 따르지
  아니한". In these places the matching duty is an explicit norm (`A63.P1.submit`,
  `A63.P2.tolerate`, `A64.P1.obey`, `A28_9.P1.obey`, `A11_2.P2.submit`, `A32_2.P6.false`) with a
  review candidate.
- **Sanctions are linked to the norms they enforce.** Each sanction's `violates` list and the
  `Registry.consequences` entries follow the links through definitions and other sanctions' triggers.
  The review sheet lists the sanctions under each norm. Four sanctions have no norm in the Act, by
  design: the offences of 제70조 and its 양벌 (제74조제1항).
- **Tense.** "처리하거나 처리하였던 자" and similar phrases are folded into one predicate, with a reading.
- **Addenda** say which version of a rule applies in time. The Lean model holds one version (the
  pinned text), so addenda are recorded as statuses, not as norms.

## Foundation reuse and local gaps

The modules reuse the following foundation pieces:
- `Foundation.Source`, `Assumption`, `Effect`, `Consequence` and `LawScopeFilter` (`Checks.scopeFilter`, 제6조);
- the Base vocabulary (사람, 법인, 공무원, 법원, 국회, 고의, 과실, 손해, 징역, 벌금, 몰수, 추징 …);
- the `Sym` norm, sanction and deeming records.

Some concepts are missing from the foundation layer or too weak for the Act. These are defined
locally, marked `LOCAL` in `Framework.lean`, and listed as requests to the owners of `Foundation`
and `Sym`:

1. **`LawScopeFilter` for `Sym.NormB`.** `LawScopeFilter.restrict` works on `Core.Norm` only.
   `NormB.restrictTo` does the same for bound norms (제6조, 제58조).
2. **Prison terms in sanctions.** `Sym.SanctionB.capOk` bounds money only, so `PenaltySpec` records
   the prison years and the 또는/병과 form of 벌칙.
3. **Measures of entities.** The numeric helpers are `years`, `ageYears`, `count`, `yearGap` and
   `withinYears`. The Act also needs terms of office, age (만 14세), member counts (9명), months
   (6개월, 60개월), money amounts (20억원, 연 100분의 6) and turnover (`measure 매출액`).
   `Foundation.Period` counts days only.
4. **A grade measure.** 고위공무원단 and 3급 이상 are written with `count "직급"`; a proper
   `grade` would be clearer.
5. **Senses missing from Base.** Several Base words have a different sense from the one the Act
   needs, so PIPA declares a separate word for the Act's sense:

   | Base word (its sense) | PIPA word (the Act's sense) |
   |---|---|
   | 검사 (prosecutor) | 검사함 (inspection) |
   | 기피 (challenge of a judge) | 기피함 (evading an inspection) |
   | 명령 (judicial ruling) | 명령함 (administrative order) |
   | 관할 (court jurisdiction) | 수사관할 (competent investigative body) |
   | 결정 (court decision) | 결정함 |
   | 정당 (political party) | 정당하게 (fairly) |

   Base may want these senses too.

## Not covered

- The Enforcement Decree (시행령). Delegations to it are `deleg` words with their units.
- The temporal validity of addenda (see `buchik.pipa`).
- Quantities that the text leaves to the decree (amounts of fines, detailed criteria).
