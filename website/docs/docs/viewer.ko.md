# 뷰어와 시각화

## 뷰어

법령·행정규칙·자치법규·판례 사이의 참조관계를 찾아보고, 조문마다 정의어·LLM 결과(IR·분류)·Lean 코드를 같이 보는 로컬 앱입니다. 모든 코드가 `viewer/` 안에 있고 파이프라인 산출물은 읽기만 합니다.

```
파이프라인 OUT/ (jsonl·csv·lean)  ──build_index.py──▶  viewer.sqlite  ──▶  Electron 앱 / 웹 서버 모드
```

### 1. 인덱스 만들기 (Python 3.10+, 표준 라이브러리만)

```bash
python viewer/indexer/build_index.py --out out                       # → out/viewer.sqlite
python viewer/indexer/build_index.py --out out --lean-root lean      # Lean Gen 파일·컴파일 오류까지
python viewer/indexer/build_index.py --out out --fts law,admrule,precedent
```

| 옵션 | 뜻 |
|---|---|
| `--fts` | 본문 전문검색(FTS5 trigram)에 넣을 코퍼스. 기본 `law`, `all`, `none` 가능. 제목 검색은 항상 됨 |
| `--lean-root` | `lean/` 경로. `Lawlean/Gen/*.lean` 과 `OUT/llm/lean_errors/*.json` 을 붙임 |
| `--db` | 출력 경로 (기본 `OUT/viewer.sqlite`) |

인덱스는 SQLite 파일 하나이고 매번 새로 만듭니다 (`*.building` 에 쓰고 끝나면 바꿔치기). 파이프라인 결과가 쌓이면 다시 돌리면 됩니다. 참고: 법령 전체 + 행정규칙 + 판례, 본문 색인 law·admrule·precedent → 문서 15.4만 · 단위 294만 · 간선 160만, **2.5 GB, 3분**.

### 2. 데스크톱 앱 (Electron, Node 22.13+)

```bash
cd viewer/app
npm install
npm start -- --db ../../out/viewer.sqlite     # 또는 파일 › 인덱스 열기… (Ctrl/Cmd+O)
```

### 3. 웹 서버 모드

```bash
cd viewer/app
node src/server.js --db ../../out/viewer.sqlite     # http://127.0.0.1:8765/
```

같은 화면·같은 API. 기본은 127.0.0.1 에만 열리고, `--host 0.0.0.0` 이면 Tailscale 등에 읽기 전용으로 공개됩니다.

### 4. 쓰는 법

- 검색(`/` 키): 법령명, `개인정보 보호법 제15조제1항제2호` · `민법 14조의2` · `형법 283조` 같은 조문 표기, 단위 ID(`L011357.A15.P1`), 본문 문구(3글자 이상).
- 문서 화면: 메타데이터, 상위·하위법령, **관계도**(다른 문서와 주고받는 간선 수), 가리키는/가리켜지는 문서 표, 정의어, LLM·Lean 진행.
- 조문 화면: 본문 안 참조 표현이 링크 (파랑=참조, 굵게=다른 법령, 보라 점선=위임, 주황=애매, 빨강=대상 없음). 단위를 누르면 오른쪽 패널이 그 단위 기준으로 바뀝니다: 참조, 피참조, 정의어, Lean (LLM 초안 + 컴파일된 Gen 구간과 오류), IR·분류, 분석 (03 CSV 행 + 불확정 개념).
- 뒤로·앞으로: Alt+← / →, 주소(해시)에 위치가 기록됩니다.

Electron 을 고른 이유는 데이터 층(`api.js`) 하나를 데스크톱 앱, Node 웹 서버, 나중의 정적 웹판(브라우저에서 HTTP range 로 읽는 SQLite)까지 그대로 쓰기 위해서입니다. Electron 에 든 Node 에 `node:sqlite` 가 있어 네이티브 모듈 빌드가 없습니다.

## 시각화 (`07_visualize.py`) {#visualize}

브라우저로 여는 단독 HTML 파일을 만듭니다.

```bash
python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1 --html out/viz/pipa15.html   # 조문 중심 관계망
python scripts/07_visualize.py laws --out out --top 150 --html out/viz/laws.html                       # 법령 인용망
python scripts/07_visualize.py dashboard --out out --html out/viz/dashboard.html                       # 분석 요약 차트
```

| 모드 | 보여 주는 것 |
|---|---|
| `ego` | 조문·법령 하나를 중심으로 참조·위임·하위법령·행정규칙·자치법규·판례 관계망 |
| `laws` | 가장 많이 인용되는 법령 상위 N 개의 법령 단위 참조망 |
| `dashboard` | 03 / 03b / 03c 산출물 요약 차트 |

색과 모양이 모두 코퍼스를 나타내고(색만으로 구분하지 않도록), 선 모양이 관계 종류를 나타냅니다. 관계망은 vis-network 를 CDN 에서 불러오며, 오프라인에서는 `--vis-js` 로 로컬 파일을 지정합니다.
