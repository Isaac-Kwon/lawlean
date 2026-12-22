# `lawlean-cli pipeline`

Whole sequences of stages run in order.

| Commands | Summary |
|---|---|
| [`llm`](#pipeline-llm) | Run the per-article model stages in order (costs money) |
| [`official`](#pipeline-official) | Run every analysis of the official law.go.kr data whose inputs exist, in plan order (no model calls) |
| [`rules`](#pipeline-rules) | Run every rule-based stage in order (no model calls) |

### `pipeline llm` { #pipeline-llm }

Run the per-article model stages in order (costs money)

Kind: native (implemented in the CLI); Resource class: `llm`

<a href="../command-flow/#pipeline.llm">Command flow</a>

Run the per-article model stages in order (costs money). Steps: `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding`. Each step is a stage run; its inputs are the runs made by the earlier steps (else the current runs), and each successful step becomes current.

Environment: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MAX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_PIN_SLOTS`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**Examples**

```bash
lawlean-cli pipeline llm
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | one of `04_llm_batch:classify`, `04_llm_batch:refcheck`, `04_llm_batch:ir`, `04_llm_batch:lean`, `04_llm_batch:holding` | Start at this step; earlier steps are skipped. |
| `--yes` | `boolean` |  |  | switch | Confirm that the steps call a model and can cost money. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |

### `pipeline official` { #pipeline-official }

Run every analysis of the official law.go.kr data whose inputs exist, in plan order (no model calls)

Kind: native (implemented in the CLI); Resource class: `cpu`

<a href="../command-flow/#pipeline.official">Command flow</a>

Run every analysis of the official law.go.kr data whose inputs exist, in plan order (no model calls). Steps: `lawgo_build`, `lawgo_reconcile`, `official_aliases`, `official_renames`, `official_term_conflicts`, `official_homonyms`, `official_annex_refs`, `official_definitions`, `official_outside_definitions`, `official_unknown_words`, `official_everyday_terms`, `official_batch_corpus`, `official_repealed`, `official_deleted_refs`, `official_cross_ministry`, `official_relation_types`, `official_lex_specialis`, `official_delegation_agreement`, `official_notice_delegation`, `official_ordinance_delegation`, `official_redelegation`, `official_delegation_depth`, `official_citation_marks`, `official_article_dates`, `official_renumbering`, `official_amend_stats`, `official_rule_pins`, `official_english_lag`, `official_annex_stats`, `official_rule_owners`, `official_list_topics`, `official_annex_sanctions`, `official_hierarchy`, `official_rule_amendments`, `official_amendment_content`, `official_local_coverage`, `official_ordinance_reasons`, `official_term_scope`, `official_term_translations`, `official_parallel_articles`, `official_constitutional`, `official_delegation_lag`, `official_history_stats`, `official_oldnew_agreement`, `official_local_review_deadline`, `official_local_ordinance_basis`, `official_local_standard_deviation`, `official_interp_index`, `official_interp_findings`, `official_interp_questions`, `official_interp_stale`, `official_interp_bodies`, `official_interp_bai`, `official_signal_validation`, `official_interp_cases`, `official_parse_vs_official`, `official_unit_hashes`, `official_treaty_refs`, `official_treaty_implementation`, `official_cc_status`. Each step is a stage run; its inputs are the runs made by the earlier steps (else the current runs), and each successful step becomes current. A step whose input data is missing is skipped with a plain message; the others still run.

**Examples**

```bash
lawlean-cli pipeline official
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | one of `lawgo_build`, `lawgo_reconcile`, `official_aliases`, `official_renames`, `official_term_conflicts`, `official_homonyms`, `official_annex_refs`, `official_definitions`, `official_outside_definitions`, `official_unknown_words`, `official_everyday_terms`, `official_batch_corpus`, `official_repealed`, `official_deleted_refs`, `official_cross_ministry`, `official_relation_types`, `official_lex_specialis`, `official_delegation_agreement`, `official_notice_delegation`, `official_ordinance_delegation`, `official_redelegation`, `official_delegation_depth`, `official_citation_marks`, `official_article_dates`, `official_renumbering`, `official_amend_stats`, `official_rule_pins`, `official_english_lag`, `official_annex_stats`, `official_rule_owners`, `official_list_topics`, `official_annex_sanctions`, `official_hierarchy`, `official_rule_amendments`, `official_amendment_content`, `official_local_coverage`, `official_ordinance_reasons`, `official_term_scope`, `official_term_translations`, `official_parallel_articles`, `official_constitutional`, `official_delegation_lag`, `official_history_stats`, `official_oldnew_agreement`, `official_local_review_deadline`, `official_local_ordinance_basis`, `official_local_standard_deviation`, `official_interp_index`, `official_interp_findings`, `official_interp_questions`, `official_interp_stale`, `official_interp_bodies`, `official_interp_bai`, `official_signal_validation`, `official_interp_cases`, `official_parse_vs_official`, `official_unit_hashes`, `official_treaty_refs`, `official_treaty_implementation`, `official_cc_status` | Start at this step; earlier steps are skipped. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |

### `pipeline rules` { #pipeline-rules }

Run every rule-based stage in order (no model calls)

Kind: native (implemented in the CLI); Resource class: `cpu`

<a href="../command-flow/#pipeline.rules">Command flow</a>

Run every rule-based stage in order (no model calls). Steps: `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts`. Each step is a stage run; its inputs are the runs made by the earlier steps (else the current runs), and each successful step becomes current.

**Examples**

```bash
lawlean-cli pipeline rules
```

| Option | Type | Default | Required | Values | Meaning |
|---|---|---|---|---|---|
| `--from-stage` | `string` |  |  | one of `01_enumerate`, `01b_enumerate_ext:admrule`, `01b_enumerate_ext:ordinance`, `01b_enumerate_ext:precedent`, `02a_alias_table`, `02_build_graph`, `02b_ext_graph:admrule`, `02b_ext_graph:ordinance`, `03_analyses`, `03b_ext_analyses`, `03c_open_texture`, `03d_legal_checks`, `03f_unit_cycles`, `03g_implicit_terms`, `06_conflicts` | Start at this step; earlier steps are skipped. |
| `--params-file` (common) | `path` |  |  | free path | Read options from this JSON file: an object keyed by option name, the same keys as the params of a daemon job. Flags given on the command line win over the file. |
| `--print-params` (common) | `boolean` |  |  | switch | Print the effective options as JSON, in the format of --params-file, and exit without running. |
