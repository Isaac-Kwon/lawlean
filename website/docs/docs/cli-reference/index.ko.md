# 명령 레퍼런스

`lawlean-cli schema --json`(`lawlean.cli-schema/v1`)에서 생성한 `lawlean-cli`의 모든 명령입니다. 그룹 9개, 명령 95개, 옵션 633개를 담고 있습니다. 명령줄이 어떻게 만들어지는지는 [대화형 설명기](explorer.md)에서 볼 수 있습니다.

| 그룹 | 명령 | 요약 |
|---|---|---|
| [`collection`](collection.md) | 8 | 입력을 모으고 열거합니다: 말뭉치, law.go.kr 공개 API 응답, 법원 결정. |
| [`graph`](graph.md) | 11 | 법령, 조문, 용어의 참조 그래프. 그래프 비교와 보기. |
| [`analysis`](analysis.md) | 28 | 말뭉치와 그래프에 대한 규칙 기반 분석. |
| [`llm`](llm.md) | 16 | 모델 작업: 조문별 분석, 심볼릭 IR, 배치, 벤치마크. |
| [`quality`](quality.md) | 7 | 답과 참조의 점검. |
| [`lean`](lean.md) | 9 | Lean 생성, 컴파일, 검증. |
| [`export`](export.md) | 5 | 데이터 공개: 내보내기 트리, 릴리스 묶음, 질의 카탈로그. |
| [`ml`](ml.md) | 9 | lawlean-ml의 전용 모델 (선택 설치 패키지). |
| [`pipeline`](pipeline.md) | 2 | 여러 단계를 순서대로 이어 실행하는 묶음. |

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
