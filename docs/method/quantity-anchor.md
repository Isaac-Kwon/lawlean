# Numeric anchor check and translation status (XK6 step 1, XK9)

Numbers in the statute text and numbers in the symbolic translation (IR and the Lean made from it) must agree. This
stage compares them per unit and reports how far each unit got in the translation. Findings are review candidates:
a translation may state a number through a defined term or a cited article, and a reading may legitimately differ.

## Unit and sides

A unit is an article, the key of one sym answer. The text side is every typed value `quantity.parse_text` finds in the
texts of the article's units (titles and deleted units left out). The IR/Lean side is every typed value the emitter
makes from number-bearing symbol names plus the values in the formula literals of the accepted norms, sanctions and
deemings whose `src` lies in the article. Names the emitter keeps (ordinal, index, unparsed) are counted as
`kept_names` and are not values.

Two values meet when `quantity.canon` of the value without its comparison word is equal. Metadata (`rel`, `base`,
`anchor`) does not take part. Per unit: `both`, `text_only` (in the text, not in the IR/Lean), `ir_only`, and
`coverage = both / (both + text_only)`. Per law the sums, plus how many units have numbers and how many are fully
anchored.

## Status (XK9)

First match wins: `skipped(kind)` (accepted answer with only skip slots; kinds joined with `+`), `unsplit` (no accepted
answer, or one with neither norms nor skip slots), `typed` (a typed quantity is used in the unit), `opaque` (a norm uses
an open-texture symbol and no typed quantity), else `structural_only`. `status.tsv` counts units by status and by numeric
anchor (`no_numbers`, `full`, `partial`, `none`). Public tables carry no field derived from an external project.

## Parser gaps closed (quantity.py)

| Wording | Value |
|---|---|
| `7일 전까지` | at least 7 days, `rel: before` |
| `7일 전` | 7 days, `rel: before` |
| `180일을 지나면` | more than 180 days, `rel: after` |
| `3년이 지나지 아니한` | less than 3 years, `rel: after` |
| `5년이 경과한`, `지난` | at least, `rel: after` |
| `반수 이상` | at least 1/2 |
| `5할 이상` | at least 5/10 (one 할 is a tenth) |
| `삼분의 이`, `이십오분의 삼` | 2/3, 3/25 |

Ratios are exact integer pairs, never floats. A ratio gets the optional field `base` (`재적` or `출석`) when the words
before it name the base, a period gets `anchor` (the clause before `날부터`, "the day the reason arose"). These are
optional metadata for later steps: `canon` and the Lean terms ignore them. Name parsing (`names=True`) never reads
event words, so symbol names are unchanged. Not closed: `과반수 이상` still reads as more than half.

## Run on the main host (analyses wait for the owner)

```
lawlean-cli analysis quantity-anchor   --graph <graph run id> --sym <path to sym_run/<name>>
lawlean-cli analysis translation-status --graph <graph run id> --sym <path to sym_run/<name>>
```

Both read only; no model, no network. Outputs under `out/runs/<run id>/`: `units.tsv`, `laws.tsv`, `status.tsv`
(`translation-status`), `emit_errors.json` (groups that did not emit), `counts.json` and the manifest (graph run id and
sha256 of `units.jsonl`, `law_nodes.csv`, `answers.jsonl`, the pinned corpus commits, the code commit, the command).
The script is `scripts/quantity_anchor.py`; it prints one status line per phase (no terminal UI needed). The manifest
carries no host name: do not export it with the tables.
