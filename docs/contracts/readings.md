# Reading table (`vocab/readings.tsv`)

Maps each label of the label studies (`lawlean/annot/codebooks.json`) to a **reading** of the clause and to the IR/Lean
form that reading asks for. Loader and check: `lawlean/annot/readings.py`; command `scripts/annot_readings.py`.

**A row is a draft unless its status is `decided`** (with the date in `decided`). A draft value is used only when the
caller asks for it: `readings.load(drafts=True)`, `--drafts` of the commands that score against the table. Without it a
consumer compares clauses on decided rows only (`Table.usable`) and counts the rest as not compared; `load` raises
`DraftError` when the table has no decided row.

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
| `decided` | date of the decision (YYYY-MM-DD); empty for drafts. It is the last column of the file |
| `depends_on` | open decisions the row hangs on, `\|`-separated (§2); empty otherwise and on decided rows |
| `today`, `proposed` | only when `depends_on` is set: what the nine existing norm kinds allow today, and the proposed form |
| `reason` | only for `none`: why the label gives no single reading |

A label whose meaning cannot be mapped to one reading (`mixed`, `other`, `unreadable`, `unclear`, a sense that can be a
duty or a power) has `reading = none` with a reason; no value is forced. For `hs2-cannot` `other` the sub-kind rows of
`hs2c-other` decide.

## 2. Decisions

Owner decision 2026-12-25; the rows that hung on these two questions, and only those, are `decided`:

- "할 수 없다" is read per clause, not always as a prohibition.
- The nine norm kinds stay. `no_power` and `no_right` are written as `constitutive`; `bound` as a `prohibition` of
  exceeding the value. The finer reading stays in `reading`, so a dedicated form can be added later.
- Provisions where a breach by a public body must be expressible are not taken by the constitutive default; they are on
  the review list (§5).

Rows: `hs2-cannot` prohibition, no_power, no_right; `hs2c-other` numeric_ceiling and the three `not_other:` kinds;
`hs5-negation` no_legal_effect; `hs5-prohibition` numeric_cap. No decision is open in `depends_on` now.

## 3. Check

```
python scripts/annot_readings.py [--store RUN] [--table FILE] [--json]
```

Fails (exit 1) when a label of the store has no row or more than one, or a row is malformed, and names the labels. Rows
without any label in the store are listed, not an error.

## 4. Scoring an IR run (`scripts/annot_irscore.py`)

```
python scripts/annot_irscore.py --sym DIR [--drafts] [--store RUN] [--out-dir DIR]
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
adverbial or embedded). Others are `inner`, and are not scored. A head clause on the review list and not decided is
`needs_owner` (§5); one that rests on a draft row is `draft_row` without `--drafts`. Both are counted, not compared.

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

Files: `clauses.tsv`, `confusion.tsv` (reading x IR outcome, each cell marked draft or decided), `disagreements.tsv`, `rerun.tsv`,
`summary.json`, `summary.md`, `manifest.json`. A disagreement is a review candidate: the labels are single-model silver
and part of the table is a draft, so neither side counts as the truth.

## 5. Review list (`vocab/readings_review.tsv`)

```
python scripts/annot_readings.py --review [--store RUN] [--out-dir DIR]
```

A constitutive norm cannot be breached. Some provisions read as `no_power` or `no_right` limit what a public body may
do, so a breach must stay expressible (헌법 제37조제2항, "본질적인 내용을 침해할 수 없다"). The list names review
candidates, not errors. A clause is listed when a first labelling reads it as `no_power` or `no_right` and

- `constitution`: it is a clause of the Constitution (법령ID 001444); or
- `public_limit`: a public body (국가, 지방자치단체, 행정기관, 장관, ... followed by 은/는) stands before the labelled words,
  and they either begin with 침해, 제한 or 박탈 after a word for rights (권리, 자유, 기본권, 인권, 권익, 재산권), or begin
  with 부과 directly after 의무를.

The criterion is deliberately narrow: it does not find limits worded otherwise (a permit that may not be granted, a
treatment that may not be given), which stay with the default.

Columns: the span key (`uid`, `start`, `end`, `text_sha256`), `law`, `reading`, `span_text`, `sentence`, `criterion`,
`reason`, `status`, `ir_kind`, `decided`. A new row is `needs_owner`: consumers give the clause no reading and no expected
kind (`irscore` status `needs_owner`), with or without `--drafts`. To decide a row, set `status` to `decided`, `ir_kind`
to `constitutive` (the default holds) or `prohibition` (a breach is expressible: the clause is then compared as a
prohibition, its reading unchanged) and `decided` to the date. A new run of the command keeps the decided rows.

Owner decision 2026-12-25 on the 17 listed rows: 7 are `prohibition` (헌법 제11조제2항, 제12조제7항, 제20조제2항, 제37조제2항,
제116조제2항, 제126조; 행정규제기본법 제4조제3항), 10 are `constitutive`.

## 6. Label gate (`lawlean.lean.symgate check`)

```
python -m lawlean.lean.symgate check --sym DIR --drafts [--store RUN] [--codes K1,P1,U1,F1,B1,N1,N2] [--dest DIR]
```

No model call. The join and the comparison are those of §4; this command only decides which units go on a list to run
again. It is off by default: the sym run, its validation and `17_check` read no labels, and no answer is changed. A unit
is listed when a clause has one of `--codes` (default: all of §4, so also the bearer and number codes, which
`annot_irscore` reports but does not put on its own list). A mismatch is a review candidate: the labels come from a single
model and part of the table is a draft: without `--drafts` only decided rows are compared (the rest are counted), and a
clause on the review list and not decided is never compared (§5). `table_status` in the summary says which rows were used.

Files (run stage `sym_gate`): `gate_rerun.tsv` (uid, article, codes, tier, depends_on, reason), `gate_clauses.jsonl`
(the clauses with a code), `gate_summary.json`, `manifest.json`. The manifest inputs include the reading
table and the review list (their hashes go in the params when the checkout is outside the workspace).

`python -m lawlean.lean.transdefects check --labels RUN [--drafts] [--table FILE]` uses the same join for TD6: a negated
act is flagged only when the clause reads `prohibition`; a norm without a reading is judged as without labels.

## 7. Ending accounting (`lawlean.lean.symgate account`)

```
python -m lawlean.lean.symgate account --sym DIR [--dest DIR]
```

No labels and no model call. Every deontic ending of a unit (obligation, prohibition, cannot, may, may+not, as found by
the rows of `lawlean.nlp.modality`; not 간주, 추정 or ~지 아니한다) must be consumed by exactly one norm or skip slot.

An ending counts as a norm of its own when it closes a clause (final form, or a coordinating connective). These are only
counted (`non_norm`): inside quotation marks (`quoted`), inside parentheses (`parenthetical`), `adnominal` (할 수 있는),
`embedded` (수 있도록, 한다는), and a `condition` (a connective no slot splits at, without a comma, whose clause goes on
to 경우, 때, ~면, or 자·것 with a particle).

| Consumed by | When |
|---|---|
| `slot` | the norm or skip slot whose clause the ending closes; a second duty inside one slot is unconsumed |
| `proviso` | the ending is in a 다만 sentence and the slot it belongs to carries an exception (`exempt`, `alt`, `overrides` or a negation) or is a skip |
| `list_items` | the ending is in the lead-in of a list whose items hold the norms |

`unconsumed` (reasons `slot_not_answered`, `second_ending_in_slot`, `proviso_not_carried`, `no_slot`) and `double` (more
than one entry for the slot) are reported apart; both are review candidates. An article whose slots no longer match its
answer is listed under `skipped_articles`.

Files (run stage `sym_account`): `account_rerun.tsv` (uid, article, unconsumed, double, reason), `unconsumed.jsonl`,
`double.jsonl`, `account_summary.json`, `manifest.json`.

## 8. Label hints in the sym prompt (`scripts/13_sym_run.py --label-hints RUN`)

Off by default; `prompts/task_sym.md` is then sent unchanged. With hints the run sends prompt version `sym-labels/v1`:
`prompts/task_sym_labels.md` and a clause table per labelled article, which the model may disagree with. Draft rows of the
table need `--label-drafts`. One run directory holds one prompt version and one label input (`label_hints.json`); the
manifest of the run records the fragment's hash, and each answer row the record ids it was shown and the hashes of the
reading table and the review list.

## 9. Label guide (`vocab/label_guide.json`)

The only source of the guide that explains every label, for readers who know neither the codebooks nor Lean. UTF-8,
schema `lawlean.label_guide/v1`; loader and checks `lawlean/annot/label_guide.py`, test `tests/annot/test_label_guide.py`.

- Top level: `schema`, `readings` (the ten, in order), `codebooks` (`id`, `title`, `intro`, `labels`), `paths`
  (`ending`, `steps: [{question, yes}]`; `yes` is a reading, or null for "no single reading"), `notes` (`id`, `title`,
  `text`). Every text is `{en, ko}`.
- Entry: `id` (a reading name, or `codebook/label`), `name`, `status` (`decided` | `provisional`), `meaning`, `test`,
  `applies`, `not_applies` (a case plus `instead`, an entry id), `result` (`reading` or null, `ir_kinds`, `violable`
  `yes` | `no` | `depends`, `text`, `otherwise: [{when, label}]`), `confused_with` (entry ids).
- Optional: `applies_none` (`{en, ko}`: why `applies` is empty), `contrast` (`with` an entry id, `how` `{en, ko}`,
  `pair`: two cases).
- Case: `uid`, `start`, `end`, `law`, `article`, `quote` (the pinned unit text at those offsets), `mark` (the words inside
  the quote that carry the label), `why`.
- For a finer label `status`, `result.reading`, `result.ir_kinds` and `result.violable` repeat the reading table.

```
python scripts/annot_readings.py --guide [--check]      # write docs/labels.md and docs/labels.ko.md, or say whether they are current
python scripts/annot_readings.py --label NAME [--lang ko]  # one entry: a reading, a label or codebook/label
```

`--guide` also takes `status`, `reading`, `ir_kinds` and `violable` of the finer labels from the table again; the test
fails when a label or reading has no entry, a quote is not the pinned text, or a document is stale.
