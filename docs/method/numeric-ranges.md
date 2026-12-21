# Numeric variance and hierarchy ranges (XK11 + XK13)

Two questions on the numbers of the statutes, answered by one stage: does the value a decree or rule states lie within the
range the statute delegated, and how are the values of one concept spread across laws. Everything is a review candidate:
a delegation may legitimately read differently, and precision is not claimed until an independent judge has read the
samples.

## Key and comparison

A quantity is keyed by **(concept, value type, comparator, base, anchor)**.

* concept: the noun the clause measures ("임기", "담보조달비율", "대법관의 수"). Rules in `survey/numvar/concept.py`: the nearest
  measure noun before the value, else within 40 characters after it, else the verbal noun of the predicate; a value without
  a concept stays in the item tables and out of the cross-law tables. The measure nouns are a short pinned list, not a model.
* value type: the typed values of `lean/quantity.py` (period, ratio, money, count with its count word, age, times, amount
  with its unit). Dates, days of the year, frequencies and references are not compared.
* comparator (`eq`, `lt`, `le`, `ge`, `gt`), `base` of a ratio (재적 / 출석) and `anchor` of a period are the metadata the
  parser records; two values with different bases, count words or amount units are not compared.

**No conversion.** 1년 is never turned into 12개월 and a ratio is never a float. Ratios, money, counts and ages are exact
rationals. A period is an interval of days (a year 365 to 366, a month 28 to 31, a week 7, a day 1; compound periods add the
intervals), so a year and twelve months overlap and are never reported as different. **Only disjoint intervals are
`out_of_range`.** An interval that sticks out of the range on one side is `partial_overlap` and is not flagged.

## Ranges on delegation edges (main use)

The statute states "5개월 이내의 범위에서 대통령령으로 정하는 ...", "100분의 75 이하의 범위에서 ...", or "20년 이상 30년 이하의
범위에서 ..." (two-sided, also with 부령 and the other instruments of `extract/delegation.py`). The range is the interval that
the comparison words allow ("at most V": 0 up to the top of V; "at least V": from the bottom of V). A plain "6개월의
범위에서" reads as at most 6 months.

The lower instrument's values are taken from the units of the target law that refer to the delegating unit (reference edges
of the graph run; `link` says `exact`, `article_level` when the decree cites the article only, or `descendant`) and from the
sub-units of those units. A sentence is compared only when it names the delegated noun (the measure word of the phrase after
"정하는", else of the clause) in itself or, for a sub-unit, in the referring unit; and only values of the same type. The number the
decree states is what is delegated: "3개월 이내" delegates 3 months, its own comparison word is not applied.

Results per range and per pair: `in_range`, `partial_overlap`, `out_of_range` (a review candidate: any pair outside gives
the range this label), `not_comparable` with the reason (`no_decree_unit_refers_to_the_delegating_unit`, `no_concept_noun`,
`concept_noun_not_in_decree`, `decree_sentence_without_value`, `decree_value_type_differs:<types>`, `value_type_differs`,
`unit_differs`, `base_differs`, `event_relation_differs`, `anchor_differs`).

## Distributions across laws (secondary)

Per key and in-force status: n, laws, distinct values, min / median / max (ordered on the middle of the quantity; equality
stays on the canonical value), mode and top values. Outliers: a group with at least 20 occurrences in at least 3 laws, a value
outside the 1.5 x IQR fence on the log scale. **In-force and not-yet-in-force values are never mixed**: the flag is per unit
(XK1: `unit_dates.jsonl` of an `official_article_dates` run, an article that takes effect after the corpus pin is
`not_yet_in_force`, `basis: article`); a unit without a date row takes the law-level date (`basis: law`). `staged_values.tsv`
lists every not-yet-in-force value with its effective date; a staged article such as 법원조직법 제4조 (the new count of
justices) shows there and in the `not_yet_in_force` rows only.

## Annex (별표) values: TODO

Annex tables are not read. `survey/numvar/annex.py` is the interface (`read(run)` returns the occurrences of an annex run in the
shape the distribution takes); it returns nothing today and `stats.json` carries `annex_status: todo`, `annex_values: 0`. A
decree annex often holds the value a statute range delegates, so ranges without a decree value may be annex cases.

## Run on the main host (analyses wait for the owner)

```
lawlean-cli analysis numeric-ranges --graph <graph run id> --unit-dates <official_article_dates run id> --seed 20261213
lawlean-cli analysis numeric-ranges-sample --run <numeric-ranges run id> --seed 20261213
```

Read only; no model, no network. Files under the run: `ranges.tsv` (one row per range), `range_values.tsv` (one row per decree
value compared, with `link`, both sentences and a `key`), `distribution.tsv`, `outliers.tsv`, `staged_values.tsv`, `samples.tsv`,
`stats.json`, `counts.json`, `view.json` and the manifest (sha256 of `laws.jsonl`, `units.jsonl`, `edges.jsonl`, the unit dates
and judgement files, the pinned corpus commits, the code commit, the command). Every row carries its unit uid and article.
`--no-distributions` skips the tables across laws (the units are then read only for the ranges).

**Sampling for a judge.** `samples.tsv` holds 30 items per class (`in_range`, `out_of_range`, `partial_overlap`,
`not_comparable`, `outlier`), drawn with the seed independently of row order; `numeric-ranges-sample` draws again from a finished
run. `verdict` and `reason_judged` are empty: the stage does not judge. A judgement file passed with `--judgements` fills them and
the precision record of the run.

## Limits

The concept of a clause is a heuristic and a wrong concept puts a value in the wrong group; a decree value in a sentence that
names the same noun but belongs to another matter can be compared by mistake; ranges that follow the wording ("정하는 기간(3년
이내)") are not read; delegations to 고시 and 조례 (the lawgo edge files) are not read. Fixtures of the tests are lines of the
pinned text.
