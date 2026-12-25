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

## 4. Scoring an IR run (`scripts/annot_irscore.py`)

```
python scripts/annot_irscore.py --sym DIR --drafts [--store RUN] [--out-dir DIR]
```

No model call. `DIR` is a sym run directory (`answers.jsonl`); the run id stage is `annot_irscore`.

**Unit.** A labelled clause: one span key of the store. Second labellings are not scored (a differing reading is
counted); an `hs2-cannot` `other` is replaced by its `hs2c-other` sub-kind on the same span. Rows that disagree on the
reading of one span give `label_conflict`. Copied labels (`lineage.copied_from`) are not independent and are counted
apart in every table.

**Join rule.** The IR has no text positions, so the norm slots of each answered article are recomputed from the pinned
text with `lawlean.corpus.slots` (the code that made them) and located in the unit text. A label joins the slot whose
clause overlaps its span: same `uid`, same `text_sha256`. pids are never used. Join is `none` (article not answered, not
in an article, text changed, slots changed, proviso sentence, lead-in of a list whose items carry the norms, no slot, slot skipped), `one`, or `several` (ambiguous, not scored). A skipped
slot is still compared, so a deeming read as `skip:deeming` agrees.

**Scored** are labels that are the predicate of the slot clause (span at the end of the clause, function not condition,
adverbial or embedded). Others are `inner`, and are not scored.

| Code | Meaning |
|---|---|
| K1 kind_conflict | the IR kind (or skip) is not among the row's `ir_kinds` |
| P1 polarity_conflict | the act is negated and the wording is not, or the reverse |
| U1 skipped_deontic | a duty, prohibition, permission, claim, power, no_power or no_right clause was skipped |
| F1 factual_as_norm | a factual reading has a norm of its own |
| B1 bearer_conflict | label bearer private / public against the IR subject (`vocab/actors.tsv`) |
| N1 text_number_not_in_ir | a number of the clause is not in the norm |
| N2 ir_number_not_in_text | a number of the norm is nowhere in the unit |

K1, P1, U1 and F1 put the unit on `rerun.tsv` with the reason. **TD6** (negated act under an obligation or prohibition)
precision is `confirmed / (confirmed + refuted)`: confirmed when the wording does not negate the act, refuted when it
does, undetermined when the row does not check polarity.

Files: `clauses.tsv`, `confusion.tsv` (reading x IR outcome, marked draft), `disagreements.tsv`, `rerun.tsv`,
`summary.json`, `summary.md`, `manifest.json`. A disagreement is a review candidate: the labels are single-model silver
and the table is a draft, so neither side counts as the truth.
