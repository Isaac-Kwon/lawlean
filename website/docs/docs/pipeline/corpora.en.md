# Other corpora: administrative rules, local ordinances, case law

Stages 1b, 2a, 2b and 2c extend enumeration and the reference graph beyond statutes. They are all rule-based.

| Corpus | Repository | Files | Document key | uid |
|---|---|---:|---|---|
| Administrative rules (행정규칙: notices, directives, established rules) | legalize-kr/admrule-kr | 22,744 | 행정규칙ID (else serial no.) | `R{ID}.A…` |
| Local ordinances & rules (자치법규) | legalize-kr/ordinance-kr | 165,722 (297 bodies) | 자치법규ID | `O{ID}.A…` |
| Court decisions (판례) | legalize-kr/precedent-kr | 125,420 | 판례일련번호 | `J{no}`, issues `.H{n}`, summary `.Y{n}` |
| Former statute editions | legalize-kr git history | — | 법령ID@법령MST | `L{ID}@{MST}.A…` |

## 1b. Enumeration {#1b}

`scripts/01b_enumerate_ext.py --corpus admrule|ordinance|precedent --repo data/<corpus>-kr --out out [--limit N]`

Outputs `docs_{corpus}.jsonl`, `units_{corpus}.jsonl`, `parsed/{uid}.json` and `enumerate_{corpus}_report.json`, in the same format as stage 1.

- **Administrative rules** use the same Markdown as statutes. Notices without articles (about 28% of administrative rules) put the whole body in a single unit `A0`.
- **Local ordinances** mark paragraphs as `①` (not bold, indented); the parser accepts both forms. Documents carrying the `원문오류` (source error) flag are parsed as is — numbers are never corrected.
- **Court decisions** are split into sections. Each `[n]` of 판시사항 (issues decided) becomes `J….H{n}` and each `[n]` of 판결요지 (summary of judgment) becomes `J….Y{n}`. The full text (판례내용) is enumerated but never sent to the LLM.

## 2a. Global abbreviation table {#2a}

`scripts/02a_alias_table.py --out out [--min-count 3] [--min-share 0.9]` → `aliases_global.json`

Administrative rules, ordinances and decisions often use abbreviations without declaring them ("보조금법" for the Subsidy Management Act, "국가계약법 시행령"). The table collects every `「full title」(이하 "abbrev"이라 한다)` declaration across all corpora and adopts an abbreviation globally only if it points at one law at least 90% of the time.

## 2b. Administrative rule and ordinance graph {#2b}

`scripts/02b_ext_graph.py --out out --corpus admrule|ordinance` → `edges_{corpus}.jsonl`, `terms_{corpus}.jsonl`, `term_uses_{corpus}.jsonl`, `unresolved_names_{corpus}.json`

Edges have the same format as `edges.jsonl` (`ref`, `delegation`, `mutatis`, `attachment`). The difference is **scope**: ordinance titles repeat from one local government to the next, so a 「」 title is resolved in this order:

1. national statutes (current title, original title)
2. ordinances of the same city/county → the same province → unique nationwide
3. administrative rules of the same issuing body → unique nationwide

In-document declarations such as `「full title」(이하 "법"/"○○법"이라 한다)` are collected first so that `법 제N조` and `○○법 제N조` resolve (`refs.scan_aliases / expand_aliases`), then the global abbreviation table fills the rest.

## 2c. Case-law graph and former editions {#2c}

`scripts/02c_precedent_graph.py --out out --history-git data/legalize-kr.git` → `edges_precedent.jsonl`, `versions/`, `precedent_graph_report.json`

Needs a bare clone with full history: `git clone --bare https://github.com/legalize-kr/legalize-kr data/legalize-kr.git`.

### Citation parser (`lawlean/corpus/precedent_refs.py`)

`## 참조조문` (cited provisions) uses its own conventions, which the statute extractor does not handle: spaced forms like `제2조 제2호 (라)목`, `[1] … / [2] …` and `가. … / 나. …` groupings, omitted titles (inherit the previous law), and `구 ○○법(… 개정되기 전의 것)` ("former X Act, before its amendment by …").

### Choosing the edition

| Citation says | Edition used |
|---|---|
| `(YYYY. M. D. … 개정되기 전의 것)` "before amendment of date D" | last edition **before** D |
| `(YYYY. M. D. … 개정된 것)` "as amended on D" etc. | last edition up to D |
| no date | last edition up to the decision date *[assumption: the law in force at the time of the case]* |

If the chosen edition equals the current text, the current uid (`L…`) is used. In legalize-kr, a commit date is the promulgation date; **editions promulgated before 1970 all carry the date 1970-01-01**, so they cannot be told apart and are marked `ambiguous`.

Only the (law, edition) pairs that decisions actually cite are extracted into `versions/` (`docs_versions.jsonl`, `units_versions.jsonl`, `parsed/L{id}@{MST}.json`); the full history is never enumerated.

### Decision → decision

`## 참조판례` (cited cases) such as `대법원 2009. 1. 19.자 2008부4 결정` resolve by (case number, decision date). Decisions not present in precedent-kr remain unresolved.
