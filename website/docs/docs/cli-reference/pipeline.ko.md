# 파이프라인 (pipeline)

Whole sequences of stages run in order.

| 명령 | 요약 |
|---|---|
| [`llm`](#pipeline-llm) | Run the per-article model stages in order (costs money) |
| [`rules`](#pipeline-rules) | Run every rule-based stage in order (no model calls) |

### `pipeline llm` { #pipeline-llm }

Run the per-article model stages in order (costs money)

종류: 내장 (CLI 안에 구현); 자원 등급: `llm`

Run the per-article model stages in order (costs money). Steps: 04_llm_batch:classify, 04_llm_batch:refcheck, 04_llm_batch:ir, 04_llm_batch:lean, 04_llm_batch:holding. Each step is a stage run; its inputs are the current runs of the earlier stages.

**예시**

```bash
lawlean-cli pipeline llm
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | 다음 중 하나 `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding` | Start at this step; earlier steps are skipped. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | Confirm that the steps call a model and can cost money. |

### `pipeline rules` { #pipeline-rules }

Run every rule-based stage in order (no model calls)

종류: 내장 (CLI 안에 구현); 자원 등급: `cpu`

Run every rule-based stage in order (no model calls). Steps: 01_enumerate, 01b_enumerate_ext:admrule, 01b_enumerate_ext:ordinance, 01b_enumerate_ext:precedent, 02a_alias_table, 02_build_graph, 02b_ext_graph:admrule, 02b_ext_graph:ordinance, 03_analyses, 03b_ext_analyses, 03c_open_texture, 03d_legal_checks, 03f_unit_cycles, 03g_implicit_terms, 06_conflicts. Each step is a stage run; its inputs are the current runs of the earlier stages.

**예시**

```bash
lawlean-cli pipeline rules
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | 다음 중 하나 `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts` | Start at this step; earlier steps are skipped. |
