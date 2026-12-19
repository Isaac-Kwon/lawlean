# Quality control and known limits

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 7. Quality control / 품질 관리

- **Regression tests:** `tests/test_refs.py` holds reference-extraction cases. Add a line for every error you find.
- **LLM output checks:** `lawlean/quality/evalmetrics.py` (used by `bench_llm.py`) checks the following automatically:
  - schema validity
  - language mixing
  - invented IDs
  - norm sources outside the article
  - agreement with the rule-based reference graph
  - gold-label scores (`gold/README.md`)
- **Sample audit:** a person compares a random 5% of articles per law against the IR.
- **Pin versions:** with every result, record the legalize-kr commit hash, 법령MST, model name/tag and prompt file hash.

---

## 9. Known limits / 알려진 한계

- Appended tables (별표, 서식) are only linked in legalize-kr → their content has to be fetched from law.go.kr separately.
- `term_uses` is longest string match, so compounds produce false hits (the term "처리" also matches inside "처리자", "처리방침"). Consider a morphological analyzer (kiwi etc.).
- Precedent bodies (판례내용) are not given to the LLM.
- 전조 (preceding article) resolution approximates branch articles (the article before 제5조의2, etc.) and marks them ambiguous.
- Version dates are promulgation dates; before 1970 git dates collapse (§12.2).
- Constitutional Court decisions need an external source (§12.3).

## Official-data analyses: how to read the classes (revision of December 2026)

An agent-judged sample of the official-data analyses led to these rules. Rows remain review candidates; legal discretion may make a flagged row valid.

- **Interpretations that the law has outrun.** Only `unit_deleted`, `unit_missing` and `article_changed` set the stale flag. A law that was rewritten or amended often (`law_rewritten`, `law_amended`) is a weak signal kept in the `weak` column. A law name that is only an old title of a renamed law gives `renamed_unchecked` instead of `unit_missing`. A share counts an interpretation once per law.
- **Treaty names.** Spelling variants (마라케쉬/마라케시), linking phrases (에 관한, 을 위한) and the short names a record carries in its own title resolve to the record (`resolved_variant`). A record that only amends or implements another treaty is not taken for the base treaty unless the quoted name says so.
- **Statutes that implement treaties.** `implements` rests on the title of the statute (`…협정의 이행을 위한…`), implementing wording or several kinds of evidence. Everything else is `not_classified`: that is a lack of evidence, never to be quoted as "mentions only".
- **Audit-office opinions.** Negative conclusions ("부적정", "적정하지 않", "(기각)") are read as such; an empty 종합의견 is class `no_body`.
- **Ordinance reasons.** The class depends on whether the quoted basis is a statute or an ordinance (`basis` column); a reason that cites only ordinances is `follows_other_ordinance` or `ordinance_basis`.
- **Lineage.** `summary.json` of these runs carries `lineage`: the law.go.kr collection read (targets, file count, sha256 of `snapshot.jsonl`), the corpus pins behind the graph files, and the real parameters.
