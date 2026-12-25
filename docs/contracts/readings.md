# Reading table (`vocab/readings.tsv`)

Maps each label of the label studies (`lawlean/annot/codebooks.json`) to a **reading** of the clause and to the IR/Lean
form that reading asks for. Loader and check: `lawlean/annot/readings.py`; command `scripts/annot_readings.py`.

**Every row is a draft.** Nothing in the table is decided. `readings.load` raises `DraftError` when a row has
`status = draft` unless the caller passes `drafts=True`; commands that score against the table need `--drafts`.

## 1. Columns

Tab-separated, `#` lines are comments, then one header line.

| Column | Content |
|---|---|
| `codebook`, `label` | the key: codebook id and the value of its label field. Exactly one row per pair |
| `reading` | duty, prohibition, permission, claim, power, no_power, no_right, constitutive, bound, factual, or `none` |
| `ir_kinds` | what the sym IR may hold for such a clause, `\|`-separated: norm kinds, `skip:<kind>`, `atom` (no norm of its own, an atom in another norm's condition) |
| `act_polarity` | `text`: the act is negated exactly when the wording negates beyond the modal ending; `any`: not checked |
| `lean_form`, `violated_by` | the Lean shape and whether a breach is definable (yes, no, `-` open) |
| `cue`, `source` | wording cue; where the draft value comes from |
| `status` | `draft` or `decided` |
| `depends_on` | open decisions the row hangs on, `\|`-separated (§2); empty otherwise |
| `today`, `proposed` | only when `depends_on` is set: what the nine existing norm kinds allow today, and the proposed form |
| `reason` | only for `none`: why the label gives no single reading |

A label whose meaning cannot be mapped to one reading (`mixed`, `other`, `unreadable`, `unclear`, a sense that can be a
duty or a power) has `reading = none` with a reason; no value is forced. For `hs2-cannot` `other` the sub-kind rows of
`hs2c-other` decide.

## 2. Open decisions

| Name | Question |
|---|---|
| `cannot_reading` | whether "할 수 없다" is read per clause instead of always as a prohibition |
| `new_forms` | whether the IR and Lean may gain forms for no_power, no_right and bound, or these must fit the nine existing norm kinds |

## 3. Check

```
python scripts/annot_readings.py [--store RUN] [--table FILE] [--json]
```

Fails (exit 1) when a label of the store has no row or more than one, or a row is malformed, and names the labels. Rows
without any label in the store are listed, not an error.
