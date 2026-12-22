# 수집 (collection)

입력을 모으고 열거합니다: 말뭉치, law.go.kr 공개 API 응답, 법원 결정.

| 명령 | 요약 |
|---|---|
| [`ccourt`](#collection-ccourt) | 헌법재판소 결정 |
| [`enumerate`](#collection-enumerate) | 법령과 단위(조, 항 등) 열거 |
| [`enumerate-ext`](#collection-enumerate-ext) | 행정규칙, 조례, 판례 열거 |
| [`inforce-convert`](#collection-inforce-convert) | 받은 시행 본문을 legalize-kr 형식 오버레이로 변환 |
| [`inforce-fetch`](#collection-inforce-fetch) | 기준일에 시행 중인 본문을 law.go.kr에서 받기 |
| [`inforce-list`](#collection-inforce-list) | 고정 본문이 시행 중이 아닌 법령의 기준일 시행 버전 목록 |
| [`lawgo-api`](#collection-lawgo-api) | law.go.kr 공개 API: 수집, 네트워크 구축, 대조, 응답 하나 가져오기, 비교 (모든 모드) |
| [`lawgo-build`](#collection-lawgo-build) | 수집한 law.go.kr 응답으로 만드는 법령 간 네트워크 |
| [`lawgo-collect`](#collection-lawgo-collect) | law.go.kr 공개 API 응답을 data/collection에 수집 |
| [`lawgo-collect-all`](#collection-lawgo-collect-all) | 판례를 뺀 law.go.kr 공개 API의 모든 대상 수집 |
| [`lawgo-reconcile`](#collection-lawgo-reconcile) | law.go.kr 네트워크와 참조 그래프를 대조 |

### `collection ccourt` { #collection-ccourt }

헌법재판소 결정

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

<a href="../command-flow/#collection.ccourt">명령 흐름</a>

헌법재판소 결정. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `ccourt`.

환경 변수: `LAWGO_OC`

**예시**

```bash
lawlean-cli collection ccourt
lawlean-cli collection ccourt --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--mode` | `string` | `import` |  | 다음 중 하나 `import`, `fetch` | 파일을 가져올지 서버에서 내려받을지. |
| `--file` | `string` |  |  | 자유 입력 (path) | 내려받는 대신 읽을 로컬 파일. |
| `--max-pages` | `integer` |  |  | 자유 입력 (number) | 결과 페이지를 이 개수만큼 받으면 멈춥니다. |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection enumerate` { #collection-enumerate }

법령과 단위(조, 항 등) 열거

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.enumerate">명령 흐름</a>

법령과 단위(조, 항 등) 열거. 쓰는 산출물: `enumerate_report`, `laws`, `parsed_docs`, `units`.

**예시**

```bash
lawlean-cli collection enumerate
lawlean-cli collection enumerate --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--only` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | kr/ 아래 디렉터리 이름 |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 법령 디렉터리를 파싱하는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 결과는 같습니다. |
| `--unit-dates` | `string` |  |  | 자유 입력 (text) | unit_dates.jsonl(조문별 공식 시행일)의 경로: 주면 각 단위에 선택 키 `in_force`와 `effective`를 넣습니다(선택, 없으면 units.jsonl은 그대로). |
| `--date` | `string` |  |  | 자유 입력 (text) | 조문 시행일을 견줄 기준일(YYYYMMDD, 기본값: 코퍼스 고정일). |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection enumerate-ext` { #collection-enumerate-ext }

행정규칙, 조례, 판례 열거

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.enumerate-ext">명령 흐름</a>

행정규칙, 조례, 판례 열거. 쓰는 산출물: `parsed_docs`.

**예시**

```bash
lawlean-cli collection enumerate-ext --corpus <CORPUS>
lawlean-cli collection enumerate-ext --corpus <CORPUS> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | 예 | 다음 중 하나 `admrule`, `ordinance`, `precedent` | 열거할 말뭉치: admrule(행정규칙), ordinance(조례), precedent(판례). |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection inforce-convert` { #collection-inforce-convert }

받은 시행 본문을 legalize-kr 형식 오버레이로 변환

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.inforce-convert">명령 흐름</a>

받은 시행 본문을 legalize-kr 형식 오버레이로 변환. 쓰는 산출물: `inforce_convert`.

**예시**

```bash
lawlean-cli collection inforce-convert
lawlean-cli collection inforce-convert --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--list-run` | `string` |  |  | `runs`에서 | 변환할 시행 버전 목록: inforce-list 실행(기본값: 최신). |
| `--only` | `string` |  |  | `laws`에서 | 이 법령들(쉼표로 구분한 법령ID)만 변환하고 manifest의 나머지 항목은 그대로 둡니다. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection inforce-fetch` { #collection-inforce-fetch }

기준일에 시행 중인 본문을 law.go.kr에서 받기

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

<a href="../command-flow/#collection.inforce-fetch">명령 흐름</a>

기준일에 시행 중인 본문을 law.go.kr에서 받기. 쓰는 산출물: `inforce_fetch`.

환경 변수: `LAWGO_OC`

**예시**

```bash
lawlean-cli collection inforce-fetch
lawlean-cli collection inforce-fetch --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--list-run` | `string` |  |  | `runs`에서 | 본문을 받을 시행 버전 목록: inforce-list 실행(기본값: 최신). |
| `--gap` | `number` |  |  | 자유 입력 (number) | 두 요청 사이에 기다리는 시간(초). |
| `--dry-run` | `boolean` |  |  | 켜고 끄는 스위치 | 요청 수를 세어 적고 멈춥니다. 네트워크와 키가 필요 없습니다. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection inforce-list` { #collection-inforce-list }

고정 본문이 시행 중이 아닌 법령의 기준일 시행 버전 목록

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.inforce-list">명령 흐름</a>

고정 본문이 시행 중이 아닌 법령의 기준일 시행 버전 목록. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `inforce_list`.

**예시**

```bash
lawlean-cli collection inforce-list
lawlean-cli collection inforce-list --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--unit-dates` | `string` |  |  | 자유 입력 (text) | unit_dates.jsonl(조문별 공식 시행일)의 경로: 같은 버전이지만 단계 시행 조문이 있는 법령도 목록에 넣습니다(선택). |
| `--date` | `string` |  |  | 자유 입력 (text) | 기준일(YYYYMMDD): 이 날에 시행 중인 버전을 목록에 올립니다(기본값: 코퍼스 고정일). |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection lawgo-api` { #collection-lawgo-api }

law.go.kr 공개 API: 수집, 네트워크 구축, 대조, 응답 하나 가져오기, 비교 (모든 모드)

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-api">명령 흐름</a>

law.go.kr 수집기의 전체 명령줄입니다. `lawgo_collect`, `lawgo_build`, `lawgo_reconcile` 단계가 실행마다 매니페스트를 남기며 흔한 실행을 맡습니다. fetch나 compare가 필요하거나 단계에 없는 옵션이 필요할 때 이 명령을 씁니다.

환경 변수: `LAWGO_OC`

**예시**

```bash
lawlean-cli collection lawgo-api <COMMAND>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `command` (위치 인자) | `string` |  | 예 | 다음 중 하나 `collect`, `build`, `reconcile`, `fetch`, `compare` | 실행할 동작: `collect`, `build`, `reconcile`, `fetch`, `compare`. |
| `--units` | `path` |  |  | `runs`에서 | 01_enumerate 산출물 (laws.jsonl). reconcile의 기본값은 --graph |
| `--graph` | `path` |  |  | `runs`에서 | 02_build_graph 산출물 (`compare`, `reconcile`) |
| `--network` | `path` |  |  | `runs`에서 | 빌드 산출물 (reconcile. 기본: 가장 최근 것) |
| `--law` (반복 가능) | `string` |  |  | `laws`에서; `@파일` 가능 | 법령 uid, 예: L011357 (반복 가능. `fetch`, `compare`, `collect`) |
| `--targets` | `string` |  |  | `lawgo_targets`에서 | 쉼표로 구분한 목록: `lawList`, `lsDelegated`, `licbyl`, `lsRlt`, `lsStmd`, `thdCmpCite`, `thdCmpDeleg`, `lnkLsOrdJo` |
| `--gap` | `number` | `1.0` |  | 자유 입력 (number) | 작업자 하나의 요청 사이 간격(초) (collect) |
| `--workers` | `integer` | `4` |  | 자유 입력 (number) | 동시에 진행하는 요청 수, 최대 16 (collect) |
| `--retries` | `integer` | `2` |  | 자유 입력 (number) | 일시적 실패의 재시도 횟수 (collect) |
| `--summary` | `path` |  |  | 자유 입력 (path) | collect의 결과도 이 파일에 씁니다 |
| `--to` | `path` |  |  | 자유 입력 (path) | 새 실행 디렉터리 대신 build나 reconcile 결과를 여기에 씁니다 |
| `--view` | `path` |  |  | 자유 입력 (path) | `view.json` 파일을 쓸 위치(`reconcile`, 기본값: 실행 디렉터리 안). |
| `--daily-limit` | `integer` | `0` |  | 자유 입력 (number) | 하루 요청 수, 0 = 제한 없음 (collect) |
| `--limit` | `integer` | `0` |  | 자유 입력 (number) | 이 실행에서 N번 요청하면 멈춥니다 (collect) |
| `--latency` | `number` | `0.5` |  | 자유 입력 (number) | 답 하나당 가정하는 시간(초) (collect --dry-run) |
| `--sample` | `integer` | `5` |  | 자유 입력 (number) | 유형, 수준, 쪽마다의 행 수 (reconcile) |
| `--cache` | `path` |  |  | 자유 입력 (path) | law.go.kr 응답을 캐시해 둔 디렉터리. |
| `--runs` | `path` |  |  | `out_dirs`에서 | 실행들이 있는 디렉터리 (기본: out/runs). |
| `--dry-run` | `boolean` | `false` |  | 켜고 끄는 스위치 | 할 일만 보여 주고 멈춥니다. 요청도 쓰기도 하지 않습니다. |
| `--refresh` | `boolean` | `false` |  | 켜고 끄는 스위치 | 응답이 캐시에 있어도 다시 내려받습니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection lawgo-build` { #collection-lawgo-build }

수집한 law.go.kr 응답으로 만드는 법령 간 네트워크

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.lawgo-build">명령 흐름</a>

수집한 law.go.kr 응답으로 만드는 법령 간 네트워크. 쓰는 산출물: `lawgo_network`.

**예시**

```bash
lawlean-cli collection lawgo-build
lawlean-cli collection lawgo-build --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection lawgo-collect` { #collection-lawgo-collect }

law.go.kr 공개 API 응답을 data/collection에 수집

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-collect">명령 흐름</a>

law.go.kr 공개 API 응답을 data/collection에 수집. 앞선 실행의 산출물을 읽습니다: `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `lawgo_collect`.

환경 변수: `LAWGO_OC`

**예시**

```bash
lawlean-cli collection lawgo-collect
lawlean-cli collection lawgo-collect --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | `lawgo_targets`에서 | 쉼표로 구분한 목록. 기본: lnkLsOrdJo를 뺀 전체 |
| `--law` (반복 가능) (공통) | `string` |  |  | `laws`에서; `@파일` 가능 | 작업할 법령. uid나 제목으로 지정하며 여러 개면 반복. |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--gap` | `number` |  |  | 자유 입력 (number) | 같은 서버에 보내는 요청 사이의 대기 시간(초). |
| `--retries` | `integer` |  |  | 자유 입력 (number) | 실패한 요청을 몇 번 다시 시도할지. |
| `--daily-limit` | `integer` |  |  | 자유 입력 (number) | 하루에 이 횟수만큼 요청하면 멈춥니다 (공개 API에는 일일 할당량이 있습니다). |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 이 횟수만큼 요청하면 멈춥니다. |
| `--refresh` | `boolean` |  |  | 켜고 끄는 스위치 | 응답이 캐시에 있어도 다시 내려받습니다. |
| `--latency` | `number` |  |  | 자유 입력 (number) | dry_run이 걸리는 시간을 추정할 때 쓰는, 답 하나당 가정 시간(초)입니다. |
| `--dry-run` | `boolean` |  |  | 켜고 끄는 스위치 | 할 일만 보여 주고 멈춥니다. 요청도 쓰기도 하지 않습니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection lawgo-collect-all` { #collection-lawgo-collect-all }

판례를 뺀 law.go.kr 공개 API의 모든 대상 수집

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `io`; 읽는 비밀값: `LAWGO_OC`

<a href="../command-flow/#collection.lawgo-collect-all">명령 흐름</a>

판례를 뺀 law.go.kr 공개 API의 모든 대상 수집. 쓰는 산출물: `lawgo_collect_all`.

환경 변수: `LAWGO_OC`

**예시**

```bash
lawlean-cli collection lawgo-collect-all
lawlean-cli collection lawgo-collect-all --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--targets` | `string` |  |  | `lawgo_targets`에서 | 쉼표로 구분한 목록. 기본: 전체 (--list로 확인) |
| `--workers` (공통) | `integer` |  |  | 자유 입력 (number) | 병렬 작업자 수. |
| `--gap` | `number` |  |  | 자유 입력 (number) | 같은 서버에 보내는 요청 사이의 대기 시간(초). |
| `--retries` | `integer` |  |  | 자유 입력 (number) | 실패한 요청을 몇 번 다시 시도할지. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 대상마다 이 횟수만큼 요청하면 멈춥니다. |
| `--probe` | `boolean` |  |  | 켜고 끄는 스위치 | 대상마다 요청을 한 번 보내 키와 각 서비스를 확인하고 멈춥니다. 답은 자료가 아니라 _probe/에 저장됩니다. |
| `--dry-run` | `boolean` |  |  | 켜고 끄는 스위치 | 대상별로 남은 요청 수와 예상 시간을 세고 멈춥니다. 네트워크를 쓰지 않고 키도 필요 없습니다. |
| `--list` | `boolean` |  |  | 켜고 끄는 스위치 | 대상을 우선순위대로 보여 주고 멈춥니다. 네트워크와 키가 필요 없습니다. |
| `--retry-failed` (반복 가능) | `string` |  |  | 자유 입력 (text); `@파일` 가능 | 영구적인 원인으로 실패한 항목을 다시 요청합니다. 원인(`refused`, `not-a-file`, `empty`, `not-json`, `no_match`)을 적거나 모든 원인은 `all`로 적습니다. 네트워크 실패는 항상 다시 시도합니다. |
| `--retry-older-than` | `integer` |  |  | 자유 입력 (number) | 마지막 시도가 이 일수보다 오래된 영구 실패도 다시 요청합니다. |
| `--plain` | `boolean` |  |  | 켜고 끄는 스위치 | 대시보드 대신 상태 줄을 씁니다. |
| `--glyphs` | `string` |  |  | 다음 중 하나 `auto`, `unicode`, `basic`, `ascii` | 대시보드 글자 모양입니다. `auto`는 CJK 코드 페이지의 구형 콘솔에서 ASCII를 고르고, 나머지는 `unicode`, `basic`, `ascii`입니다. |
| `--no-color` | `boolean` |  |  | 켜고 끄는 스위치 | 대시보드를 색 없이 그립니다(NO_COLOR 환경변수도 같은 효과입니다). |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `collection lawgo-reconcile` { #collection-lawgo-reconcile }

law.go.kr 네트워크와 참조 그래프를 대조

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#collection.lawgo-reconcile">명령 흐름</a>

law.go.kr 네트워크와 참조 그래프를 대조. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `lawgo_network`, `laws`, `term_uses`, `terms` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `lawgo_reconcile`.

**예시**

```bash
lawlean-cli collection lawgo-reconcile
lawlean-cli collection lawgo-reconcile --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--sample` | `integer` |  |  | 자유 입력 (number) | 보고서에 예시로 남기는 불일치 링크 수. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
