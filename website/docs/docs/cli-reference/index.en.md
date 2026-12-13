# Command reference

Every command of `lawlean-cli`, generated from `lawlean-cli schema --json` (`lawlean.cli-schema/v1`): 9 groups, 104 commands, 681 options. To see how a command line is put together, use the [interactive explainer](explorer.md).

| Group | Commands | Summary |
|---|---|---|
| [`collection`](collection.md) | 8 | Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions. |
| [`graph`](graph.md) | 11 | Reference graph of laws, articles and terms; graph comparison and views. |
| [`analysis`](analysis.md) | 37 | Rule-based analyses over the corpus and the graph. |
| [`llm`](llm.md) | 16 | Model work: per-article analysis, symbolic IR, batches, benchmarks. |
| [`quality`](quality.md) | 7 | Checks of answers and references. |
| [`lean`](lean.md) | 9 | Lean generation, compilation and validation. |
| [`export`](export.md) | 5 | Publish data: export trees, release bundles, the query catalog. |
| [`ml`](ml.md) | 9 | Dedicated models in lawlean-ml (optional package). |
| [`pipeline`](pipeline.md) | 2 | Whole sequences of stages run in order. |

## Choice providers

A provider lists the valid values of an option from the real state of the workspace. Their values are not part of the schema.

| Provider | Where the values come from |
|---|---|
| `backend_profiles` | Backend sections [backends.*] of the user and workspace configuration (names only). |
| `batches` | Anthropic Message Batches recorded in run directories (batches.json, batch_state.json); read from the local record, the API is never called. |
| `boolean` | A switch: true or false. |
| `corpora` | Corpora pinned in corpus.lock.json, with whether a checkout is present. |
| `corpus_kinds` | Corpus kinds of the pipeline: law, admrule, ordinance, precedent. |
| `data_dirs` | The data directory and the corpus and collection directories below it. |
| `lawgo_targets` | Target names of the law.go.kr collector catalog (scripts/lawgo_catalog.py). |
| `laws` | Laws of the current 01_enumerate run: uid and title (the corpus at the pinned commit). |
| `lean_dirs` | Directories that hold a Lean project (lakefile): the lawlean repository and sibling repos. |
| `models` | Model names: priced Anthropic models, models recorded in run manifests, and local model files under models/ (names only). |
| `out_dirs` | The run directory (out/runs) and the output directory (out). |
| `presets` | Saved parameter sets: out/presets and [presets.*] of the configuration. Argument: stage. |
| `profiles` | Compute profile names of lawlean-ml (names and memory budgets only, never machines). Empty when lawlean-ml is not installed. |
| `run_stages` | Stage and tool ids of the stage registry (lawlean-cli stages ls). |
| `runs` | Runs in out/runs and out/legacy. Arguments: stage (several separated by commas), artifact (the run must output it; several separated by commas mean any of them), stage, status (default succeeded). The run that is current for its stage is marked. |
| `sym_runs` | Runs that hold sym answers (artifact sym_answers), newest first. |
| `workspace_repos` | Sibling repositories of the workspace that take exported files: lawlean-data, lawlean-lean, lawlean-viewer. |
