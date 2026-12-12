# 데스크톱 앱 (`gui/`)

웹 뷰어를 담은 Electron 앱입니다. workspace 의 [데몬](daemon.md)에 연결하거나 데몬을 시작해 데이터와 작업을 보여 줍니다. 창을 닫아도 작업은 멈추지 않습니다.

설치 파일은 아직 없어 체크아웃에서 실행합니다. pip 가 설치하는 `lawlean-gui` 명령은 안내문만 출력하는 자리 표시자입니다.

## 실행

Node.js, [빠른 시작](getting-started.md)의 Python 설치, lawlean-viewer 저장소가 필요합니다.

```bash
git clone https://github.com/Isaac-Kwon/lawlean-viewer   # next to lawlean/, in the workspace
cd lawlean-viewer && npm ci && cd ../lawlean/gui
npm ci
npm run build:ui
npm start
```

| 변수 | 뜻 |
|---|---|
| `LAWLEAN_VIEWER` | lawlean-viewer 체크아웃 경로 (기본: `gui/` 에서 위로 올라가며 찾음) |
| `LAWLEAN_WORKSPACE` | workspace (기본: 저장한 선택, 없으면 위로 올라가며 처음 만나는 `lawlean.toml` 또는 `data/legalize-kr` 폴더) |
| `LAWLEAN_DAEMON_CMD` | 데몬 명령 (JSON 배열, 기본: workspace 가상 환경의 `lawleand`, 없으면 `PATH`) |

테스트: `npm test` (라우팅, 데몬 연결), `npm run smoke` (뷰어의 mock 데몬으로 앱 확인).
