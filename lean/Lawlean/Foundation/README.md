# Lawlean foundation layer (hand-written)

Modules under `lean/Lawlean/Foundation/`, `lean/Lawlean/Constitution/` and `lean/Lawlean/CivilAct/` are written
by hand from the pinned corpus (legalize-kr `430ea6e8`). They are never generated and never overwritten by a
pipeline stage. Generated Lean for other laws may use their names.

## Rules

1. **Text decides definitions.** A definition restates what the statute says. Where the text delegates
   ("법률로 정한다"), the gap stays visible (`Delegated`, an opaque predicate, or a parameter).
2. **Interpretation is a named assumption.** A contested reading is an `Assumption` (name, claim, basis) or a
   named `HolderReading`. A theorem that needs it takes it as a hypothesis, so the dependency shows in the
   signature. No `axiom`, no `sorry`.
3. **Judgments stay parameters.** Evaluative terms ("필요한 경우", "현저히", "불리한 경우") are opaque
   predicates or explicit arguments; the library never decides them.
4. **Source text is checked.** Every `Source` literal (`⟨"L001444.A12.P3", "…"⟩`) is compared with the
   corpus by `tests/lean/test_foundation_sources.py`.
5. **Findings are review candidates.** Nothing here labels a provision as an error.

## Modules (L3.1)

| Module | Gives | Main facts proved |
|---|---|---|
| `Basic`   | `Source`, `Assumption` | — |
| `Effect`  | `EffectKind` (sanction / civil / procedural), `Effect`, `Consequence`, `Unbacked` | every family is inhabited; a norm backed by a civil or procedural effect is not unbacked |
| `Period`  | `PeriodMode` (6 modes), `CountingRule`, `Expires` (spec), `expiry` (computable, day/week units) | `expiry` meets the spec; expiry is unique; 형소법 제66조 본문 = 민법 for day periods; the burden rule of 행정기본법 제6조제2항 always ends earlier than the civil rule |
| `Scope`   | `LawScopeFilter` (exclusion list + subsidiarity), `restrict`; instances for 행정절차법 제3조, 행정기본법 제5조제1항 and the self-exclusions of 제30조제3항, 제36조제8항, 제37조제8항 (an item can limit named provisions only: `within`) | a restricted norm never applies to an excluded matter; restriction only removes conflicts |
| `Subject` | `SubjectClass` (22 classes, two trees), `Below` (decidable), `holds`, `Sound`, `HolderReading`, `HolderUnder` | inclusion of classes is inclusion of meanings under `Sound`; text-defined edges need no hypothesis; 외국인 is not below 국민 |

## Assumption register

| Name | Kind | Claim | Basis |
|---|---|---|---|
| `C.foreigner-definition` | borrowed definition (not contested) | 외국인 ↔ 사람 ∧ ¬국민 | 출입국관리법 제2조제2호 |
| `SubjectClass.Sound` | hypothesis bundle (like `Base.taxonomy`) | every edge of the class graph holds of the meanings | edge bases in `parentsWithBasis` (민법 제3조·제34조, 국가공무원법 제2조제2항제2호, …) |

Constitution (L3.2, `lean/Lawlean/Constitution/`). Readings are passed as values, so each theorem names the
one it uses; where two readings exist, both are defined and neither is the default.

| Name | Kind | Claim | Basis |
|---|---|---|---|
| `C.foreigner-dignity` | `HolderReading` (example) | 제10조 제1문 reaches foreigners (`person`) | doctrine of rights of human beings; which rights belong there is disputed |
| `C.A6.treaty-rank-by-consent` | `TreatyRankReading` | treaty with Assembly consent ranks as statute, otherwise as decree | 제6조제1항 with 제60조제1항; contested for some treaties |
| `C.A11.grounds-exhaustive` / `C.A11.grounds-illustrative` | `GroundsReading` | the grounds list of 제11조제1항 제2문 is closed / open | wording vs. doctrine |
| `C.A16.text-only` / `C.A16.proviso-applies` | `HomeSearchReading` | the 단서 of 제12조제3항 does not / does reach home searches (제16조 제2문) | 제16조 has no 단서; disputed |
| `C.A37.form-statute` / `C.A37.form-delegated` | `FormReading` | "법률로써" means a statute / also a lower rule under specific delegation | wording vs. 제75조·제95조 |
| `A27.P4.presumption.statement` | the clause itself as hypothesis | defendant ∧ ¬final conviction → treated as not guilty | 제27조제4항 |

## Design choices worth checking

- `EffectKind.procedural` includes the defect of an administrative decision taken without a required step;
  the family is about *where* the consequence bites (inside a procedure), not about public vs. private law.
- `PeriodMode.criminalExecution` does not move a last day that falls on a holiday: 형법 has no such rule and
  release must happen on the last day (형법 제86조, 형의 집행 및 수용자의 처우에 관한 법률 제124조제2항).
- `adminMode unfavourable` applies 행정기본법 제6조제2항 단서; "unfavourable to the citizen" is an input.
- `SubjectClass` puts 피의자·피고인·형사피해자 under `legalSubject`, not `person`: juristic persons can be
  prosecuted (양벌규정). 체포·구속된 자 is under `person`.
- 국민 and 외국인 are not disjoint by construction; use `foreignerDefinition` when a proof needs it.
- Constitution `chapter1`/`chapter2`: "모든 국민" is recorded as holder `national`, "누구든지" as `person`;
  `ClauseKind` is read off the verb, not off doctrine (an `endeavour` clause may or may not be enforceable).
  Narrow holders are mapped to the nearest class: 제28조 "구금되었던 자" → `arrestee`, 제21조제4항 "피해자" →
  `legalSubject`; 제29조제2항 names several groups and is handled by `A29.P2.group`, not by `holder`.
- 제12조제3항 단서 "사후에 영장을 청구할 수 있다" is read as: in the listed cases a warrant requested afterwards
  replaces the prior one; with no warrant at all the clause is violated (`A12.P3.met`).
- `restrictionAllowed` = 제37조제2항 permits ∧ 제21조제2항 does not bar; licensing of expression and assembly
  is therefore excluded regardless of necessity.
- Constitutional clauses are not axioms. A theorem that relies on one takes it as a hypothesis
  (`A27.P4.until_final`) or proves a fact about its definition (`A12.P3`, `A29.rules`, `A37.P2`).

## Constitution coverage (L3.2)

| Part | Recorded (`Source` + `Clause`) | Formalised (definitions + theorems) |
|---|---|---|
| 제1장 제1조–제9조 | all 17 paragraphs | 제2조제1항 (delegation), 제6조제1항 (treaty rank reading) |
| 제2장 제10조–제39조 | all 76 paragraphs | 제10조, 제11조제1항, 제12조제3항, 제12조제7항 (+ 제2항), 제13조제1항 전단, 제16조, 제21조제2항, 제27조제4항, 제29조, 제37조제2항 |
| 전문, 제3장–제10장, 부칙 | — | — |

Not formalised in chapter 2 (recorded only): the content of each freedom (what counts as interfering), double
jeopardy (제13조제1항 후단), retroactive legislation (제13조제2항), the social rights' content (제31조–제36조),
the duties of 제38조·제39조, 제37조제1항 (unenumerated rights).

## Civil Act core (L3.3, `lean/Lawlean/CivilAct/`)

| Module | Recorded | Formalised |
|---|---|---|
| `Period`     | 제155조–제161조 | each switch of `PeriodMode.civil` tied to its article (제157조 본문·단서, 제161조); weeks as days (제160조); age rule (제158조) |
| `Validity`   | 제5조, 제10조, 제17조, 제103조, 제104조, 제107조–제110조, 제130조, 제133조, 제139조–제141조, 제143조–제146조, 제151조제1항 | `ActFacts` → `defects` → `initial` status; `step`/`run` over rescission, confirmation, deemed confirmation, lapse, ratification, refusal; retroactivity; who may rescind; good-faith third parties |
| `Vocabulary` | 제3조, 제4조, 제18조, 제98조, 제99조, 제777조 (source only) | definitions as propositions; 물건 = 부동산 ⊎ 동산 under 제99조제2항; `standardTerms` (word → defining unit → base symbol) |

Modelling choices in `Validity` (stated in the module): a void ground wins over a voidable one; an
unauthorised agency contract without a void ground is `pending` even with a voidable ground; judgments
(공정을 잃음, 중요부분, 중대한 과실, 알 수 있었음) are Boolean findings in `ActFacts`; 제146조 counts completed
years outside Lean.

## Not covered

- Periods in hours, months and years (calendar arithmetic stays in `lawlean/graph/legal.py`).
- 행정기본법 제7조 enforcement-date computation beyond the counting rule (the relation between the expiry day
  and the first day in force is not modelled).
- A machine-readable export of the foundation vocabulary for the LLM packet (would let prompts and checks
  use these names; not started).
- Wiring `EffectKind` into defect N1 in `lawlean/lean/defects.py` (sym output carries no effect family yet).
