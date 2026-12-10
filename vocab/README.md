# Base vocabulary layer / 기초 어휘층

The six foundational codes are the bottom layer of the Lean formalization:
대한민국헌법 (L001444), 민법 (L001706), 형법 (L001692), 상법 (L001702), 민사소송법 (L001700), 형사소송법 (L001671).
Their core terms are declared **once** as shared Lean symbols in `Lawlean.Base`, and every other law imports
and reuses them (`open Lawlean.Base`).

헌법·민법·형법·상법·민사소송법·형사소송법의 핵심 개념을 한 번만 기호로 정의하고, 다른 모든 법령은 이 기호를 가져다 쓴다.

## Files

| file | what |
|---|---|
| `base_terms.txt` | the curated term list (hand-labelled, Opus; draft for review). **Edit this.** |
| `base_terms.resolved.jsonl` | generated: each term with its source article, how it was found, frequency in its law |
| `base_review.txt` | generated: terms whose word is not literally in the pinned article (check these) |
| `../lean/Lawlean/Base/*.lean` | generated Lean modules, one per code, in dependency order |
| `../lean/Lawlean/Base/Refine.lean` | hand-written: `Refinement`, `resolve` (lex specialis) |
| `../scripts/09_base_vocab.py` | `build` (vocab → Lean) and `link` (corpus → base links) |

Current draft: 679 terms (Common 12, 헌법 79, 민법 219, 형법 105, 상법 117, 민사소송법 86, 형사소송법 61) and 437 `isa` facts.

## Design

* **One symbol per concept.** `«대리인»`, `«법정대리인»`, `«고의»`, `«과실»`, `«판결»`, `«피고인»` … are `opaque`
  predicates (`P`: `World → Entity → Prop`) or relations (`R`: `World → Entity → Entity → Prop`, argument order
  in the docstring, e.g. `«대리인» w x y` = x 는 y 의 대리인).
* **Taxonomy as hypotheses, not axioms.** `«법정대리인».isa : Prop := ∀ w x y, «법정대리인» w x y → «대리인» w x y`.
  `Lawlean.Base.taxonomy` is the conjunction of all of them; assume it where a proof needs it (same policy as
  `InterpSet` in Core: nothing curated becomes an `axiom`).
* **Placement by hierarchy.** A term lives in the highest layer that uses it meaningfully: 체포·구속·압수·수색·영장 in
  the Constitution (제12조), 고의·과실 in the Civil module (shared by 형법 제13조·제14조), 사람·법인 in Common
  (anchored to 민법 제3조·제31조) because the Constitution already needs them.
* **Homonyms are split** (동음이의어): 과실 (negligence) vs 천연과실·법정과실 (fruits); 검사 (prosecutor) vs 목적물검사
  (inspection); 정당방위 (형법) vs 민사정당방위 (민법 제761조); 사기 (민법) vs 사기죄 (형법).

## Redefinition in other laws = Refinement (lex specialis)

When a law says "이 법에서 X란 …", X is not a new unrelated symbol. It is a `Refinement` of the base X, scoped to
that law (or to one article/paragraph), with a mode:

| mode | pattern | meaning |
|---|---|---|
| `narrows` | "X란 …하는 Y를 말한다" | here ⊆ base |
| `widens` | "X에는 …를 포함한다" | base ⊆ here |
| `deems` | "…는 X로 본다" | base ⊆ here (by fiat) |
| `same` | restates | here = base |
| `replaces` | same word, other concept | no inclusion |

`resolve base refinements ctx` returns the meaning at a citing unit: the in-scope refinement with the longest
scope wins, else the base. A *new* word whose definition names a base genus ("근로자란 … 사람을 말한다") gets an
`isa` fact instead (`«근로자» → «사람»`). Worked example: `lean/Lawlean/Examples/BaseLinks_L001872.lean` (근로기준법).

다른 법의 "이 법에서 X란"은 기초 개념 X의 범위 한정 재정의(Refinement)로 적는다. 적용 범위가 가장 좁은 것이 이긴다
(특별법 우선). 새 용어가 기초 개념을 유개념으로 쓰면("…하는 사람을 말한다") isa 사실로 잇는다.

## Commands

```bash
# 1. regenerate Lean from the vocab file (OUT = any 01/02 output containing the six codes, e.g. the full run)
python3 scripts/09_base_vocab.py build --out OUT
# 2. link the whole corpus to the base (needs 01, 02 and 08_term_clusters output in OUT)
python3 scripts/09_base_vocab.py link --out OUT [--lean L001872]
#    → OUT/base_links/{overrides,genus,subconcepts}.csv, summary.json, Refine_<law>.lean
cd lean && lake build
```

First full-corpus link (5,786 statutes, 2026-12-10): 788 same-word redefinitions in 613 laws (most: 조합 64,
특수관계인 48, 공무원 42, 피해자 37, 채권 30), 2,102 genus links (사람 663, 기관 315, 행위 239, 법인 116),
6,875 suffix subconcept candidates (법정대리인 → 대리인 style; homonym heads such as 검사·명령·결정 are excluded
from suffix matching). All are candidates for review, not facts.
