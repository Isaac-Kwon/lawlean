# Tax computation chains

A tax statute defines an amount from other amounts: by subtraction, addition, a rate, a cap or a choice, spread over a
statute, its decree and its rule, and over companion laws. The chain analysis (lane TX) extracts these definitions into a
graph of quantities and operations, checks its structure, and keeps the result as review candidates. Nothing in it is tax
advice; legal discretion and interpretation may make any finding valid.

Pilot: 소득세법 (법률, 시행령, 시행규칙), resident 종합소득, from 총수입금액 to the amount to pay. Companions: 조세특례제한법
(reductions, credits, overlap exclusion), 국세기본법 (가산세), 지방세법 (개인지방소득세).

## Commands

```
lawlean-cli analysis tax-ops        # TX0: phrase-form inventory and a sample for an independent judge
lawlean-cli analysis tax-chain      # TX1, TX2: nodes, edges, exact rate tables, checks
```

Both read the pinned corpus (read-only), write a run directory with a manifest (inputs with sha256, code commit, corpus
pin, rule table hash), show progress per phase (plain status lines when output is not a terminal) and attach a lineage
record to every item (source units with file hash and effective date, rule, steps, no model).

## Rule table (TX0)

`vocab/tax_ops.tsv`: one row per phrase form (`id`, `form`, `operation`, regular `pattern`, an `example_uid` of the pilot
law, the file kind it comes from, a note). Operations: minus, plus, sum, times, times-rate, divide, min, max, cap,
floor-at-zero, excess-over, choose-by-condition, round, formula, delegated-amount, rate. A sentence is split on sentence
ends and matched form by form; one sentence can hold several forms. `rate`, `delegated-amount`, `named-amount` and
`rate-table` rows are counted but are not operations on their own. The inventory writes `coverage.tsv` (units and
occurrences per form and file) and `sample_for_judge.tsv`: 20 seeded sentences (sixteen found by the rules, four that the
rules did not match) whose judge columns stay empty. An independent judge fills them; the implementing lane does not.

## Quantities and edges (TX1)

- Nodes: the quantities of `lawlean/tax/pilot_quantities.tsv` (English identifier, Korean name, aliases) placed at the
  unit that defines them (a defined term, a statement "X은 ...", or an article heading, in that order), and the defined
  terms of the pilot law whose name is an amount. A quantity without a defining unit has an empty `defined_at` and lists
  its first mentions.
- Operation edges: a sentence with a form of the rule table and quantity names. Operands in reading order; the result when
  the sentence says what it computes ("X은 ... 한다", "... X를 계산한다"); a condition clause kept as text. The generic
  words 산출세액, 과세표준 and 결정세액 count as the pilot quantities only as weak aliases (`confidence: weak_alias`).
- Delegation edges: "대통령령으로 정하는 금액/비율/율" in the statute and the 시행령 or 시행규칙 units that cite that
  paragraph (or only the article) as 법 제N조.
- Reference edges: citations in the units above, resolved by the shared reference extractor (the published graph run does
  not cover the pilot law, so the extractor runs on the pilot files directly).
- Overlay edges: 조세특례제한법 credit, reduction and overlap-exclusion articles, 가산세 articles, and the 지방세법
  derivation articles (제91조, 제92조), by heading rule.
- Rate tables (`rate_tables.jsonl`): box-drawing text of the form "base + (the part over a threshold x rate)" or
  "subject x rate". Money is an integer number of won, a rate is numerator and denominator, never a float. A bracket is
  "N 초과 M 이하". Tables with only an image are reported `image_only`; text that does not fit the form is `unparsed`
  with the reason. The image copy is never read.

## Versions

Some laws hold text that is not yet in force at the corpus pin (for the pilot: 소득세법, 조세특례제한법 and 지방세법
statutes). Every node and edge carries the status of its source file; an edge whose ends have different statuses is marked
`cross_status`. `--status in_force` or `--status not_yet_effective` keeps one version only. The in-force statute text of
an earlier version is not read (it exists only in the corpus history).

## Checks (TX2)

Each row of `checks.jsonl` has `check`, `result` (pass, candidate, note, info), `subject`, `message`, `evidence`, lineage.

| check | what |
|---|---|
| bracket_continuity | each base equals the tax at the lower bound computed from the brackets below (exact); contiguous brackets |
| monotonicity | no negative rate, no fall across a bound (exact, piecewise) |
| dangling_quantity | used in an operation, defined nowhere |
| delegated_but_missing | a delegated amount with no lower-rule unit citing it (a note when only the article is cited) |
| cycle | quantities that depend on each other through operation edges |
| conflicting_definitions | an amount term defined in several units of one law file |
| chain_complexity | depth and direct inputs per computed amount (a note at depth 6 or 10 inputs) |
| floor_rounding | floor-at-zero or rounding wording near a quantity; subtractions without a floor (noted, not judged) |
| effective_date_split | files and definitions with different statuses; operation edges across statuses |

## Gold chain

`gold_template.tsv` lists 30 quantities for an independent judge (columns for defined-at, inputs, operation, delegation,
overlays). The judgement is a separate step; edge precision and recall are measured against it later.

## Lean

The pilot chain is stated in `lean/Lawlean/Tax/` (total functions over won in the naturals and rates in the rationals);
its constants come from the generated spec of this run, checked by a test.
