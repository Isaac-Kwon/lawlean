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
| `Scope`   | `LawScopeFilter` (exclusion list + subsidiarity), `restrict`; instances for 행정절차법 제3조, 행정기본법 제5조제1항 | a restricted norm never applies to an excluded matter; restriction only removes conflicts |
| `Subject` | `SubjectClass` (22 classes, two trees), `Below` (decidable), `holds`, `Sound`, `HolderReading`, `HolderUnder` | inclusion of classes is inclusion of meanings under `Sound`; text-defined edges need no hypothesis; 외국인 is not below 국민 |

## Assumption register

| Name | Kind | Claim | Basis |
|---|---|---|---|
| `C.foreigner-definition` | borrowed definition (not contested) | 외국인 ↔ 사람 ∧ ¬국민 | 출입국관리법 제2조제2호 |
| `SubjectClass.Sound` | hypothesis bundle (like `Base.taxonomy`) | every edge of the class graph holds of the meanings | edge bases in `parentsWithBasis` (민법 제3조·제34조, 국가공무원법 제2조제2항제2호, …) |

Constitution and Civil Act assumptions are listed in their own module docs and added here as they land.

## Design choices worth checking

- `EffectKind.procedural` includes the defect of an administrative decision taken without a required step;
  the family is about *where* the consequence bites (inside a procedure), not about public vs. private law.
- `PeriodMode.criminalExecution` does not move a last day that falls on a holiday: 형법 has no such rule and
  release must happen on the last day (형법 제86조, 형의 집행 및 수용자의 처우에 관한 법률 제124조제2항).
- `adminMode unfavourable` applies 행정기본법 제6조제2항 단서; "unfavourable to the citizen" is an input.
- `SubjectClass` puts 피의자·피고인·형사피해자 under `legalSubject`, not `person`: juristic persons can be
  prosecuted (양벌규정). 체포·구속된 자 is under `person`.
- 국민 and 외국인 are not disjoint by construction; use `foreignerDefinition` when a proof needs it.

## Not covered

- Periods in hours, months and years (calendar arithmetic stays in `lawlean/graph/legal.py`).
- 행정기본법 제7조 enforcement-date computation beyond the counting rule (the relation between the expiry day
  and the first day in force is not modelled).
- A machine-readable export of the foundation vocabulary for the LLM packet (would let prompts and checks
  use these names; not started).
- Wiring `EffectKind` into defect N1 in `lawlean/lean/defects.py` (sym output carries no effect family yet).
