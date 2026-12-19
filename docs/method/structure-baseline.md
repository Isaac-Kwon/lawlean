# Structure baseline against the symbolic IR (XK8)

A deterministic split of each 본문/항 into condition, exception, effect and ending class, compared per unit with the
norm fields of the accepted symbolic IR (`kind`, `cond`, `exempt`, `alt`). No model is called. Disagreements are review
candidates, not errors: a reading may legitimately differ from the baseline, and the baseline is a heuristic too. The
output is a list of units where a selective rerun or a human look is most likely to pay off.

```
lawlean-cli analysis structure-baseline --graph <graph run> --sym <sym run directory> [--laws L011357,...]
```

Files: `units.tsv` (one row per unit), `disagreements.tsv` (units with a code), `laws.tsv`, `summary.tsv` (agreement per
dimension, code counts), `rerun_candidates.txt` (unit ids with a strong code), `counts.json`, and the run manifest with
every input (run id or path, sha256), the commit and the parameters. Progress is one plain status line per phase.

## Unit and sides

A unit is an `article` or `paragraph` unit of the graph run that has text and is not deleted. Only articles with an
accepted sym answer are read. IR norms and deemings belong to the nearest article/paragraph ancestor of their `src`, so a
norm made from a 호 counts for its 항; skip slots of the answer count for every unit of the article.

Baseline (from `lawlean.nlp.clauses`, the Kiwi clause split of Q1.2):

| Field | Meaning |
|---|---|
| `cond` | number of clauses of kind `condition` (…경우, …때, …면) in non-proviso sentences |
| `exc` | `proviso` (a sentence starting with 다만), else `excl` (제외하고, 제외한다, 외에는), else empty |
| `ending` | modality of the sentence-final clause of the first non-proviso sentence |
| `proviso_ending` | the same for the first proviso sentence |
| `enum` | the text ends in a lead-in to 각 호 / 각 목: effect and condition live in the child units |

IR: norm kinds, `cond` rich (contains ∃, ∨, ¬, →, ↔, a typed value or an `@` reference; a plain conjunction of unary
predicates is a sort binding and does not count), `exempt` or `alt` present, deemings, skip slots.

## Dimensions and codes

`kind`: the ending against the IR kinds through a fixed table (obligation → obligation; prohibition → prohibition; may →
permission, power, right; cannot → prohibition or power, so the open reading of "할 수 없다" is not decided here;
deeming → constitutive, presumption, declaration or a deeming entry). A declarative ending is `uninformative`. `cond` and
`exc` are `both`, `text_only`, `ir_only` or `neither`.

| Code | Name | Condition |
|---|---|---|
| K1 | kind_conflict | ending and IR kinds disjoint |
| U1 | no_norm | deontic ending, answer has neither norm nor skip slot |
| E1 | exc_text_no_exempt | exception marker, no `exempt`/`alt`, at most one norm for the unit |
| E2 | exempt_no_exc_text | `exempt` without an exception marker (weak) |
| C1 | cond_text_no_cond | condition clause, no rich `cond` |
| C2 | cond_ir_no_text | rich `cond`, no condition clause (weak) |

Rerun candidates are the units with K1, U1 or E1. Agreement rates (kind over agree + disagree; cond and exc over both +
neither) are in `summary.tsv`.

## Limits

The clause split is conservative: a condition spelled "-ㄹ 때" inside a long sentence, a condition in a 호, or an
exception in a separate paragraph is not seen. A proviso that the IR keeps as a separate norm gives E1 only when the unit
has a single norm. Real-data run: on the main host after a sym run exists (see the command above); this page does not
carry numbers from real data.
