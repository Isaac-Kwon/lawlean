# Pipeline manual

Every script under `scripts/`, in the order it is normally run. `OUT` is the directory given as `--out`; `RUN` is `OUT/sym_run/<name>`; `DATA` is the corpus directory. Run a script with `-h` for all options. Install and data steps are in [QUICKSTART](../QUICKSTART.md).

## Status and stage ids

- **current**: part of the path being developed.
- **deprecated**: replaced by something else (named in the row); still works until the replacement is complete.
- **legacy**: still works, kept for reference, not developed.
- **needs history**: requires git history of the corpus. The pinned corpora are shallow clones ([`corpus.lock.json`](../corpus.lock.json)), so these are deferred.
- **tool**: run by hand when needed; not a pipeline stage.

**Stage id** is the identifier in the stage registry ([`lawlean/platform/stages.py`](../lawlean/platform/stages.py)), usually the script name without `.py`; the registry is final where it differs. `-` means the script has no stage.

The numbers **17** and **18** are each used twice: `17_batch_fetch` / `17_check` and `18_batch_stats` / `18_closure` are unrelated scripts. Stage 2a also runs before stage 2 despite its name.

## 1. Enumeration and graph (rules only)

| Order | Script | Inputs | Outputs | Status | Stage id |
|---|---|---|---|---|---|
| 1 | `01_enumerate.py` | `DATA/legalize-kr` | `OUT/laws.jsonl`, `units.jsonl`, `parsed/`, `enumerate_report.json` | current | `01_enumerate` |
| 2 | `01b_enumerate_ext.py --corpus …` | `DATA/admrule-kr`, `ordinance-kr` or `precedent-kr` | `docs_<corpus>.jsonl`, `units_<corpus>.jsonl`, `parsed/`, report | current (precedent corpus is not pinned) | `01b_enumerate_ext` |
| 3 | `01c_ccourt.py import\|fetch` | `laws.jsonl`; a CSV/JSONL list or the law.go.kr API | `ccourt.jsonl` | tool (`fetch` unverified) | `01c_ccourt` |
| 4 | `02a_alias_table.py` | `laws.jsonl`, `units*.jsonl` | `aliases_global.json` | current | `02a_alias_table` |
| 5 | `02_build_graph.py` | `laws.jsonl`, `units.jsonl`, `parsed/` | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_edges.csv`, `law_nodes.csv`, `law_order.json`, `article_order/`, reports | current | `02_build_graph` |
| 6 | `02b_ext_graph.py --corpus …` | outputs of 01, 01b, 02a | `edges_<corpus>.jsonl`, `terms_<corpus>.jsonl`, `term_uses_<corpus>.jsonl`, reports | current | `02b_ext_graph` |
| 7 | `02c_precedent_graph.py --history-git` | outputs of 01, 01b (precedent); bare clone of legalize-kr | `edges_precedent.jsonl`, `versions/`, report | needs history | `02c_precedent_graph` |

## 2. Rule-based analyses

| Order | Script | Inputs | Outputs | Status | Stage id |
|---|---|---|---|---|---|
| 8 | `03_analyses.py` | outputs of 01, 02 | `OUT/analysis/*.csv`, `summary.md` | current | `03_analyses` |
| 9 | `03b_ext_analyses.py` | outputs of 01, 01b, 02, 02b (02c if present) | `OUT/analysis_ext/` | current | `03b_ext_analyses` |
| 10 | `03c_open_texture.py` | `units*.jsonl`; precedent units and edges if present | `OUT/open_texture/` | current | `03c_open_texture` |
| 11 | `03d_legal_checks.py --repo` | outputs of 01, 02; `DATA/legalize-kr`; `ccourt.jsonl` if present | `OUT/legal/` | current | `03d_legal_checks` |
| 12 | `03e_temporal.py drift\|snapshot\|diff` | outputs of 01, 02; legalize-kr history | `OUT/temporal/` | needs history | `03e_temporal` |
| 13 | `03f_unit_cycles.py` | outputs of 02 | `OUT/analysis/unit_cycles.json`, `unit_cycles.md`, `article_cycles.csv` | current | `03f_unit_cycles` |
| 14 | `03g_implicit_terms.py` | outputs of 01, 02 | `OUT/implicit_terms.jsonl`, `implicit_terms_report.md` | current | `03g_implicit_terms` |
| 15 | `06_conflicts.py collect` | outputs of 01, 02; 03d, 03e and LLM results if present | `OUT/conflicts/candidates.jsonl` | current | `06_conflicts` |
| 16 | `07_visualize.py ego\|laws\|dashboard` | graph and analysis outputs | HTML file given by `--html` (`laws` also writes tables and charts next to it) | **deprecated**: `ego` and `laws` are replaced by the viewer's network (`#/ego/<uid>`) and law map (`#/map`); see `app/web/docs/ego-parity.md` | `07_visualize` |

`06_conflicts.py report` runs after a review of the candidates (`04_llm_batch.py --task conflict`, legacy path) and writes `conflicts/report.md`, `report.csv`, `conflicts.json`.

## 3. Vocabulary preparation (rules only)

| Order | Script | Inputs | Outputs | Status | Stage id |
|---|---|---|---|---|---|
| 17 | `08_term_clusters.py` | `laws.jsonl`, `units.jsonl` | `OUT/terms/tokens.tsv`, `terms.tsv`, `clusters.md` | current | `08_term_clusters` |
| 18 | `09_predicates.py` | `laws.jsonl`, `units.jsonl` | `OUT/predicates/` | current | `09_predicates` |
| 19 | `10_decompose.py` | `laws.jsonl`, `units.jsonl` | `OUT/decomp/clauses.jsonl`, `report.md`, `residual.tsv` | current | `10_decompose` |
| 20 | `11_term_types.py` | outputs of 08 and 10; `laws.jsonl` | `OUT/terms/term_types.tsv`, `types.md`, `llm_residual.tsv` | current | `11_term_types` |
| 21 | `12_base_vocab.py build\|link` | `vocab/base_terms.txt`, outputs of 01/02 (and 08 for `link`) | `build`: `lean/Lawlean/Base*`, `vocab/base_terms.resolved.jsonl` (files in the repository); `link`: `OUT/base_links/` | current | `12_base_vocab` |

## 4. Symbolic IR path (current LLM path)

| Order | Script | Inputs | Outputs | Status | Stage id |
|---|---|---|---|---|---|
| 22 | `13_sym_run.py` | outputs of 01, 02a, 02; `vocab/`; `prompts/`; an LLM backend | `RUN/plan.tsv`, `answers.jsonl`, `lean/`, `report.md` | current | `13_sym_run` |
| 23 | `17_batch_fetch.py --name` | `RUN/batch_state.json`; Anthropic API | `RUN/batches/<batch_id>.jsonl` (results expire 29 days after creation) | current | `17_batch_fetch` |
| 24 | `18_batch_stats.py --name` | `RUN/batches/`, `batch_state.json`, `plan.tsv`, `answers.jsonl` | `RUN/batch_stats.md`, `.json` | current | `18_batch_stats` |
| 25 | `14_sym_axes.py` | `RUN/answers.jsonl`; an LLM backend | `RUN/answers_axes.jsonl`, `answers_with_axes.jsonl` | current | `14_sym_axes` |
| 26 | `15_sym_merge.py` | `RUN/answers.jsonl`, `answers_axes.jsonl` | `RUN/answers_merged.jsonl` | current | `15_sym_merge` |
| 27 | `16_sym_compare.py <run> <run>` | several runs | `OUT/sym_run/compare_<time>.md` | current | `16_sym_compare` |
| 28 | `17_check.py check\|lean\|verify\|all` | `RUN` and/or outputs of 01/02; `lake` for `verify` | `RUN/check/` (or `OUT/check/`) | current | `17_check` |
| 29 | `18_closure.py <item>` | outputs of 02 and/or `RUN`; `vocab/` | standard output (md, json, dot, lean) | current | `18_closure` |

## 5. Legacy LLM path

| Order | Script | Inputs | Outputs | Status | Stage id |
|---|---|---|---|---|---|
| L1 | `04_llm_batch.py --task …` | outputs of 01, 02; `prompts/`; an LLM backend | `OUT/llm/<task>/` | legacy | `04_llm_batch` |
| L2 | `05_lean_check.py` | `OUT/llm/lean/`; Lean | `lean/Lawlean/Gen/`, `OUT/llm/lean_errors/` | legacy | `05_lean_check` |

## 6. Tools and wrappers

| Script | What it does | Status | Stage id |
|---|---|---|---|
| `bench_llm.py` | throughput and accuracy per server setting → `OUT/bench/` | tool (legacy task prompts) | - |
| `bench_diag.py` | slot-by-slot comparison of one bench result with the gold set | tool | - |
| `sym_trial.py` | sym IR on a few articles → `OUT/sym/<time>/`; `13_sym_run.py` also imports it | tool | - |
| `gold_to_lean.py` | deterministic IR (gold or sym) → Lean file | tool | - |
| `run_all.sh` | clone, rule stages, then the legacy LLM path, resumable | legacy wrapper (also runs history stages on unpinned clones) | - |
| `run_rules.sh` | rule stages 01–03c | wrapper (runs 02c, which needs history) | - |
| `run_llm_all.sh` | legacy LLM path over every corpus | legacy wrapper | - |
| `dev/check_pins.py` | corpora match the pinned commits | tool | - |
| `dev/linkcheck.py` | relative links in Markdown files | tool | - |
