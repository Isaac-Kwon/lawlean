# 0001. Terms a statute uses without defining them

Status: proposed (2026-12-12)

## Question
Does a term that a statute does not define need a definition taken from outside that statute?

## Measurement
`scripts/q3_adr_measure.py`, run `20261212-144502-q3_adr_measure-b31b`, legalize-kr pin `430ea6e8`,
stage-01/02 output in `lawlean/out`. A decree or rule is counted together with its statute (by title).
"Defined term" means a word with a `"X"란` definition somewhere in the statutes. Matching is by string,
word start plus particle, so the counts are upper bounds.

| Count | Value |
|---|---|
| defined terms | 7,222 |
| defined by two or more statutes / with differing text | 1,064 / 981 (92%) |
| (statute, term) uses defined locally | 9,150 |
| uses not defined locally | 220,556 |
| of those, cited with another law at least once (`「…」…에 따른 X`) | 33,149 (15%) |
| of those, bare | 187,407 (85%) |
| bare, one definition exists elsewhere | 112,886 |
| bare, several differing definitions exist elsewhere | 74,521 (40% of bare) |

The most frequent bare "terms" are ordinary words (공무원, 기관, 법령, 관리, 신청, 1년, 구분) that some
statute defines for its own purpose.

## Decision
- No outside definition is attached by name. A bare term stays a symbol of its own statute.
- An outside definition is used only when the text names its source (citation of a law or article), or the
  statute belongs to the same family (statute, decree, rule).
- Undefined common nouns are not merged across statutes. A definition found elsewhere may be listed as a
  review candidate next to the symbol, never substituted.

## Consequences
- Lean output keeps separate symbols for the same word in different statutes; linking them needs an explicit,
  reviewable bridge statement.
- Terms defined in a basic act that other acts rely on without citing it are not linked automatically.
  Open: whether basic acts (기본법) of the same field deserve a candidate list.
