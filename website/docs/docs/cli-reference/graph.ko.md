# 그래프 (graph)

Reference graph of laws, articles and terms; graph comparison and views.

| 명령 | 요약 |
|---|---|
| [`alias-table`](#graph-alias-table) | Corpus-wide table of short law names |
| [`build`](#graph-build) | Name and reference graph |
| [`closure`](#graph-closure) | Concept closure of a term, article, actor or act |
| [`compare-graphs`](#graph-compare-graphs) | Compare two graph runs and list what changed |
| [`ext-graph`](#graph-ext-graph) | References of administrative rules and ordinances |
| [`lawmap`](#graph-lawmap) | Law map data (domains, folding, aggregated cross-law edges, finding counts) |
| [`lawmap-domain-table`](#graph-lawmap-domain-table) | Make or check the ministry-to-domain table of the law map |
| [`precedent-graph`](#graph-precedent-graph) | Precedent to statute graph (needs full history) |
| [`visualize-dashboard`](#graph-visualize-dashboard) | HTML dashboard of the graph statistics |
| [`visualize-ego`](#graph-visualize-ego) | HTML view of the neighbourhood of one unit |
| [`visualize-laws`](#graph-visualize-laws) | HTML view of the law-to-law graph |

### `graph alias-table` { #graph-alias-table }

Corpus-wide table of short law names

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Corpus-wide table of short law names. Reads the outputs of earlier runs: laws, units (the current run of the producing stage unless --input-run names another). Writes: aliases.

**예시**

```bash
lawlean-cli graph alias-table
lawlean-cli graph alias-table --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--min-count` | `integer` |  |  | 자유 입력 (number) | Smallest number of laws that must use a short name. |
| `--min-share` | `number` |  |  | 자유 입력 (number) | Smallest share of the corpus that must use a short name. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph build` { #graph-build }

Name and reference graph

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Name and reference graph. Reads the outputs of earlier runs: laws, parsed_docs, units (the current run of the producing stage unless --input-run names another). Writes: article_order, edges, graph_report, law_graph, term_uses, terms.

**예시**

```bash
lawlean-cli graph build
lawlean-cli graph build --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--max-term-uses` | `integer` |  |  | 자유 입력 (number) | Largest number of uses kept per term. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph closure` { #graph-closure }

Concept closure of a term, article, actor or act

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Concept closure of a term, article, actor or act. Reads the outputs of earlier runs: edges, law_graph, laws, term_uses, terms, units (the current run of the producing stage unless --input-run names another). Writes: closure.

**예시**

```bash
lawlean-cli graph closure --query <QUERY>
lawlean-cli graph closure --query <QUERY> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--query` (반복 가능) | `string` |  | 예 | 자유 입력 (text); `@파일` 가능 | Term, article, actor or act to start from; repeat for several. |
| `--group` | `string` |  |  | 자유 입력 (text) | Restrict the closure to one group of units. |
| `--depth` | `integer` |  |  | 자유 입력 (number) | How many steps of relations to follow from the query. |
| `--rels` | `string` |  |  | 자유 입력 (text) | Comma-separated relation names to follow. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Largest number of nodes returned. |
| `--format` | `string` | `md` |  | 다음 중 하나 `md`, `json`, `dot`, `lean` | Output format: md, json, dot (graph) or lean. |
| `--forward` | `boolean` |  |  | 켜고 끄는 스위치 | Follow links forward (what the item refers to) instead of backward (what refers to it). |
| `--through-laws` | `boolean` |  |  | 켜고 끄는 스위치 | Follow links across law boundaries. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph compare-graphs` { #graph-compare-graphs }

Compare two graph runs and list what changed

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli graph compare-graphs --old <OLD> --new <NEW>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--old` | `path` |  | 예 | `runs`에서 | The older graph run. |
| `--new` | `path` |  | 예 | `runs`에서 | The newer graph run. |
| `--out` | `path` |  |  | 자유 입력 (path) | Directory with the pinned graph, for lookups. |
| `--seed` | `integer` | `0` |  | 자유 입력 (number) | Seed of the random sample, so a run can be repeated. |
| `--verbose -v` | `string` | `0` |  | 자유 입력 (text) | more output: -v per document, -vv per interpretation, -vvv everything (출력 늘리기) |
| `--no-tui` | `boolean` | `false` |  | 켜고 끄는 스위치 | no live dashboard, plain progress lines (실시간 화면 끄기) |
| `--quiet -q` | `boolean` | `false` |  | 켜고 끄는 스위치 | no progress bars or intermediate output (조용히) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `graph ext-graph` { #graph-ext-graph }

References of administrative rules and ordinances

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

References of administrative rules and ordinances. Reads the outputs of earlier runs: laws, parsed_docs, units (the current run of the producing stage unless --input-run names another).

**예시**

```bash
lawlean-cli graph ext-graph --corpus <CORPUS>
lawlean-cli graph ext-graph --corpus <CORPUS> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--corpus` | `string` |  | 예 | 다음 중 하나 `admrule`, `ordinance` | Which corpus to build the reference graph for. |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph lawmap` { #graph-lawmap }

Law map data (domains, folding, aggregated cross-law edges, finding counts)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Law map data (domains, folding, aggregated cross-law edges, finding counts). Reads the outputs of earlier runs: edges, law_graph, laws (the current run of the producing stage unless --input-run names another). Writes: lawmap.

**예시**

```bash
lawlean-cli graph lawmap
lawlean-cli graph lawmap --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--analyses-run` | `string` |  |  | `runs`에서 | analyses run (stage 03) for the broken-reference counts |
| `--checks-run` | `string` |  |  | `runs`에서 | 17_check run for the defect counts |
| `--rules-run` | `string` |  |  | `runs`에서 | q7_rule_checks run for the rule-check counts |
| `--verify-run` | `string` |  |  | `runs`에서 | verify_refs run for the law.go.kr disagreement counts |
| `--lawgo-cache` | `string` |  |  | 자유 입력 (text) | lsStmd cache directory (parent fallback) |
| `--today` | `string` |  |  | 자유 입력 (date) | YYYY-MM-DD for the pending flag |
| `--note` | `string` |  |  | 자유 입력 (text) | Free text recorded in the run manifest. |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph lawmap-domain-table` { #graph-lawmap-domain-table }

Make or check the ministry-to-domain table of the law map

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli graph lawmap-domain-table
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--write` | `boolean` | `false` |  | 켜고 끄는 스위치 | Rewrite vocab/ministry_domain.tsv from the ministries at the corpus pin. |
| `--check` | `boolean` | `false` |  | 켜고 끄는 스위치 | Compare the table with what the rules make; exit 1 if it differs. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `graph precedent-graph` { #graph-precedent-graph }

Precedent to statute graph (needs full history)

종류: 단계 (manifest가 있는 실행을 만듦); 자원 등급: `cpu`

Precedent to statute graph (needs full history). Reads the outputs of earlier runs: docs_precedent, laws, parsed_docs, units (the current run of the producing stage unless --input-run names another). Writes: edges_precedent.

**예시**

```bash
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT>
lawlean-cli graph precedent-graph --history-git <HISTORY_GIT> --job
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--history-git` | `string` |  | 예 | 자유 입력 (text) | Bare git history of the statute corpus (needs the full history, not the pinned shallow clone). |
| `--limit` | `integer` |  |  | 자유 입력 (number) | Stop after this many items (0 or empty: no limit). |
| `--input-run` (반복 가능) | `string` |  |  | `runs`에서 | Use the outputs of this run as input instead of the current run of the producing stage. Repeat for several. |
| `--preset` | `string` |  |  | `presets`에서 | Start from this saved parameter set. |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the stage on the daemon instead of running it here. |

### `graph visualize-dashboard` { #graph-visualize-dashboard }

HTML dashboard of the graph statistics

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli graph visualize-dashboard
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `graph visualize-ego` { #graph-visualize-ego }

HTML view of the neighbourhood of one unit

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli graph visualize-ego --unit <UNIT>
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--unit` | `string` |  | 예 | 자유 입력 (text) | Unit (article or paragraph) to start from, for example L011357.A15. |
| `--depth` | `integer` | `1` |  | 자유 입력 (number) | How many steps to follow from the start item. |
| `--max-edges` | `integer` | `400` |  | 자유 입력 (number) | Largest number of edges drawn. |
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--vis-js` | `path` |  |  | 자유 입력 (path) | 오프라인용: 로컬 vis-network.min.js 를 HTML 에 넣음 (CDN 대신) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |

### `graph visualize-laws` { #graph-visualize-laws }

HTML view of the law-to-law graph

종류: 도구 (명령 하나 뒤의 스크립트); 자원 등급: `cpu`

**예시**

```bash
lawlean-cli graph visualize-laws
```

| 옵션 | 타입 | 기본값 | 필수 | 값 | 설명 |
|---|---|---|---|---|---|
| `--top` | `integer` | `150` |  | 자유 입력 (number) | How many of the highest-ranked items to keep. |
| `--rank-top` | `integer` | `2000` |  | 자유 입력 (number) | 피인용 순위 목록(top2000.md)에 넣을 개수 |
| `--with-subordinate` | `boolean` | `false` |  | 켜고 끄는 스위치 | SCC 에 시행령→법률 간선도 포함 |
| `--peel` | `integer` | `30` |  | 자유 입력 (number) | 거대 SCC 에서 허브를 하나씩 빼 볼 횟수 |
| `--max-cycle-len` | `integer` | `4` |  | 자유 입력 (number) | 열거할 짧은 순환의 최대 길이 |
| `--cycle-cap` | `integer` | `200000` |  | 자유 입력 (number) | 열거할 순환 개수 상한 |
| `--html` | `path` |  |  | 자유 입력 (path) | 저장 경로 (없으면 표준출력) |
| `--vis-js` | `path` |  |  | 자유 입력 (path) | 오프라인용: 로컬 vis-network.min.js 를 HTML 에 넣음 (CDN 대신) |
| `--job` | `boolean` |  |  | 켜고 끄는 스위치 | Queue the command on the daemon instead of running it here. |
