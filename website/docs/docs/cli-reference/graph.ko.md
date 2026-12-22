# 그래프 (graph)

법령, 조문, 용어의 참조 그래프. 그래프 비교와 보기.

| 명령 | 요약 |
|---|---|
| [`alias-table`](#graph-alias-table) | 말뭉치 전체의 법령 약칭 표 |
| [`build`](#graph-build) | 명칭과 참조 그래프 |
| [`closure`](#graph-closure) | 용어, 조문, 주체, 행위의 개념 폐포 |
| [`compare-graphs`](#graph-compare-graphs) | 두 그래프 실행을 비교해 바뀐 점을 나열 |
| [`ext-graph`](#graph-ext-graph) | 행정규칙과 조례의 참조 |
| [`lawmap`](#graph-lawmap) | 법령 지도 데이터 (분야, 접기, 법령 간 간선 집계, 발견 수) |
| [`lawmap-domain-table`](#graph-lawmap-domain-table) | 법령 지도의 부처-분야 대응표 만들기 또는 점검 |
| [`precedent-graph`](#graph-precedent-graph) | 판례에서 법령으로 가는 그래프 (전체 이력 필요) |
| [`visualize-dashboard`](#graph-visualize-dashboard) | 그래프 통계의 HTML 대시보드 |
| [`visualize-ego`](#graph-visualize-ego) | 단위 하나의 주변 관계를 보여 주는 HTML 보기 |
| [`visualize-laws`](#graph-visualize-laws) | 법령 간 그래프의 HTML 보기 |

### `graph alias-table` { #graph-alias-table }

말뭉치 전체의 법령 약칭 표

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.alias-table">명령 흐름</a>

말뭉치 전체의 법령 약칭 표. 앞선 실행의 산출물을 읽습니다: `laws`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `aliases`.

**예시**

```bash
lawlean-cli graph alias-table
lawlean-cli graph alias-table --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-count` | `integer` |  |  | 자유 입력 (number) | 약칭을 쓰는 법령의 최소 수. |
| `--min-share` | `number` |  |  | 자유 입력 (number) | 약칭을 쓰는 말뭉치 비율의 최솟값. |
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

### `graph build` { #graph-build }

명칭과 참조 그래프

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.build">명령 흐름</a>

명칭과 참조 그래프. 앞선 실행의 산출물을 읽습니다: `laws`, `parsed_docs`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `article_order`, `edges`, `graph_report`, `law_graph`, `term_uses`, `terms`.

**예시**

```bash
lawlean-cli graph build
lawlean-cli graph build --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--max-term-uses` | `integer` |  |  | 자유 입력 (number) | 용어마다 남기는 용례의 최대 수. |
| `--workers` | `integer` |  |  | 자유 입력 (number) | 법령별 관계 계산과 law.go.kr 읽기에 쓰는 프로세스 수 (0 = 8과 CPU 수 중 작은 값, 1 = 프로세스 하나). 값에 관계없이 결과는 같습니다. |
| `--treaties` | `string` |  |  | 자유 입력 (text) | 인용된 조약명을 해소할 조약 기록입니다. 기록 파일(.json, .jsonl) 또는 trty/, trtyList/가 있는 국가법령정보 캐시 디렉터리를 지정합니다. 기본값은 끔이며, 끄면 출력이 달라지지 않습니다(LG8d). |
| `--verbose` (공통) | `integer` |  |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--quiet` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--overlay` | `string` |  |  | 자유 입력 (text) | 그래프를 만들 때 쓸 시행 본문: inforce_convert 실행 또는 고정 코퍼스와 같은 구조(kr/<dir>/<kind>.md)의 디렉터리. 안의 법령은 id가 같은 고정 법령을 대신합니다. 이 실행은 변형본이며 저절로 현재 실행이 되지 않습니다. |
| `--note` | `string` |  |  | 자유 입력 (text) | 실행 매니페스트에 기록할 자유 형식 메모. |
| `--lawgo-cache` | `string` |  |  | 자유 입력 (text) | 캐시한 국가법령정보 답변 디렉터리입니다. edges_lawgo_admrule.jsonl도 함께 씁니다. |
| `--admrule` | `string` |  |  | 자유 입력 (path) | 행정규칙 말뭉치(고정 커밋의 admrule-kr 체크아웃) 디렉터리. |
| `--ordinance` | `string` |  |  | 자유 입력 (path) | 조례 말뭉치(고정 커밋의 ordinance-kr 체크아웃) 디렉터리. |
| `--snapshot` | `string` |  |  | 자유 입력 (path) | 캐시의 새 스냅샷을 뜨는 대신 이 스냅샷이 가리키는 캐시 파일을 읽습니다. |
| `--settle` | `number` |  |  | 자유 입력 (number) | 쓴 지 이 초 수가 지나지 않은 캐시 파일은 건너뜁니다(수집기가 아직 돌고 있을 수 있습니다). |
| `--rule-records` | `string` |  |  | 자유 입력 (text) | 위임과 준용 기록을 간선에 합칠 extract_rules 실행입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph closure` { #graph-closure }

용어, 조문, 주체, 행위의 개념 폐포

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.closure">명령 흐름</a>

용어, 조문, 주체, 행위의 개념 폐포. 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws`, `term_uses`, `terms`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `closure`.

**예시**

```bash
lawlean-cli graph closure --query <QUERY>
lawlean-cli graph closure --query <QUERY> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--query` (반복 가능) | `string` |  | 예 | 자유 입력 (text); `@파일` 가능 | 시작할 용어, 조문, 주체, 행위. 여러 개면 반복. |
| `--group` | `string` |  |  | 자유 입력 (text) | 폐포를 단위 한 그룹으로 제한합니다. |
| `--depth` | `integer` |  |  | 자유 입력 (number) | 질의에서 관계를 몇 단계까지 따라갈지. |
| `--rels` | `string` |  |  | 자유 입력 (text) | 따라갈 관계 이름. 쉼표로 구분. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 돌려주는 노드의 최대 수. |
| `--format` | `string` | `md` |  | 다음 중 하나 `md`, `json`, `dot`, `lean` | 출력 형식: `md`, `json`, `dot`(그래프), lean. |
| `--forward` | `boolean` |  |  | 켜고 끄는 스위치 | 링크를 거꾸로(이 항목을 인용하는 쪽) 따르지 않고 앞으로(이 항목이 인용하는 쪽) 따릅니다. |
| `--through-laws` | `boolean` |  |  | 켜고 끄는 스위치 | 법령 경계를 넘어서도 링크를 따릅니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph compare-graphs` { #graph-compare-graphs }

두 그래프 실행을 비교해 바뀐 점을 나열

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#graph.compare-graphs">명령 흐름</a>

**예시**

```bash
lawlean-cli graph compare-graphs --old <OLD> --new <NEW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--old` | `path` |  | 예 | `runs`에서 | 더 오래된 그래프 실행. |
| `--new` | `path` |  | 예 | `runs`에서 | 더 새로운 그래프 실행. |
| `--out` | `path` |  |  | 자유 입력 (path) | 조회에 쓸 고정 그래프가 있는 디렉터리. |
| `--seed` (공통) | `integer` | `0` |  | 자유 입력 (number) | 무작위 표본의 시드. 같은 실행을 되풀이할 수 있게 합니다. |
| `--verbose -v` (공통) | `integer` | `0` |  | 자유 입력 (number) | 더 자세히 출력합니다. |
| `--no-tui` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 전체 화면 대시보드 대신 일반 줄로 출력합니다. |
| `--quiet -q` (공통) | `boolean` | `false` |  | 켜고 끄는 스위치 | 경고와 오류만 출력합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph ext-graph` { #graph-ext-graph }

행정규칙과 조례의 참조

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.ext-graph">명령 흐름</a>

행정규칙과 조례의 참조. 앞선 실행의 산출물을 읽습니다: `laws`, `parsed_docs`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행).

**예시**

```bash
lawlean-cli graph ext-graph --corpus <CORPUS>
lawlean-cli graph ext-graph --corpus <CORPUS> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | 예 | 다음 중 하나 `admrule`, `ordinance` | 참조 그래프를 만들 말뭉치. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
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

### `graph lawmap` { #graph-lawmap }

법령 지도 데이터 (분야, 접기, 법령 간 간선 집계, 발견 수)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.lawmap">명령 흐름</a>

법령 지도 데이터 (분야, 접기, 법령 간 간선 집계, 발견 수). 앞선 실행의 산출물을 읽습니다: `edges`, `law_graph`, `laws` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `lawmap`.

**예시**

```bash
lawlean-cli graph lawmap
lawlean-cli graph lawmap --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--analyses-run` | `string` |  |  | `runs`에서 | 깨진 참조 수를 낼 분석 실행(03단계) |
| `--checks-run` | `string` |  |  | `runs`에서 | 결함 수를 낼 17_check 실행 |
| `--rules-run` | `string` |  |  | `runs`에서 | 규칙 점검 수를 낼 q7_rule_checks 실행 |
| `--verify-run` | `string` |  |  | `runs`에서 | law.go.kr 불일치 수를 낼 verify_refs 실행 |
| `--lawgo-cache` | `string` |  |  | 자유 입력 (text) | lsStmd 캐시 디렉터리 (없으면 상위 디렉터리) |
| `--today` | `string` |  |  | 자유 입력 (date) | 시행 예정 표시에 쓸 날짜. YYYY-MM-DD |
| `--note` | `string` |  |  | 자유 입력 (text) | 실행 매니페스트에 기록할 자유 형식 메모. |
| `--audited-cross-law-refs` | `integer` |  |  | 자유 입력 (number) | 대조 결과 옆에 보여 줄, 검증을 마친 법령 간 참조 수입니다. |
| `--input-run` (반복 가능) (공통) | `string` |  |  | `runs`에서 | 해당 산출 단계의 현재 실행 대신 이 실행의 산출물을 입력으로 씁니다. 여러 개면 반복. |
| `--preset` (공통) | `string` |  |  | `presets`에서 | 저장해 둔 이 매개변수 묶음에서 시작합니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph lawmap-domain-table` { #graph-lawmap-domain-table }

법령 지도의 부처-분야 대응표 만들기 또는 점검

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#graph.lawmap-domain-table">명령 흐름</a>

**예시**

```bash
lawlean-cli graph lawmap-domain-table
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--write` | `boolean` | `false` |  | 켜고 끄는 스위치 | 고정 말뭉치의 부처 정보로 vocab/ministry_domain.tsv를 다시 씁니다. |
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | 표를 규칙이 만든 결과와 견주고, 다르면 종료 코드 1로 끝냅니다. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph precedent-graph` { #graph-precedent-graph }

판례에서 법령으로 가는 그래프 (전체 이력 필요)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

<a href="../command-flow/#graph.precedent-graph">명령 흐름</a>

판례에서 법령으로 가는 그래프 (전체 이력 필요). 앞선 실행의 산출물을 읽습니다: `docs_precedent`, `laws`, `parsed_docs`, `units` (--input-run으로 다른 실행을 지정하지 않으면 해당 산출 단계의 현재 실행). 쓰는 산출물: `edges_precedent`.

**예시**

```bash
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT>
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--history-git` | `string` |  | 예 | 자유 입력 (text) | 법령 말뭉치의 bare git 이력 (고정 커밋의 얕은 복제가 아니라 전체 이력이 필요합니다). |
| `--limit` | `integer` |  |  | 자유 입력 (number) | 이 개수만큼 처리하면 멈춥니다 (0 또는 비움: 제한 없음). |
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

### `graph visualize-dashboard` { #graph-visualize-dashboard }

그래프 통계의 HTML 대시보드

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#graph.visualize-dashboard">명령 흐름</a>

**예시**

```bash
lawlean-cli graph visualize-dashboard
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph visualize-ego` { #graph-visualize-ego }

단위 하나의 주변 관계를 보여 주는 HTML 보기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#graph.visualize-ego">명령 흐름</a>

**예시**

```bash
lawlean-cli graph visualize-ego --unit <UNIT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--unit` | `string` |  | 예 | 자유 입력 (text) | 시작할 단위(조 또는 항). 예: L011357.A15. |
| `--depth` | `integer` | `1` |  | 자유 입력 (number) | 시작 항목에서 몇 단계까지 따라갈지. |
| `--max-edges` | `integer` | `400` |  | 자유 입력 (number) | 그리는 간선의 최대 수. |
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--vis-js` | `path` |  |  | 자유 입력 (path) | 기본 스크립트 대신 내장할 로컬 vis-network 스크립트 경로. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |

### `graph visualize-laws` { #graph-visualize-laws }

법령 간 그래프의 HTML 보기

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

<a href="../command-flow/#graph.visualize-laws">명령 흐름</a>

**예시**

```bash
lawlean-cli graph visualize-laws
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--top` | `integer` | `150` |  | 자유 입력 (number) | 순위가 높은 항목을 몇 개 남길지. |
| `--rank-top` | `integer` | `2000` |  | 자유 입력 (number) | 피인용 순위 목록(top2000.md)에 넣을 개수 |
| `--with-subordinate` | `boolean` | `false` |  | 켜고 끄는 스위치 | SCC 에 시행령→법률 간선도 포함 |
| `--peel` | `integer` | `30` |  | 자유 입력 (number) | 거대 SCC 에서 허브를 하나씩 빼 볼 횟수 |
| `--max-cycle-len` | `integer` | `4` |  | 자유 입력 (number) | 열거할 짧은 순환의 최대 길이 |
| `--cycle-cap` | `integer` | `200000` |  | 자유 입력 (number) | 열거할 순환 개수 상한 |
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--vis-js` | `path` |  |  | 자유 입력 (path) | 기본 스크립트 대신 내장할 로컬 vis-network 스크립트 경로. |
| `--job` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 여기서 실행하지 않고 데몬의 대기열에 올립니다. |
| `--params-file` (공통) | `path` |  |  | 자유 입력 (path) | 옵션을 이 JSON 파일에서 읽습니다. 옵션 이름을 키로 하는 객체이며, 데몬 작업의 params와 같은 키를 씁니다. 명령줄에 준 플래그가 파일보다 우선합니다. |
| `--print-params` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 실제로 적용될 옵션을 --params-file 형식의 JSON으로 출력하고, 실행하지 않고 끝냅니다. |
| `--print-run-id` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | 표준 출력에는 새 실행 id만 쓰고, 진행 상황과 로그는 모두 표준 오류로 보냅니다 (셸 스크립트에서 `RUN=$(lawlean-cli ... --print-run-id)`). 명령이 실패하면 0이 아닌 값으로 끝납니다. |
| `--host` (공통) | `string` |  |  | `hosts`에서 | 모델 서버 주소. 비우면 설정된 주소를 씁니다. |
| `--allow-commit-mismatch` (공통) | `boolean` |  |  | 켜고 끄는 스위치 | --host와 함께 쓰며, 이 체크아웃과 호스트의 커밋이 달라도 올립니다. 쓰지 않으면 두 커밋을 보여 주고 멈춥니다. |
