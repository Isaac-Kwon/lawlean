# Lawlean 뷰어

법령·행정규칙·자치법규·판례 사이의 참조관계를 바로 찾아보고, 조문마다 정의어·LLM 결과(IR·분류)·Lean 코드를 같이 보는 로컬 앱.

```
파이프라인 OUT/ (jsonl·csv·lean)  ──build_index.py──▶  viewer.sqlite  ──▶  Electron 앱 / 웹 서버 모드 / (나중) 정적 웹
```

- 파이프라인 파일은 **읽기만** 한다. 뷰어 쪽 코드는 모두 `viewer/` 안에 있다.
- 색인은 SQLite **파일 하나**. 데스크톱·웹이 같은 파일을 쓰고, Zenodo 같은 곳에 데이터셋으로 그대로 올릴 수 있다.

## 1. 색인 만들기 (Python 3.10+, 표준 라이브러리만)

```bash
python viewer/indexer/build_index.py --out out                       # → out/viewer.sqlite
python viewer/indexer/build_index.py --out out --lean-root lean      # Lean Gen 파일·컴파일 오류까지
python viewer/indexer/build_index.py --out out --fts law,admrule,precedent
```

| 옵션 | 뜻 |
|---|---|
| `--fts` | 본문 전문검색(FTS5 trigram)에 넣을 코퍼스. 기본 `law`. `all`, `none` 가능. 제목 검색은 항상 됨 |
| `--lean-root` | `lean/` 경로. `Lawlean/Gen/*.lean` 과 `OUT/llm/lean_errors/*.json` 을 붙임 |
| `--db` | 출력 경로 (기본 `OUT/viewer.sqlite`) |

다시 돌리면 처음부터 새로 만든다 (만드는 동안은 `*.building` 에 쓰고 끝나면 바꿔치기). 파이프라인을 더 돌린 뒤(LLM 결과가 쌓인 뒤 등) 다시 실행하면 된다.

참고 수치 (2026-12-09, 컨테이너): 법령 전체 + 행정규칙 + 판례(참조 간선은 법령·행정규칙만), 본문 색인 law·admrule·precedent → 문서 15.4만 · 단위 294만 · 간선 160만, **2.5 GB, 3분**. 자치법규 본문까지 색인하면 몇 GB 더 늘어난다 [추정].

## 2. 데스크톱 앱 (Electron)

Node 22.13+ 필요.

```bash
cd viewer/app
npm install
npm start -- --db ../../out/viewer.sqlite     # 또는 앱에서 파일 › 색인 열기… (Ctrl/Cmd+O)
```

마지막으로 연 색인을 기억한다. `LAWLEAN_DB` 환경변수로도 지정 가능.

## 3. 웹 서버 모드 (Electron 없이 브라우저로)

```bash
cd viewer/app
node src/server.js --db ../../out/viewer.sqlite     # http://127.0.0.1:8765/
```

같은 화면·같은 API. 기본은 127.0.0.1 에만 열린다 (`--host 0.0.0.0` 으로 Tailscale 등에 공개 가능, 읽기 전용).

## 4. 쓰는 법

- 검색창(`/` 키): 법령명, `개인정보 보호법 제15조제1항제2호` · `민법 14조의2` · `형법 283조` 같은 조문 표기, 단위 ID(`L011357.A15.P1`), 본문 문구(3글자 이상).
- 문서 화면: 메타데이터, 상위·하위법령, **관계도**(다른 문서와 주고받는 간선 수), 가리키는/가리켜지는 문서 표, 정의어, LLM·Lean 진행.
- 조문 화면: 본문 안 참조 표현이 링크 (파랑=참조, 굵게=다른 법령, 보라 점선=위임, 주황=애매, 빨강=대상 없음). 단위를 누르면 오른쪽 패널이 그 단위 기준으로 바뀐다.
  - 참조 / 피참조 / 정의어 / Lean (LLM 초안 + 컴파일된 Gen 파일 구간과 그 구간의 오류) / IR·분류 / 분석(03 분석 CSV 행 + 불확정 개념)
- 뒤로·앞으로: Alt+←/→, 주소(해시)가 바뀌므로 위치가 기록된다.

## 5. 구조

```
viewer/
  indexer/build_index.py     OUT → SQLite (스키마는 파일 위쪽 SCHEMA)
  app/src/core/db.js         SQLite 열기 (node:sqlite, 네이티브 빌드 없음)
  app/src/core/api.js        데이터 API: meta, search, doc, unit, term, egoGraph — db 인터페이스 {all, get} 에만 의존
  app/src/main.js            Electron: IPC 로 api 노출
  app/src/server.js          Node HTTP: /api/<name>?a=<json>
  app/src/renderer/          화면 (빌드 없는 HTML/JS/CSS)
  app/src/selftest.js        node src/selftest.js --db … : API 응답·시간 점검
```

### Electron 을 고른 이유
- 데이터 층(`api.js`)을 **JavaScript 하나로** 데스크톱(Electron), 웹 서버(Node), 나중의 정적 웹(브라우저에서 sql.js/wasm SQLite)까지 그대로 쓸 수 있다. Tauri 는 백엔드가 Rust 라서 웹판을 만들 때 데이터 층을 다시 써야 한다.
- Electron 45 의 Node 24 에 `node:sqlite` 가 들어 있어 **네이티브 모듈 빌드가 없다** (`npm install` 만으로 끝).
- 대가: 앱 크기(~100 MB). 로컬 도구라 문제 삼지 않음. 나중에 배포판이 필요하면 electron-builder 추가.

### 웹으로 올릴 때 (미정, 메모)
- 서버가 있으면: `server.js` 를 그대로 (읽기 전용 SQLite).
- 정적 호스팅(GitHub Pages 등)이면: `db.js` 자리에 sql.js-httpvfs 같은 HTTP Range 읽기 SQLite 를 넣으면 `api.js`·화면은 그대로 쓸 수 있다 [추정: 2.5 GB 파일에서 쿼리당 요청 수 확인 필요]. 색인 파일은 Zenodo 데이터셋으로 배포.

## 6. 한계 / TODO
- 판례 참조 간선(`edges_precedent.jsonl`)은 02c 가 만든 뒤에만 보인다.
- 참조 표현 링크는 `surface` 문자열을 본문에서 찾아 거는 방식이라 같은 표현이 여러 번 나오면 어긋날 수 있다 (간선에 글자 위치가 없음).
- 관계도는 1단계 이웃만. 다단계·필터(코퍼스별)는 다음 버전.
- 옛 판본(`L…@MST`) 비교 화면 없음.
