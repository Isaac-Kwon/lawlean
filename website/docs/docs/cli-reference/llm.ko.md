# LLM (llm)

모델 작업: 조문별 분석, 심볼릭 IR, 배치, 벤치마크.

| 명령 | 요약 |
|---|---|
| [`batch`](#llm-batch) | 조문별 LLM 분석 (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`) |
| [`batch-fetch`](#llm-batch-fetch) | 배치 결과 원본 내려받기 |
| [`batch-fetch-all`](#llm-batch-fetch-all) | 기록된 모든 배치의 결과 내려받기 |
| [`batch-list`](#llm-batch-list) | 로컬 기록에 있는 Anthropic 배치 목록 |
| [`batch-map`](#llm-batch-map) | 내려받은 배치 결과를 조문에 대응시키고 재검증 |
| [`batch-plan`](#llm-batch-plan) | 배치 결과를 조문에 되돌려 대응시키는 계획 세우기 |
| [`batch-stats`](#llm-batch-stats) | 배치 실행의 토큰과 비용 통계 |
| [`bench-diag`](#llm-bench-diag) | 벤치마크 원본 파일 하나의 슬롯별 축 점수가 낮은 이유 설명 |
| [`bench-llm`](#llm-bench-llm) | 동시 요청 수와 사고 모드별 모델 서버의 처리량과 정확도 |
| [`decider`](#llm-decider) | 판단용 모델에게 묻는 간단한 선택 질문 |
| [`ir-batch-compare`](#llm-ir-batch-compare) | 기존 답과 재실행 답 비교: 종류별 변화, 건너뜀, 효과, 시드 표본 |
| [`ir-batch-init`](#llm-ir-batch-init) | sym 일괄 재실행 준비: 모델, 프롬프트, 가격, 두 차례분을 고정 |
| [`ir-batch-measure`](#llm-ir-batch-measure) | 아무것도 보내지 않고 sym 재실행의 모든 요청을 만들어 크기를 잼 |
| [`ir-batch-report`](#llm-ir-batch-report) | sym 재실행의 실제 토큰·비용·품질과 전체 추정 |
| [`ir-batch-resolve`](#llm-ir-batch-resolve) | 중단된 배치 제출이 서버에 닿았는지 지정 |
| [`ir-batch-run`](#llm-ir-batch-run) | sym 재실행의 한 차례분을 보내고 받음. 승인 플래그 없이는 보내지 않음 |
| [`ir-batch-score`](#llm-ir-batch-score) | 채운 판정과 실행 수치를 답을 보기 전에 정한 기준과 비교해 셈 (검토 후보) |
| [`ir-batch-sheet`](#llm-ir-batch-sheet) | sym 배치의 답으로 눈가림 판독표 두 벌을 만듦. 일부 조문은 양쪽에 넣음 (모델 호출 없음) |
| [`ladder`](#llm-ladder) | 사다리 실행기: 작은 로컬 표본, 이어서 Haiku 동기, 이어서 배치 |
| [`sym-axes`](#llm-sym-axes) | 직접 목적어와 규율 대상 채워 넣기 |
| [`sym-compare`](#llm-sym-compare) | sym 실행 비교 |
| [`sym-merge`](#llm-sym-merge) | 조문마다 한 행으로 sym 답 합치기 |
| [`sym-run`](#llm-sym-run) | LLM으로 만드는 심볼릭 IR |
| [`sym-trial`](#llm-sym-trial) | 시험: 로컬 모델이 몇몇 조문의 심볼릭 IR을 쓸 수 있는지 |

### `llm batch` { #llm-batch }

조문별 LLM 분석 (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

<a href="../command-flow/#llm.batch">명령 흐름</a>

조문별 LLM 분석 (`classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`). 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `llm_answers`. 모델을 호출하며 비용이 들 수 있어 확인(--yes)을 요구합니다.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MAX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_PIN_SLOTS`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch --task <TASK>
lawlean-cli llm batch --task <TASK> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--task` | `string` |  | 예 | 다음 중 하나 `classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict` | 모델에게 시킬 작업: `classify`, `ir`, `refcheck`, `lean`, `holding`, `conflict`. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | 답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`. |
| `--model` | `string` |  |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--corpus` | `string` |  |  | 다음 중 하나 `law`, `admrule`, `ordinance`, `precedent` | 조문을 읽어 올 말뭉치. |
| `--skip-deleted` | `boolean` |  |  | 켜고 끄는 스위치 | 삭제된 조문을 제외합니다. |
| `--think` | `string` |  |  | 다음 중 하나 `on`, `off` | 모델의 사고(thinking) 모드를 켜거나 끕니다. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--shard` | `string` |  |  | 자유 입력 (text) | 문서 목록을 n등분한 i번째 조각만 처리합니다. i/n으로 적습니다(서버 여럿에 나눌 때). |
| `--llm-host` | `string` |  |  | 자유 입력 (text) | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다. |
| `--num-ctx` | `integer` |  |  | 자유 입력 (number) | 모든 요청에 쓰는 고정 문맥 크기입니다. 기본값은 문서마다 가장 긴 프롬프트에 출력 몫을 더해 16k, 32k, 64k로 올린 값입니다. |
| `--max-tokens` | `integer` |  |  | 자유 입력 (number) | 답변의 최대 토큰 수입니다(생각이 끝없이 이어지는 것을 막습니다). |
| `--dry-run` | `boolean` |  |  | 켜고 끄는 스위치 | 모델을 부르지 않고 프롬프트를 llm/_dry/에 쓴 뒤 멈춥니다. 모델과 키가 필요 없습니다. |
| `--ping` | `boolean` |  |  | 켜고 끄는 스위치 | 서버 연결과 모델 목록만 확인하고 멈춥니다. |
| `--review-list` | `boolean` |  |  | 켜고 끄는 스위치 | `refcheck`: 저장된 답의 검토 후보 목록(llm/refcheck/review_list.csv)을 쓰고 끝냅니다. 모델과 키가 필요 없습니다. |
| `--sort` | `string` |  |  | 다음 중 하나 `p`, `margin` | 검토 후보 목록의 순서. `p`: 첫째 선택의 확률이 높은 것부터, `margin`: p1 - p2 가 작은 것부터. 확률은 순서일 뿐 보정된 값이 아닙니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | 실행을 이 조문으로 제한합니다. L<uid>.A<n> 형식이며, --law가 하나면 A<n>도 됩니다. |
| `--base-run` | `string` |  |  | `runs`에서 | 범위 밖의 기록은 이 실행의 것을 유지합니다 (부분 실행을 여기에 합칩니다). |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-fetch` { #llm-batch-fetch }

배치 결과 원본 내려받기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`

<a href="../command-flow/#llm.batch-fetch">명령 흐름</a>

배치 결과 원본 내려받기. 앞선 실행의 산출물을 읽습니다: `batch_state` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `batch_results`.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-fetch
lawlean-cli llm batch-fetch --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-fetch-all` { #llm-batch-fetch-all }

기록된 모든 배치의 결과 내려받기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `io`

<a href="../command-flow/#llm.batch-fetch-all">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-fetch-all
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | 이 실행 디렉터리를 씁니다 |
| `--new` | `boolean` | `false` |  | 켜고 끄는 스위치 | 새 실행 디렉터리에서 시작합니다 |
| `--since` | `string` |  |  | 자유 입력 (date) | 이 날짜 이후의 항목만. YYYY-MM-DD 형식. |
| `--workers` | `integer` | `4` |  | 자유 입력 (number) | 병렬 내려받기 수 (기본 4) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-list` { #llm-batch-list }

로컬 기록에 있는 Anthropic 배치 목록

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.batch-list">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-list
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--since` | `string` |  |  | 자유 입력 (date) | 이 시점 이후에 만든 것 (ISO 날짜 또는 시각) |
| `--json` | `boolean` | `false` |  | 켜고 끄는 스위치 | 배치를 JSON으로 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-map` { #llm-batch-map }

내려받은 배치 결과를 조문에 대응시키고 재검증

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#llm.batch-map">명령 흐름</a>

내려받은 배치 결과를 조문에 대응시키고 재검증. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `batch_mapping`.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-map
lawlean-cli llm batch-map --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--from-run` | `string` |  |  | `runs`에서 | batches/가 있는 out/runs 아래 디렉터리. 기본: 결과가 있는 가장 최근 batch-recover 실행 |
| `--judge-workers` | `integer` |  |  | 자유 입력 (number) | 재검증 프로세스 수 (0 = CPU 수) |
| `--data` | `string` |  |  | `data_dirs`에서 | 배치 기록이 가리키는 데이터 디렉터리입니다. |
| `--config` | `string` |  |  | 자유 입력 (path) | 배치 계획기의 설정 파일입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-plan` { #llm-batch-plan }

배치 결과를 조문에 되돌려 대응시키는 계획 세우기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.batch-plan">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-plan --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | 이 실행 디렉터리를 씁니다 |
| `--new` | `boolean` | `false` |  | 켜고 끄는 스위치 | 새 실행 디렉터리에서 시작합니다 |
| `--out` | `path` |  | 예 | 자유 입력 (path) | 01–02단계 산출물 (laws.jsonl, edges.jsonl …) |
| `--data` | `path` |  |  | `data_dirs`에서 | 말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더). |
| `--config` | `path` |  |  | 자유 입력 (path) | 배치 계획기의 설정 파일 경로. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm batch-stats` { #llm-batch-stats }

배치 실행의 토큰과 비용 통계

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#llm.batch-stats">명령 흐름</a>

배치 실행의 토큰과 비용 통계. 앞선 실행의 산출물을 읽습니다: `batch_results`, `batch_state`, `sym_answers`, `sym_plan` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `batch_stats`.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm batch-stats
lawlean-cli llm batch-stats --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--top` | `integer` |  |  | 자유 입력 (number) | 비용이 큰 순서로 나열할 조문 수. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm bench-diag` { #llm-bench-diag }

벤치마크 원본 파일 하나의 슬롯별 축 점수가 낮은 이유 설명

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.bench-diag">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm bench-diag <RAW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `raw` (위치 인자) | `path` |  | 예 | 자유 입력 (path) | 살펴볼 벤치마크 원본 파일. |
| `--gold` | `path` |  |  | 자유 입력 (path) | 견줄 정답 파일. |
| `--examples` | `integer` | `15` |  | 자유 입력 (number) | 보고서에서 발견 사항마다 남길 예시 행 수. |
| `--axis` | `string` |  |  | 자유 입력 (text) | 이 축이 틀린 경우의 예시만 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm bench-llm` { #llm-bench-llm }

동시 요청 수와 사고 모드별 모델 서버의 처리량과 정확도

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

<a href="../command-flow/#llm.bench-llm">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm bench-llm --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 파일럿 법령 (기본: 개인정보 보호법) |
| `--task` | `string` | `ir` |  | 다음 중 하나 `classify`, `ir`, `refcheck`, `holding` | 모델에게 시킬 작업. 선택지에 이 명령의 작업이 나옵니다. |
| `--workers` | `string` |  |  | 자유 입력 (text) | 쉼표로 여러 값 (기본: --backends JSON 의 workers, 없으면 1,2,4,8) |
| `--think` | `string` | `off,on` |  | 자유 입력 (text) | off,on 중 하나 또는 둘 |
| `--n` | `integer` | `48` |  | 자유 입력 (number) | 설정마다 보내는 요청 수. 마지막 구간이 결과를 좌우하지 않도록 가장 큰 작업자 수의 4배까지 늘어납니다. |
| `--no-repeat` | `boolean` | `false` |  | 켜고 끄는 스위치 | 첫 설정을 다시 실행하지 않습니다. 이 반복은 실행마다 생기는 잡음을 재는 용도입니다. |
| `--warmup` | `integer` | `1` |  | 자유 입력 (number) | 측정 전에 미리 보낼 요청 수. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--model` | `string` |  |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | 답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다. |
| `--max-tokens` | `integer` |  |  | 자유 입력 (number) | 모델 답변 하나의 최대 토큰 수. |
| `--num-ctx` | `integer` |  |  | 자유 입력 (number) | 고정 num_ctx (기본: 표본에서 가장 긴 프롬프트에 여유를 더해 구간으로 맞춤) |
| `--gold` | `path` |  |  | 자유 입력 (path) | 사람이 고친 정답 jsonl (labeled=true인 줄만 채점). 기본은 gold/<task>.jsonl. |
| `--gold-only` | `boolean` | `false` |  | 켜고 끄는 스위치 | 정답이 붙은 조문만 보냅니다 (정답 파일의 모든 법령. --law와 --n은 무시). 실행 사이의 정답 점수를 견줄 수 있게 합니다. |
| `--make-gold` | `boolean` | `false` |  | 켜고 끄는 스위치 | 답에서 정답 파일을 만들어 씁니다. |
| `--corpus-jobs` | `integer` | `0` |  | 자유 입력 (number) | 전체 코퍼스 요청 수 (예상 소요 시간 계산용, 0 이면 units 에서 조 수를 셈) |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--no-log` | `boolean` | `false` |  | 켜고 끄는 스위치 | 로그 파일 out/bench/bench_<stamp>.log를 쓰지 않습니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm decider` { #llm-decider }

판단용 모델에게 묻는 간단한 선택 질문

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

<a href="../command-flow/#llm.decider">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm decider --units <UNITS>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--units` | `path` |  | 예 | `runs`에서 | 01_enumerate 산출물 (units.jsonl) |
| `--lean-run` | `path` |  |  | `runs`에서 | lean_emit 실행 (laws/*/lean/pure.lean, index.json) |
| `--sym-run` | `path` |  |  | `sym_runs`에서 | 13_sym_run 디렉터리 (answers.jsonl) |
| `--questions` | `string` | `faithful,norm_kind` |  | 자유 입력 (path) | 물어볼 질문이 든 파일. |
| `--model` | `string` | `perplexity/pplx-decider-v1.3:free` |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--url` | `string` | `https://openrouter.ai/api/alpha/decisions` |  | 자유 입력 (text) | 모델 서비스 주소. 비우면 기본 주소를 씁니다. |
| `--rpm` | `integer` | `20` |  | 자유 입력 (number) | 분당 최대 요청 수. |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | 새 요청을 최대 N개까지만 보냅니다 |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | 할 일만 보여 주고 멈춥니다. 요청도 쓰기도 하지 않습니다. |
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | 이 실행을 이어서 합니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-compare` { #llm-ir-batch-compare }

기존 답과 재실행 답 비교: 종류별 변화, 건너뜀, 효과, 시드 표본

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-compare">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-compare --run-dir <RUN_DIR> --stored <STORED>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--stored` | `path` |  | 예 | 자유 입력 (path) | 저장된 실행의 채택된 답 (JSONL, .gz) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-init` { #llm-ir-batch-init }

sym 일괄 재실행 준비: 모델, 프롬프트, 가격, 두 차례분을 고정

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-init">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-init --run-dir <RUN_DIR> --graph <GRAPH> --plan <PLAN> --tranche1 <TRANCHE1>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--graph` | `path` |  | 예 | `runs`에서 | 그래프 실행 (laws.jsonl, parsed/, edges.jsonl) |
| `--plan` | `path` |  | 예 | 자유 입력 (path) | 저장된 sym 실행의 plan.tsv |
| `--tranche1` | `path` |  | 예 | 자유 입력 (path) | article 열이 있는 TSV (1차분) |
| `--config` | `path` |  |  | 자유 입력 (path) | 배치 계획기의 설정 파일 경로. |
| `--alts` | `boolean` | `false` |  | 켜고 끄는 스위치 | 프롬프트에 다른 해석 부분을 더함 |
| `--owner-approved-review` | `boolean` | `false` |  | 켜고 끄는 스위치 | 검사를 통과하지 못한 판의 검토용 묶음을 만듭니다(소유자의 지시가 있을 때만). |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-measure` { #llm-ir-batch-measure }

아무것도 보내지 않고 sym 재실행의 모든 요청을 만들어 크기를 잼

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-measure">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-measure --run-dir <RUN_DIR>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-report` { #llm-ir-batch-report }

sym 재실행의 실제 토큰·비용·품질과 전체 추정

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-report">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-report --run-dir <RUN_DIR>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-resolve` { #llm-ir-batch-resolve }

중단된 배치 제출이 서버에 닿았는지 지정

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-resolve">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-resolve --run-dir <RUN_DIR> --part <PART>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--part` | `string` |  | 예 | 자유 입력 (text) | 중단된 묶음 (예: part-0003) |
| `--batch-id` | `string` |  |  | 자유 입력 (text) | 배치가 있음: 그 ID |
| `--not-sent` | `boolean` | `false` |  | 켜고 끄는 스위치 | 배치가 만들어지지 않음: 묶음을 다시 보냄 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-run` { #llm-ir-batch-run }

sym 재실행의 한 차례분을 보내고 받음. 승인 플래그 없이는 보내지 않음

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

<a href="../command-flow/#llm.ir-batch-run">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-run --run-dir <RUN_DIR>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 실행 디렉터리 (두 차례분 공통) |
| `--tranche` | `integer` | `1` |  | 다음 중 하나 `1`, `2` | 1: 지정한 조문, 2: 나머지 |
| `--max-usd` | `number` |  |  | 자유 입력 (number) | 실행 디렉터리 전체의 비용 상한(달러). 선택, 기본값 없음 |
| `--owner-approved-submit` | `boolean` | `false` |  | 켜고 끄는 스위치 | 배치를 보냄 (소유자가 말한 때에만) |
| `--owner-approved-review` | `boolean` | `false` |  | 켜고 끄는 스위치 | 검토용 묶음을 실행합니다. 답은 아직 읽지 않은 검토 후보로 표시합니다(소유자의 지시가 있을 때만). |
| `--poll` | `number` | `60.0` |  | 자유 입력 (number) | 상태 확인 간격(초) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-score` { #llm-ir-batch-score }

채운 판정과 실행 수치를 답을 보기 전에 정한 기준과 비교해 셈 (검토 후보)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-score">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-score --run-dir <RUN_DIR> --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 배치 실행 디렉터리 |
| `--out` | `path` |  | 예 | 자유 입력 (path) | 판독표, 판정, 집계를 두는 디렉터리 |
| `--plan-articles` | `integer` | `82866` |  | 자유 입력 (number) | 전체 계획의 조문 수 (남은 분의 비용 추정) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ir-batch-sheet` { #llm-ir-batch-sheet }

sym 배치의 답으로 눈가림 판독표 두 벌을 만듦. 일부 조문은 양쪽에 넣음 (모델 호출 없음)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#llm.ir-batch-sheet">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ir-batch-sheet --run-dir <RUN_DIR> --out <OUT> --list <LIST>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--run-dir` | `path` |  | 예 | 자유 입력 (path) | 배치 실행 디렉터리 |
| `--out` | `path` |  | 예 | 자유 입력 (path) | 판독표, 판정, 집계를 두는 디렉터리 |
| `--recheck-dir` | `path` |  |  | 자유 입력 (path) | 같은 목록의 재점검 실행: 두 판을 읽는 읽기표 세 장을 만든다 |
| `--list` | `path` |  | 예 | 자유 입력 (path) | article 열이 있는 TSV: 읽을 조문 |
| `--seed` | `string` | `ir-p8-tranche1` |  | 자유 입력 (text) | 순서, 나누기, 공통 조문을 정하는 시드 |
| `--shared` | `integer` | `20` |  | 자유 입력 (number) | 두 판독표에 모두 넣는 조문 수 |
| `--sanction-rows` | `integer` | `0` |  | 자유 입력 (number) | 제재 읽기표만 만든다(sym/p9, 기준 D): 목록에 있는 조문의 제재 행을 이 수까지 담는다 |
| `--new-run` | `path` |  |  | 자유 입력 (path) | 같은 목록에 대한 다른 프롬프트 판의 첫 실행 |
| `--new-reask` | `path` |  |  | 자유 입력 (path) | 그 판에서 빠진 자리만 다시 묻는 실행 (`sym/p11`) |
| `--new-recheck` | `path` |  |  | 자유 입력 (path) | 그 판의 재점검 실행 |
| `--audit` | `boolean` | `false` |  | 켜고 끄는 스위치 | 판정을 채운 뒤: 옮겼다고 답한 말 조각의 읽기표 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm ladder` { #llm-ladder }

사다리 실행기: 작은 로컬 표본, 이어서 Haiku 동기, 이어서 배치

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

<a href="../command-flow/#llm.ladder">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm ladder --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` | `path` |  | 예 | 자유 입력 (path) | 01–02단계 산출물 |
| `--data` | `path` |  |  | `data_dirs`에서 | 말뭉치가 있는 데이터 디렉터리 (기본: 작업 공간의 data 폴더). |
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--run-dir` | `path` |  |  | 자유 입력 (path) | 이 사다리(ladder) 실행을 이어서 합니다 |
| `--plan-file` | `path` |  |  | 자유 입력 (path) | 계획을 새로 만들지 않고 이 plan.tsv에서 표본을 뽑습니다 |
| `--kinds` | `string` | `법률,헌법` |  | 자유 입력 (text) | 포함할 조항 종류. 쉼표로 구분. |
| `--nemotron-n` | `integer` | `10` |  | 자유 입력 (number) | nemotron 단계의 조문 수 (0 = 계획 전체) |
| `--haiku-n` | `integer` | `30` |  | 자유 입력 (number) | haiku-sync 단계의 조문 수 (0 = 계획 전체) |
| `--batch-n` | `integer` | `500` |  | 자유 입력 (number) | 배치 단계의 조문 수 (0 = 계획 전체) |
| `--nemotron-backend` | `string` | `openrouter` |  | 다음 중 하나 `ollama`, `openai`, `openrouter` | 소형 모델 단계의 백엔드. |
| `--nemotron-model` | `string` |  |  | `models`에서 | 소형 모델 단계의 모델. |
| `--nemotron-host` | `string` |  |  | 자유 입력 (text) | 소형 모델 단계의 서버 주소. |
| `--haiku-model` | `string` | `claude-haiku-5-5` |  | `models`에서 | 동기 Haiku 단계에서 답하는 모델. |
| `--budget-usd` | `number` | `0` |  | 자유 입력 (number) | 모델 호출의 예상 비용이 이 미국 달러 금액을 넘기 전에 멈춥니다. |
| `--no-per-law --per-law` | `string` | `true` |  | 자유 입력 (text) | 법령을 하나씩 실행해 실패가 그 법령 안에 머물게 합니다. |
| `--no-candidates --candidates` | `string` | `true` |  | 자유 입력 (text) | 후보 조문을 표본에 포함합니다. |
| `--min-validation` | `number` |  |  | 자유 입력 (number) | 모든 단계의 기준(gate)을 이 값으로 바꿉니다 |
| `--min-grounding` | `number` |  |  | 자유 입력 (number) | 답이 통과하려면 근거가 확인된 술어가 차지해야 하는 최소 비율. |
| `--skip` (반복 가능) | `string` |  |  | 다음 중 하나 `nemotron`, `haiku-sync`, `batch` | 제외할 단계. |
| `--redo` (반복 가능) | `string` |  |  | 다음 중 하나 `nemotron`, `haiku-sync`, `batch` | 결과가 이미 있어도 다시 실행할 단계. |
| `--submit-batch` | `boolean` | `false` |  | 켜고 끄는 스위치 | 배치 단계를 실제로 제출합니다 |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | 각 단계의 첫 요청만 씁니다. 네트워크를 쓰지 않습니다 |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm sym-axes` { #llm-sym-axes }

직접 목적어와 규율 대상 채워 넣기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

<a href="../command-flow/#llm.sym-axes">명령 흐름</a>

직접 목적어와 규율 대상 채워 넣기. 앞선 실행의 산출물을 읽습니다: `edges`, `laws`, `parsed_docs`, `sym_answers` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `sym_axes`. 모델을 호출하며 비용이 들 수 있어 확인(--yes)을 요구합니다.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm sym-axes
lawlean-cli llm sym-axes --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | 답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`. |
| `--model` | `string` |  |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--llm-host` | `string` |  |  | 자유 입력 (text) | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | 실행을 이 조문으로 제한합니다. L<uid>.A<n> 형식이며, --law가 하나면 A<n>도 됩니다. |
| `--base-run` | `string` |  |  | `runs`에서 | 범위 밖의 기록은 이 실행의 것을 유지합니다 (부분 실행을 여기에 합칩니다). |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm sym-compare` { #llm-sym-compare }

sym 실행 비교

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#llm.sym-compare">명령 흐름</a>

sym 실행 비교. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `parsed_docs`, `sym_answers`, `term_uses`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `sym_report`.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm sym-compare
lawlean-cli llm sym-compare --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm sym-merge` { #llm-sym-merge }

조문마다 한 행으로 sym 답 합치기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#llm.sym-merge">명령 흐름</a>

조문마다 한 행으로 sym 답 합치기. 앞선 실행의 산출물을 읽습니다: `sym_answers` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `sym_merged`.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm sym-merge
lawlean-cli llm sym-merge --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--all-tries` | `boolean` |  |  | 켜고 끄는 스위치 | 채택된 시도만이 아니라 조문의 모든 시도를 남깁니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm sym-run` { #llm-sym-run }

LLM으로 만드는 심볼릭 IR

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `llm`

<a href="../command-flow/#llm.sym-run">명령 흐름</a>

LLM으로 만드는 심볼릭 IR. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `parsed_docs`, `term_uses`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `sym_answers`, `sym_plan`, `sym_report`. 모델을 호출하며 비용이 들 수 있어 확인(--yes)을 요구합니다.

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_FIXED`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm sym-run
lawlean-cli llm sym-run --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | 답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`. |
| `--model` | `string` |  |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--scope` | `string` |  |  | 다음 중 하나 `cited`, `all` | 포함할 조문: cited(다른 조항이 인용하는 조문만) 또는 all. |
| `--kinds` | `string` |  |  | 자유 입력 (text) | 포함할 조항 종류. |
| `--max-articles` | `integer` |  |  | 자유 입력 (number) | 이 개수만큼 조문을 처리하면 멈춥니다. |
| `--retries` | `integer` |  |  | 자유 입력 (number) | 검증에 실패한 답을 오류와 함께 몇 번 다시 물을지. |
| `--budget-usd` | `number` |  |  | 자유 입력 (number) | 모델 호출의 예상 비용이 이 미국 달러 금액을 넘기 전에 멈춥니다. |
| `--sync` | `boolean` |  |  | 켜고 끄는 스위치 | 배치 인터페이스 대신 동기 방식으로, 한 번에 요청 하나씩 묻습니다. |
| `--per-law` | `boolean` |  |  | 켜고 끄는 스위치 | 법령을 하나씩 실행해 실패가 그 법령 안에 머물게 합니다. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--upload-workers` | `integer` |  |  | 자유 입력 (number) | 배치를 올리는 동시 작업 수입니다(Anthropic은 항상 1). |
| `--retry-failed` | `boolean` |  |  | 켜고 끄는 스위치 | 이어서 돌릴 때 실패로 끝난 조문도 다시 요청합니다(계획 순서대로, 새 조문과 함께). |
| `--only-failed` | `boolean` |  |  | 켜고 끄는 스위치 | 실패로 끝난 조문만 다시 돌리고 멈춥니다. |
| `--recheck` | `boolean` |  |  | 켜고 끄는 스위치 | 모델을 부르지 않고 실패한 조문의 마지막 답을 지금 파서(자동 보정 포함)로 다시 검사해 통과하면 수락합니다. |
| `--num-ctx` | `integer` |  |  | 자유 입력 (number) | Ollama 문맥 크기이며 실행 내내 고정합니다(기본 32768). 들어가지 않는 조문은 too_long으로 기록합니다. |
| `--batch-poll` | `integer` |  |  | 자유 입력 (number) | 배치 상태를 확인하는 간격(초)입니다. |
| `--est-out` | `integer` |  |  | 자유 입력 (number) | 비용 추정에 쓰는 조문당 출력 토큰 수입니다. |
| `--hours` | `number` |  |  | 자유 입력 (number) | 이 시간이 지나면 새 조문을 시작하지 않습니다(0이면 제한 없음). |
| `--rate` | `number` |  |  | 자유 입력 (number) | 계획에 쓰는 처리량 가정입니다(분당 조문 수, 재시도 포함). |
| `--per-base` | `integer` |  |  | 자유 입력 (number) | 기본 6법 각각에서 가져올, 인용을 많이 받은 상위 조문 수입니다. |
| `--per-hub` | `integer` |  |  | 자유 입력 (number) | 허브 법령 각각에서 가져올, 인용을 많이 받은 상위 조문 수입니다. |
| `--exclude-kinds` | `string` |  |  | 자유 입력 (text) | 제외할 법령 종류입니다. 쉼표로 구분합니다(예: 법률,헌법을 빼면 시행령, 시행규칙 등 나머지를 대상으로 합니다). |
| `--seed-from` | `string` |  |  | 자유 입력 (text) | 다른 실행의 이름을 쉼표로 구분해 적습니다. 거기서 끝난 조문은 건너뛰고 수락된 어휘를 법령 그룹에 미리 넣습니다. |
| `--batch-chunk` | `integer` |  |  | 자유 입력 (number) | 배치 하나에 넣을 요청 수입니다. 준비되는 대로 이만큼씩 올립니다(기본 2000). |
| `--judge-workers` | `integer` |  |  | 자유 입력 (number) | 배치 요청 준비, 답 검사, recheck를 하는 프로세스 수입니다(0이면 CPU 수). |
| `--think` | `string` |  |  | 다음 중 하나 `on`, `off` | 모델의 생각 단계를 켜거나 끕니다. 기본값은 스크립트가 정합니다. |
| `--plan-only` | `boolean` |  |  | 켜고 끄는 스위치 | 조문 계획만 쓰고 멈춥니다. 모델을 부르지 않습니다. |
| `--llm-host` | `string` |  |  | 자유 입력 (text) | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다. |
| `--batch-min` | `integer` |  |  | 자유 입력 (number) | per_law에서 작은 법령을 묶습니다. 요청이 이만큼 모이기 전에는 법령이 바뀌어도 올리지 않습니다. |
| `--candidates` | `boolean` |  |  | 켜고 끄는 스위치 | 후보 제한 조립입니다. 절과 조사 후보를 packet에 넣고, 주체, 대상, 객체는 후보 id만 쓸 수 있습니다. |
| `--plan-file` | `string` |  |  | 자유 입력 (path) | 계획을 만들지 않고 이 plan.tsv(조문, 법령, 그룹)를 씁니다. |
| `--dump-requests` | `string` |  |  | 자유 입력 (text) | 첫 회차 요청을 이 JSONL 파일에 쓰고 멈춥니다. 네트워크와 키가 필요 없습니다. |
| `--label-hints` | `string` |  |  | 자유 입력 (text) | 주석 저장소(annot_import 실행 또는 records.jsonl)를 지정합니다. 조문의 절 라벨을 프롬프트에 더하며, 모델이 달리 답할 수 있는 새 프롬프트 판입니다. 기본은 꺼짐. |
| `--label-table` | `string` |  |  | 자유 입력 (text) | 라벨 힌트에 쓰는 읽기 표를 지정합니다(기본값 vocab/readings.tsv). |
| `--label-drafts` | `boolean` |  |  | 켜고 끄는 스위치 | 라벨 힌트에서 읽기 표의 초안 행도 사용합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--article` (반복 가능) | `string` |  |  | 자유 입력 (text) | 실행을 이 조문으로 제한합니다. L<uid>.A<n> 형식이며, --law가 하나면 A<n>도 됩니다. |
| `--base-run` | `string` |  |  | `runs`에서 | 범위 밖의 기록은 이 실행의 것을 유지합니다 (부분 실행을 여기에 합칩니다). |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `llm sym-trial` { #llm-sym-trial }

시험: 로컬 모델이 몇몇 조문의 심볼릭 IR을 쓸 수 있는지

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `llm`

<a href="../command-flow/#llm.sym-trial">명령 흐름</a>

환경 변수: `ANTHROPIC_API_KEY`, `LAWLEAN_BACKEND`, `LAWLEAN_BACKENDS`, `LAWLEAN_EFFORT`, `LAWLEAN_KEEP_ALIVE`, `LAWLEAN_LANG_RETRY`, `LAWLEAN_LOGPROBS`, `LAWLEAN_MAX_TOKENS`, `LAWLEAN_MODEL`, `LAWLEAN_NUM_CTX`, `LAWLEAN_NUM_CTX_MIN`, `LAWLEAN_OPENROUTER_PROVIDER`, `LAWLEAN_OUT_RESERVE`, `LAWLEAN_POOL_USAGE`, `LAWLEAN_SECRETS_FILE`, `LAWLEAN_SEED`, `LAWLEAN_TIMEOUT`, `NVIDIA_API_KEY`, `OLLAMA_HOST`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `OPENROUTER_HOST`

**예시**

```bash
lawlean-cli llm sym-trial --out <OUT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--out` (공통) | `path` |  | 예 | 자유 입력 (path) | 결과를 쓸 디렉터리. 파이프라인 스크립트에서는 입력을 읽는 곳이기도 합니다. |
| `--law` (공통) | `string` | `개인정보 보호법` |  | `laws`에서 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--articles` | `string` |  |  | 자유 입력 (text) | 조문 목록 (A15,A34,…). 없으면 정답지의 이 법 조문에서 --n 개 |
| `--n` | `integer` | `12` |  | 자유 입력 (number) | 시도할 조문 수. |
| `--retries` | `integer` | `2` |  | 자유 입력 (number) | 파서 오류 시 다시 묻는 횟수 |
| `--lexicon` | `path` |  |  | 자유 입력 (path) | 시작 어휘 (sym 파일의 vocab) |
| `--think` | `string` | `off` |  | 다음 중 하나 `on`, `off` | 모델의 사고(thinking) 모드를 켜거나 끕니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--model` | `string` |  |  | `models`에서 | 모델 이름. 선택지에 단가가 있는 모델, 이전 실행에서 쓴 모델, 로컬 모델 파일이 나옵니다. |
| `--backend` | `string` |  |  | 다음 중 하나 `ollama`, `openai`, `openrouter`, `anthropic` | 답하는 모델 백엔드: `ollama`, `openai`(OpenAI 호환 서버), `openrouter`, `anthropic`. |
| `--backends` | `string` |  |  | `backend_profiles`에서 | 설정 파일의 백엔드 구역 이름 ([backends.<name>]). 백엔드와 접속 주소를 함께 정합니다. |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--yes` | `boolean` |  |  | 켜고 끄는 스위치 | 이 명령이 모델을 호출하며 비용이 들 수 있음을 확인합니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
