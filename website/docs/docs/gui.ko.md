# 데스크톱 앱 (`lawlean-desktop`)

자체 작업대 UI 를 가진 Electron 앱입니다. workspace 의 [데몬](daemon.md)에 연결하거나 데몬을 시작해 데이터와 작업을 보여 줍니다. 창을 닫아도 작업은 멈추지 않습니다. 같은 데몬의 터미널 클라이언트인 [터미널 UI](tui.md)(`lawlean`)는 SSH 나 데스크톱이 없는 환경에서 쓸 수 있습니다.

코드는 별도 저장소 lawlean-desktop 에 있습니다. 데이터 계층과 공유 화면은 lawlean 체크아웃의 `app/` 에서 상대 경로로 가져옵니다. lawlean 릴리스 페이지에 서명 없는 설치 파일(Windows, macOS)이 올라갑니다. `lawlean-gui` 가 앱을 엽니다. 데몬을 찾고(없으면 시작하고), 설치된 앱이나 체크아웃의 빌드를 찾습니다.

## 체크아웃에서 실행

Node.js, [빠른 시작](getting-started.md)의 Python 설치, `lawlean/` 옆의 lawlean-desktop 저장소가 필요합니다.

```bash
git clone https://github.com/Isaac-Kwon/lawlean-desktop   # lawlean/ 옆, workspace 안
(cd lawlean/app && npm ci)
cd lawlean-desktop && npm ci
npm run build:ui
lawlean-gui          # 또는: npm start
```

`lawlean-gui --check` 는 쓰게 될 데몬과 앱을 출력합니다. `--desktop <체크아웃>` 이나 `--shell <실행 파일>` 로 앱을 직접 고릅니다.

| 변수 | 뜻 |
|---|---|
| `LAWLEAN_DESKTOP` | lawlean-desktop 체크아웃 경로 (기본: `<workspace>/lawlean-desktop`, 다음으로 lawlean 체크아웃 옆) |
| `LAWLEAN_GUI_BIN` | 패키지된 빌드의 실행 파일 |
| `LAWLEAN_REPO` | UI 빌드가 가져오는 lawlean 체크아웃 (기본: `../lawlean`) |
| `LAWLEAN_WORKSPACE` | workspace (기본: 저장한 선택, 없으면 위로 올라가며 처음 만나는 `lawlean.toml` 또는 `data/legalize-kr` 폴더) |
| `LAWLEAN_DAEMON_CMD` | 데몬 명령 (JSON 배열, 기본: workspace 가상 환경의 `lawleand`, 없으면 `PATH`) |

lawlean-desktop 의 테스트: `npm test` (셸과 작업대), `npm run e2e`, `npm run smoke` (`app/data` 의 mock 데몬으로 앱 확인).
