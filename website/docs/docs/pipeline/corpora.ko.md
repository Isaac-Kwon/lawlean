# 확장 코퍼스: 행정규칙 · 자치법규 · 판례

1b, 2a, 2b, 2c 단계가 열거와 관계도를 법령 밖으로 넓힙니다. 모두 규칙 기반입니다.

| 코퍼스 | 저장소 | 파일 수 | 문서 키 | uid |
|---|---|---:|---|---|
| 행정규칙 (고시·훈령·예규) | legalize-kr/admrule-kr | 22,744 | 행정규칙ID (없으면 일련번호) | `R{ID}.A…` |
| 자치법규 | legalize-kr/ordinance-kr | 165,722 (기관 297곳) | 자치법규ID | `O{ID}.A…` |
| 판례 | legalize-kr/precedent-kr | 125,420 | 판례일련번호 | `J{번호}`, 판시사항 `.H{n}`, 판결요지 `.Y{n}` |
| 법령 옛 판본 | legalize-kr git 이력 | — | 법령ID@법령MST | `L{ID}@{MST}.A…` |

## 1b. 열거 {#1b}

`scripts/01b_enumerate_ext.py --corpus admrule|ordinance|precedent --repo data/<corpus>-kr --out out [--limit N]`

1단계와 같은 형식으로 `docs_{corpus}.jsonl`, `units_{corpus}.jsonl`, `parsed/{uid}.json`, `enumerate_{corpus}_report.json` 을 만듭니다.

- **행정규칙**은 법령과 같은 마크다운입니다. 조문 없는 고시·공고(행정규칙의 약 28%)는 본문 전체를 단위 `A0` 하나로 둡니다.
- **자치법규**는 항 표기가 `①` (굵게 아님, 들여쓰기)입니다. 파서가 두 형식을 모두 받습니다. `원문오류` 표시가 있는 문서는 그대로 파싱하고 번호를 고치지 않습니다.
- **판례**는 섹션으로 나눕니다. 판시사항의 `[n]` 은 `J….H{n}`, 판결요지의 `[n]` 은 `J….Y{n}` 이 됩니다. 판례내용(전문)은 열거만 하고 LLM 에는 넣지 않습니다.

## 2a. 전역 약칭표 {#2a}

`scripts/02a_alias_table.py --out out [--min-count 3] [--min-share 0.9]` → `aliases_global.json`

행정규칙·자치법규·판례는 "보조금법", "국가계약법 시행령" 같은 약칭을 선언 없이 자주 씁니다. 모든 코퍼스에서 `「정식명」(이하 "약칭"이라 한다)` 선언을 모아, 한 법령을 90% 이상 가리키는 약칭만 전역 약칭으로 채택합니다.

## 2b. 행정규칙·자치법규 관계도 {#2b}

`scripts/02b_ext_graph.py --out out --corpus admrule|ordinance` → `edges_{corpus}.jsonl`, `terms_{corpus}.jsonl`, `term_uses_{corpus}.jsonl`, `unresolved_names_{corpus}.json`

간선 형식은 `edges.jsonl` 과 같다 (`ref`, `delegation`, `mutatis`, `attachment`). 다른 점은 **범위**입니다. 자치법규는 같은 이름이 지자체마다 반복되므로 「」 안 이름을 다음 순서로 찾습니다.

1. 국가 법령 (현행 제목·원본제목)
2. 같은 기초 지자체 → 같은 광역 → 전국에서 유일한 자치법규
3. 같은 발령기관 → 전국에서 유일한 행정규칙

문서 안의 `「정식명」(이하 "법"/"○○법"이라 한다)` 선언을 먼저 모아 `법 제N조`, `○○법 제N조` 를 해소하고(`refs.scan_aliases / expand_aliases`), 나머지는 전역 약칭표로 채웁니다.

## 2c. 판례 관계도와 옛 판본 {#2c}

`scripts/02c_precedent_graph.py --out out --history-git data/legalize-kr.git` → `edges_precedent.jsonl`, `versions/`, `precedent_graph_report.json`

전체 이력이 든 bare clone 이 필요합니다: `git clone --bare https://github.com/legalize-kr/legalize-kr data/legalize-kr.git`.

### 참조조문 파서 (`lawlean/corpus/precedent_refs.py`)

`## 참조조문` 은 법령 추출기가 다루지 않는 표기를 씁니다: 띄어 쓴 `제2조 제2호 (라)목`, `[1] … / [2] …` 와 `가. … / 나. …` 묶음, 이름 생략(앞 법령 이어받기), `구 ○○법(… 개정되기 전의 것)`.

### 판본 결정

| 인용 표기 | 쓰는 판본 |
|---|---|
| `(YYYY. M. D. … 개정되기 전의 것)` | 그 날짜 **이전** 마지막 판본 |
| `(YYYY. M. D. … 개정된 것)` 등 | 그 날짜까지의 마지막 판본 |
| 날짜 없음 | 선고일까지의 마지막 판본 *[추정: 재판 당시 법 적용]* |

고른 판본이 현행과 같으면 현행 uid(`L…`)를 씁니다. legalize-kr 의 커밋 날짜는 공포일인데, **1970년 이전 공포분은 날짜가 모두 1970-01-01** 이라 판본을 구분할 수 없어 `ambiguous` 로 표시합니다.

판례가 실제로 인용한 (법령, 판본) 쌍만 `versions/` 에 꺼낸다 (`docs_versions.jsonl`, `units_versions.jsonl`, `parsed/L{id}@{MST}.json`). 전체 이력을 열거하지는 않습니다.

### 판례 → 판례

`## 참조판례` 의 `대법원 2009. 1. 19.자 2008부4 결정` 같은 표기를 (사건번호, 선고일) 로 연결합니다. precedent-kr 에 없는 판례는 미해소로 남습니다.
