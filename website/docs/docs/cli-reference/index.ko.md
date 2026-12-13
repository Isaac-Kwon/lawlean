# 명령 레퍼런스

`lawlean-cli schema --json`(`lawlean.cli-schema/v1`)에서 생성한 `lawlean-cli`의 모든 명령입니다. 그룹 9개, 명령 106개, 옵션 697개를 담고 있습니다. 명령줄이 어떻게 만들어지는지는 [대화형 설명기](explorer.md)에서 볼 수 있습니다.

| 그룹 | 명령 | 요약 |
|---|---|---|
| [`collection`](collection.md) | 8 | Collect and enumerate inputs: corpora, law.go.kr Open API answers, court decisions. |
| [`graph`](graph.md) | 11 | Reference graph of laws, articles and terms; graph comparison and views. |
| [`analysis`](analysis.md) | 39 | Rule-based analyses over the corpus and the graph. |
| [`llm`](llm.md) | 16 | Model work: per-article analysis, symbolic IR, batches, benchmarks. |
| [`quality`](quality.md) | 7 | Checks of answers and references. |
| [`lean`](lean.md) | 9 | Lean generation, compilation and validation. |
| [`export`](export.md) | 5 | Publish data: export trees, release bundles, the query catalog. |
| [`ml`](ml.md) | 9 | Dedicated models in lawlean-ml (optional package). |
| [`pipeline`](pipeline.md) | 2 | Whole sequences of stages run in order. |

## 선택지 제공자

제공자는 작업 공간의 실제 상태에서 옵션의 유효한 값을 나열합니다. 그 값은 스키마에 들어 있지 않습니다.

| 제공자 | 값의 출처 |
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
