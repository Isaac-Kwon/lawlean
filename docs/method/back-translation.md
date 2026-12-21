# Lean to Korean reading (back-translation)

Task L2.4 and its follow-up. A deterministic, model-free reading of Lean declarations in Korean, used (1) to compare
what the Lean says with the statute text, and (2) to give a human reader a Korean line beside each declaration.
Findings are review candidates, never verdicts: the reading repeats what the Lean says, also where the Lean is wrong
(a reading that reproduces a defect is useful), and it never adds words. A construct it cannot verbalise is marked
`⟦읽을 수 없음: reason⟧` and listed in the `unreadable` field.

## Tools

| What | Command |
|---|---|
| Per norm, with recall and missing objects against the statute | `lawlean-cli lean backtranslate --lean FILE… [--conversion conversion.json]` |
| Reading of norms and other declarations, three formats | `lawlean-cli lean to-korean --lean FILE… \| --law UID [--mode norms\|declarations] [--format md\|jsonl\|tsv] [--out DIR]` |
| Field `reading_ko` on every norm record of the export | `python -m lawlean.export … --reading-ko` (optional; off: output unchanged) |

`--mode declarations` (default) prints, per declaration, the source statute text when it can be recovered (the
`@[law "UID"]` doc comment, the `--| 원문` comment lines of a human version, or the unit text when `LAWLEAN_UNITS`
is set), the Lean name and the Korean reading. This is meant for reviewing hand-written foundation modules.
`--mode norms` adds the recall figures and needs `LAWLEAN_UNITS`. Every run writes `manifest.json`; progress is
plain lines on stderr.

## What the reading does

- Particles by the final sound (은/는, 이/가, 을/를, 와/과, 으로/로); modality endings 하여야 한다, 하여서는 아니 된다,
  할 수 있다; exceptions as 다만 …; replacement acts as 갈음.
- Conditions: more than two alternatives, or alternatives that nest, are listed as "다음 각 호의 어느 하나(1. …; 2. …)".
  Negation reads "…에 해당하지 아니함"; implication "…인 경우 …".
- Typed `Quantity` values in Korean forms and never converted: `3년 2일`, `만 18세 미만`, `100분의 5`, `과반수`
  (greater than one half), `3,000만원 이내`, `3월 말`, and article references such as `제15조의2제1항제2호`.
- Atoms read through the vocabulary: the conversion table turns identifiers back into the statute's own terms, and an
  optional lexicon maps a term to a longer phrase.
- `overrides` fields read as precedence; sanctions (with ceilings), deemings, delegations and definitions have their own
  wording; `opaque` reads as a primitive concept the statute does not define.

## Figures (recorded 2026-12-19, fixture text of the unit `L011357.A15.P1`)

Recall is the share of the source nouns that appear in the reading; a missing object is an object (을/를) of the source
clause that the reading of the act does not mention.

| Input | Norms | Recall | Norms with a missing object | Norms with an unreadable part |
|---|---|---|---|---|
| `Examples/PIPA_A15.lean` (hand-written pilot, act without object) | 1 | 7/10 | 1 (개인정보) | 0 |
| `Examples/PIPA_A15_Reading.lean` | 6 | 12/20 | 0 | 0 |
| `Examples/SymPIPA.lean` | 5 | 14/20 | 0 | 0 |
| generated from `sym/examples/L011357.sym.json` (pure + conversion) | 5 | 14/20 (only A15.P1 has fixture text) | 0 | 0 |

The pilot's missing object is still found. Figures over real corpus laws were not refreshed: this lane makes no corpus
run. Rerun `lean backtranslate` with `LAWLEAN_UNITS` set to refresh them.

## Declaration kinds (all 122 files of `lean/Lawlean`, `--mode declarations`)

| Kind | Declarations | Readable |
|---|---|---|
| NormB / Norm (also `Sym.NormB`) | 900 | yes (27 with an unreadable part) |
| definition over `Pred` / `World → … → Prop` | 290 | yes |
| alias (`def a : Pred := «b»`) | 1 | yes |
| SanctionB | 89 | yes |
| Deeming | 12 | yes |
| Delegated | 176 | yes |
| opaque | 2675 | yes, as primitive concept |
| `def` of another type (Source, PenaltySpec, Cond, Nat, …) or a body without `fun w …` | 2386 | no |
| theorem | 298 | no |
| structure / inductive / instance / abbrev / example | 68 / 43 / 12 / 12 / 28 | no |

The reading cannot read: proofs and checks (theorem, example), type and instance declarations, provenance records
(`Source`), penalty tables other than `SanctionB`, and definitions written without `fun w x =>` (for example by `match`
or by composing other predicates). They appear in the output as `unreadable` with the Lean keyword or type, so a
reviewer sees that nothing was said about them.
