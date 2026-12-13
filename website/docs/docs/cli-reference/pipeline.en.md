# `lawlean-cli pipeline`

Whole sequences of stages run in order.

| Commands | Summary |
|---|---|
| [`llm`](#pipeline-llm) | Run the per-article model stages in order (costs money) |
| [`rules`](#pipeline-rules) | Run every rule-based stage in order (no model calls) |

### `pipeline llm` { #pipeline-llm }

Run the per-article model stages in order (costs money)

Kind: native (implemented in the CLI); Resource class: `llm`

Run the per-article model stages in order (costs money). Steps: 04_llm_batch:classify, 04_llm_batch:refcheck, 04_llm_batch:ir, 04_llm_batch:lean, 04_llm_batch:holding. Each step is a stage run; its inputs are the current runs of the earlier stages.

**Examples**

```bash
lawlean-cli pipeline llm
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | one of `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding` | Start at this step; earlier steps are skipped. |
| `--yes` | `boolean` |  |  | switch | Confirm that the steps call a model and can cost money. |

### `pipeline rules` { #pipeline-rules }

Run every rule-based stage in order (no model calls)

Kind: native (implemented in the CLI); Resource class: `cpu`

Run every rule-based stage in order (no model calls). Steps: 01_enumerate, 01b_enumerate_ext:admrule, 01b_enumerate_ext:ordinance, 01b_enumerate_ext:precedent, 02a_alias_table, 02_build_graph, 02b_ext_graph:admrule, 02b_ext_graph:ordinance, 03_analyses, 03b_ext_analyses, 03c_open_texture, 03d_legal_checks, 03f_unit_cycles, 03g_implicit_terms, 06_conflicts. Each step is a stage run; its inputs are the current runs of the earlier stages.

**Examples**

```bash
lawlean-cli pipeline rules
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | one of `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts` | Start at this step; earlier steps are skipped. |
