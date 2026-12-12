# Extension corpora

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 10. Extension corpora: administrative rules, ordinances, precedents / 확장 코퍼스

### 10.1 Data and IDs
| Corpus | Repository | Document key | uid |
|---|---|---|---|
| administrative rules (행정규칙) | legalize-kr/admrule-kr | 행정규칙ID (else serial) | `R{ID}.A…` |
| local ordinances (자치법규) | legalize-kr/ordinance-kr | 자치법규ID | `O{ID}.A…` |
| precedents (판례) | legalize-kr/precedent-kr | 판례일련번호 | `J{n}`, 판시사항 `.H{n}`, 판결요지 `.Y{n}` |
| old statute versions | legalize-kr git history | 법령ID@법령MST | `L{법령ID}@{MST}.A…` |
- Notices without articles (about 28% of administrative rules) keep the whole body as a single `A0`.
- Ordinances write paragraphs as plain `①` (not bold, indented); the parser accepts both. Documents marked `원문오류` are left unnumbered-as-is.

### 10.2 Name resolution
- **Ordinances:** the same names repeat across local governments, so lookup goes **same municipality → same province → unique nationwide**. Administrative rules prefer the same issuing agency.
- **Declared aliases:** declarations inside a document, `「정식명」(이하 "법"/"○○법"이라 한다)`, are collected first to resolve `법 제N조` and `○○법 제N조` (`refs.scan_aliases / expand_aliases`).
- **Undeclared short names:** names such as "보조금법" or "국가계약법 시행령" are resolved with a global alias table built from declarations across the whole corpus (`aliases_global.json`). It keeps only aliases used for one law at least 90% of the time.

### 10.3 Precedent → statute version
- **Parser:** a dedicated parser for `## 참조조문` (`lawlean/corpus/precedent_refs.py`) handles:
  - spaced references such as `제2조 제2호 (라)목`
  - groups `[1] … / [2] …` and `가. … / 나. …`
  - omitted law names (inherited from the previous reference)
  - `구 ○○법(… 개정되기 전의 것)`
- **Which version:**
  - "개정되기 전의 것" → the last commit **before** that date
  - "개정된 것" → up to that date
  - no date → up to the decision date **[assumption: the law at the time of judgment]**
  - If the version equals the current one, the current uid is used. If no version can be found, the edge is flagged (`version_note`), never replaced by current text.
- **Dates:** legalize-kr commit date = promulgation date. **Promulgations before 1970 are all dated 1970-01-01**, so versions cannot be told apart and are flagged ambiguous.
- **Materialization:** only the (law, version) pairs that precedents actually cite are written to `versions/`; the full history is not enumerated.
- **Precedent to precedent:** `## 참조판례` → J→J links by (case number, decision date). Precedents missing from precedent-kr stay unresolved.

### 10.4 LLM
- Administrative rules and ordinances use the same classify/ir/lean tasks. The packet header names the document kind and issuer. Lean namespaces are `Lawlean.R{ID}` / `Lawlean.O{ID}`, and `tier` is required.
- Statute packets gain a `[판례]` section with the opening of the holdings of precedents that cite the article.
- Precedents have the `holding` task (`prompts/task_holding.md`). For each holding it extracts the interpreted provision, concept, rule type, factual requirements, conclusion and threshold.
