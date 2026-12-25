# Evidence features (`lawlean.annot-evidence/v1`)

Features about the predicate spans of the annotation store (`annot.md`) that come from somewhere other than a labeller.
Stage `annot_evidence` (`scripts/annot_evidence.py`); no model is called, no request is made. A feature is evidence: it
never changes a label, a tier or a reading, and a feature that disagrees with a label is a review candidate.

## 1. Inputs

| Input | Default | Used |
|---|---|---|
| annotation store (`--annot`) | newest successful `annot_import` run | span keys, `modality`; labels only in the report |
| `sanctions.jsonl` of a rule extraction run (`--sanctions`) | `…-extract_rules-db03` | records with `type=sanction` and `breach.status=decided`. That run predates a later fix to money amounts; amounts are not used |
| pinned corpus | `corpus.lock.json` | unit texts |
| cached law.go.kr `elaw` and `elawList` answers (`--english-cache`) | `data/collection/lawgo-api` | English text, when present |

## 2. `evidence.jsonl`: one row per span key, sorted by key

A consumer joins on `(uid, start, end, text_sha256)`. Every span of the store has a row, with or without evidence.

| Field | Content |
|---|---|
| `schema`, `rule` | `lawlean.annot-evidence/v1`, `annot_evidence/1` |
| `uid`, `start`, `end`, `text_sha256`, `modality` | copied from the store |
| `text_found` | false when no unit text has that hash (no features then) |
| `flags` | short form, §3 |
| `sanction` | list of links, §4 |
| `void` | list, §5 |
| `english` | object or null, §6 |
| `drafting_candidate` | only with `--drafting-candidates`, §7 |

## 3. `flags`

A link whose `qualifier_fit` is false is not counted in any flag.

| Flag | True / content when |
|---|---|
| `sanction` | a 형벌 or 과태료 link exists |
| `sanction_direct` | … with `basis=direct` ("제N조를 위반"): the form to use as evidence that the provision itself can be breached |
| `sanction_one_sentence` | … whose cited provision (with everything below it) is one sentence, not through a lead-in |
| `sanction_levels`, `sanction_wording` | sorted `level` / `wording` values of the 형벌 and 과태료 links |
| `surcharge` | a 과징금 link exists (kept apart) |
| `void_sentence` | invalidity is stated in the span's own sentence |
| `void_cited` | a voidness sentence elsewhere in the law names the unit as breached |

## 4. Sanction links

| Field | Content |
|---|---|
| `sanction_unit`, `sanction_head` | the penalty item or sentence, and the unit with the penalty words |
| `category` | 형벌, 과태료, 과징금 |
| `cited_uid`, `surface` | the provision cited and the words that cite it (`(range)`: inside "A부터 B까지") |
| `level` | what the citation points to: `article`, `paragraph`, `item`, `subitem`. A law named as a whole makes no link |
| `relation` | `exact` (the cited unit is the span's unit), `ancestor` (it is above it), `lead_in` (an item is cited and the span's sentence introduces the list with "다음 각") |
| `cited_sentences` | sentences in the cited provision; above 1 the citation does not say which one is punished |
| `basis` | `direct` ("…을 위반"), `under` ("…에 따른 …": often a power or permission whose order or filing was breached), `near`, `omission` |
| `qualifier`, `qualifier_fit` | 본문 / 단서 / 전단 / 후단 after the citation, and whether the span's sentence is that one (null: none, or cannot be told) |
| `wording` | how the condition describes the breach: `banned_act` (위반하여 … 한 자), `failed_duty` (… 하지 아니한 자), `act_without_step` (… 하지 아니하고 … 한 자), `mixed` (both kinds as alternatives), `bare_violation` (위반한 자), `other` |

`failed_duty` and `banned_act` are different evidence (a duty and a prohibition); `bare_violation` does not say which.
Citations through 준용 are not expanded.

## 5. Stated invalidity

`{form, relation, unit, clause_text, clause, same_clause}`. `form`: `void` (무효), `no_effect` (효력이 없다, 생기지 아니
…), `may_void` (무효로 할 수). `relation`: `same_sentence`, `same_unit` (another sentence), `cited` (a sentence of the
same law that says 위반/반하는 … and names the span's unit by 제N조, 제N항 or 전항). `clause` is the comma- or -며-bounded
piece that holds the marker, in offsets of `unit`; which act is void must be read there. Citations of other laws are
not followed.

## 6. English text

`{level, counts, phrases, mst, announced, status}`. Articles are paired by uid as in the parallel-article analysis
(deleted and renumbered ones excluded); the paragraph is used when both texts mark it, else the whole article
(`level`). Classes: `shall_not`, `must_not`, `may_not`, `cannot`, `is_not`, `shall`, `must`, `may`. The translation has
`status=unofficial_translation` and may render an older Korean text. A row has no English feature when the article has
no English version or the cache is absent (`summary.json` `english.state`).

A run with English text needs, under `--english-cache`: `elawList/*.json` (all pages of the English law list) and
`elaw/<MST>.json` (the body of the newest version of each law), as written by the official collector. Then run the same
command; the files read are listed with their hashes in `english_inputs.json`.

## 7. Drafting review candidates (off by default)

With `--drafting-candidates`, a `cannot` span is marked when a 형벌 or 과태료 provision cites its one-sentence
provision directly and not only as a failed duty. It is a candidate for review of the wording, not an error.

## 8. Other run files

`summary.json` / `summary.md`: coverage, and per first label of the `수 없다` study, per codebook and per sense the share
of spans with each feature with 95% Wilson intervals. Copied labels and second labellings are left out. The labels are
single-model silver, so this is agreement, not accuracy; spans cluster by article, so intervals are narrower than the
truth. `links_sample.tsv`: a seeded sample of sanction links with the condition and the cited text, to read.
