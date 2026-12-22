# 파이프라인 (pipeline)

여러 단계를 순서대로 이어 실행하는 묶음.

| 명령 | 요약 |
|---|---|
| [`llm`](#pipeline-llm) | 조문별 모델 단계를 순서대로 실행 (비용 발생) |
| [`official`](#pipeline-official) | 공식 law.go.kr 자료로 하는 분석을 입력이 있는 것부터 계획 순서대로 실행 (모델 호출 없음) |
| [`rules`](#pipeline-rules) | 규칙 기반 단계를 모두 순서대로 실행 (모델 호출 없음) |

### `pipeline llm` { #pipeline-llm }

조문별 모델 단계를 순서대로 실행 (비용 발생)

종류: 내장 (CLI 안에 구현); 자원 등급: `llm`

<a href="../command-flow/#pipeline.llm">명령 흐름</a>

조문별 모델 단계를 순서대로 실행 (비용 발생). 단계: `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding`. 각 단계는 단계 실행이며, 입력은 앞선 단계가 방금 만든 실행(없으면 현재 실행)이고, 성공한 단계의 실행은 현재 실행이 됩니다.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MAX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_PIN_SLOTS`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli pipeline llm
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | 다음 중 하나 `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding` | 이 단계부터 시작합니다. 앞 단계는 건너뜁니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 단계들이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |

### `pipeline official` { #pipeline-official }

공식 law.go.kr 자료로 하는 분석을 입력이 있는 것부터 계획 순서대로 실행 (모델 호출 없음)

종류: 내장 (CLI 안에 구현); 자원 등급: `cpu`

<a href="../command-flow/#pipeline.official">명령 흐름</a>

공식 law.go.kr 자료로 하는 분석을 입력이 있는 것부터 계획 순서대로 실행 (모델 호출 없음). 단계: `lawgo_build`, `lawgo_reconcile`, `official_aliases`, `official_renames`, `official_term_conflicts`, `official_homonyms`, `official_annex_refs`, `official_definitions`, `official_outside_definitions`, `official_unknown_words`, `official_everyday_terms`, `official_batch_corpus`, `official_repealed`, `official_deleted_refs`, `official_cross_ministry`, `official_relation_types`, `official_lex_specialis`, `official_delegation_agreement`, `official_notice_delegation`, `official_ordinance_delegation`, `official_redelegation`, `official_delegation_depth`, `official_citation_marks`, `official_article_dates`, `official_renumbering`, `official_amend_stats`, `official_rule_pins`, `official_english_lag`, `official_annex_stats`, `official_rule_owners`, `official_list_topics`, `official_annex_sanctions`, `official_hierarchy`, `official_rule_amendments`, `official_amendment_content`, `official_local_coverage`, `official_ordinance_reasons`, `official_term_scope`, `official_term_translations`, `official_parallel_articles`, `official_constitutional`, `official_delegation_lag`, `official_history_stats`, `official_oldnew_agreement`, `official_local_review_deadline`, `official_local_ordinance_basis`, `official_local_standard_deviation`, `official_interp_index`, `official_interp_findings`, `official_interp_questions`, `official_interp_stale`, `official_interp_bodies`, `official_interp_bai`, `official_signal_validation`, `official_interp_cases`, `official_parse_vs_official`, `official_unit_hashes`, `official_treaty_refs`, `official_treaty_implementation`, `official_cc_status`. 각 단계는 단계 실행이며, 입력은 앞선 단계가 방금 만든 실행(없으면 현재 실행)이고, 성공한 단계의 실행은 현재 실행이 됩니다. 입력 자료가 없는 단계는 안내 문구와 함께 건너뛰고 나머지는 계속 실행합니다.

**예시**

```bash
lawlean-cli pipeline official
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | 다음 중 하나 `lawgo_build`, `lawgo_reconcile`, `official_aliases`, `official_renames`, `official_term_conflicts`, `official_homonyms`, `official_annex_refs`, `official_definitions`, `official_outside_definitions`, `official_unknown_words`, `official_everyday_terms`, `official_batch_corpus`, `official_repealed`, `official_deleted_refs`, `official_cross_ministry`, `official_relation_types`, `official_lex_specialis`, `official_delegation_agreement`, `official_notice_delegation`, `official_ordinance_delegation`, `official_redelegation`, `official_delegation_depth`, `official_citation_marks`, `official_article_dates`, `official_renumbering`, `official_amend_stats`, `official_rule_pins`, `official_english_lag`, `official_annex_stats`, `official_rule_owners`, `official_list_topics`, `official_annex_sanctions`, `official_hierarchy`, `official_rule_amendments`, `official_amendment_content`, `official_local_coverage`, `official_ordinance_reasons`, `official_term_scope`, `official_term_translations`, `official_parallel_articles`, `official_constitutional`, `official_delegation_lag`, `official_history_stats`, `official_oldnew_agreement`, `official_local_review_deadline`, `official_local_ordinance_basis`, `official_local_standard_deviation`, `official_interp_index`, `official_interp_findings`, `official_interp_questions`, `official_interp_stale`, `official_interp_bodies`, `official_interp_bai`, `official_signal_validation`, `official_interp_cases`, `official_parse_vs_official`, `official_unit_hashes`, `official_treaty_refs`, `official_treaty_implementation`, `official_cc_status` | 이 단계부터 시작합니다. 앞 단계는 건너뜁니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |

### `pipeline rules` { #pipeline-rules }

규칙 기반 단계를 모두 순서대로 실행 (모델 호출 없음)

종류: 내장 (CLI 안에 구현); 자원 등급: `cpu`

<a href="../command-flow/#pipeline.rules">명령 흐름</a>

규칙 기반 단계를 모두 순서대로 실행 (모델 호출 없음). 단계: `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts`. 각 단계는 단계 실행이며, 입력은 앞선 단계가 방금 만든 실행(없으면 현재 실행)이고, 성공한 단계의 실행은 현재 실행이 됩니다.

**예시**

```bash
lawlean-cli pipeline rules
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | 다음 중 하나 `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts` | 이 단계부터 시작합니다. 앞 단계는 건너뜁니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
