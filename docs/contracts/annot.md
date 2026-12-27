# Annotation records (`lawlean.annot/v1`)

Labels attached to predicate occurrences of the pinned statute text. Produced by the stage `annot_import`
(`scripts/annot_import.py`); read by later annotation stages. Schema: `lawlean/annot/annot_record.v1.json`, codebooks:
`lawlean/annot/codebooks.json`, validator: `lawlean.annot.record.validate`. Labels are readings for review, not errors and
not ground truth.

The ranked form (first, second and third choice with p) is the one of every model task; see [ranked.md](ranked.md).

## 1. The text the offsets index

- Corpus: legalize-kr at the pin of `corpus.lock.json`.
- A **unit** is a 조, 항, 호, 목, or a 부칙 block or article, as walked by `lawlean.survey.cannot.run.scan_doc`; its `uid` is the
  id that walk gives (`lawlean/corpus/ids.py`, `lawlean/corpus/buchik.py`). Deleted units are not walked.
- The **unit text** is that node's `text` as returned by `lawlean.corpus.parse` (amendment tags such as `<개정 …>` removed,
  whitespace normalised; 부칙 texts keep line breaks). Child units are not part of it. It is not the Markdown file.
- `start`, `end`: half-open offsets in Unicode code points into the unit text.
- `text_sha256`: SHA-256 (hex) of the whole unit text in UTF-8. A parser or pin change shows as a hash that no longer
  matches; such records must be imported again, never shifted by hand.
- One uid can have more than one text (repeated numbering in a source file). `(uid, text_sha256)` picks the text.

## 2. Key and identity

- **Span key**: `(uid, start, end, text_sha256)` (`record.key_of`).
- **Record id**: `id` = `<source>:<packet>:<pid>`, unique in a store. One record is one labelling of one label line.
- Several records may share a key: two labellings of one line (first and second) stay two records; and where the extractor
  split one written predicate into several lines (`지도ㆍ감독하게 할 수 있다` read once per verb), the lines of one source
  share the span of the written words. Do not assume one record per (source, key).
- `pid` is lineage only. It belongs to one extraction run; never key on it.

## 3. Span

The span is the written predicate occurrence, without the final punctuation:
- `<verb> 수 없…`: from the verb word to the end of `없…` (`설치할 수 없다`).
- Clause-final predicates: the words of the modal ending plus the word it attaches to (`신고하여야 한다`, `하지 아니하고`,
  `것으로 본다`, `할 수 있다`, `하여서는 아니 된다`); for plain present clauses the last word (`결정한다`).
- A member of a compound written with `ㆍ`: when the compound word is the verb word, the span starts at the member
  (`설치ㆍ운영하지 아니하고` for 설치, `운영하지 아니하고` for 운영).
- `span_text` is the unit text from `start` to `end` (it shows the text's own ending, not the rewritten clause).
- `sentence_span`: offsets of the sentence the label line quoted.

## 4. Record

| Field | Content |
|---|---|
| `schema` | `lawlean.annot/v1` |
| `id`, `uid`, `start`, `end`, `text_sha256`, `span_text`, `sentence_span` | §1–§3 |
| `modality` | the ending class of the study: cannot, obligation, may, prohibition, negation, deeming, presumption, declarative (the extraction script's class, not a label) |
| `codebook` | id in `codebooks.json`: `hs2-cannot`, `hs2c-other`, `hs5-<modality>` |
| `tier` | `silver` \| `consensus` \| `contested` \| `owner` (§6) |
| `facets` | §5; a facet that is not set is `null` |
| `unset` | facet name → reason, for exactly the `null` facets |
| `labels` | the labeller's line, verbatim values (`pid`, `label`/`kind`/`sense`, `reason`, …). For a ranked answer: the label of the first choice, the other fields, `cue` |
| `candidates` | optional: the ranked choices of the labeller (§4.1). Absent in single-label records, which have **no** probabilities (not probability 1) |
| `lineage` | `source`, `source_run`, `extraction_run`, `file` (workspace-relative), `line`, `packet`, `pid`, `copied_from`, `labellers: [{model, role}]`, `prompts: [{file, sha256 \| sha256_prefix}]` |
| `match` | `{method}`: `extraction_offset` (the extraction's offset, checked against the text), `sentence_ending` (sentence, then the ending of the clause), `sentence_ending+pid` (the extraction pid chose between identical sentences) |

`lineage.copied_from`: the `수 없다` studies labelled one representative per identical (sentence, verb). The label is copied
to the other units with that sentence; `copied_from` is the representative's pid, `labels.pid` stays the representative.
Agreement and sampling statistics must use the records with `copied_from = null`, or state how copies are weighted.

### 4.1 Ranked choices

`candidates`: `[{"label", "p"}, ...]`, first, second and third choice (`record.check_candidates`):

- 1 to 3 entries with exactly `label` and `p`; labels of the record's codebook, all different;
- `p` in [0, 1], never rising along the list (ties allowed), the first above 0, sum at most 1. The remainder means "some
  other label";
- `p` means: of 100 items like this one, in how many would this label be right. The second and third are left out when the
  labeller gives them no weight; an entry with `p` = 0 counts as left out;
- the first entry is the record's label. Facets and tiers come from it.

An answer with a wrong or repeated label, or an empty or over-long list, is rejected and reported. Where only the figures
break the form (missing, out of range, rising, sum above 1), the labels keep their order, every `p` is null and the
record has `p_invalid: true` (`ranked.md`). Such records are counted and left out of the probability statistics. Nothing
is sorted, rescaled or filled in.

## 5. Facets

| Facet | Values | Set by the importer from |
|---|---|---|
| `function` | rule, condition, adverbial, embedded, amendment, none | HS5 `clause_function` |
| `reading` | duty, prohibition, permission, claim, power, no_power, no_right, constitutive, bound, factual | never: the label-to-reading table is a separate, open decision |
| `bearer`, `counterparty` | `{type, span}` or null | `bearer.type` = HS5 `actor` (no span) |
| `frame` | list of proviso, list_item, buchik, junyong, or `["main"]` | computed from the sentence (`다만`/`단` at its start, `준용`) and the uid; not a labeller judgement |
| `quantity` | object or null | never |
| `sense` | string | the label of the codebook (`label`, `kind` or `sense`); read it together with `codebook` |

An `hs2-cannot` sense such as `prohibition` is that codebook's label, not the `reading` facet.

## 6. Tiers

`silver`: one labeller. `consensus`: two labellers of **different models**, adjudicated (the validator rejects one model).
`contested`: still split after adjudication. `owner`: audited. The importer writes only `silver`; both existing labellings
of a line come from the same model.

## 7. Sources

| `source` | Run (default) | Lines |
|---|---|---|
| `hs2`, `hs2-second` | `…-cannot_study-2c92`, `…-cannot_agree-0d2f` | `수 없다` labels; second labelling of 10 packets |
| `hs2c`, `hs2c-second` | `…-cannot_other-4cd0` (`labels/o*`, `labels/x_*`) | sub-kinds of `other` |
| `hs5`, `hs5-second` | `…-modal_label-1d65` (`merged/`, `second/`) | sense labels per modality; extraction `…-modal_study-c9a2` |

A later extraction has other pids; the importer locates lines by text, so labels are not tied to it.

## 8. Locating, and what is not located

A line is located by `uid`, then its sentence, then the ending of its clause: the verb word and the ending words before it
must be the same, and the role (`assertion` = last clause) restricts the candidates. When more than one place fits equally
the line is **ambiguous**; nothing is assigned to the first one. Per source, total = matched + ambiguous + unmatched.
Ambiguous and unmatched lines are in `unmatched.jsonl`:
`{id, source, status, reason, uid, pid, copied_from, file, line, packet, candidates, sentence, clause, labels}`.

## 9. Run files

| File | Content |
|---|---|
| `records.jsonl` | records, sorted by (uid, start, end, id) |
| `unmatched.jsonl` | §8 |
| `summary.json`, `summary.md` | per source: total, matched, ambiguous, unmatched (own and copied lines), methods, reasons; hashes of the label files |
| `check_sample.tsv` | seeded sample of matches with the span marked `⟦ ⟧`, to read against the text |
| `manifest.json` | inputs by sha256 (label and corpus files), corpus pin, code commit, command |

## 10. API

```python
from lawlean.annot import store, record, corpus
run = store.latest_run(workspace)                 # newest successful annot_import run, or None
s = store.AnnotStore.open(run)                    # or a records.jsonl path
s.records; s.by_uid(uid); s.by_key()              # key -> records of that span
store.write_records(path, records)                # validated, atomic; ids unique
record.validate(rec) -> list[str]; record.key_of(rec); record.codebooks()
texts = corpus.unit_texts(repo, uids, workers=8)  # uid -> [unit text]
corpus.text_of(rec, texts)                        # the unit text of a record, None when changed
corpus.text_sha256(text)
```

## 11. Report (`annot_report`)

`scripts/annot_report.py [--store RUN]` writes `report.json`, `report.md`, `shares.tsv`. It reads the store and the study
runs its records name; it writes no label.

- **Lines.** One per (codebook, packet, pid) of the first labellings, unlocated lines included: they are labels too.
  A pid alone is not unique (repeated unit numbers in a source file).
- **Copies** (`lineage.copied_from`) are never counted in n, intervals, kappa or support. Their share of all hits is
  given separately as `occurrences`.
- **Frames** come from the study's own files. `수 없다` codebooks: census when every line of the population has a label
  (`hits.jsonl` minus `pid_alias.tsv`; for the `other` sub-kinds, the lines labelled `other`); no interval then. Sense
  codebooks: `groups.tsv` of the extraction run; weight = distinct lines of the pool / labelled lines of the pool.
  Where a frame cannot be built the status is `none`, the reason is stated and only sample shares are given.
- **Interval**: Wilson at the Kish effective n. Stratification inside a pool (by kind and law, and by verb in the
  rare pools) is not modelled, so weights are approximate there.
- **Splits**: in force / future text (the study's `force`), body / supplementary provision (uid), assertion (final clause).
- **Scope**: the lines were selected by an extraction script; shares describe that selection. Both existing labellings
  of a line are from one model, so their kappa is same-model consistency; the owner-audited count is stated (0 included).

## 12. Labelling packets and merge (`annot_packets`, `annot_merge`)

Neither calls a model. A packet run holds `packets/<name>.jsonl` (the items) with `packets/<name>.guide.md` (everything a
labeller needs), `key.jsonl` (what each item is; outside `packets/`, never given to a labeller), `guides.json` (codebook
values, guide files of the first labelling, answer format) and `summary.json` (counts, codebooks, items and guide hash per
packet, answer file pattern `answers/<packet>.labels.jsonl`).

- **Guide**: the definitions are the guide files of the first labelling, checked against the hashes in the records, with
  the sections about its input, output and files cut and line ids removed; the answer format replaces them. An
  instruction to pick `mixed` or `other` when unsure is dropped (doubt goes into the probabilities), so these two
  labels may be used less than in the first labelling.

- **Item**: opaque id from seed, kind and record id. A packet line holds only `item`, the fields the first labeller read
  (law, kind, article, modality, sentence, clause, attached, object, subject, condition, proviso, group, role, negated,
  joiner) and `marked`, the sentence with the span in `⟦ ⟧`. No label, pid, uid or control mark.
- **Sample**: seeded simple random sample of `--per-class` (300) independent silver lines per codebook. It is random over
  the labelled lines, which the extraction had selected, not over the corpus.
- **Controls**: `--control-share` (5%) of each packet, from `consensus` and `owner` lines outside the sample. A store
  without such lines gives packets without controls.
- **Ablation** (`abl_*`): `--ablate` (300) sample lines again, without `group`, `role`, `modality`.
- **Minimal pairs**: `--mutants` (30) per codebook; the ending of the span or (sense codebooks) the bearer is swapped and
  the label, or the actor, must change. They sit among the sample lines.
- **Adjudication** (`--adjudicate`, `adj_*`): lines whose two labels differ, both readings with their reasons in a seeded
  order, no labeller named; the answer names the label (or `split`) and the cue.
- **Answers**: `<packet>.labels.jsonl` and `<packet>.meta.json` (`{model, prompt_sha256}` of the guide). A line is
  `{item, candidates, other codebook fields, cue}` with exactly these keys, `candidates` as in §4.1, `cue` not empty; the
  other fields (actor, ...) belong to the first choice. Adjudication: `{item, <label field>, cue}`. A key row with
  `answer: ranked` asks for this form; packet runs without it take `{item, <label field>, fields, reason}`.
- **Join and copies**: an answer joins its record through the key (`record`). Sampled lines are independent ones. Where a
  sentence's first label was copied to identical sentences, the new label and tier go to the representative record only;
  the copies keep the first label (`lineage.copied_from` leads to the representative). Both runs count these lines
  (`sample_with_copies` in the packet summary, `copies` in `merge.json`).
- **Merge**: Cohen kappa per codebook, `same_model` and `cross_model` apart, hinted and ablated apart. Originals are
  never changed. New records: `relabel:<model>:<item>` (role `second`, silver) and, for different models only,
  `consensus:<first record id>`: tier `consensus` when all other-model labels agree with the first, or the adjudicator
  picks one of the two; `contested` when the adjudicator answers otherwise. A difference without adjudication is listed
  in `disagreements.jsonl` and has no new tier. Same-model agreement leaves the line `silver`.
- **Ranked answers** (`merge.json` `ranked`, sample lines with hints, per model): margin p1 - p2 per codebook and per
  first choice (deciles; share under 0.1, 0.2, 0.3); the label pairs of the close cases; whether the other labelling's
  label is the first, second, third or none of the choices; agreement with it by p1 bin. Stated probabilities of a
  language model are not calibrated in themselves, and agreement is not accuracy. Close cases are reported, not
  resolved: how to treat them is an open decision. Tiers come from the first choices only.
- **Drift**: per model, accuracy on the controls; below `--control-min` (0.9) the alarm is raised and the script exits 2.
- A merge run's `records.jsonl` is a store (`--store`). `store.latest_run` finds only import runs, so name it.

## 13. Rules (`annot_rules`)

A decision list per codebook, learned from the independent, located, uncontested lines (copies are not examples).

- **Features** (never a label field): the last four characters of the span, the detector's ending rule
  (`lawlean.nlp.modality`), attached verb, clause role, frame, first word after and last word before the span, object
  noun and its head, actor class of the subject (`vocab/actors.tsv`) and its noun, and with `--sanction FILE` two more:
  `sanction` (a 형벌 or 과태료 link exists) and `sanction_direct` (one of the "…을 위반" form). `FILE` is the
  `evidence.jsonl` of `annot_evidence` (`annot-evidence.md`: joined on the span key, read from `flags`; a span the file
  lacks, or whose text was not found, has neither feature) or JSONL with one `uid` (unit or article) per line, which
  gives `sanction` only.
- **Split**: by sentence text with digits and spacing normalised, so identical sentences are on one side, across all
  codebooks; seeded hash; train 50%, accept 25%, test 25%. `split.tsv` records it.
- **Acceptance**: candidates are conjunctions of at most `--max-terms` (2) features with purity >= `--purity` (0.95) and
  at least `--min-n` (30) train lines; a candidate is accepted with the same two thresholds on the accept lines. A rule
  that takes no new line is dropped. The order is the Wilson lower bound on accept.
- **Reported precision** is from the test lines only, with a Wilson interval, per rule, per label and for the list;
  `test_low_bonferroni` widens the per-rule interval for all kept rules of a codebook at once. The numbers of candidates
  seen, tried on accept, passed and kept are stated. Which rules are proposed, accepted, kept and in what order is
  decided by train and accept alone.
- **Holds for the selection**: the lines were chosen by an older extraction and, in the sense codebooks, capped per verb.
  Coverage and purity are of that set (`weighted` figures use its sampling frame), not of the corpus.
- Files: `rules.json` (rules as data, with the store and its hash, label and extraction runs, parameters), `rules.md`,
  `residual.jsonl` (lines no rule takes), `split.tsv`.
