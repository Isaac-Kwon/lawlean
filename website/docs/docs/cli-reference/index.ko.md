# 명령 레퍼런스

`lawlean-cli schema --json`(`lawlean.cli-schema/v1`)에서 생성한 `lawlean-cli`의 모든 명령입니다. 그룹 9개, 명령 213개, 옵션 2632개를 담고 있습니다. 명령줄이 어떻게 만들어지는지는 [대화형 설명기](explorer.md)에서, 명령이 무엇을 읽고 쓰는지는 [명령 흐름](command-flow.md)에서 볼 수 있습니다.

| 그룹 | 명령 | 요약 |
|---|---|---|
| [`collection`](collection.md) | 11 | 입력을 모으고 열거합니다: 말뭉치, law.go.kr 공개 API 응답, 법원 결정. |
| [`graph`](graph.md) | 11 | 법령, 조문, 용어의 참조 그래프. 그래프 비교와 보기. |
| [`analysis`](analysis.md) | 131 | 말뭉치와 그래프에 대한 규칙 기반 분석. |
| [`llm`](llm.md) | 16 | 모델 작업: 조문별 분석, 심볼릭 IR, 배치, 벤치마크. |
| [`quality`](quality.md) | 13 | 답과 참조의 점검. |
| [`lean`](lean.md) | 10 | Lean 생성, 컴파일, 검증. |
| [`export`](export.md) | 9 | 데이터 공개: 내보내기 트리, 릴리스 묶음, 질의 카탈로그. |
| [`ml`](ml.md) | 9 | lawlean-ml의 전용 모델 (선택 설치 패키지). |
| [`pipeline`](pipeline.md) | 3 | 여러 단계를 순서대로 이어 실행하는 묶음. |

*공통*으로 표시한 옵션은 이를 가진 모든 명령에서 똑같이 동작합니다. 이름, 플래그, 타입, 도움말이 같은 옵션이 3개 이상의 그룹에 걸쳐 명령 8개 이상에 있는 경우입니다 (`common-options.json`: 옵션 15개).

## 환경 변수

lawlean이 읽는 모든 환경 변수입니다. 키는 비밀값이라 어디에도 값을 보여 주거나 남기지 않습니다. `lawlean-cli env`는 현재 값과 함께 이 표를 출력합니다. 범위: `user`는 사람이 직접 정하는 값, `system`은 운영체제나 터미널이 설정하는 값, `internal`은 lawlean이 하위 프로세스에 설정하는 값, `dev`는 테스트와 개발 도구만 읽는 값입니다.

| 변수 | 범위 | 타입 | 기본값 | 설명 | 설정하지 않으면 | 명령 |
|---|---|---|---|---|---|---|
| `ANTHROPIC_API_KEY` | user | `string` | 비밀값 | Anthropic 백엔드의 API 키 (또는 `ant auth login`으로 로그인). | `ant auth login`의 로그인을 씁니다. | 17 |
| `LAWGO_OC` | user | `string` | 비밀값 | law.go.kr 공개 API의 OC 키. | 공개 API를 호출하는 명령은 안내 문구와 함께 멈춥니다. | 5 |
| `LAWLEAN_BACKEND` | user | `ollama | openai | openrouter | anthropic` | `ollama` | 모델 백엔드. | ollama를 씁니다. | 17 |
| `LAWLEAN_BACKENDS` | user | `path` |  | 백엔드 풀 설정 파일 (한도가 각각 다른 여러 접속 지점). | 백엔드 하나를 씁니다. | 17 |
| `LAWLEAN_CC_STATUS` | user | `path` |  | Lean 머리말에 `-- court:` 줄로 넣을 헌법재판소 결정 표시가 든 cc_status.jsonl. | court 줄을 쓰지 않습니다. | 19 |
| `LAWLEAN_DATA` | user | `path` |  | 말뭉치(legalize-kr, admrule-kr, ordinance-kr)가 있는 디렉터리. | <작업 공간>/data를 씁니다 (또는 lawlean.toml의 경로). | 전체 |
| `LAWLEAN_DESKTOP` | user | `path` |  | lawlean-gui가 시작할 lawlean-desktop 체크아웃. | 체크아웃 옆의 lawlean-desktop을 씁니다. | 없음 (진입점) |
| `LAWLEAN_EFFORT` | user | `string` |  | Anthropic 백엔드의 추론 강도. | 모델의 기본값을 씁니다. | 17 |
| `LAWLEAN_GUI_BIN` | user | `path` |  | lawlean-gui가 쓸 패키지된 데스크톱 빌드 실행 파일. | 설치된 빌드나 뷰어 체크아웃을 씁니다. | 없음 (진입점) |
| `LAWLEAN_HOST` | user | `string` |  | 원격 호스트의 별칭(hosts.local.toml). 데몬을 쓰는 명령이 SSH로 그 호스트의 데몬에 갑니다. `local`은 이 컴퓨터입니다. | 이 컴퓨터의 데몬을 씁니다. | 없음 (진입점) |
| `LAWLEAN_KEEP_ALIVE` | user | `string` | `30m` | ollama가 모델을 메모리에 두는 시간. | 30m을 씁니다. | 17 |
| `LAWLEAN_LANG` | user | `ko | en` |  | 터미널 UI 대시보드의 언어: ko 또는 en. | 로케일(LC_ALL, LC_MESSAGES, LANG)로 정합니다. 한국어면 ko, 아니면 en. | 없음 (진입점) |
| `LAWLEAN_LANG_RETRY` | user | `integer` | `1` | 엉뚱한 언어로 온 답을 다시 묻는 횟수. | 1을 씁니다. | 17 |
| `LAWLEAN_LAWS` | user | `path` |  | Lean 머리말에 쓰는 법령 이름이 든 laws.jsonl. | 체크아웃이나 작업 공간에서 가장 가까운 out/을 찾아 씁니다. | 20 |
| `LAWLEAN_LOGPROBS` | user | `boolean` |  | 1이면 ollama에 로그 확률(라벨 신뢰도)을 요청합니다. | 요청하지 않습니다. | 17 |
| `LAWLEAN_MAX_TOKENS` | user | `integer` |  | 모델 답변 하나의 최대 토큰 수. | 컨텍스트에 남은 만큼(ollama) 또는 16000(anthropic)을 씁니다. | 17 |
| `LAWLEAN_ML_PATH` | user | `path` |  | lawlean-ml 체크아웃(선택 설치 ml 패키지) 디렉터리. | 체크아웃 옆에 lawlean-ml 폴더가 있으면 그것을 씁니다. | 9 |
| `LAWLEAN_MODEL` | user | `string` |  | 모델 이름. | ollama는 qwen4:latest, anthropic은 claude-haiku-5-5를 씁니다. | 17 |
| `LAWLEAN_NUM_CTX` | user | `integer` | `16384` | 컨텍스트 창 크기(토큰, ollama). | 16384를 씁니다. | 17 |
| `LAWLEAN_NUM_CTX_FIXED` | user | `integer` | `32768` | 심볼릭 IR 실행 내내 고정해 두는 컨텍스트 창 (모델을 다시 올리지 않게 함). | 32768을 씁니다. | `llm.sym-run` |
| `LAWLEAN_NUM_CTX_MAX` | user | `integer` | `65536` | 조문별 단계에서 문서 하나에 쓰는 컨텍스트의 상한. | 65536을 씁니다. | `llm.batch`, `pipeline.llm` |
| `LAWLEAN_NUM_CTX_MIN` | user | `integer` | `16384` | 가장 작은 컨텍스트 구간. 더 크게 필요하면 두 배씩 키웁니다 (ollama). | 16384를 씁니다. | 17 |
| `LAWLEAN_OPENROUTER_PROVIDER` | user | `json` |  | OpenRouter의 제공자 라우팅 (JSON 객체). | OpenRouter가 정합니다. | 17 |
| `LAWLEAN_OUT` | user | `path` |  | 실행 산출물을 두는 디렉터리. | <작업 공간>/out을 씁니다 (또는 lawlean.toml의 경로). | 전체 |
| `LAWLEAN_OUT_RESERVE` | user | `integer` |  | 답변을 위해 비워 두는 토큰 수. | 사고(thinking)를 켜면 8192, 끄면 3072를 씁니다. | 17 |
| `LAWLEAN_PIN_SLOTS` | user | `tuple | count | 0` | `tuple` | ir 답변의 슬롯을 스키마로 고정하는 방식. | tuple을 씁니다. | `llm.batch`, `pipeline.llm` |
| `LAWLEAN_POOL_USAGE` | user | `path` |  | 백엔드 풀이 일일 사용량을 기록하는 파일. | ~/.cache/lawlean/pool_usage.json을 씁니다. | 17 |
| `LAWLEAN_PRIVACY_DENYLIST` | user | `string` |  | 해석 내보내기가 호스트 자리표시자로 바꿀 호스트나 계정 이름(쉼표나 줄바꿈으로 구분). | 옵션과 파일로 준 이름, 이 컴퓨터의 호스트 이름과 사용자 이름만 바꿉니다. | `export.interp-index`, `export.interp-measure`, `export.interp-write` |
| `LAWLEAN_PRIVACY_DENYLIST_FILE` | user | `path` |  | 해석 내보내기에 쓸, 한 줄에 호스트나 계정 이름 하나를 적은 파일(`#`은 주석). | 작업 공간 위쪽 디렉터리에 privacy-denylist.local.txt가 있으면 그것을 씁니다. | `export.interp-index`, `export.interp-measure`, `export.interp-write` |
| `LAWLEAN_REPO` | user | `path` |  | 작업을 실행할 lawlean 체크아웃의 루트. | 설치된 패키지가 있는 디렉터리를 씁니다. | 전체 |
| `LAWLEAN_SECRETS_FILE` | user | `path` | `~/.lawlean/secrets.json` | API 키를 담은 JSON 파일 경로 (키와 같은 이름의 환경 변수가 있으면 그쪽이 우선합니다). | ~/.lawlean/secrets.json을 씁니다. | 17 |
| `LAWLEAN_SEED` | user | `integer` | `42` | 모델 표집의 시드. | 42를 씁니다. | 17 |
| `LAWLEAN_SETTINGS_FILE` | user | `path` | `~/.lawlean/settings.json` | 사용자 설정 파일(경로, 말뭉치, 백엔드, 프리셋, 기본값, 풀, 호스트) 경로. | ~/.lawlean/settings.json이 있으면 그 파일을 씁니다. | 전체 |
| `LAWLEAN_SSH` | user | `string` |  | 원격 호스트에 쓰는 ssh 프로그램과 앞쪽에 고정하는 인자(JSON 목록이나 명령줄). | PATH의 `ssh`를 씁니다. | 없음 (진입점) |
| `LAWLEAN_TIMEOUT` | user | `number` | `600` | 모델 요청 하나를 포기하기까지의 시간(초). | 600을 씁니다. | 17 |
| `LAWLEAN_TUI` | user | `boolean` | `1` | 0이면 전체 화면 대시보드 대신 일반 줄로 출력합니다. | 터미널에서는 대시보드를 보여 줍니다. | 전체 |
| `LAWLEAN_UNITS` | user | `path` |  | Lean 역번역에 쓰는 units.jsonl. | 명령이 안내 문구와 함께 멈춥니다. | `lean.backtranslate`, `lean.to-korean` |
| `LAWLEAN_USER_CONFIG` | user | `path` |  | 사용자 설정 파일 경로. | 사용자 설정 디렉터리의 config.toml을 씁니다. Windows는 %APPDATA%/lawlean/config.toml, macOS는 ~/Library/Application Support/lawlean/config.toml, 그 밖에는 $XDG_CONFIG_HOME/lawlean/config.toml 또는 ~/.config/lawlean/config.toml입니다 (이전 형식. LAWLEAN_SETTINGS_FILE 참고). | 전체 |
| `LAWLEAN_VERBOSE` | user | `integer` | `1` | 로그 줄의 자세한 정도 (0 조용히, 1 보통, 2 이상 더 자세히). | 1을 씁니다. | 전체 |
| `LAWLEAN_VIEWER` | user | `path` |  | 이전 구성: desktop/ 폴더에 셸이 있는 lawlean-viewer 체크아웃. | lawlean-desktop을 먼저 찾습니다. | 없음 (진입점) |
| `LAWLEAN_WORKERS_MAX` | user | `integer` |  | 실행 중인 작업에 + 키나 데몬 제어로 줄 수 있는 작업자의 최대 수. 기본값은 16, 백엔드 풀 용량, 작업이 지금 쓰는 작업자 수 중 가장 큰 값입니다. | 작업마다 계산합니다. | 전체 |
| `LAWLEAN_WORKSPACE` | user | `path` |  | 작업 공간 디렉터리 (data/, out/과 저장소들이 있는 폴더). | 현재 위치에서 위로 올라가며 처음 만나는, data/legalize-kr이 있는 디렉터리를 씁니다. | 전체 |
| `NO_COLOR` | user | `boolean` |  | 비어 있지 않은 값이면 색을 끕니다. | 색을 씁니다. | 전체 |
| `NVIDIA_API_KEY` | user | `string` | 비밀값 | NVIDIA API(OpenAI 호환)의 API 키. api_key_env로 이 이름을 지정한 pool 항목이 씁니다. | 이 이름을 지정한 pool 항목이 시작되지 않습니다. | 17 |
| `OLLAMA_HOST` | user | `string` |  | ollama 또는 OpenAI 호환 서버의 주소. | 이 컴퓨터의 서버를 씁니다 (ollama는 11434번, openai는 8000번 포트). | 17 |
| `OPENAI_API_KEY` | user | `string` | 비밀값 | OpenAI 호환 서버가 키를 요구할 때 쓰는 API 키. | 키를 보내지 않습니다. | 17 |
| `OPENROUTER_API_KEY` | user | `string` | 비밀값 | OpenRouter의 API 키. | openrouter 백엔드가 시작되지 않습니다. | 17 |
| `OPENROUTER_HOST` | user | `string` | `https://openrouter.ai/api` | OpenRouter API의 주소. | https://openrouter.ai/api를 씁니다. | 17 |
| `APPDATA` | system | `path` |  | Windows에서 사용자 설정 디렉터리의 기준 위치. | 대신 홈 디렉터리에서 설정을 찾습니다. | 전체 |
| `ConEmuANSI` | system | `string` |  | ConEmu가 ANSI를 이해하면 ON입니다. 유니코드 글리프를 고릅니다. | 콘솔 코드 페이지로 정합니다. | 전체 |
| `LAWLEAN_LAWGO_BASE` | dev | `string` |  | 모의 law.go.kr 서버 주소. 이 컴퓨터의 주소만 받습니다. | 실제 law.go.kr 주소를 씁니다. | 없음 (진입점) |
| `LAWLEAN_LIVE_HOST` | dev | `string` |  | 원격 전송을 실제로 확인하는 선택 시험에 쓸 호스트 별칭. | 그 시험을 건너뜁니다. | 없음 (진입점) |
| `LAWLEAN_PROGRESS` | internal | `path` |  | 작업이 진행 상황 파일을 쓰는 디렉터리. 실행기가 작업마다 설정합니다. | 진행 상황 파일을 쓰지 않습니다. | 전체 |
| `LAWLEAN_PROGRESS_PHASE` | internal | `string` |  | 작업의 하위 프로세스에 넘기는 단계 이름. lawlean이 설정합니다. | 단계 이름을 쓰지 않습니다. | 전체 |
| `LAWLEAN_PYTHON` | dev | `path` |  | 점검 스크립트와 문서 빌드가 쓸 파이썬 해석기. | 체크아웃의 .venv를 씁니다. | 없음 (진입점) |
| `LAWLEAN_READ_LOG` | internal | `path` |  | 도구 명령이 읽은 실행의 파일을 적는 곳. 실행기가 설정하고, 그 실행들을 매니페스트에 기록합니다. | 적지 않습니다. | 없음 (진입점) |
| `LOCALAPPDATA` | system | `path` |  | Windows가 사용자별 프로그램을 두는 곳. lawlean-gui가 설치된 빌드를 여기서 찾습니다. | 설치된 빌드를 찾지 않습니다. | 없음 (진입점) |
| `PYTHONPATH` | internal | `path` |  | 파이썬 모듈 검색 경로. lawlean은 체크아웃(ml 명령에서는 lawlean-ml도)을 앞에 둡니다. | lawlean이 더하는 경로만 씁니다. | 9 |
| `TERM` | system | `string` |  | 터미널 종류. dumb이면 대시보드를 끕니다. | 대시보드를 허용합니다. | 전체 |
| `TERM_PROGRAM` | system | `string` |  | 여러 터미널이 설정합니다. 유니코드 글리프를 고릅니다. | 콘솔 코드 페이지로 정합니다. | 전체 |
| `WT_SESSION` | system | `string` |  | Windows Terminal이 설정합니다. 유니코드 글리프를 고릅니다. | 콘솔 코드 페이지로 정합니다. | 전체 |
| `XDG_CONFIG_HOME` | system | `path` |  | 사용자 설정 디렉터리의 기준 위치 (Windows 제외). | ~/.config를 씁니다. | 전체 |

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
| `hosts` | Remote host aliases of hosts.local.toml in the workspace, with the compute profile of each (no machine names, no paths). `local` is this computer. |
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
| `workspace_repos` | Sibling repositories of the workspace that take exported files: lawlean-data and lawlean-lean. |
