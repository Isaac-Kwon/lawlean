# Annexes (별표): text and typed tables

Fines, sanction standards, fees, rates and benefit amounts are often stated only in an annex. These stages make every
pinned annex readable and its tables usable in calculations. They are rule-based: no model is called.

| Stage | Script | Writes |
|---|---|---|
| `annex_fetch` | `scripts/annex_fetch.py` | the files the collected official list lacks, into `collection/lawgo-api/files/` |
| `annex_text` | `scripts/annex_text.py` | `annexes.jsonl`: one record per pinned annex, with paragraphs and tables |
| `annex_tables` | `scripts/annex_tables.py` | `annex_tables.jsonl`: header rows, row keys, typed cells, rules and notes |
| `annex_rules` | `scripts/annex_rules.py` | `annex_rules.jsonl`: rules read from 일반기준 and 비고, and the sentences not read |
| `annex_ceilings` | `scripts/annex_ceilings.py` | `annex_ceilings.jsonl`: the statutory maximum behind each article reference of the general rules, with its sentence, or why not |
| `annex_calc` | `scripts/annex_calc.py` | `calc_answers.jsonl`: each query answered with a value, a range or a refusal with its reason |
| `annex_check` | `scripts/annex_check.py` | `cells.jsonl`: a seeded sample of typed cells to verify |

## Identity and matching

The list of annexes is the front matter (`첨부파일`, `별표구분: 별표`) of the pinned statute files. The id is
`L<법령ID>.T<number>[_<branch>]`. A file is matched to an annex by `(법령MST, 별표번호, 가지번호)` in the official annex
list (`licbyl`), and used only when the titles agree (punctuation, HTML entities, the cited-article tail and amendment
notes aside). Otherwise the file of the pinned link is used, which `annex_fetch` downloads. `title_in_file` records
whether the file itself shows the pinned title. Every annex has a `status`; unreadable, picture-only, equation-only,
empty, deleted and missing ones are counted, never dropped. A failure on one annex, in either stage, gives its row
`error` with the cause, and the run goes on. `annex_fetch` asks the network, so no pipeline or preset runs it: start it
by name. It creates files and never replaces one. No stage overwrites an earlier output: the analyses refuse a result
directory that holds one, and `annex_fetch` renames its earlier report.

`referred_by` lists the units whose text names the annex (stage 02 attachment edges, and unnumbered "별표" where a law
has one annex), so an article leads to the annex
and from there to a cell. A mention written as "「another law」 별표 1" or "법 별표 1" is moved to that law.

`annexes.jsonl` records carry `version` (now 2). Version 2 adds `paras` to a table block: `{"r,c": [lines]}` for the
cells with two or more paragraphs or forced line breaks. `rows` still joins them with a blank, so literals are unchanged.

## Table structure

- **Spanning rows** cut a table into parts. A long one, or one that lists numbered general rules, goes to
  `general_rules`; a short title becomes the `section` of the parts below. A part whose first row is a header of its own
  (the same first label, spaces aside, or a declared unit) does not inherit the header above.
- **Further header levels.** A row of ranges only, each under a header cell that spans its columns, beside a column that
  continues from the header above, with mostly other cell kinds below, is a header: the column path holds both levels.
- **Key columns** under one header cell ("구분" over two) are all row keys, unless a later one holds values, or a single
  header row has another spanning group further right.
- **Stacked rows.** A row is split when at least two cells hold the same number (over 1) of parallel lines, each column
  of one kind. A cell of words is cut at its item numbers, or by line unless it looks like one wrapped or vertical label.
  Such cells carry `part`, and the typed part lists `unstacked: [{row, parts, original}]` with source row numbers.
  A split is a reading of the layout: check `original` when the pairing matters. A sanction and its period wrapped over
  two lines ("영업정지" / "180일") count as one line, and a column of charges per unit ("1GB당 10원") that has a line for
  only some brackets does not stop the other columns from splitting.
- **Amount before brackets.** Where the first columns are numbers under a header that names an amount of money in a
  declared unit, and every later column shares one header over ranges only, the ranges are the row keys and the
  amounts the values.
- **General rules inside one cell** are also found under a heading "가. 일반기준" or "가. 개별기준".

- **Parent items.** A row numbered under an item of an earlier row (가. > 1) > 가) > (1)) carries that item in
  `row_key`.
- **Merged value cells** also list `columns_covered` and `row_keys_covered`: a lookup should use them, since `columns`
  and `row_key` name only the first position.
- **Size brackets** under the same header cell as a key column are keys when they are bounded from both sides; limits
  that run one way are values.

- **Column groups.** Where every column before a group of sub-headed columns has one header cell down all header
  rows ("시·도 | 시·군 | 지역 및 등급: 가, 나"), those columns are row keys. A second header level of one type
  ("영업정지 1개월 | 3개월") over cells never of that type is a header.
- **Keys shown by numbering.** In a text table, a column whose cells are all items one level below those of the column
  to its left also names rows. A blank key cell takes the label above when the list to its right goes on.
- **Numbered violations.** A row of "1회 | 2회 | 3회" (or 차), counting up from the first, is a header, not data.
- **Ranges** carry `range_as`: `condition` (a key, a header, or a scale cut at both ends beside another value column:
  it picks the row) or `answer` (what the row gives). Read it instead of guessing from the column.
- **Formula pieces.** Numbers in a row with an operator of a formula drawn in cells, or beside an equation object, are
  left untyped; the cell and its part carry `doubt` (`formula_fragment`, `equation_object`). A formula drawn without
  any operator is not recognised.

A part with `header_inherited` has no header rows of its own: read `header`, not `header_rows`. A header is inherited
only when the part is as wide, no cell lies across the border of two column names, no name gets more cells in a row than
before, and the columns still hold the same kind of thing. Otherwise `columns` is empty and the part carries
`header_mismatch`. A row of ranges over cells of another kind is a header of its own. A table cut into two
blocks keeps its header when only blank paragraphs lie between and the first row already holds values.

A part may carry `doubt`: `drawing_or_form` (pictures or mostly blank cells), `keys_unproven` (no typed column shows
where the keys of a text table end), `lines_left_joined` (a split row has a cell whose lines could not be paired; the
columns are in `unstacked[].joined`). Check the source before relying on such a part.

`python tests/annex/lookup.py check annex_tables.jsonl tests/annex/lookup_questions.json` repeats the lookup test:
questions written from source text, answered through row and column keys.

## Typed cells

A source table is cut into parts as above. Each part has header
rows, key columns and value cells; every cell keeps its literal text and position (`block`, `r`, `c`, spans).

| `value.type` | From | Value |
|---|---|---|
| `money` | `500만원`, `1억 2천만원`, a bare number under a declared unit | won, with `scale` of the unit |
| `rate` | `5%`, `100분의 14`, `1천분의 3`, `2분의 1` | `%`, `‰` or `ratio` |
| `duration`, `quantity` | `6개월`, `10점`, `150 V` | number and unit |
| `number` | a bare number with no declared unit | unit `null` |
| `range` | `이상`, `초과`, `이하`, `미만`, `이내`, `≤` | `lower`/`upper` with `closed`; `a~b` leaves `closed` null |
| `action` | `등록취소`, `경고`, `시정명령`, `등록취소 영업폐쇄` | the sanction's name |
| `suspension` | `영업정지 1개월 15일`, `운영중단 10일`, `6개월간 … 지급정지` | action and period |
| `product` | `정가의 6배`, `매출액의 100분의 3`, `총액 × 20/100`, `건수에 50만원을 곱한 금액` | `of`, `factor`, `cap`, `floor`, `at_most` |
| `linear` | `500만원 + [(수익액 - 1천만원) × 0.2]` | `base` + (`of` - `over`) x `factor` |
| `per_unit` | `1일 과징금 금액: 생산능력 1톤당 1,500원` | `of`, `factor`; bounds stand in the general rules |
| `stepped` | `1만원에 11일째부터 계산하여 1일마다 4천원을 더한 금액` | `base`, `from_day`, `per_day`, `cap` |
| `alternatives` | `영업정지 6개월 또는 영업폐쇄` | `options`, each an action or a suspension; none is chosen |
| `shares` | `국고 70% 지방비 30%` (adds to 100) | `shares` |
| `period` | `다음 연도 2월 18일부터 2월 말일까지` | `from`, `to` (`year_after`, `month`, `day`) |
| `at_cost` | `실비(상한액: 160)` | `cap`; the currency stays in the caption |

The values from `product` on are computed values or choices: typed in value cells only, from the whole cell, with `value` repeating the words. A
reader must skip a type it does not handle. `까지` closes a range of money only.

`unit_from` says whether a unit came from a header, the row key or a caption (`단위: 만원`). A caption unit reaches a
column when its header names the unit or a word of its kind (an amount or a rate), or when it is the only value
column. When no value column of a part shows it, the caption is read as speaking for all its values, except where the
column header or a short row key names another unit or kind of quantity (count, points, area, years, ...), and only when a paragraph or spanning row declares the caption (not the header cell of one column), the table declares no second unit, and the cell is not a sentence. Those cells
have `unit_from.source` `caption_uniform`: weaker evidence than `caption`, which a calculation can tell apart. A cell is typed only when its
whole text is one value: other formulas and prose, alternatives that are not two sanctions, signed numbers, calendar years and code columns (번호, 세번) stay
untyped. 일반기준 and 비고 text is attached to the annex with the rules it names (`aggravation`, `mitigation`,
`aggregation`, `rounding`); it is not computed.

## General rules

`lawlean/annex/rules.py` reads the prose of 일반기준 and 비고 by fixed patterns. Text is cut into list items (by the
paragraph lines of `annex_text`) and sentences; a sentence is one clause or joined clauses, and each pattern has to
match its whole clause. A segment is `full`, `partial` (the rest in `unparsed`), `none`, or `ground`: a listed item
under a `full` sentence that announces it, kept as quoted text and not interpreted. An annex is `full` only when
every segment is read.

A record has `kind` (reduction, aggravation, repeat_window, repeat_count_basis, heaviest, sum_of_several, cap, floor,
per_unit_addition, unit_conversion, rounding, proportional_formula, replacement, exclusion, reference), `params` (strings;
fractions as "1/2"), `scope`, `modality` (`may`, `must`), `conditions` (quoted), `limit`, `applies_to` (the record an
exception or ceiling belongs to), `source` (the sentence) and `unparsed`.

A record whose `unparsed` is not empty is partial, although its own sentence was read: an exception after it
(다만, 이 경우) was not read, or its list of grounds is incomplete. Each condition says where it comes from: `inline`,
`listed`, `deleted` (an item the text marks 삭제), `unread` (a listed item that says more than the name of a case) or
`items` (see below).
A skipped number in a list also makes the rule partial.
So does a proviso (다만), or a limit (이 경우), on a sentence of the same item that was not read.

Qualifiers have fields of their own, so that a reader of the record does not have to search quoted text:

- `unless`: an exception written in brackets ("…(법 …에 해당하는 경우는 제외한다)") is taken out of the condition or the
  clause and listed here. A condition and its exception are answered separately.
- `items`: `only` when the sentence is about certain items of the individual standards ("제2호나목에 따른 처분을 감경"),
  also on the records of a following "이 경우" sentence; `except` when items are left out. `only` is repeated as a
  condition with `of: items`, so a reader that does not know the field leaves the question open and does not apply the
  rule to every item. An exception of items stands in `unless`. A bare mark ("가목에 따른 과징금 금액") that names a
  general rule computing the amount is not an item limit.
- `replacement` (a lighter sanction in place of a cancellation, closure or suspension): `from`, `to`, `mode` and
  `value`, or `min` and `max`. `mode` is `exact`, `up_to`, `at_least`, `range` or `replace` (no amount). With
  `at_least` the record also says `upper: not stated`; no upper bound is supplied. A sentence that names two
  dispositions gives one record for each.
- A ceiling in brackets ("가중(최대 1년으로 한정한다)") is a `cap` with `applies_to` naming the aggravation. A sentence
  with two ceilings ("합산한 기간 또는 6개월을 넘을 수 없다") gives two `cap` records.
- A second window for some violations ("최근 1년간(… 위반은 3년간으로 한다)") gives two `repeat_window` records, the
  first with that case in `unless` and the second with it in `conditions`.
- `params.includes` and `params.same_means` keep what the sentence says counts as the kind of suspension or as the
  same violation.

**Several violations, and limits of a raise or reduction.** "The heaviest standard applies" is read with what the
same sentence adds: a raise of that standard (`aggravation` with `fraction_of: heaviest standard` or
`each other standard`; `mode` `up_to` or `add_within`) and the ceiling of the raise (a `cap`: the sum of the separate
standards, a period, or a statutory maximum named by article). "N의 범위에서" stated before the heaviest standard is
read as a fixed ceiling. A `cap` also records that overlapping reductions may not cut more than a stated fraction, and
a `floor` that an amount reduced below a sum is set at that sum. "That raised period may not exceed N" is left unread
where the period it refers to is not settled by the sentence. A replacement worded as "the previous count" (전 차수)
depends on an earlier disposition and stays partial.

**Floors and ceilings that were not read.** A sentence that is `partial` or `none` but words a floor or a ceiling
(하한, 상한, 최고액, "원을 넘을 수 없" and the like) gets a `floor` or `cap` record whose `unparsed` is the whole
sentence, with `origin: mark`, so that a reader of the records does not compute past it. A mark is not a reading.

**Conditions.** A case named before "다음 사유를 고려하여" stays as the condition and the listed grounds follow it; a
lead "…로 인정되는 경우에는 그 처분…" before a sentence that is otherwise read becomes its condition. A sentence read
only in part is never counted as `full`, also when a model reading of it is merged, and a ceiling found in it is kept.

Records carry `origin`: `pattern`, `model` or `mark` (above). With `--reading` the stage takes finished model readings of the
sentences the patterns left unread (`lawlean/annex/rules_model.py`; no model is called by the stage). A sentence read in
full by the patterns keeps the pattern records only. A model record also names `run`, `sentence_id` and `quote`; its
parameters are read from the Korean words of the quote, never from the model's English summary. It is refused when its
kind is unknown, a number it lists is not in the sentence, or a phrase is not copied from the sentence. It is partial
when the reading leaves words out (`left`), a 경우/때 or 제외 clause of the sentence is held by no condition, exception,
limit or `left`, another record of the sentence was refused, a parameter cannot be read, the list of grounds is
incomplete, or it qualifies a sentence that was not read. Kind `base_amount`
(`of`, `basis`, `years`) comes only from readings; `other` is quoted text (`params.text`) and is never computed. A model
record has no `slot`.

A number parameter has to stand in the record's own `quote`; a fraction shared by one coordination (2분의 1 범위에서
가중하거나 감경) belongs to both. An amount followed by 이하, 이내, 범위 or 까지 is `up_to`; an `exact` amount in words
that have one of these elsewhere is partial. A reading that names nothing taking another's place is
kept as `other`, not as a replacement. A reduction,
aggravation or replacement with a number that reaches no parameter is partial. "X에도 불구하고" sets X aside and is
never a `reference`; the other records of
that sentence name it in `sets_aside`.

`slot` states the record as a table rule of the effect language (`GenRule.mitigate`, `aggravate`, `cap` with an amount
in won, `cutDown`) where it maps directly. The table rules cannot state: choosing or combining several violations
(heaviest, sum; these are expressions over a list of facts), the repeat window and how violations are counted (the
count is a fact the caller supplies), per-unit additions and formulas (expressions), a floor, an exception to another
rule (a rule's `unless_`), a ceiling given only by reference to an article, replacement of one sanction by another, and
a limit to certain items.

`python tests/annex/rules_lookup.py check annex_rules.jsonl tests/annex/rules_questions.json` repeats a lookup test.
Patterns were chosen from the sentence frequencies of penalty annexes; prose of facility, staffing and technical
standards is mostly not read. A record says what a sentence states, not that it applies to a case.

## Limits

PDF and HWP 3 are not read. Equations, pictures and OLE objects are marked in the text (`⟦equation: …⟧`, `⟦picture⟧`)
and not interpreted. Header rows, key columns, sections and split rows are found by heuristics; forms and drawings laid out as tables
can be read as data. A typed value is a reading to verify against
the source, not a legal conclusion.

Known structural limits (each seen in a read or a lookup; no general rule found):

- Text tables without a typed column keep only the first column (or header cell) as key unless a column group or the
  numbering shows more (`L014875.T0`).
- Lines of a cell that the text stage drops as empty cannot be paired with their brackets again (`L012244.T3`).
- A charge per unit with a condition in the same cell ("다만, … 1톤당 750원") stays untyped (`L003723.T1`).
- A data row read as a header is still inherited by rows of the same shape.
- A numbered list in one cell with sub-items is not split against its amounts (`L007842.T5`).
- A title standing in a paragraph before a table is not its `section`, so equal tables of two classes of goods or
  buildings are not told apart (`L009705.T1`, `L011770.T1`).
- Some forms and drawings carry no `doubt` on every part (`L006128.T13`).
- A transposed table (quantities down the first column) can be read with its first row as keys (`L008578.T7`).
- A wrapped action name can leave one column of a split row joined (`L009889.T9`, marked by `doubt`).
- A sanction stated only in the title of a table (licence revocation) is not a cell value (`L007079.T29`).
- Amounts inside sentences are not typed (`L006037.T2`).
- Borders are not read: cells whose borders are hidden to look merged stay separate and empty (`L007079.T28`, the
  30 points printed beside items 8 to 12).

## Statutory maxima (`annex_ceilings`)

Annexes of decrees name the ceiling of a raised penalty only by article ("법 제60조제1항에 따른 과태료 금액의 상한").
`lawlean/annex/ceilings.py` reads it from the pinned Act (stage 01 `laws.jsonl`, `units.jsonl`), without a model.

- **Reference.** Parsed by the extractor of the reference graph (lists, ranges, 의-numbers, "같은 조", 「other law」). "법"
  is the Act filed with the decree or rule in the corpus, which has to agree with what the decree declares
  (「…」(이하 "법"이라 한다)); without one, the declared law, then the title. Titles are not unique in the corpus
  (repealed and pre-1948 namesakes), so a title alone picks only a single current law. A reference without a law word
  ("제1항 및 제2항") is not resolved.
- **Maximum.** Fixed patterns over the sentences of the named units: amounts ("500만원 이하의 과태료", "…을 초과하지
  아니하는 범위에서"), periods of a suspension, and ratios ("매출액의 100분의 3", "3배"), which stay formulas and are
  never turned into an amount. A sentence on the same penalty with a figure that no pattern reads refuses the reference.
- **Several maxima** are listed per provision (`per_provision`). `annex_calc` takes one only when the 근거 법조문 cell
  of the looked-up row names a provision that states it.
- **Dates.** A version at the pin that takes effect after the pin date (2026-12-09), of the Act or of the decree, is
  listed in `doubts`; the answer that uses such a value is a review candidate.

One row per annex, reference and kind of penalty: `status` (`resolved`, `formula`, `per_provision`, `refused` with
`reason_code`), `value`, `unit`, `uid`, `sentence`, `candidates`, `act`, `doubts` and `basis` (the legal-basis cells of
the annex, resolved). Each value is a reading to check against its sentence.

## Lookups and calculations (`annex_calc`)

`lawlean/annex/calc.py` turns typed cells into lookups; `calc_rules.py` applies the general rules that `annex_rules`
read. It takes an `annex_tables` run, optionally an `annex_rules` run and an `annex_ceilings` run, and a file of queries
(format below). It refuses rather than guesses: an unknown type or unit, two matching tables that disagree, a row
the query does not fix, a rule that is needed and was not read, or a sentence on the same subject that was only partly
read. A rule's amount or fraction is taken from the annex record only; the one exception is the statutory maximum that
annexes name by article and do not state: `facts.ceiling`, else the `annex_ceilings` row (without either the answer
refuses and names the article in `needs_ceiling`). `facts.ceiling` wins over the looked-up value; `ceilings` in the
answer shows both and whether they differ. An annex that names several ceilings with different maxima refuses. Answers that involve discretion are marked `review_candidate`.

A rule record with `unparsed` words is never applied; on the subject of a query it refuses and is quoted. A record with
`conditions`, `unless`, a scope of several violations, `applies_to` or `sets_aside` applies only when they are met.
Recognised from the query itself: what restates it (several violations, raising, a listed ground of a reduction or
raise it asks for, the kind of suspension the looked-up cells state) and what the authority weighs ("…을 고려하여")
under `facts.reduce` / `facts.aggravate`. Any other condition may be answered in `facts.holds` / `facts.not_holds`, by
the whole phrase, the id the answer prints, or words that fit one condition only. If it is left open the answer is
`conditional`: `cases` gives the result under each outcome, none as a default, and a query with an outcome that cannot
be answered is refused. Outcomes that differ in one condition only and agree are merged; more than 16 remaining cases
(or 64 computed) refuse. When all outcomes agree the value is given and the conditions are listed in `not_material`. A rule whose condition is false is listed in `ruled_out` and changes nothing. A model record
without conditions takes those of the other records of its sentence.

A `floor` holds a reduced value; a `replacement` (a revocation changed to a suspension) is applied to a looked-up
disposition it names. A ceiling or floor that would not change the answer, and a partly read ceiling that did not, are
listed in `open_caps`. Every applied record is listed in the answer with its sentence and origin (`pattern` / `model`).
Without queries the stage counts the typed cells it can state.

### Query format

One JSON object per line. It holds what the question states; no amount, fraction or period of a general rule goes into
it.

| Key | Meaning |
|---|---|
| `id`, `annex` | the query and the annex (`L000001.T0`) |
| `unit` | unit of the table cell: `원`, `ratio`, `action` (a disposition as words), `susp` (months and days), `날짜`, `num`, or a duration or quantity unit (`일`, `개월`, ...) |
| `row`, `column`, `section` | words of the source text; a word matches a label that starts with it |
| `num` | numbers that pick a bracket, by unit (`{"원": 400000000}`). A list is summed: state the amounts of the case, not their total |
| `of`, `share`, `year` | the amount or count a computed cell is taken of (a list is summed), the name of a share, the year of a period |
| `b` | a second lookup: only the keys that differ. A list of such objects for a third and later (`b`, `c`, ... in `compute`) |
| `compute` | arithmetic of the case over the looked-up values; default `"a"`. A bare number times a ratio has no known unit unless the number is repeated in `num` |
| `facts` | which general rules the case calls for, below |

| `facts` key | Meaning |
|---|---|
| `reduce`, `aggravate` | `true`: a ground holds. `false`: none does. `"unknown"`: the case does not settle it; the answer lists both outcomes. Left out: the standard is given unadjusted and `unadjusted` names the rules that could change it |
| `ground` | words that pick one of several reduction or aggravation rules |
| `arrears` | `true`, `false` or `"unknown"` |
| `offence` | `{"count": 2, "priors": [{"years_ago": 0.5, "ordinal": 1}]}`, checked against the repeat window |
| `offence`, not known | `"count": "unknown"` with `"years_ago": "unknown"` (date of the earlier disposition) or `"counts": "unknown"` (whether it was for the same violation) on a prior. Write the column with any number (`"1차"`): it is set to each possible count. A prior with `"counts": false` is not counted |
| `holds`, `not_holds` | conditions or exceptions that are true or false in the case: the whole phrase, the id an answer prints, or words that fit one condition only (words that fit more refuse and both are named). A condition the case does not settle is left out: the answer then lists both outcomes. This covers grounds of exclusion and replacement |
| `combine`, `combine_extra` | `"heaviest"` or `"sum"` of the lookups; the case asks for the addition to the heaviest |
| `disposition` | the kind of suspension asked about |
| `as`, `ceiling`, `round` | `"day"` / `"month"`; the statute's maximum; cut as the rounding rule says |
| `unsupported` | words: a rule the calculator does not apply, so the query is refused |

### What an answer says beside the value

- `status`: `value`, `range`, `conditional` (read `cases`) or `refused` (read `reason`).
- `otherwise`: the sentence of the replacement is a power ("감경할 수 있다"). `value` (with `disposition`) is what may
  be imposed instead, `otherwise` what stands if the power is not used. Read both.
- `open_above`: the value is "at least" (`"6.."`); the annex states no upper bound.
- `unadjusted`: the value is the table's standard; these sentences could still reduce or raise it.
- A disposition of a suspension cell carries its period (`"업무정지 3개월"`).
- `doubts`: among others, that a sentence offers two sanctions without saying which replaces which, or that the unit of
  a computed value is not known (`unit` is then null).

Rules about certain items ("제2호나목 및 다목") are decided from the marks of the looked-up row. Two reductions that an
exclusion keeps from being combined are outcomes of their own.

The lookup is the rule of `Lawlean.Effect.Table.lookup` (`lean/Lawlean/Effect.lean`) written again in Python; no
proof connects the two.

`python tests/annex/calc_bench.py annex_tables.jsonl [annex_rules.jsonl [annex_ceilings.jsonl]] [--no-ceiling]` runs the benchmark fixture
(`tests/annex/fixtures/calc_bench.jsonl`: 71 cases, and 14 drawn blind for the converter).
