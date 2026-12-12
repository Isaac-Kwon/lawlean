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
