# Annexes (별표): text and typed tables

Fines, sanction standards, fees, rates and benefit amounts are often stated only in an annex. These stages make every
pinned annex readable and its tables usable in calculations. They are rule-based: no model is called.

| Stage | Script | Writes |
|---|---|---|
| `annex_fetch` | `scripts/annex_fetch.py` | the files the collected official list lacks, into `collection/lawgo-api/files/` |
| `annex_text` | `scripts/annex_text.py` | `annexes.jsonl`: one record per pinned annex, with paragraphs and tables |
| `annex_tables` | `scripts/annex_tables.py` | `annex_tables.jsonl`: header rows, row keys, typed cells, rules and notes |
| `annex_rules` | `scripts/annex_rules.py` | `annex_rules.jsonl`: rules read from 일반기준 and 비고, and the sentences not read |
| `annex_ceilings` | `scripts/annex_ceilings.py` | `annex_ceilings.jsonl`: the statutory maximum behind each article reference of the general rules, and the longest suspension the Act allows behind each sanction annex, with its sentence, or why not |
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
  (the same first label, spaces aside, or a declared unit) does not inherit the header above. A title that is the last
  line of a long note ("... 다음 각 목과 같다. / 가. 돼지") is the `section` too, until a later long row starts a later
  item. A part of a split row is never a title.
- **Titles above a row** (`under`) end when the numbering shows they are over. A line that begins with a reference mark
  (※) or only states the unit is not such a title.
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
- **Empty lines of a cell** (`places`, kept by `annex_text` where a fuller neighbour has more lines of text) say which
  line a shorter column of values stands beside; the other lines of that column are empty. A row is not split when a
  cell left whole lists more lines of figures than there would be parts.
- **Amount before brackets.** Where the first columns are numbers under a header that names an amount of money in a
  declared unit, and every later column shares one header over ranges only, the ranges are the row keys and the
  amounts the values.
- **General rules inside one cell** are also found under a heading "가. 일반기준" or "가. 개별기준".

- **Parent items.** A row numbered under an item of an earlier row (가. > 1) > 가) > (1)) carries that item in
  `row_key`. Where the earlier cell also lists its own items on that level, its label is cut before them.
- **A numbered sub-item** ("1)", "가)", "(1)") under a header that is not numbered that way is a row, not a new header.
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

- **Titles of nested tables.** A table nested in a cell carries `lead`, the lines of that cell since the table before
  it. Where every table of the group has a numbered title as its last lead line, the chain of those titles ("2. … 라. …
  2) …") is the `section`, and a titled table does not inherit a header.
- **Merged cells off the grid.** Where the merged cells of a run of rows do not fit the header, each row's cells are
  matched to the header names in order (the same cuts in every row, one cell per name). The header of an earlier part of
  the block may be used for violation counts. The part carries `realigned_by_order`; `c` and `cs` stay source positions.
- **One amount for every count.** Items graded by a measure (a period, a size) that print money only in the first
  violation column, all siblings alike and other rows filling several counts, get `columns_covered` for all the counts
  and `one_amount_for_all_counts`. This is a reading of the layout, not of a sentence.
- **Labels of several levels** in one cell that only descend ("6. …" over "가. …") stay one label; the other items of
  an earlier split cell are cut out of a parent label.

A part with `header_inherited` has no header rows of its own: read `header`, not `header_rows`. A header is inherited
only when the part is as wide, no cell lies across the border of two column names, no name gets more cells in a row than
before, and the columns still hold the same kind of thing. Otherwise `columns` is empty and the part carries
`header_mismatch`. A row of ranges over cells of another kind is a header of its own. A table cut into two
blocks keeps its header when only blank paragraphs lie between and the first row already holds values.

A part may carry `doubt`: `drawing_or_form` (pictures or mostly blank cells), `keys_unproven` (no typed column shows
where the keys of a text table end), `lines_left_joined` (a split row has a cell whose lines could not be paired; the
columns are in `unstacked[].joined`). Check the source before relying on such a part. Where a joined key cell lists several
items, the values split out of the other cells cannot be attributed to an item: unless another key column tells the
parts apart, those that differ within a column are untyped, each with `doubt: lines_left_joined`.

Brackets written on two lines of a header (lower ends over upper ends in the same columns) are both header rows.
An amount column left of the bracket column may take its unit from the caption when its header names an amount. A
numbered table title that ends the cell of the annex heading ("1. … 기준표") is the first table's `section`.

`python tests/annex/lookup.py check annex_tables.jsonl tests/annex/lookup_questions.json` repeats the lookup test:
questions written from source text, answered through row and column keys.

**Lines that are not drawn** (HWP 5; `open_top` of a table block). A blank cell that no line parts from an amount, in
rows whose other columns do draw lines, is read with it as one merged cell; its value says `joined_by: open_border`.
Without lines beside it (a table that draws none, a group unruled in every column, lines not read) nothing is joined:
a blank cell of a money or rate column that has an undrawn line above or below is a value of type `not_printed`, so no
neighbour's amount is taken for the row. The calculator has to say that the amount is not printed in that row. A row
keyed from the second column only gets the label of the first column back on the same evidence, or on its own
numbering (`parent_from`); otherwise it says `parent_label` in `context_missing`. An untyped size ("38×13") has
`kind: size`.

**An amount printed once for numbered rows.** In a table that draws lines only where the amount changes (from the first
amount of the column down, the lines part two or more groups, each with one amount in its first row, neighbours
differing, and no line inside a group in any column), a group whose rows are numbered on from the row with the amount
is read with it as one merged cell; its value says `joined_by: printed_once` and `covers_rows`.

A row that only heads rows numbered afresh under it, with no amount of its own, gets no `not_printed` value. A value
of a table with no header at all has `context_hint: ["column"]`. A row that begins an item of its own after a keyed
row does not put `row_runs_on` on that row.

**A row of brackets inside a table.** A row whose cells beside its name are all brackets of one quantity, over figures
in the same columns, is read as their header when the brackets cut one scale step by step, or when its name is carried
down from a header row. It stays a row of values where the columns have names of their own, since it may say what each
name is. A label written low in its cell (a drawn line above the cell, none between the rows above the label and the
label) keys those rows where one of them had been keyed by the label over the line.

**Section titles.** A numbered title is over at the next item of its level, also where it is named inside a longer
title ("2. 개별기준 (1) 설치자" ends its "(1) 설치자" at "(2)") and where the next item is numbered "4의2".

**Amounts at the top of a table.** Won figures in ten thousands ("2만1천") each under a bracket of the first row are a
row of values, not a second header row. They are money where the row is labelled "금액(원)" under the name of the
quantity; the column is then that quantity and its bracket.

**A scale row that was not read as a header.** Where nothing above gives the columns names of their own, the figures
under it say `context_hint: column`, which the calculator reports as a doubt.

**A second amount for persons.** "3,000 (법인이 아닌 자의 경우 1,500)", and the same for officers and staff or an
individual, is `by_case`: the case the brackets name and "그 밖의 경우"; neither amount is given without a case.

**Rows with no key.** A value row with no key under a keyed one (a table broken over pages, a row that goes on under
a numbered one) takes a key only where the source shows which row it goes on from; its cells then say
`row_key_from: the_row_it_continues`, and `continued_by` names the evidence:

- `merged_cell`: the first cell of the row is merged with a keyed row (not used in a drawing or form);
- `series`: the row's numbering (가. 나., 1. 2., circled, "3호", a code "01-02" or of four digits) goes on from a row
  that belongs to the keyed one, in the same column; a list that starts again shows nothing;
- `announced`: the keyed row announces "다음 각 목" and the list starts in the next row;
- `chapter_code`: the row's tariff code begins with the chapter number that is the key.

Position alone is never evidence. Otherwise the row's cells say `row_key_above` in `context_missing`, and the keyed
row above, which may hold only the first part, says `row_runs_on`. The calculator has to refuse on both.

**Condition columns.** A column of words headed as a condition of the amount beside it (이행·감면·지급·적용·부과 조건, 감면·
적용·면제 기간, 위반 … 기간) is carried as the value's `condition`, after a limit the value states itself. Other columns
of periods and times (an evaluation period, the time of a training) are left as columns.

## Typed cells

A source table is cut into parts as above. Each part has header
rows, key columns and value cells; every cell keeps its literal text and position (`block`, `r`, `c`, spans).

| `value.type` | From | Value |
|---|---|---|
| `money` | `500만원`, `1억 2천만원`, a bare number under a declared unit | won, with `scale` of the unit |
| `foreign_money` | a figure under a declared 달러, or under a column that names a currency ("(엔)", "(파운드)") | the figure with `unit` and, where the column, the row or the declared unit names which it is, `currency` (else open, `context_missing: currency`); never `money`, so that no reader takes it for won |
| `rate` | `5%`, `100분의 14`, `1천분의 3`, `2분의 1` | `%`, `‰` or `ratio` |
| `duration`, `quantity` | `6개월`, `10점`, `150 V` | number and unit |
| `number` | a bare number with no declared unit | unit `null` |
| `range` | `이상`, `초과`, `이하`, `미만`, `이내`, `≤`; `~` and `〜` | `lower`/`upper` with `closed`; `a~b` leaves `closed` null |
| `action` | `등록취소`, `경고`, `시정명령`, `등록취소 영업폐쇄`, `제조업 (수입업) 허가취소`, `상담소 업무의 폐지` | the sanction's name |
| `suspension` | `영업정지 1개월 15일`, `운영중단 10일`, `6개월간 … 지급정지`, `효력정지(180일)` | action and period |
| `product` | `정가의 6배`, `매출액의 100분의 3`, `매각가격의 20퍼센트`, `총액 × 20/100`, `건수에 50만원을 곱한 금액` | `of`, `factor`, `cap`, `floor`, `at_most` |
| `linear` | `500만원 + [(수익액 - 1천만원) × 0.2]` | `base` + (`of` - `over`) x `factor` |
| `per_unit` | `1일 과징금 금액: 생산능력 1톤당 1,500원` | `of`, `factor`; bounds stand in the general rules |
| `stepped` | `1만원에 11일째부터 계산하여 1일마다 4천원을 더한 금액` | `base`, `from_day`, `per_day`, `cap` |
| `alternatives` | `영업정지 6개월 또는 영업폐쇄`, `등록취소 또는 사업정지 9개월` | `options`, each an action or a suspension; none is chosen |
| `combined` | `표시정지 6개월 및 판매정지 6개월` | `measures`, each an action or a suspension; all apply |
| `shares` | `국고 70% 지방비 30%` (adds to 100) | `shares` |
| `period` | `다음 연도 2월 18일부터 2월 말일까지` | `from`, `to` (`year_after`, `month`, `day`) |
| `at_cost` | `실비(상한액: 160)` | `cap`; the currency stays in the caption |

The values from `product` on are computed values or choices: typed in value cells only, from the whole cell, with `value` repeating the words. A
reader must skip a type it does not handle. `까지` closes a range of money only.

Two measures that only stand side by side ("경고 영업정지 10일", two lines of a cell run together) are not one suspension
and stay untyped. Under a declared won, a bracket that leaves "원" out ("1억 초과 ~ 2억 이하") is a range of money.

A figure written as zeros only ("000,000.0", "0000원", "00") or as circles ("○○") is a specimen's blank and stays untyped; "0" and "0.00" are values.

Digits that write a code are not typed: in a column that writes some runs of digits with a leading zero ("06", "051",
and rates written without their point, "500" beside "024"), and in the item columns of a budget classification
("과목" over 관, 항, 목).

`unit_from` says whether a unit came from a header, the row key or a caption (`단위: 만원`). A caption unit reaches a
column when its header names the unit or a word of its kind (an amount or a rate), or when it is the only value
column. When no value column of a part shows it, the caption is read as speaking for all its values, except where the
column header or a short row key names another unit or kind of quantity (count, points, area, years, ...), and only when a paragraph or spanning row declares the caption (not the header cell of one column), the table declares no second unit, and the cell is not a sentence. Those cells
have `unit_from.source` `caption_uniform`: weaker evidence than `caption`, which a calculation can tell apart. A bare number that is still without a unit takes the one that stands outside the cell: its column name
(`unit_from.source` `column`), else the title of the table (`title`), else the lines above it (`caption`). Only where one
unit governs it: a declaration that names two units or adds an exception, a row or a column that measures something else,
a column of units of its own, or a ratio, coefficient or step column leaves the cell without a unit, marked
`context_missing: unit`. Amounts in 천원, 만원 and so on are scaled to 원 once, with `scale` kept. A cell is typed only when its
whole text is one value: other formulas and prose, alternatives that are not two sanctions, signed numbers, calendar years and code columns (번호, 세번) stay
untyped. 일반기준 and 비고 text is attached to the annex with the rules it names (`aggravation`, `mitigation`,
`aggregation`, `rounding`); it is not computed. A declaration in a line that explains a symbol of a formula ("L: 길이 (단위: m)") is the symbol's unit and is not taken for the table. A row or column of a quantity without a unit (pH) takes none from a title or a line above the table. A declaration that speaks of amounts ("금액단위") goes only to a cell whose names say money, a unit in an upper heading over points of an axis ("24㎞/h", "10U") is not the values' unit, and a cell with no column name and no worded row key takes none from outside unless its line holds nothing but figures (the dimensions of a drawing). A line of names right under a unit declaration is a header of its own, whatever header stood before.

A footnote mark glued to a figure ("1,9001") is cut where the notes list its number and the figure left can have been written; otherwise the cell is marked `footnote`. A head count with its posts ("8명 (4급 1명, …)") is typed as the count only where the posts add up to it.

A suspension may stop something other than business (`정지`, `중단`, `중지`, `금지`, `배제`, `제한`, `감봉`, `정직`:
"사용중지 1개월", "재정지원 제한 1년"). The same sanction written two or three times in one cell is two or three items run
together and stays untyped. A `stepped` ceiling may be worded "넘지 못한다"; `cap_per` holds what the ceiling is per
("자동차 1대").

**Context of a value.** A value is not used alone, so what a cell lost of its place is read again from the table.

- **Section titles.** A title with a number is over when its list goes on in the rows below it (the next number of the
  title's own list, or of a list outside it that began before the title; a list that counts from one again under the
  title is its content). The title above it is in force again, and the part is cut there.
- **Price per unit.** A bare number is money per unit (`per`, with the scale) where the column header or the labels of
  the row name exactly one "(원/…)".
- **What a fee is charged for.** A column headed 기준, 단위, 수량 or 중량 that holds a count ("1점당", "20㎏") is copied to
  `per` of the money to its right.
- **Empty row key.** The cells to the left of the value are the key, marked `row_key_from: cells_to_the_left`.
- **Header inside the table.** A row with a label of its own, words over every value column and figures in the row
  below adds its names to `columns`, marked `column_from: row_inside_table`. Rows of sanctions, ranges or long prose
  are not read this way.
- **A title past a note.** A header with new columns after a note starts a table of its own. The title above the note
  is kept there and each value cell carries `section_unsure: true`: the source does not show whether that title still
  holds. It is dropped where the source shows a new table with a title of its own (a sentence, a numbered line that
  names a basis, a rate or a method, or a numbering of another style than the note's).
- **Strips.** A table written as alternating rows of names and rows of values (an even number of at least four rows)
  names each value from the row of names above it and has no row key.
- **Header levels and counts.** A first row that counts (10, 9, 8 … under an empty label) is a header. A second header
  row under a label merged from the top is not read as data. A proviso "(다만, …)" is not part of a column name.
- **Words as values.** In a column of dispositions, a short phrase without figures or provisos that names a measure
  (경고, 정지, 취소, 폐쇄, 금지, …) is typed `action` with the words as its value; "N퍼센트 미지급" is a rate. Words
  that look like two cells run together stay untyped. A price per area written out ("제곱미터당 4,000", and the
  ditto under it) is money with `per`. Amounts listed beside numbered conditions ("1. 승용차 2. 이륜차") are a
  `by_case` value. In a numbered list with a column of names (품명, 명칭), the name is added to the row key.
- **An amount with its condition.** "… 3개월 이하인 경우 25" (one condition, then the amount) and "100분의 70
  (4년분부터 9년분까지)" (an amount, then what limits it) are typed with `condition`, and the words are added to
  `columns`; "(매품목당)" becomes `per`. A second amount in the words ("… 경우에는 2,000") leaves the cell untyped.
  Where the cells of a row state the steps of one quantity, each step starts where the one before ends and the words
  also stand as a header cell with that range.
- **Brackets as a header row.** A row of brackets under one title over all value columns, with only figures below,
  names the columns.
- **No header.** A row "납입자본금 | 5천만원 이상" followed by another such row or by a sentence is data.
- **Rows that name columns.** A row of codes or angles, no two alike, under one name that spans them, with its stub
  carried down from the header, is part of the header. Speeds in a small table inside a table ("설계속도 (㎞/h)") head
  the row below that stands in the same columns. A row at the top of a piece whose list number goes on in the next row
  is data carried over a page, not a header. The ends of a bracket column ("이상 | 미만") and two rows of names divided
  under group names are header rows too. A six-figure commodity number in a table of origin or item numbers is left
  untyped.
- **Keys by numbering.** A text table whose first column numbers its rows (1. 2. 3. …) with a name each does not
  carry the doubt `keys_unproven`.
- A value cell that nothing names among several value columns has `context_hint: ["column"]`. An empty row key, a
  "(원/…)" left in a label and a number without a unit are visible on the cell itself; `annex_calc` names them in
  `doubts`.

**What the key does not hold** (`lawlean/annex/context.py`). Fields beside `row_key` and `columns`, which keep their
meaning; a reader that uses a value alone should take these too.

| Field | What it holds |
|---|---|
| `under` | titles and group labels above the row, outermost first, that neither `section` nor the row key holds |
| `row_key_of` | beside `row_key`: what a key that is only a number or a bracket counts, from the header over its column |
| `row_bracket` | brackets of its row that are not in the row key: those left of the value, both ends of a scale written in two columns, and a single one right of a value keyed by a number; in a table in halves, its own half's |
| `column_from: row_above` | the column name was taken from a header that counts (1, 2, 3; 1급, 2급) or cuts one scale |
| `section_unsure` | the `section` may not reach the cell: a note stands between them (see above) |
| `context_missing` | `section`, `row_key_of`: the direction whose words the key holds none of |
| `context_hint` | `column`, `row_key`: the same, for the two kinds that are often raised on a cell that lost nothing |

Both fields are set by a second reading of the source, apart from the typing: the words above the value in its column
(header-like rows of its table), the words left of it in its row, and whether a numbered title stands over it while
the part has no section. They are lists of places to look, not of errors. Share of flagged cells that had lost
nothing, one cell per annex, on annexes the rules were not adjusted on: `section` 0 of 8, `row_key_of` 0 of 5,
`column` 14 of 28, `row_key` 15 of 28. A reader may refuse on `context_missing`; `context_hint` is only information.

**Brackets in labels.** These are read only in the labels that pick a row or a column (and in cells already known to
hold what a row gives), so that they do not move the line between the keys and the values of a table.

- Units of measure beyond the common ones (`values.MEASURES`: "9㎑ 초과 535㎑ 이하", "0.58MW 초과"). The unit is kept
  as written; nothing is converted.
- A label that states its bracket in a sentence that ends with it ("…재산 피해가 50억원 이상 100억원 미만인 경우").
  `of` keeps the words before it. Not read with another figure in the label or with a second branch ("…하거나…").
- Column headers "1개월 이하 | 2개월 이하 | 3개월 초과": the open last column shows that the columns cut one scale, so
  each upper end after the first also gets the begin (`word: implied`).
- "6개월 미만의 기간을 단위로 하여 총 1년 이내": a range up to the total, with `in_steps`.

**Lists and bands inside one cell** (`tables.unstack`). In a numbered list inside one cell an outer mark (나.) ends the title before
it and heads the items that follow; where outer numbers skip, or items count from one again with no title between, the
row is left whole. A list with sub-items ("가. …", "나. …", "1) …", "2) …") is
split at its leaves when the values are as many as the leaves, each with the items above it. A column of lower ends
with fewer lines than the column of upper ends beside it is aligned where every lower end meets the upper end before
it; the other lines get "-". A parent item in a row key is read without the sisters of the item under it.
One name wrapped over two lines is not cut into two keys: a line that stops mid-phrase ("… 및"), a last line that names nothing by itself ("표지", "형태"), or words without numbers beside cells that are numbered lists ("전문 소방시설" / "설계업" beside "가. … 나. …").

**Halves side by side** (`context.side_halves`). Where the column names repeat in units ("연 | 월 | 계수 | 연 | 월 | 계수"), each unit is keyed by its own leading columns, and "연" with "월" are both keys. A half that holds figures and no key of its own is left untyped with `context_missing: halves`.

**A row of bounds only** (`context.parallel_bounds`, `tables._column_and_figure`). "21 미만 | 15 미만" under its column names, with no column naming the row, is two values; "편도 4차로 이상" over "30 미만", each across the whole width, is a column name and its value, not two titles.

**Names of columns.** A row under the header that splits every name above it into narrower names is a further header level ("운반 용기" over "내장 용기 | 외장 용기", `tables._subdivides`). Columns called "배점비율", "점수" or "의미" that repeat are named after the column to their left (`context.neighbour_columns`).

**Titles inside a table.** A "※" remark across the table is not a title and ends none. A long cell whose first line is an outer item ("나. 2016년 1월 1일부터 …까지" over "1) …") ends a deeper title in force and titles the rows below it. So is a long "… 경우" item over one more table with the same column names. A spanning name that reads as a sanction ("영업정지 및 등록취소") over "1차 | 2차 | 3차" is a column name.

**Figures that name columns.** "1점 | 2점 | 3점 …" and a rising scale under one name ("가슴높이 지름" over "8 | 10 | … | 30 이상") are header rows. Values under a section title that is a picture carry `context_missing: section_title`.

**Where a header stops** (`tables.py`). A second band of names inside a table (names with units in brackets, or the same names with other figures) ends the reach of the first, for names and for units. The first line of a piece carried over after another table is not read as its header, and a row under a label merged down from rows of values is data.

**Keys that tell rows apart** (`context.bands_beside`, `context.ticks_beside`). Where rows of one key differ by a band to the left of a cell, the band joins the key of the cells to its right; in a table of ticks, every cell left of the ticks that covers the row joins it.

**Cells that hold more than one thing** (`lawlean/annex/cells.py`; value cells only; every part has to be read, or
the cell stays untyped). `value` keeps the words, so a reader that does not know a type finds no number in it.

| `value.type` | From | Value |
|---|---|---|
| `alternatives` | also "A, B 또는 C", "사업 정지 또는 제한 20일" (one period, two kinds) | `options` |
| `combined` | also "A, B 및 C", "영업정지 1개월과 해당 제품 폐기" | `measures` |
| `several` | a comma alone, or 또는 and 및 together | `measures`, `relation: unclear` |
| `sanction_span` | "파면-해임", "강등∼정직": a span of disciplinary grades | `from`, `to` |
| `by_case` | "국내: … 국제: …", "1차: … 2차: …", "1) … 경우: 1.4 2) … 경우: …" | `cases` of `case` and `result`; one named group alone is such a cell too |
| `per_excess` | "5천원에 2천제곱미터를 초과할 때마다 1천원을 가산한 금액", late-filing fines "3일 초과 시마다" | `base`, `per`, `every`, `over` (null: the case names the threshold) |
| `suspension_by_reference` | "인정정지(… 기간으로 한정한다)", "시설보완 시까지 업무정지" | `action`, `reference`; no period |
| `times_previous` | inside `by_case`: "그 위반직전의 부과계수에 1.4를 곱한 값" | `factor` |

A cell with an amount and a proviso for another case ("1,000 다만, 법인이 아닌 자의 경우에는 500만원으로 한다") is
`by_case` with the cases "그 밖의 경우" and the one the proviso names. A period in brackets ("(90일)") under an item
whose cell in the same column names the sanction ("사업일부정지") is a `suspension` of that name, with `action_from:
"parent item"`. A cancellation may be of a permit, selection, recognition, certificate, finding, entrusted office or
appointment.

A suspension may say what stops ("해당 품목 제조ㆍ수입업무정지 3개월", "해당 명칭의 비료 영업정지 2개월"): the words are
part of `action`. "1개월 이내 사업정지" is a limit, not a period, and stays untyped. A named order ("환경기술인 선임명령")
is an `action`; goods dealt with beside a sanction ("…, 해당 제품 회수·폐기") make it `combined`. An amount with a
limit on the sum of several ("120 다만, 과태료 금액의 합산액은 1,000만원을 초과할 수 없다") is `sum_capped` with `each` and
`total_cap`. A header "(원/일)" types its numbers as money with `per: 일`.

Where the two halves of one scale stand side by side with different numbers of lines, the right half follows the left
one in rows of its own (cells keep their source column); this needs the right scale to begin where the left ends. A
title in a single cell above the header row ("가. 생산업") is the `section`. An item and its count of violations in one
label ("… 경우 1) 1차 위반행위를 한 경우") are two entries of `row_key`.

**Lines paired by order.** Where neighbouring cells of one row hold the same number of lines of one kind, the lines are
the rows of the table, paired by their order. A column of upper ends written one line short of the lower ends is
completed when every upper end given meets the next lower one. A value cell that stays whole although another cell of its
row has as many lines carries `unpaired_lines`.

"… 요구" (a sanction asked of whoever imposes it) keeps 요구 in the action's name. A bare "취소" is an `action` only
where a column header or the annex title names exactly one object; `object_from` says which. A sanction broken into
words by a narrow column ("영업" / "정지" / "1개월") is put together before a row is split, and beside a numbered list
with as many bare amounts a cell that says one quantity ("1점") does not stop the split.

**A scale carried on by a note** ("… 5% 이상인 경우에는 초과 1%마다 … 3일씩 가산") is listed in the record's
`beyond_table` (`of`, `from`, `unit`, `every`, `add`, `add_unit`, `round_up`, `source`).

**Two or more bracket columns.** A part has `bracket_columns`: `relation` and, per column, `c`, `header` and
`value_columns`. `both_ends`: lower and upper end of one scale. `side_by_side`: the table is laid out in halves.
`per_case`: each column is the scale of its own case and the value columns are shared. `unknown`: not shown by these
signs, often because the ranges are what the row gives and do not bracket it; no `value_columns` then.

**Rate beside an amount bracket.** A `rate`, a `product`, or money per unit of the bracketed quantity, in a row
bracketed by money or quantity, has `band`: `{"basis": "excess"|"whole"|"unknown", "words": …}`. `excess` means the
text says the rate applies to the part within or above the band (초과하는 금액, 초과분, 누진, 구간별), `whole` that it
applies to all of it, and `words` quotes the sentence. `unknown` means the annex has no such words (or two that
disagree); it is not evidence for `whole`, and it does not say what the rate is multiplied with.

## General rules

`lawlean/annex/rules.py` reads the prose of 일반기준 and 비고 by fixed patterns. Text is cut into list items (by the
paragraph lines of `annex_text`) and sentences; a sentence is one clause or joined clauses, and each pattern has to
match its whole clause. A segment is `full`, `partial` (the rest in `unparsed`), `none`, or `ground`: a listed item
under a `full` sentence that announces it, kept as quoted text and not interpreted. An annex is `full` only when
every segment is read.

A record has `kind` (reduction, aggravation, repeat_window, repeat_count_basis, heaviest, sum_of_several, cap, floor,
per_unit_addition, unit_conversion, rounding, proportional_formula, replacement, exclusion, reference,
added_sanction, per_repetition), `params` (strings;
fractions as "1/2"), `scope`, `modality` (`must`: "가중한다"; `may`: "할 수 있다"; every record has it), `conditions` (quoted), `limit`, `applies_to` (the record an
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
- A window may be counted in `days` or `months` instead of `years`; one for certain items has `items.only`, and
  `other_items` marks the "그 밖의 경우" window.
- `added_sanction` ("경고를 함께 부과할 수 있다"): `sanction`, and `included` (what has to be among the standards). Where
  the same sentence speaks of "둘 이상의 기준이 동일한 업무정지", the kind is `params.among` and not a scope over all the
  violations.
- `per_repetition` ("그 위반 횟수마다 처분기준의 2분의 1씩 더하여"): `fraction`, `base` (처분기준), `mode` (`add` or
  `up_to`), `cap` and `cap_unit` where the sentence or the one after it gives a total.
- A raise or reduction by one amount per ground that holds has `mode: per_ground`, `value` and `money`. A second
  fraction for some listed grounds ("2분의 1[1) 및 2)의 경우에는 4분의 3]") gives two records with `ground_marks`.
- A note that puts a heavier sanction in place of another has `replacement` with `direction: heavier`. "…처분에 갈음하여"
  without a number is read as a reduction only under a parent item that says 감경할 수 있다.
- Items left out of a rule by a following proviso ("제N호… 해당하는 경우는 제외한다") stand in its `unless`.
- Alternatives of one sentence ("A인 경우에는 …, B인 경우에는 X로, C인 경우에는 Y로 각각 감경") give one record each; a shared
  bracketed exception stands in the `unless` of each replacement. "줄이고 … 줄인다" of a "이 경우" sentence is read as the
  extent of the reduction above it (`modality: may`). A sentence that leaves detailed criteria to a rule is a
  `reference`.
- A ceiling named by the Act ("법 제N조에 따른 … 기간/상한을 넘을 수 없다") is a `cap` by reference; "법 …에 따라 6개월" is
  fixed. "합산한 기간(1년을 초과하는 경우에는 1년)" gives the sum and the fixed ceiling.
- "…에 해당하는 자에 대해서는 줄일 수 없다" is an `exclusion` (`no reduction`) conditional on the group.
- A raise of the heaviest surcharge is read only where the standards are surcharges or surcharge amounts that differ;
  one that speaks of suspensions replaced by surcharges stays unread.
- A ceiling written as a period times the amount for one day has no `limit`: `times_period`, `days` and `times` are kept
  and no amount is stated. A raise by a fraction of the lighter standard has `fraction_of: lighter standard`. A fee
  raised for when a service is done is an `aggravation` with `mode: add` (and `times` for "N배").
- A lead-in "그 처분을 다음의 구분에 따라 감경" with one item per kind of sanction gives one record per item, only when every
  item is read.
- A replacement said for a kind of sanction ("감차명령을 감경하는 경우에는 …로 할 것") is read; "one step lower standard"
  is not.
- An annex of a sanction that has no table is read from its running text.
- A window with its exceptions in one bracket ("최근 1년(제5호의 경우에는 2년, 제26호의 경우에는 5년)간") gives one window for
  each case and one for the rest (`items.only` / `items.except` where the cases are items). "그 기간을 합한 기간으로
  한다" after a suspension gives a second window with `plus: period of the suspension`.
- A period as the law sets it ("…에 따라 산정된 기간(…)을 말한다") is a `reference`. An amount over a sum that becomes that
  sum, a total that may not pass a sum "법 …에 따라", and a ceiling of the base amount (`base_amount_cap`, no `limit`) are
  `cap` records. A ceiling on a raise that says so itself ("늘리는 경우에도 … 상한") is read even when the sentence before it
  is not.
- A warning that was not obeyed and counts as a repeat is `repeat_count_basis` with `deemed_repeat`.
- A segment read in part whose every unread clause begins with its own case ("지정취소인 경우…") has `unread_when`
  (`text`, `when`), also set on the records read from it; a reader may then refuse only where such a case applies.
  `unparsed` is unchanged.
- **A sanction set for a numbered violation, or as a multiple of the step before.** Two kinds that a reader may not
  know. The record is complete (`unparsed` empty) but its segment stays `partial`, so a reader that does not apply the
  kind keeps refusing; a reader that applies it may treat that clause as read.
  - `step_sanction`: `count` (the number of the violation), `or_more` (`yes` where "N차 이상"), `years` (the window).
    Then either `sanction` ("4회 위반인 경우에는 지정 취소한다"), or `use_step` (the standard of that violation is used)
    with `times` for the sanction named in `times_for` ("영업정지의 경우 … 2배"); a sanction not named there takes the
    standard of `use_step` as it is.
  - `step_replacement` ("취소 전 차수의 행정처분이 정지이면 그 처분기준의 2배 이하의 정지로 감경"): `from` (the cancellation),
    `to` (the suspension), `of_step: previous`, `previous` (what that step has to be), `times`, `mode` (`up_to`: at most
    `times` x the period of the previous step; `at_least`). Excluded grounds stand in `unless`. To compute: period =
    `times` x the standard of the violation number one below the case's; if that standard is not a suspension named in
    `previous`, the rule does not apply.
- Others added by a share ("가장 무거운 처분기준에 나머지 … 의 각 2분의 1을 합산") are `heaviest` with `aggravation`
  (`fraction_of: each other standard`) and the `cap` of the sentence, never a sum. "각각의 처분기준의 2분의 1 범위에서"
  keeps `fraction_of: each standard`: the sentence does not set the heaviest one apart. A model record of a sentence that
  states a share none of its records holds is partial.
- `repeat_count_basis` may also say `counted_per` (offences counted for each field), `once_per` (several detections in
  one day count once), `include_found_later` (earlier violations found after a disposition are counted within that
  time), `earlier_combined`. `repeat_window` says `counted` where violations count whether or not a disposition
  followed. A ceiling of each part of a fee is a `cap` with `part_cap` and `each_of` and no `limit`.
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

**Text outside the tables.** A sentence outside 일반기준 and 비고 that names a rule or a limit is a `general_rules`
entry with `unheaded: true` and `after_table` (index of the table part before it). All other text of an annex that is in
neither a table nor the rules or notes is kept in `other_text`. The run summary counts both
(`clauses_without_heading`, `texts_unassigned`).

`python tests/annex/rules_lookup.py check annex_rules.jsonl tests/annex/rules_questions.json` repeats a lookup test.
Patterns were chosen from the sentence frequencies of penalty annexes; prose of facility, staffing and technical
standards is mostly not read. A record says what a sentence states, not that it applies to a case.

A last check reads every sentence that a model record would count as `full` (`lawlean/annex/rules_lost.py`): each share,
amount, period, date and count the sentence states, a bound word after one ("이상", "초과", "미만", "이내"), a case
("경우"), an exception, "한정", "각각", a proviso, the items of the annex a rule is stated for and a ceiling must be held
by a parameter, a scope, a limit, an inline condition or an exception of some record. The quote and the source of a
record hold nothing. Whatever no record holds makes the sentence `partial`; the segment names the pieces (`missing`),
its records carry "not held: …", and the run counts them (`model.lost.*`). The check compares values and phrases, not
places: a figure stated twice and held once passes, and a value held in the wrong parameter passes. Article references
are compared as well, and the ceiling of a record must cite the articles the words name for its own part ("물류창고업자의
경우 법 제21조의9…"); a reading run takes the article after the record's own case and a whole list of provisions. A
sentence that announces grounds ("다음 … 사유") whose records have none attached is `partial` too.

The same comparison runs over the sentences the patterns read, where a record states much standard wording by its kind
alone (that list is in `rules_lost`). There only attached grounds, figures and article parts change the status; a case,
"한정", an exception, "각각", a proviso or an item found missing is only written to `model_checks.jsonl`
(`flag_pattern`), because on annexes the check was not tuned on such flags were standard wording. A scope that names
items ("제2호의 개별기준") is recorded; the calculator applies the rule only to the rows under them (*Scopes that name
items*).

**Spellings and exceptions.** "Several violations" is also read when written with a count ("2개 이상") or as
"동시에 둘 이상의 위반행위가 있는 경우". A sentence that only says which sanction is named in place of a named one
("견책을 감경하는 경우에는 경고로 감경하고 …") is a `replacement` that may be given, with its ceiling on a raised suspension
as a `cap`. A listed ground that ends in a proviso saying which record of the person does not count ("… 경력은
제외한다") is a ground; its quoted text keeps the proviso. A proviso that excepts persons, items or cases is a rule of
its own and leaves the rule `partial`. A waiver the authority may give ("면제하거나 … 할 수 있다") is never recorded as a
`must` exclusion.

**A model reading against its sentence.** A model record is refused, and its sentence stays `partial` or unread, when:
`may` or `must` is not what the clause says (for reductions, aggravations, replacements, waivers and the rules for
several violations); a fraction or amount is followed by "이상", "초과" or "미만"; a `repeat_window` states another
period than its words, or the sentence counts no earlier violations; a reference is part of another word or is set aside
by "…에도 불구하고". The standard 차수 sentence ("…의 다음 차수로 한다") keeps no conditions: its cases are what
`next` and `window_item` mean. A "limit" that only repeats the share ("2분의 1 범위에서") is no separate ceiling, and
"각 처분기준을 합산한 기간을 넘지 않는 범위에서" is a `cap` record of the sum.
A share said as a ceiling ("그 합은 100분의 75의 범위를 초과할 수 없다") is no share to reduce or raise by. A period that says
which years or how long ("4년분", "1년간 적용"), or that a period is set to ("180일로 한다"), is no amount of change.
An exclusion needs excluding words outside brackets: "…에만 …한다" says when a rule applies. What a bracket leaves out
of an offence count is an exception (`unless`) of the `repeat_window` record. A pattern `reference` record names the
source (`ref`) and the term (`scope`), not its whole sentence.

**Two forms built from lists** (`rules_forms.py`, kinds no calculator reads yet; the sentence stays unread for it,
with the kind named in the segment's `missing`, and the record carries `unparsed`).

* `by_ground`: a share or an amount chosen by the ground, under "… 다음의 구분에 따른 …". `params`: `direction`
  (`raise`, `lower`, `both`), `of` (what is changed), `cases` (each `mark`, `direction`, `ground` as quoted words,
  `share` or `amount`, `base` = `table_amount` / `previous_imposed` / `none` with `base_words`, `mode`,
  `excluded_marks`), `exceptions` (sentences), `combine` (`how` = `summed` / `not_stated`, `at_most`, `source`) and
  `incomplete` (what the text does not give, such as a list that begins at 2)). A list in which any item has neither
  a share nor an amount gives no record.
* `application_order`: "… 다음의 순서에 따라 … 가중하거나 감경한다". `params`: `of`, `steps` in order (each `mark`,
  `item`, `by`, `direction`) and `incomplete`.

**A limit of a sentence.** "…에만", "…만 해당한다", "…에 한정하여" and "…에 한하여" are held on every record they
limit: a limit that opens the sentence, or one in brackets on the step it begins with, is a condition of each record;
one that says which thing is meant is also a condition of the later records about that thing. A record of the heaviest
standard that cannot hold the case it is confined to is refused. A sum over two kinds of damage of one case has its own
scope, and the ceiling stated with it is a ceiling on that sum. A power to make detailed criteria by a rule is read and
gives no record.

**What a record must not take from its sentence.** A period that says which case is meant ("최근 3년간 2회 이상 …인
경우에는") is no `repeat_window`; only a sentence that states over which period violations are counted gives one. A
provision the sentence sets aside ("…에도 불구하고") is not what the rule refers to (`sets_aside`). "이 경우" is no
condition: a ceiling is put on the rule of the sentence before it qualifies (`applies_to`), else the case pointed to is
carried, and a definition or a way of counting goes on without one. A ceiling stated "…경우에도" loses that
condition and is put on the rule its own figure is stated for, where that rule is to be told. A heaviest standard keeps
only its own case.

**Forms that are repaired after reading.** A rule or ceiling that names items of the schedule limits those items
alone, and an item takes the discretion ("할 수 있다") of the sentence that announces it. The range of an extra payment is
no ceiling. A reading that the form of its sentence shows to be wrong is repaired or refused: a share for each ground
taken as one share, a substitute in brackets taken as a condition, an included case taken as a condition. A bar on
reducing for arrears is an exception the query's `arrears` decides. "이 경우 각 처분기준을 합산한 …" limits the raise
stated before it, not every value; "합산한 기간이나 1년" is two ceilings; "늘릴 때에도" is no condition. A computed amount
over the ceiling of the Act's fine is that ceiling.

A sum over several violations says how (`params.how`): "added" where one total is stated or fines are imposed each,
"separately" where each offence is given its own disposition, which is no added period. The longer of two measures
with the excess of the other, the heaviest with a share of each other, and an average worked out from amounts are no
plain sum, and an amount taken off is no exclusion. A limit on several reductions beside one reduction by no more than
that share cannot bind, and is kept as text. "…에도 불구하고" is no condition of a ceiling.

A record says no more than its sentence. An amount the sentence mentions only as the bound of a case or of a calculation tier is no ceiling and the record is kept as text, as is a sentence about what is carried into a later year. A sentence on one act that falls under several standards is scoped `one violation, several criteria`, apart from several violations. A condition that was the whole sentence is cut to its case (and, for a deemed repeat, the failure to correct); the subject of a base-amount sentence is no condition; words that say which violations are counted exclude nothing. Where a proviso says that connected violations take only the heaviest standard and are neither added nor raised, every raise and sum of the annex carries that case as an exception.

### The items a record holds for

A rule limited to some items of the table carries `items`:

```json
"items": {"only": "제2호가목부터 다목까지 및 마목1)", "list": [{"under": "제2호", "from": "가", "to": "다"}, {"under": "제2호", "mark": "마", "sub": ["1)"]}]}
```

- `only` or `except` holds the words of the sentence; which of the two is present says whether the record holds for
  the listed items or for all but them.
- `list` is the same, typed. An entry is one mark (`mark`, with `sub` for named sub-items, or `sub_from`/`sub_to`) or a
  range of marks (`from`, `to`, both ends included). A mark is a 목 letter or, where the rows are numbered, a 호
  ("제5호의2").
- `under` is the heading the marks stand under as the sentence states it ("제2호", "제3호", "위 표"), "" where it states
  none.

A record that was refused only because nothing held its items also gets a condition with `"of": "items"`, which the
calculator decides from the looked-up row. A mention that only points at an item ("라목에 따라 감경하여") limits nothing.

`params.waiver = "allowed"` on a reduction means the authority may also exempt altogether; a reader that takes the
stated fraction as the floor of the reduction is wrong there. A `rounding` with `"mode": "half_up"` and `half` rounds
remainders of the unit `below`.

### The longer of two measures and the excess of the other

Sentences of the form "if the suspension of A is at least as long as that of B, order A only; if shorter, order A and
B for the period by which B is longer" are recorded as one `sum_of_several` per pair of measures:

```json
{"kind": "sum_of_several", "scope": "several violations",
 "params": {"mode": "longer_and_excess", "first": "업무정지", "second": "품목 업무정지",
            "at_least_as_long": "first_only", "shorter": "first_and_excess_of_second", "each_by": "가목"},
 "unparsed": "not read by the calculator: the longer of two measures and the excess of the other"}
```

`first` is the measure ordered alone on a tie. `shorter` is `first_and_excess_of_second`, or `both_whole` where the
sentence does not limit the second to the excess (L007119.T3, L008741.T7, L011794.T8). `each_by` names the rule that
first computes the period of each measure, where the sentence names one. A chain of three measures (품목류 and 품목
after 영업정지) is one record per pair. Where the two halves stand in two sentences, the record's `source` is the
second and `with_sentence` holds the first. The records carry `unparsed` until the calculator reads the form, so a sum
is refused. A query for the heaviest standard does not consult `sum_of_several` records: a reader of the form has to
hold such a query to these records as well. Fifteen annexes have the form.

### Two readings, ordered reductions, a note

Where a model reading gives a `replacement` whose `to` is only the end of the word in the sentence, and the pattern
reading of the same sentence has the whole word, the whole word is taken. Other pairs of readings of one sentence that
agree in every parameter both state are left as two records. A reduction the sentence itself orders ("감경한다",
"감경하고", "줄인다") is `must`, also where the model read `may`; one of a pair ("가중 또는 감경한다") under a lead that
gives the power stays `may`. A `rounding` of mode `half_up` from a sentence that does not name the remainder (단수)
says so in `note`.

### Provisos of an exemption, and what an exemption shares

A proviso belongs to the sentence before it, or to the item it names ("다목에도 불구하고 … 면제하지 않는다"). The arrears
bar is an exception (`unless`) of every record of that sentence that reduces or exempts. A proviso that bars only the
exemption is an exception of the exemption record; on a record that both reduces and exempts, `params.waiver` is then
`allowed_except` and `params.waiver_unless` holds the barred cases, so that only a reader that knows the value exempts.
Every record with `params.waiver` also says `waiver_shares` ("sentence" where the same sentence reduces on the same
grounds, else "alone") and `own_grounds` (true where another sentence of the annex reduces on grounds that this one does
not list, so that a ground of that sentence does not open this exemption).

### What a record reaches

`rules_reach` also settles the following. Grounds listed under a sentence are listed on the records of an "이 경우"
sentence after it, per direction. Where the annex heads its grounds (가중 사유, 감경 사유), each record keeps those of its
direction; an exemption keeps only grounds whose heading allows it, and a record that also reduces then has
`params.waiver` `allowed_for_some_grounds` with `params.waiver_grounds`. A sentence that opens with its case ("하나의
행위 …") has that case as a condition. A fraction followed by "까지" or "범위" is `up_to`, not `exact`. A bar on reducing
is `exclusion` with `what` "no reduction"; where it bars only the reductions it names, it is left unread. A reduction by
another period, two minimums in brackets, and a heaviest rule in brackets for one ground are left unread.

Each entry of `items.list` says in `names` what it names: a `row` of the table, a `paragraph` of the annex (a general
rule or a section, which limits no row), or `unsure` where general rules and rows carry the same number. A reader limits
rows by `row` entries only and takes `unsure` as open. An item of an Act is no item of the annex and is not listed.

### The exception of a lead

A sentence that goes on from a lead ("이 경우 …", or an item under a lead that announces "다음의 기준에 따라") stands under the
lead's exception: its records carry the same `unless` and `items.except`. An exception written after the word of one
direction (감경) stays with that direction. One written on a measure the later sentence does not speak of is not carried;
where the words leave the reach open, the record is marked and not applied.

An exception written on one of two measures (지급제한, 등록제한) excepts no row: it is kept in `except_of_measure` and the
record is marked. A bracket after "가중하거나 감경" marks the raise as open. A mark of a 목 without its 호 ("가목 및 나목에 따른
처분") names the general rules beside the sentence (`names` "paragraph").

**Cases joined by "or".** Where the cases of one sentence are joined by "-거나", "경우 또는", "경우와" or a list that ends
in "그 밖에", any one suffices: they are conditions of `of` "listed". Cases joined by "-고", "및" or a relative clause
stay conditions that must all hold. A join that is not clear (an "or" inside a name, a second group of grounds) is
marked. A case that names its own 호 ("해당 호에 따른") has a record of its own with that item.

**What is weighed.** A phrase that only says what the authority weighs ("…을 고려하여", "…을 참작하여") is in
`params.weighed` and is no condition: denying it rules nothing out.

**A proviso about items.** "다만, 제2호가목 … 에 해당하면 낮출 수 없다" is an exclusion of those items (`items.only`);
under a lead that goes on in sub-items, the reductions of the lead and the sub-items leave them out (`items.except`).

**A repeat that brings another measure.** "…처분을 받은 날부터 3년 이내에 다시 같은 위반행위를 한 경우에는 … 처분을 해야
한다" is a heavier replacement under that case; where the annex states no counting window, the sentence also gives it.

**Words of a limit that set none** (the bracket on delegated detailed standards, an amount below an actual-cost ceiling)
make no `floor` or `cap` record.

**A list that a lead points at.** "다음 1) 및 2)의 사유", "1)부터 3)까지에 해당하는 사유" and "아래에 해당하는 사유" announce
listed grounds, for the lead, the sentence that goes on and a lighter replacement. Where the record does not have the
list, the words stay a condition and the record is marked. Listed items "…인지 여부" under a lead that says what is
considered are matters weighed (`params.weighed`), not grounds.

**One reduction only, and unread general sentences.** A limit or a bar that concerns the reduction on one ground is
marked. An unread sum of periods, a cap on it, or another measure has a marked record, so nothing is computed past it.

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

**Suspensions of sanction annexes.** An annex table may allow "2개월 이상" or add half to a standard although the Act
behind it allows a suspension of at most 3 or 6 months. For every annex with a suspension cell, rows of kind
`처분기간` give that maximum per legal-basis cell (근거 법조문; `ref` is the cell without blanks). Only provisions of an
Act count, only a sentence that grants a suspension ("6개월 이내의 기간을 정하여 … 정지를 명할 수 있다"), and every
cited provision has to state the same one; an item is read with its paragraph. Months written "6월" are read as months. A provision that only takes over others
("…에 관하여는 제40조의3제4항 및 제5항을 준용한다") has the maximum of those, unless it rewords them ("…로 본다"). An annex without a basis column uses the
one article of the Act its title names ("법 제N조 관련", `ref` `*`). Nothing is taken from a citation in a row label.
`annex_over` lists cells and replacement sentences of the annex that go above the maximum of their provision: review
candidates, not errors. The summary counts the sanction annexes (`sanction.*`). Cells that are not typed are not
compared.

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
be answered is refused, with "not stated by the query" and the case. A condition the query does not state is unknown,
not false: where a rule is read for one side of it and none for the other ("the heaviest standard, where one act falls
under several"), the answer is `conditional` and the other case carries `not_read`. Outcomes that differ in one condition only and agree are merged; more than 16 remaining cases
(or 64 computed) refuse. When all outcomes agree the value is given and the conditions are listed in `not_material`. A rule whose condition is false is listed in `ruled_out` and changes nothing. A model record
without conditions takes those of the other records of its sentence.

**The Act over a suspension.** A period (`개월`, `일`) is held to the maximum of the `처분기간` rows of the
looked-up rows: both ends are cut to it, an open "X.." gets it as its upper end, `ceilings` shows the sentence with
`source` `act`, and a doubt says when the annex itself went above.

**A maximum that was checked is said too.** A suspension that lies within the maximum of the Act keeps its value and
status, and `checked_ceilings` records the maximum: the reference, the provision, the amount as the Act states it, the
sentence and the doubts of the row, one entry per sentence. So "checked, within the maximum" does not read like "no information". Where the
legal basis of the row does not pick one maximum and the answer is within every candidate, every candidate is listed.
In a conditional answer an entry is listed only if it holds for every outcome. The run table shows `ceilings` and
`checked_ceilings` in the column `Maximum`, and the README of the run counts both. A raised amount is held to the cap the
annex names (`ceilings`); "Money under the Act" below is the rest.

**Money under the Act.** An amount of money is held against the maxima of the articles the annex names, as a
suspension is. Within every amount stated it is recorded in `checked_ceilings`. Above the one maximum (of the provision,
or the one the legal basis of the row picks) it is cut to it when the query is one charge; sums of several lookups and
given `facts.ceiling` are not cut. Otherwise the maxima are named in `open_grounds` and none is applied. A relative
maximum is said to be unchecked.

**Unread sentences that can bear.** `unread_rules` counts the sentences not read in full. `unread` names those that can
change this answer: a maximum, an exclusion or a floor; an adjustment unless the query says there is none; several
violations when the query has more than one lookup or combines; rounding when it rounds. A sentence quoted by the
computation is not named. A maximum, exclusion or floor marks the answer as a review candidate. The run table has the
column `Unread sentences that may bear`.

**Bracket columns for different cases.** Where a table has bracket columns under different headers (one per kind of
business, per year), a number or row word belongs to one of them. A `column` word that stands in one header names it.
Where none is named and the columns do not give the same answer, the query is refused and the headers are listed.
Columns under the same header (a lower and an upper end) hold together. The typed `relation` of the columns goes before
that reading: `both_ends` and `side_by_side` columns are matched together (in halves, a value is bracketed by the column
of its own half), and `unknown` columns under one header are not taken to hold together.

**Cells that say more than one thing.** Asked as `action`, `alternatives`, `combined`, `several` and `sanction_span`
give the words of the cell and `parts`: every measure, with the relation (`one of`, `all`, `not stated`, `span`). One is
never picked; a number asked of such a cell is refused. A `by_case` cell (also for its 근거 법조문, when one case is taken) takes the case the facts name, a "그 밖의 경우" being asked last; otherwise the
answer is conditional on the cases, and a single case has to be stated. A period by reference, a charge per step over a
threshold and a factor of an earlier value give their words and no number, except the base of a per-excess charge for a
quantity within the threshold. A cell of measures that all apply, one of them a period, asked with repetitions, gives
the computed period together with the other measures.

**Scales carried on by a note.** For a percentage past the table (`beyond_table`), the value just below the point is
taken and the addition made for each step. A part of a step is refused unless the note says to round it up.

**Maxima tied to addressees.** Where one sentence of the Act gives each maximum to its own kind of person
("X에게는 N원 이하, Y에게는 M원 이하") and the query or the section of the table names exactly one of them, that maximum
applies; else both are named and neither is applied. The pinned Acts have this form in 3 Acts.

**Conditions the row or the facts decide.** A condition that names only suspensions ("그 처분이 업무정지인 경우") is
decided by the sanction of the looked-up cell: true for a named one, false for a cancellation, closure, warning or
order, open for another word for a suspension. A condition that names a cancellation is true where the cell states it,
also in fuller words ("영업등록 취소" for a cell "등록취소") when the table knows one cancellation only. A clause that
names items of the annex ("제2호가목부터 라목까지에 해당하는 경우") is settled by the item of the row. A condition that only names provisions is decided by the basis column of
the rows, else by the heading of the table that says under which item of the Act the row comes. The list of what an
authority weighs ("위반행위의 내용 및 정도 … 사유를 고려하여") is what `reduce` / `aggravate` states.

**Another word for the suspensions of the table.** Where a rule about several violations names a suspension that no
cell of the table has, and the table has one word only (영업정지 in the table, "모두 업무정지인 경우" in the rule), the
answer is given for both readings: the rule applies, or it does not. It is taken to apply, and the answer says so, where
the wording shows one sanction: one word is the other with a qualifier before it (인증업무 일부정지, 업무 일부정지), or
they are 영업정지 and 사업정지. 29 annexes of the typed tables name another word.

**Surcharges, lighter standards, qualified kinds.** A surcharge of a fixed share is added only when its condition is
stated; else the answer is conditional, and two that apply are refused. A share of the lighter standard is added for two
violations; with three or more it is not applied. A general word of suspension covers its qualified kinds (영업정지:
전부정지 and 일부정지), not the other way round; where a suspension of a part is longer than one of the whole, which is
heavier is not said and the query is refused. A ceiling of a number of days times the amount for one day is computed
when the looked-up cell states that amount, else it is named as an open ground. A looked-up amount that a formula of its
table takes as a term is refused without `compute`.

**A number below the lowest band** is refused with that reason: the table does not say what applies below it.

**Formulas quoted from the annex.** Where a quoted rate or amount is worded "이내" the answer is `at_most` (and says so
in a doubt). Quoted amounts in 달러 or 유로 give the unit of the answer; cents have to be turned into dollars by the
computation, else it refuses.

**Partly read sentences that change nothing.** No window is needed when the case states no earlier disposition. The
sentence on which two dates a window is measured between is taken as read, since the query states the time between
them. "X에도 불구하고 … N원을 초과하는 경우 … N원으로 한다" is the ceiling N. "이 경우 … 기간은 N개월을 초과할 수 없다"
beside an addition per repetition is its cap. A replacement worded "… 영업폐쇄 대상인 경우" replaces 영업폐쇄; an
exclusion "… 에 따른 지정취소" or "… 에 해당하는 경우는 제외한다" is decided by the legal basis of the row.

**A maximum that was not read is said.** Where no maximum can be applied (no `annex_ceilings` run, no legal basis named
for the annex, the basis of the row not found, a provision not read, or several maxima that the value could exceed),
`open_grounds` holds an entry with the annex id and the reason, and the answer is a review candidate; `facts.ceiling`
settles it. An amount of money under a maximum that the annex names by article and that was not read has the same entry.
A provision that was read, lets the suspension be imposed and states no limit (`reason_code` `no_limit`) leaves nothing
unchecked and gets no entry. A period stated as words (`unit` `action`) is not cut; if it is above, that is an open
ground.

**Mandatory and discretionary aggravation.** A sentence that raises by its own force (a record of `modality` `must`,
"가중한다", "더하여 처분한다", whose sentence gives no power to raise) does
not leave the bare standard as an outcome: the value is `">3..4"` (above 3, up to 4) with `open_below`. A power
("가중할 수 있다") keeps it: `"3..4"`. If a ceiling leaves nothing above the standard, the ceiling is the value and a
doubt says so.

**Additions per repetition.** `facts.repetitions` (the number of times the violation was repeated while a disposition
was under way) is applied only through a rule record of kind `per_repetition`, read by `annex_rules`:

| `params` field | Value |
|---|---|
| `fraction` | the part of the standard added for each repetition, as "1/2" |
| `base` | what the fraction is of; only the disposition standard (처분기준) is computed |
| `cap`, `cap_unit` | the longest total ("6", "개월"), or empty |
| `condition` | the words of the case ("절차가 진행되는 기간 중에 반복하여 …"); stating `repetitions` asserts them |
| `source` | the sentence (the record's `source`) |

The record's `conditions` hold the words of the case; `mode` is `add` (the fraction is added for each repetition) or
`up_to` (it may be added). With `add` the value is standard x (1 + fraction x n); with `up_to` it is the range from the
standard up to that. It is cut to `cap`, to the annex's own ceilings and to the Act. It refuses without a usable record,
with another adjustment in the same query, for a sanction the record's condition does not cover, or for a value that is
not a period.

**Other record kinds.**

- One amount per ground (a reduction or aggravation of `mode` `per_ground`): the number of grounds is `facts.grounds`,
  and the value is the standard plus or minus that many amounts. A record that states another amount for a short
  standard period is used for that period. Without `facts.grounds` the query refuses.
- A heavier sanction put in place of a suspension (`replacement` with `direction` `heavier`): applied only where every
  condition of the record is stated to hold; otherwise it stays an entry of `open_grounds`. It is never treated as a
  reduction. The word "heavier" is the reader's label for such a note and not the text's: the calculator does not
  compare or rank the two measures, it applies the replacement because the sentence orders it. An answer that did not
  apply it names it in `open_grounds`, also where the same sentence was read for its counting window.
- What the authority weighs (`params.weighed`) changes no value. Where a rule that has it is applied, the phrase is
  named in `doubts`.
- An exception of one of two measures (`except_of_measure`): the columns of the looked-up cells show which measure is
  asked; the named items are excepted for that measure only, and the other stays adjustable. A record marked
  `unparsed` is still refused.
- A sentence that is partly read only for the raise ("가중(…)하거나 감경할 수 있다", the bracket open for the raise)
  does not refuse a reduction that a record of that sentence holds whole. A limit or a further case of both in the
  sentence ("초과할 수 없다" outside the raise's own bracket, "감경하는 경우에는", a second "이 경우") still refuses.
- A replacement the text orders ("해야 한다") whose case is not stated makes the answer conditional: the other measure
  where the case holds, and the looked-up one, named with its sanction, where it does not. A stated case gives the
  replacement alone, and a period only where the sentence states one. It is not asked where every case needs an
  earlier violation of the same kind and the offence number leaves none. A replacement the authority may apply stays
  an entry of `open_grounds`.
- A lead that only announces grounds is met by a stated ground, also where a further condition follows it; that
  condition is judged alone ("행정처분기준이 업무정지에 해당하는 때에는" by the looked-up cells).
- A warning imposed beside the rest (`added_sanction`): it is set aside before the standards are combined and named in
  `added_sanctions` with its `modality`. An addition limited to standards of one kind (`params.among`) applies when at
  least two combined standards are of that kind and there is no other kind; a mix refuses.
- A repeat window in days or months is converted to years. A prior within 1/200 of a year of its end refuses, since
  `years_ago` does not say on which side it is. A window stated for particular items replaces the general one for them.

**Exclusions by citation.** A condition or exception that only names provisions ("법 제19조제4항제1호에 해당하는 경우")
is decided by the legal basis the looked-up rows cite: true if all of it is among them, false if none is related, open
otherwise (a coarser citation, no basis column, or a bare article the annex's basis column never speaks of).

**Stated facts are never dropped.** A key of `facts` that is not listed below refuses. A `holds` word, a `ground`, a
`reduce` / `aggravate` of `true`, `combine_extra` or `repetitions` that no applied, ruled-out or conditional rule reads
refuses, and the reason quotes the sentence it seems to be about (a `holds` that only makes the case the offence number
already looked up, "2차 위반한 것으로 본다", is read). A `not_holds`, `arrears`, `disposition` or `as` that nothing reads
cannot change the value and is listed in `unused_facts`. An offence count has to be the one the query's "N차" word
looks up (or a header "N차 이상" covers it).

**Rates by bands.** Whether the rate of a bracketed row is taken on the whole amount or on the part in its bracket
is read from the typed cell (`band.basis` of `annex_tables`; `unknown` means the annex is silent). For bands of an amount
of money with different rates: `excess` applies each rate to the part of the amount in its band, `whole` the rate of the
band to the whole amount, and `unknown` refuses with both amounts when they differ (a first band, where they agree, is
answered). Where the annex is silent and the two cannot be compared (another amount, a bracket of a quantity) the answer
names that in `open_grounds`. An `excess` rate over other brackets is named, and not computed with.

A legal basis that stands as a key of the row, not in a column, picks the maximum of that citation.

**A fact the query does not mention.** A rule that needs a fact the query is silent on gives a `conditional` answer
that names the fact, not a refusal, as long as every outcome can be computed: each case lists in `assume` what it
supposes, and no case is a default. Where one outcome cannot be computed the query is refused and the reason begins
"if <condition> = true: …", so the condition is still named. A missing number (of grounds, of repetitions, an amount)
cannot be branched on and is refused by name. Where a second power to replace the same cancellation allows a period
that lies within what a multiple of the earlier standard allows, the range is given and `doubts` names the second rule.

**A power to exempt.** A record with `params.waiver` is read with `facts.reduce`. Where its sentence also reduces and
no other reduction of the annex has grounds of its own (`waiver_shares` "sentence", `own_grounds` false), the lower end
of the reduced amount or period goes down to 0. Any other exemption is a case of its own: the answer is the one without
it, with a further case of 0 (a sanction in words: "면제") where one of its own grounds holds and no exception of its
record applies. The grounds are answered in `facts.holds` / `not_holds`; left open, the answer is `conditional`. Under
`allowed_except` the cases of `waiver_unless` bar the exemption and not the reduction. A waiver of another value exempts
nothing and is named in a doubt. Where a `longer_and_excess` record applies, a query for the heaviest standard of several is answered only for one whole
suspension at least as long as one partial one (the whole one alone); every other case is refused.

**Sums of what happens together.** A sum stated for two kinds of damage that occur together ("같이 발생한 경우") is
refused where two looked-up rows are bands of one measure.

**Listed items.** A record with `items.list` holds for the looked-up rows its `row` entries name (`only`) or for all
others (`except`); `paragraph` entries limit no row and an `unsure` entry is open. Where the rows do not show their
item, the answer is conditional on it (`facts.holds` / `not_holds`).

**Listed grounds.** Conditions of `of` "listed" are alternatives: any one suffices, and denying some rules the record out
only when none is left. A condition that only says what is taken into account ("…을 고려하여") is met where the query
states the reduction or the raise. A phrase that fits a ground of a reduction and one of a raise is taken for the side
the query states.

A ground the query names (`ground`, or a `holds` phrase of a listed ground) limits the list to it: where every named
ground is barred for the row or denied, the measure does not apply, and the answer's doubts name the ground and the words
that bar it. A list that holds none of the named grounds is left as before while one of them survives. A listed ground
that leaves rows out of itself ("(제2호가목의 경우는 제외한다)") supports nothing for those rows, named or not; where the
words do not show whether the row is among them, the ground is open. The same holds for the grounds of an exemption.

**Joined cases.** Cases of a conditional answer with the same outcome are one case: `assume` holds one set of
conditions and `or_assume` the others.

**Rounding half up.** `round: true` also applies a `rounding` record of mode `half_up`: a remainder of `half` or more
goes up to the next `below`; the record's note is given as a doubt.

**Scopes that name items.** A reduction, raise or replacement stated for some items ("제2호의 개별기준에 따른 …",
"제2호나목 및 다목", "제2호다목부터 사목까지") is applied only to a looked-up row under them. The 호 of a row is that of the
numbered heading of the annex it stands under, its 목 the mark of its row label or section title. A row outside the
scope is not given the rule, and `doubts` says so. Where the place of the row is not shown, or the words of the scope
are not fully read, the answer is conditional on "the looked-up row is under … of the annex", which `facts.holds` /
`facts.not_holds` may answer. A 목 named without a 호 or "개별기준" in a general rule ("나목에 따른 과징금") points at a
sibling sentence and limits no row, and neither does a scope in an annex without a table.

**An exception the row states about itself** (in its labels, column header or section title: "(… 제외한다)",
"… 경우만 해당한다", "… 한정한다", "다만, …") is not passed over (`calc_except`). It is settled by a `holds` / `not_holds`
word that is the phrase, its id or six letters or more of it, or by the row (a citation against its legal basis, "영업정지의
경우" against its sanction). A case the row leaves out is refused. Otherwise the answer is `conditional` with the
exception in `assume`; only the case the row covers is listed, since the row says nothing about the other. Words that
only describe ("유도선을 제외한 유도로", "외의", "아닌") are no exception. A query with no lookup (a formula from the text)
has no row and nothing to check.

**Standards that differ, or are equal.** A rule on several violations whose record says it is for standards that differ
(or are equal) is held against the looked-up values: same unit, equal numbers are equal; 일 against 개월, equal if some
month of 28 to 31 days makes them equal (the answer is then conditional), else different; two words differ if they are
not the same word. A rule stated for the other case is not applied. Where nothing else is left the query is refused: "the
annex does not settle this case", with the sentence. A clause that names the standards anew ("둘 이상의 처분기준이 모두
업무정지인", "둘 이상이 같은 영업정지인") speaks of equal standards too; "각각의 처분기준이 …" after "다른 경우" does not. Such a
clause not read in full is not passed over with the rest of its sentence. Three forms are kept apart. The differing case alone: not settled for equal
standards. A clause on "각각의 처분기준이 업무정지인" (or "둘 이상의 처분기준이 업무정지인" without 모두/같은/동일) after
it: the answer is `conditional` on whether that clause is a case of its own; the other case carries `not_settled` in place
of a value. A case named anew, or opened again with "위반행위가 둘 이상인 경우로서": applied. The same holds for a rule
that names another word for the suspension than the table's: where one reading leaves nothing settled, it is listed as
such beside the other. Only where no outcome is answered is the query refused. A clause for "영업정지, 업무정지 또는 자격정지"
covers standards of each of the kinds.

**Months against days.** Where 일 and 개월 are combined and no rule states the days of a month, the whole answer is
computed with months of 28, 29, 30 and 31 days, in the unit of the longer standard. It is given only if all four agree
(a ceiling of one year then usually decides it), and `doubts` says so. Else the heaviest standard alone is given when no
addition to it may apply, and otherwise the query is refused.

**Partly read sentences of an excluded kind.** With `reduce` false, a sentence only about a reduction that is not read in
full does not refuse the query (the same for `aggravate` and a raise); it is named in `doubts`. A sentence not read in full whose every record states the condition the sentence begins with is
left out where `facts.not_holds` denies that condition. A count a computation takes from the question (a `given` without a
unit) is named in `doubts`: the calculator has no question text to check it against. Rules on how violations
are counted or combined are never left out this way. A ceiling conditioned on exceeding itself ("500만원을 초과하면
500만원으로") is applied without asking.

**Sentences that say which case they are about.** A sentence not read in full is no obstacle to another case: one about
the n-th or a later violation when every lookup asks an earlier one, and one marked `unread_when` when no looked-up
disposition is of its kind. Where the kind is not settled the answer is conditional and names the case. A suspension asked
as `action` and reduced or raised is worked out on its period (unit of the answer: the period's). Two replacements of
different items that disagree, one with a condition of its own, are listed as alternatives.

**What the records of the general rules add.** A ceiling of the base amount never cuts an answer; an amount above it is
refused. A window lengthened by the period of a suspension counts only priors within the plain window. A warning not
obeyed counting as a repeat is named in `open_grounds`. A sum that adds only a share of the others is refused.

**Exceptions beside the table** (the annex title, notes below the looked-up table, and for a formula the passages it
quotes) that the general rules did not read are named in `open_grounds`; the value is not changed by them.

For a condition that only names provisions the basis column may also be titled "해당 조항"; "법19조의4" and "법 제 19조의4"
are read as "법 제19조의4", and "같은 조" keeps the article of the citation before it.

**A ceiling of months on a number of days**, where no rule of the annex states the days of a month, is decided only if
every calendar count agrees (a month has 28 to 31 days, six months 181 to 184). Days within the fewest: the ceiling
changes nothing. Raised days above the most: the ceiling binds and is given in its own unit (`"6"` 개월, or
`"180일..6개월"` with a null `unit` where the lower end is not raised). Anything between is refused. A doubt says which
happened. A ceiling in days on a number of months is not compared this way.

A column header that is a range of percentages ("4% 이상 5% 미만") is held against `num.ratio` of the query.

A `floor` whose sentence speaks of lowering ("감경 후 … 미만") holds a reduced value only. Any other floor on an amount
of money ("과징금 하한은 150만원") holds the answer whether or not it was reduced; if it is not read and the answer is
under an amount its sentence names, the query is refused. A sentence that only drops fractions of a day when a period is
reduced or raised ("가중 또는 감경처분하려는 경우 … 1일 미만은 제외한다") does not by itself refuse such a query, but the
period then has to be a whole number of days (in months: whole days at 30 days a month). A `replacement` (a revocation changed to a suspension) is applied to a looked-up
disposition it names. A ceiling or floor that would not change the answer, and a partly read ceiling that did not, are
listed in `open_caps`. Every applied record is listed in the answer with its sentence and origin (`pattern` / `model`).
Without queries the stage counts the typed cells it can state.

### Query format

A queries file holds one JSON object per line (or one JSON array). A query holds what the question states: which
annex, which cell, the numbers of the case, and which facts hold. No amount, fraction or period of a general rule goes
into it. Read the annex text and its typed table first: `row`, `column` and `section` are words of that text.

```
python scripts/annex_calc.py --tables <annex_tables run> --rules <annex_rules run> \
    --ceilings <annex_ceilings run> --queries queries.jsonl [--text <annex_text run>] --plain
```

The answers are in `calc_answers.jsonl` of the new run. `--text` is needed only for quoted constants in `compute`.

#### Query fields

| Key | Value |
|---|---|
| `id` | any string, repeated in the answer |
| `annex` | the annex id, such as `L000001.T0` (required) |
| `unit` | **the unit of the table cell that is looked up, not the unit of the answer.** A cell that holds a rate is asked as `ratio` even when the answer, after `compute`, is money (with a `compute`, `원` for a bare rate is read as `ratio`). See the values below |
| `row` | list of words from the row labels |
| `column` | list of words from the column headers |
| `section` | list of words; each must occur in the title of the table (to pick one table of several) |
| `num` | `{unit of the bracket: number}`, picks a bracket row such as "20억원 이상" (`{"원": 2500000000}`, `{"㎡": 330}`, `{"일": 40}`). Numbers may be strings with commas. A list is summed: give the amounts of the case, not their total. `{"average": [..]}` is their mean |
| `of` | the amount or count a computed cell is taken of (turnover, quantity, days). A list is summed |
| `share` | the name of one share, where a cell splits a sum between named parties |
| `year` | the year, for a cell that states a period of the year (`unit` `날짜`) |
| `b`, `c`, ... `h` | further lookups, each an object with only the keys that differ from the first (of those above: `row`, `column`, `section`, `num`, `of`, `share`, `year`, `unit`). Either one object under each name, without a gap, or one list of objects under `b` |
| `compute` | arithmetic over the looked-up values; default `"a"` (the first lookup). See below |
| `facts` | which general rules the case calls for. See below |
| `as_of` | the date the case is asked about, `YYYY-MM-DD`. See "Periods of validity" below |

| `unit` | The cell holds | The answer is in |
|---|---|---|
| `원` | money, or a formula that gives money (`of` is then needed) | `원` |
| `ratio` | a rate; `%` and `‰` are turned into a plain ratio (7% is `7/100`) | `ratio` |
| `susp` | a suspension period (or a bare duration of months or of days) | `개월`, `일`, or `개월;일` if it has both |
| `action` | a sanction in words ("경고", "지정취소"), or a suspension cell to be stated as words | `action` |
| `날짜` | a period of a year (needs `year`) | `"YYYY-MM-DD..YYYY-MM-DD"` |
| `개월`, `일`, `년`, `주`, `시간`, `분` | a duration | the same unit |
| a quantity unit (`㎡`, `톤`, `명`, `점`, `배`, `건`, ...) | a quantity | the same unit |
| `num` | a bare number | `num` |
| a foreign currency (`달러`, `엔`, `유로`, `파운드`, `위안`, `크로나`, `크로네`, `프랑`, or a code such as `USD`, `SGD`) | an amount in that currency. `달러` is `USD` only | the currency code |

Any other `unit` refuses.

**Periods of validity.** A statement of when an annex holds is read from the bracket over it ("[적용일자: … 까지]",
"[시행일: …]", a 부칙 expiry "… 까지 유효함", "[시행미지정]"), from its title, and from the heading of the table and the
row and column labels of the answering cell ("… 까지 적용", "… 부터 적용"). The answer carries `valid_from` /
`valid_until`; without `as_of` the first doubt says until or from when it holds; with `as_of` outside the period the
query is refused and the period named. The date is the query's: the clock of the machine is not read. A statement over
a part that is not identified ("[시행일: …] 제2호카목", the expiry of one item) is warned of, and refused where `as_of` is
outside it, since which rows that part is is not read. A period stated in a sentence of the notes is warned of only.
**Periods of rows.** Some tables date each row: a "평가기간" column (head counts of organisations under evaluation), a
"존속기한" column, or a heading "… (존속기한: D)" over the rows of a unit of temporary posts. The period of the answering
row is held like the ones above: the column of its row, and otherwise the nearest heading row above it, the section
title of the table, or its own column header (an inherited header is not used). A cell that is empty or is not a date
("2029년 3년 31일까지") is quoted in the first doubt and refused with `as_of`; a table titled 한시정원 or 한시조직 with no
존속기한 for what is asked is warned of.

**Which table.** Where the query fits rows in more than one table of an annex (different section titles), it is refused
and the titles are listed for `section`, also when the figures are equal, and also when only the unit a column word
brackets ("제동초속도(㎞/h)" beside "제동초속도") told the tables apart. An answer from an annex of several tables names
them in `from_table`; where another table has labels of the same kind, a doubt says so.

**The date of the text.** The corpus holds one version of an instrument. Its 시행일자 (the front matter of the pinned
file, taken from `laws.jsonl` of the enumerate run for the same MST) is carried as `in_force_from`, with
`in_force_source`. An `as_of` before it, or before an amendment mark of the annex ("<개정 …>", "<신설 …>",
"삭제 <…>"), is refused: the text of that date is not in the corpus. Where the date is not in the records, a query with
`as_of` is refused. Without `as_of`, a text in force only after the date of the corpus (2026-12-09) is warned of first.

Not read: periods written without "적용", "시행" or "유효" in a label ("2012. 1. 1.부터 2012. 12. 31.까지", "2026년",
"2030년 이후"), relative periods ("공포 후 1년", "영 시행일부터", "해당 연도"), and periods that a note states in other words
("… 까지 인증을 받고 … 기준을 적용한다").

**A foreign currency.** An amount in a foreign currency is looked up only: no general rule, no ceiling, no `facts`,
`compute` or second lookup, and no conversion. A currency the table does not establish, or another one than asked,
refuses with the reason.

**What the table could not read.** Where the title over a value is a picture and another table of the annex has the
same row labels or columns, the query is refused. A figure that carries the mark of a note is given with a doubt that
names the mark; where the mark is stuck to the figure and not separated, the cell is neither answered nor quoted. Where the unit of a figure was taken over from the title of the
table, the lines above it or a row label, a doubt names the place and the words.

**No key is passed over in silence.** A key that is not in these tables refuses and is named, wherever it stands: in
the query, in a further lookup, in `facts`, in `facts.offence` or one of its `priors`, or in a `compute` node. A known
key that the answer of the case does not depend on (`of` of a cell that is not computed, `share`, `year`, a `num` whose
unit brackets no row, `ceiling`, `round`, `repetitions`, `combine` with one lookup) is listed in `unused_facts`.

**Words.** A word matches a label that *starts* with it; blanks are ignored. A word that begins with a number also
matches a label that starts with a list marker before it ("10퍼센트 이상" matches "나) 10퍼센트 이상 …"). A sub-marker ("2)", "다.", "(가)") also starts a part inside a label that joins two levels. A word of digits only must be the whole
label. Several row words may together match one joined label. A word that starts with a marker such as "2)" or "나)" also matches where that marker stands inside a label that joins two levels. Every word must match, and the matching cells must agree
on one value.

A numbered word that is the title of a table ("2. 안전인증") picks that table as `section` would, where no row fits
otherwise (not for `unit` `action`). Where a table counts violations only as "N회 위반", "N차" is read as "N회", and the
other way round.

**Columns for violation counts** are written as the header starts: `"1차"` or `"2차"` matches "1차", "1차 위반";
`"3차"` matches "3차 이상 위반", but `"3차 위반"` does **not** (the header does not start with these letters). Write only
the number and `차` (or `회`, as the header has it). The column states which offence this is; `facts.offence` only checks
it against the repeat window, or computes it.

#### `compute`

A node is a number, a name (`"a"`, `"b"`, ...; `"a.mo"` / `"a.day"` for the two parts of a `susp` lookup), an operation
`[operator, argument, ...]`, or a constant:

- `{"given": 30, "unit": "일"}`: a number of the question (`unit` `원`, `일`, `개월` or `""`; a list is summed;
  a count of things, `건`, `회` or `명`, is read as `""`);
- `{"quote": "words of the annex", "value": 0.5}`: a number of the annex; the words must be in its text and state the
  value (needs `--text`). Where the words run over several cells of a table (a formula laid out cell by cell), write
  " / " at each break; the cells have to follow one another, each word as written.

| Operators | Meaning |
|---|---|
| `add` `sub` `mul` `div` (also `+ - * / × ÷`), `min`, `max` | arithmetic |
| `["avg", x, y, ...]` | the mean |
| `["round_down", step, x]` | cut `x` down to a multiple of `step` |
| `["choose", x, y]` | anything from `x` to `y` |
| `["ite", ["lt"\|"le", x, y], a, b]`, `["ite", ["is", "a", "words"], x, y]` | a case distinction |
| `["month_days"]` | the days of a month, from a rule of the annex |
| `["text", words]`, `["unstated", words]`, `["missing", words]` | words as the value; an amount the case does not state (from 0, only added); refuse with these words |

A bare number is accepted beside a lookup and listed in `constants` as not checked. A query with a `compute` and no
`row`, `column`, `section` or `b` is a formula of the annex text: it looks nothing up, and every number in it must be a
`given` or a `quote`. The unit of the result is worked out from the units; a ratio times a bare number is not money, so
give the amount in `num` or as a `given`.

#### `facts`: what holds, what does not, what is unknown

| Key | Value |
|---|---|
| `reduce`, `aggravate` | `true`: a ground of reduction / aggravation holds, so apply the rule. `false`: none does. `"unknown"`: the answer lists both outcomes. **Left out**: the table's standard is given and `unadjusted` lists the rules that could still change it |
| `ground` | words that pick one of several reduction or aggravation rules |
| `applied` | the item of the reduction that is applied where the annex bars combining two (`"사목"`, the words of "바목에 따른 감경과 중복하여 적용하지 않는다"): give it when the question names which one. Left out, the answer lists both. Refused if no such rule reads it |
| `arrears` | `true`, `false` or `"unknown"`: the person is in arrears (some annexes then forbid a reduction) |
| `holds`, `not_holds` | lists of conditions or exceptions of the annex that are true / false in the case: the whole phrase, the id an answer prints (`c1a2b3c4d`), or words that fit one condition only (words that fit several refuse and name them). A condition in neither list is **unknown** |
| `combine` | `"heaviest"` or `"sum"`: how the lookups `a`, `b`, ... of several violations are put together |
| `combine_extra` | `true`: the case asks about the addition to the heaviest standard, so that rule has to be read |
| `disposition` | the kind of suspension asked about (`"업무정지"`, or a list), where a rule is for one kind |
| `offence` | earlier dispositions, below |
| `as` | `"day"` or `"month"`: the unit of a suspension in the answer (needs the annex's days of a month) |
| `ceiling` | the statute's maximum, in the unit of the answer; wins over the looked-up one |
| `round` | `true`: cut as the rounding rule of the annex says |
| `repetitions` | times the violation was repeated while a disposition was under way (`per_repetition`) |
| `grounds` | the number of grounds that hold, where the annex adjusts by one amount for each |
| `unsupported` | words: the case needs a rule the calculator does not have, so the query is refused |
| `previous_imposed` | the amount imposed the time before, where a list of grounds takes a share of it |

`offence` is `{"count": 2, "priors": [{"years_ago": 0.5, "ordinal": 1}]}`: `ordinal` is which offence the earlier
disposition was for (default 1), `years_ago` how long ago. A `count` that does not agree with the priors and the repeat
window of the annex refuses. When it is not known which offence this is, give `"count": "unknown"`, set
`"years_ago": "unknown"` or `"counts": "unknown"` (same violation or not) on the prior, and name in `"of"` the lookup
the earlier dispositions belong to (`"a"` by default). That lookup needs exactly one `"N차"` / `"N회"` word with any
number; it is replaced by each possible count. A prior with `"counts": false` is not counted. Where the annex counts its window from the end of the earlier measure ("이전의 … 기간이 끝나는 날부터 N년 이내"), each earlier disposition states `years_since_end` (the years from that end to this violation) in place of `years_ago`; a query without it is refused.

A value of the query that is not known (an amount, a row word) is written
`{"either": [x, y], "name": "turnover"}` in its place; the answer covers each.

#### What a query should always state

An answer covers only what the query says. Where the question settles one of these, write it; a fact left out leads to
a conditional or refused answer, or to a standard that the case does not get.

- **Exceptions of the row.** A row may say "…는 제외한다" or "다만 … 경우는 …" about itself. When the facts settle it,
  state its words in `facts.holds` or `facts.not_holds`. Left out, the answer is `conditional` on the row covering the
  case.
- **Which item was applied.** Where the annex bars combining two reductions, give the item the question names in
  `facts.applied`.
- **Combined measures.** A cell may impose a suspension together with a recall or destruction of goods ("영업정지 2개월
  및 해당 제품 회수"). Ask the period (`susp`, `개월` or `일`): the answer states both measures. Other pairs (a warning
  and a suspension, two suspensions) are asked as `action`. With `reduce` or `aggravate` the combined cell is refused,
  because what the adjustment acts on is not read.
- **Several violations.** Give every violation as a lookup of its own (`b`, `c`, …) with `facts.combine`, and
  `combine_extra` when the question asks how far the heaviest standard may be raised.
- **What the annex leaves out.** Where the title of a table leaves a group out ("군인 제외"), do not add or multiply in
  what it excludes: the table says nothing about that group. A query that does is refused; ask the value of the table.
- **A limit on a sum.** A money cell may hold the amount of one violation and the most that several may come to
  ("합산액은 1,000만원을 초과할 수 없다"). `compute` multiplies the amount; the limit is applied to the result, and the
  answer is refused if amounts of different rows are added under such a limit and exceed it.

#### The answer

| Field | Meaning |
|---|---|
| `status` | `value`, `range`, `conditional`, `passage` or `refused` |
| `passages` | for `passage` only: each with `text`, `place`, `items`, `items_below`, `notes` (below) |
| `value` | a string: a number (`"3000000"`, `"1/2"`), a range (`"2..3"`), a range without its lower end (`">3..4"`, with `open_below`), an open upper end (`"3.."`, with `open_above`), months and days (`"3;15"`), a period, or words (a suspension cell asked as `action` keeps its period: "업무정지 3개월") |
| `unit` | unit of the **answer**; null if it cannot be worked out (see `doubts`) or if refused or conditional |
| `cases` | for `conditional`: one entry per outcome with `assume` (`id`, `condition`, `source`, `holds`), `value`, `unit`, `disposition`, `otherwise`. No case is a default |
| `not_material` | open conditions that do not change the value |
| `otherwise`, `disposition` | the replacement is a power ("감경할 수 있다"): `value` of `disposition` may be imposed, `otherwise` stands if the power is not used |
| `unadjusted` | the query was silent on `reduce` / `aggravate`; these sentences could still change the value |
| `open_grounds` | sentences of the annex that may replace the sanction or add one and are **not applied**, each with its text (`source`, `why`). The value does not account for them: read each |
| `applied`, `ruled_out` | the rules used, and those dropped because a condition is false, each with its sentence |
| `open_caps` | ceilings or floors left undecided because they do not change the value |
| `ceilings`, `needs_ceiling` | statutory maxima used; the article whose maximum is missing. Where the Act cuts a suspension, `cut_from` holds what the annex alone gives and a doubt says both |
| `checked_ceilings` | maxima of the Act that were read and that the answer lies within, with provision and sentence |
| `unused_facts` | stated facts that no rule reads and that cannot change the value |
| `added_sanctions` | sanctions imposed beside `value` (a warning): `sanction`, `modality`, `source` |
| `doubts`, `review_candidate` | what to check by hand; whether discretion or a doubt is involved |
| `constants`, `formula_from_text` | numbers used by `compute` and their source |
| `sources` | for every `compute` answer, where each number was taken from: the cell of each lookup (text, row, column) and each quoted constant with the line or cell it stands in (the view column "Numbers taken from") |
| `reason` | for `refused` |

**Passages.** Where a question is answered by words, the answer is `passage`: the cell, item or sentence that fits
`row` / `column` / `section`, word for word. It is not a value (`value` and `unit` are null), nothing is read from it,
the calculator makes no yes or no of it, and no rule or stated fact is applied to it. Each entry of `passages` has

- `text`: the cell, the item or sentence, or, where a table row is asked without a column, its cells joined with " | ";
- `place`: for a table `table`, `section`, `row` (the labels) and `column` (the headers); for an annex without a table
  `item`, the marks down to it (`["3.", "가."]`);
- `items`: the items below it (in a table, the rows with no key of their own under the cell), and `items_below`
  their number. One passage has them all. Where several passages fit, one with more than 10 items below it
  (`calc_passage.MOST_ITEMS`) keeps its place and heading and has `items` empty: ask for one place to read them;
- `notes`: the notes and general rules that name it by its item ("제3호", "제3호가목") or its row label.

Given as a passage: a question for which no row of values fits and the words stand in cells, items or sentences (any
`unit` for a cell; `action` for an annex without a table), and a cell asked as `action` whose text is a list or a
sentence. One name, mark or sanction ("지정취소", "경고") stays a `value`. Up to five that fit are all listed; more are
`refused` with their number. A query that computes (`compute`, `b` …) is never answered with a passage, and no passage
is taken from a table with a doubt other than `keys_unproven`, from strips side by side, or where the row the words
belong to is not shown. Asked in a unit other than `action`, a cell with more than one figure, or with a figure in a
row that leaves a case out ("제외"), is not shown. The `answer` column of the run view quotes each passage with its place.

**Reading the query (round 26).**
- `aggravate` with `combine: heaviest`, where every aggravation of the annex is an addition to the heaviest standard,
  asks for that addition (as `combine_extra` does).
- Where a row word is the whole label of one row and only the beginning of others, and the values differ, the row named
  exactly is taken and a doubt names the others.
- `unit: action` on a cell that states a figure ("3.5㎠ 이상") gives the cell as it stands.
- A cap or floor with no figure read, in the very sentence that reduces or raises, does not block the value of the table
  where the case states no ground for either; a doubt quotes it.
- Fines of different rows asked with `also` are never added; a doubt says whether the annex speaks of several
  violations, else that 질서위반행위규제법 제13조 decides.
- A figure whose cell is marked `context_missing: unit` is refused.

An entry of `open_grounds` is a note or rule that is not read (such as "… 2회 영업정지를 받은 자가 다시 … 등록을
취소해야 한다", or for an amount "… 수수료를 무료로 한다"), or a replacement the query did not ask for. Sentences about several violations are listed only with
`combine`, and an added warning only where a looked-up sanction is a warning (or the like). To settle one, put words of
its condition in `facts.not_holds` (it is dropped) or `facts.holds` (the query is then refused, since the sentence is
not applied).

An addition to the heaviest standard taken as a part of each other standard is applied ("더한다": added; "범위에서
가중할 수 있다": a range from the heaviest up); any other form of addition to it refuses.

A cell that names two sanctions is stated with `unit` `action` only, and no general rule is applied to it: either one
of the two is chosen ("또는") or both apply ("및"). A rate per unit whose rows are bracketed by the same unit ("1GB당
20원" in "100GB 이상 ～ 1TB 미만") does not say whether it is charged on the whole quantity or on the part above the
floor: the rate itself is stated, a `compute` that uses it is refused.

#### Violations disposed of one by one, lookups, and limits on a base or on named items

- Where the annex says that each violation is disposed of on its own ("각 위반행위에 따라 각각 처분한다") and has no
  sentence by which they are added up (a `sum_of_several` record with `summed`), `combine: sum` of periods or
  dispositions adds nothing: the value is "a: …; b: …" with `unit` `each`, each lookup answered alone (its own maximum
  and reduction), listed in `separate`, with the sentence quoted. Where another sentence about several violations sets a
  case apart, the sum is refused and that sentence quoted; `combine: heaviest` is then what reads it. For money
  (`unit` `원`) every amount is due, so the total is given and the doubt names the parts. A `compute` over several of the
  lookups with `combine` is refused in such an annex.
- A lookup `b` … `h` that neither `facts.combine` nor `compute` uses refuses: an answer on the others alone would hide a
  rule on several violations.
- A limit that names the base of a rate ("매각금액이 12억원을 초과하는 경우에는 12억원으로 한다") is applied to `of`
  before the rate, not to the result; a `compute` has to hold the amount itself (`["min", amount, the quoted limit]`).
  Where the words show neither the base nor the result, the answer is refused with the sentence.
- A ceiling that names items of the annex while the record holds none refuses where it would cut; a reduction of named
  items that the looked-up row is not one of is said in `doubts`.
- A cell that lists several lines left unpaired with the lines beside it (`unpaired_lines`) is answered with none of them.
- A `reduction_at_most` limit is applied where reductions are asked: a reduction within it stands, a larger one of the
  same item is cut back, and one of another item is refused.
- A cell of words under unproven row keys is given with the doubt only where it is one short entry (at most 60 letters,
  no list), and not where the header repeats a column name (tables set side by side in strips).
- An amount cell that states a formula and its cap in words is asked with `compute`, the amounts quoted, for example
  `["min", ["mul", {"given": 70000000000, "unit": "원"}, {"quote": "공사 금액의 100분의 1에 해당하는 금액", "value": 0.01}],
  {"quote": "5억원을 초과하는 경우 5억원", "value": 500000000}]`.
- "…의 규정에도 불구하고" alone is no condition of the rule it opens.
- A quoted constant that holds only a number, its unit and a bound ("4mm 이상") does not say what the number measures. It
  is refused where that is really open: the cell or its table is a drawing or a form, or the same words stand in several
  places of the annex under different labels and the constant does not name its cell
  (`{"quote": "4mm 이상", "value": 4, "row": [...], "column": [...]}`, words that show a typed cell holding the quote).
  A cell looked up by `row` or `column` is named. Elsewhere the labels it stands under are said in `doubts`. A label
  such as "B4" is a word, not a number.
- `step_replacement` is applied to one lookup of a cancellation with `facts.reduce`: the standard of the violation
  before it is looked up (the offence number is that of `facts.offence`, else of the "N차" word) and multiplied. It is
  not applied where that standard is not a suspension the sentence names. Another replacement of the same cancellation
  that may apply leaves the answer open (`holds` / `not_holds` settle it) or refuses.
- `step_sanction` releases its sentence where the case cannot be the violation it names. At that violation it gives the
  sanction, or looks up the standard it sends to (`use_step`, times `times`); the earlier violations of
  `facts.offence` have to lie within its years.
- A share of "each standard" is computed both with and without the heaviest one among them; where the two differ the
  answer is conditional on which is meant.
- A ceiling of each part never cuts a sum. An amount above it that the computation does not itself limit by quoting it
  is refused.
- How violations are counted (by field, once a day, found later, disposed of together) is named in `open_grounds` of a
  case with earlier violations; the query gives the earlier ones as they count.
- A sentence that names a share ("2분의 1", "100분의 50") which no rule read from it holds refuses an answer that
  applies another rule of that sentence, whatever its wording.

**Items named or chosen by the looked-up row.** An exception that names an item of the annex ("제2호파목의 위반행위는
제외한다") is decided by the item of the looked-up row, as an item-limited rule is; where that item is not known it
stays open. Under a lead sentence that says "다음의 구분에 따라", an item for one kind of sanction ("영업정지처분의
경우", "등록취소의 경우") is chosen by the word of the row's sanction: applied where every cell states one of the
kinds, left out where every cell states a sanction of another family, open otherwise. Such a lead on a mild or special
ground, itself not read, is read by its items only where `facts.reduce` is true, every item under it is read in full
and the lead names no items of the table. An item under a lead about several violations applies only where they are
combined, and under "각각의 처분기준이 다른 경우" only where the standards differ. A value read from an amount printed
once for numbered rows (`joined_by: printed_once`) says so in a doubt. A lead read by its items is quoted in a doubt,
since that the case is mild or special is the query's statement.

**A list of grounds** (`by_ground` records, `calc_forms.py`). `facts.holds` names a case by words of its ground (four
characters or more; words that fit several cases of one direction refuse). The share or amount of that case is taken as
"up to", so the answer is a range from the amount the calculator gives for the same query without these facts. With
`reduce` or `aggravate` and no case named, the answer is `conditional`, one outcome per case. Several cases are added
only where the sentence says they are summed, up to the stated limit; otherwise each is given alone. A share of the
amount imposed before needs `facts.previous_imposed`. A raise is cut to the ceiling given or looked up; where the text
names a ceiling and none is known, the query refuses. A list that is not complete refuses, and a further reduction for
voluntary payment is named beside it. A list for a first violation needs that to be said, and one with an exception for
arrears is conditional while `arrears` is not said.

**A stated order of raises and reductions** (`application_order` records). `facts.holds` names the steps (the words of
the order, such as "상습"); `reduce` or `aggravate` alone names none and refuses. The steps are applied one after the
other to the result of the one before, and a doubt gives the result the shares would have if added. A step whose share
is not read refuses, as does a step for offences under an article the row is not shown to be under. An amount under
10원 is dropped, and the ceiling of the statutory fine is not compared (a doubt).

A ceiling record whose only reference is the provision its sentence sets aside limits nothing; the sentence is quoted.

#### When it refuses

- no row fits, several values fit, or the query does not fix a key;
- a row the words fit is marked `row_key_above`: the refusal names the key above and quotes the row;
- a row the words fit is marked `row_runs_on`: the row found by its key may be only the first part of its item, and the
  refusal lists the rows that follow. A query has no word for a row beyond its key (a row word starts a label of the
  key), so no exception is made for a query that fits the first part;
- the cell asked for is `not_printed`: the refusal quotes the row. The blank cells of a row do not compete with an amount
  the same row prints for the words asked (one amount that covers every column);
- a row the words fit is marked `parent_label` and another row has its key: the refusal names the label above. Where no
  other row of the annex has every label of its key, the value is given with a doubt that says so;
- the cell is not typed, its unit is not the one asked, or its type cannot be said (actual cost, an open-ended range);
- the unit of a formula or of combined values cannot be told;
- a rate per bracketed unit is put into a computation, or a general rule is asked of a cell with two sanctions;
- a rule the case needs is missing, or a sentence on its subject is only partly read;
- two rules of one kind disagree;
- a statutory maximum is needed and neither looked up nor given;
- an offence count that the earlier dispositions do not give;
- more outcomes than 16 (64 computed), or one outcome of a conditional answer cannot be answered;
- a sentence that may replace or add a sanction is not read and `facts.holds` says it applies;
- a stated fact that no rule reads, or a fact of another name;
- a rate in a band of the amount it is taken of, where the annex does not say how the bands apply;
- `facts.unsupported`.

#### Worked example

Two queries, run on `annex_tables` run `20261226-061155-annex_tables-1478`, `annex_rules` run `20261226-205329-annex-rules-89e6` and
`annex_ceilings` run `20261226-083833-annex-ceilings-b45a`.

A production company faces closure for a third unpaid-wage violation and a ground for reduction holds; the exception
for items 1 and 4 of the Act does not apply to it:

```json
{"id": "ex1", "annex": "L009138.T1", "unit": "action", "row": ["다. 법 제10조의4제1항"], "column": ["3차"], "facts": {"reduce": true, "not_holds": ["법 제58조의2제1항제1호 또는 제4호"]}}
```

Answer (other fields omitted): `"status": "range", "value": "3..", "unit": "개월", "disposition": "영업정지",
"otherwise": "영업폐쇄", "open_above": true`. That is: a suspension of 3 months or more may be imposed instead;
if the power is not used, closure stands.

A shortfall of the registration standard (second offence) found together with a failure to report, where it is not
known whether the failure was found before and counts
(`unit` is `susp`, the unit of the cells):

```json
{"id": "ex2", "annex": "L002252.T1_2", "unit": "susp", "row": ["마. 법 제16조"], "column": ["1차"], "b": {"row": ["라. 골재채취업의 등록기준"], "column": ["2차"]}, "facts": {"combine": "heaviest", "combine_extra": true, "offence": {"count": "unknown", "of": "a", "priors": [{"years_ago": "unknown", "ordinal": 1, "counts": "unknown"}]}, "reduce": false, "aggravate": false}}
```

Answer: `"status": "conditional"` with two `cases`: if the earlier disposition counts, `"2..3"` `개월`; if not, `"2"`
`개월` (the other standard is then a warning, so only the heavier applies).

#### Other notes

Rules about certain items ("제2호나목 및 다목") are decided from the marks of the looked-up row. Two reductions that an
exclusion keeps from being combined are outcomes of their own.

The lookup is the rule of `Lawlean.Effect.Table.lookup` (`lean/Lawlean/Effect.lean`) written again in Python; no
proof connects the two.

`python tests/annex/calc_bench.py annex_tables.jsonl [annex_rules.jsonl [annex_ceilings.jsonl]] [--no-ceiling]` runs the
benchmark fixture (`tests/annex/fixtures/calc_bench.jsonl`: 71 cases, and 14 drawn blind for the converter).

Rules for several violations are read form by form: the longest period plus shares of the others, one amount plus shares of the others (the annex may not say which amount is the base, and the record says so), the heaviest standard raised within the standards added up (with further fixed ceilings), a share for each repetition during a procedure, one act that is several violations, and each violation imposed separately. "가중한다" and "가중하되" are recorded as `must`, "가중할 수 있다" as `may`. A record of a rule for standards that differ carries `standards: differ`, one for equal standards `standards: equal`; a reader of the records has to check the field, because a rule for differing standards does not settle the case of equal ones.

**What the calculator reads of a cell's context.** A column named in `context_hint` and a `section_unsure` value are
named as doubts and refuse nothing by themselves. A `row_bracket` of one bracket, or of a lower and an upper end, takes
a row out when a figure of the query in the same unit lies outside it. `row_key_of` is not used to choose between rows:
rows that give different values are refused as before. A sentence a table states in a cell of its own (the label of no
value), over the rows it stands above, is applied by no reading: it is named as a doubt beside a looked-up value, and a
computation over such a row is refused unless the query gives the whole sentence in `facts.holds` / `facts.not_holds`.
A sanction cell that runs two entries of the source together is refused; one that states a sequence or a condition
("… 후 미시정 시 …") is given whole, and no general rule is applied to the measure it ends in. A cell of words that
nothing typed is given only for unit `action`, with a row and a column named, where exactly one cell fits, it is not a
mark or a repeat of its row label, and nothing flags its table, section or keys; the answer says it is the text as it
stands.

**Quoted numbers.** A quote needs at least two Korean characters of the annex beside the number ("2점" alone is too
short; "월 0.042점" is not). It states a numeral with multipliers as one number ("1천8백" is 1800, "5천" is 5000, not 5),
a proper fraction written without spaces as its value ("15/100" is 0.15; " / " is the break between two cells), and a
percentage as a share ("60퍼센트" is 0.6). The bare 60 is accepted only where it is compared with a percentage the
question states (`lt` / `le` against a `given`) or is itself the value (unit `%`). The two numbers of a fraction are
accepted only as the numerator and the denominator of one `div`.

**What the calculator established.** Every answer has `established`: `looked_up` (the value of a cell, with the general
rules applied to it), `computed` (an expression the query wrote, over looked-up cells, numbers quoted from the annex and
facts of the question; that the query picked the sentence that decides is not checked) or `query_text` (the expression
chose between texts the query wrote itself; only the choice is computed). A refusal has none. It is also a column of
`rows.jsonl` and of the view.

**Answers in words.** A yes or no, a list or a text read from prose is not produced. A "no row fits" refusal of an
`action` query says so, and quotes the cell (or, in an annex without tables, the sentence or item, if it is short) only where exactly one has the
words of the query.

**A raise and the sum.** A result of several violations is held to the sum of the separate standards only where the
annex states that limit ("각 처분기준을 합산한 기간을 초과할 수 없다", or a `cap` record `sum_of_parts`). Where it does
not, the range its words give is the answer, and a doubt names the sum it exceeds. A ceiling of the annex or a maximum
of the Act applies as before.

**Several results over the same facts.** `"also": [query, …]` (up to 8): each is a query of its own (lookup, `unit`,
`compute`) over the same `annex` and, unless it states its own, the same `facts`. Each is answered or refused on its
own and listed under `also` in the answer; `status`, `value` and `unit` at the top are those of the first.

```json
{"id": "x", "annex": "L006972.T24", "row": ["301개 이상"], "column": ["추출"], "unit": "개",
 "also": [{"row": ["301개 이상"], "column": ["채점"], "unit": "개"}]}
```

**A count in a bare number.** A cell that is a bare number answers in 개, 명 and the like where its column heading
("추출 개수", "(마리)") or the title ("단위: 개") names the unit; otherwise ask it as `num`.

**Listed grounds.** The items under a sentence that announces the grounds of a reduction or aggravation ("다음 각 목의
사유를 고려하여 … 가볍게 할 수 있다") count as that rule's grounds for a `facts.holds` word.

**A value under a condition.** A cell that states beside its value when it holds (`value.condition`) is never given
bare: `facts.holds` / `not_holds` settles it, or a number of the query where the condition is a bracket of that number;
otherwise the answer is conditional and quotes it. A price per unit (`value.per`) is for one, and a doubt says so; where
the query states how many there are and nothing multiplies by it, the query is refused.

**A minimum.** A money cell "… 이상" is read as its bound only where the annex states requirements (요건, 등록 기준,
…) and the computation is the amount less what the case has; never for "초과" or a bracket.

**A row that runs on.** A cell of words is not given as it stands where rows without a key of their own follow it (a
table broken over pages).

**A row moved one grade.** `facts.grade_shift`: `{"sentence": "<the whole sentence of the annex>", "other": "9급"}`
with a `row` that names the grade the case falls under. The sentence is checked: it is one of the annex, it orders a move
of one grade ("한 등급 높은 / 낮은", "1등급 위") with no discretion or exception, the named grade is one it covers, and
where it limits how far below a second injury may stand ("하위 3등급"), `other` is within it. The amount of the next
grade is looked up, and one on the wrong side refuses. That the sentence's case holds is the query's statement, and a
doubt says so. Other notes about cases of their own are denied in `facts.not_holds` as usual. Nothing is combined or
adjusted beside it.

**A denied raise.** With `facts.aggravate` false, the raise for circumstances of the case, the ceiling its record carries
and a ceiling that speaks of that raise are not applied; the addition for several violations is not such a raise.

Discretion by a share ("… 의 2분의 1 범위에서 … 줄일 수 있다") is read whatever names the amount, with the circumstances before it kept as the condition; a lighter sanction in place of a cancellation, waivers, and the last sentence of an item without a full stop are read too. A window counted in periods of its own for named items ("1년 단위로") is kept as partly read with those items as its condition, so that it bears on their rows only.
