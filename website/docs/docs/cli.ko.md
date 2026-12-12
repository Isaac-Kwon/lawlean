# 명령줄 (`lawlean-cli`)

전체 옵션은 `lawlean-cli <명령> --help` 로 확인합니다. `python -m lawlean.cli.main` 도 같은 프로그램입니다.

## 단계 실행

```bash
lawlean-cli stages ls                        # every registered stage
lawlean-cli stages show 13_sym_run           # command, inputs, outputs, parameter schema (JSON)
lawlean-cli run <stage> [--set k=v] [--law L011357] [--preset NAME]
```

| `run` 의 옵션 | 뜻 |
|---|---|
| `--set k=v` | 단계 파라미터 (반복 가능, 배열은 쉼표로 구분) |
| `--law` | 법령 uid 또는 제목으로 범위 제한 (반복 가능) |
| `--article` | LLM 단계: `L011357.A15`, 또는 `--law` 하나와 `A15` |
| `--input-run` | current 대신 지정한 run 에서 입력을 가져옴 |
| `--base-run` | 범위 밖 기록은 이 run 것을 유지 ([부분 재실행](protocols/run.md)) |
| `--preset` | 저장한 파라미터 묶음에서 시작 |
| `--yes` | 모델을 호출하는 단계에 필요 |
| `-q` | 스크립트 출력을 보여 주지 않음 |

`run` 은 단계를 그 자리에서 실행하며 데몬이 필요 없습니다.

!!! warning "LLM 단계"
    `llm` 종류의 단계는 비용이 들 수 있고, `--yes` 없이는 실행되지 않습니다. 먼저 백엔드, 모델, 범위를 확인하세요.

## run 관리

```bash
lawlean-cli runs ls [--stage 13_sym_run]
lawlean-cli runs show <run_id>               # the manifest
lawlean-cli runs diff <run_id> <run_id>
lawlean-cli runs adopt <run_id>              # make it current for its stage
lawlean-cli runs merge <run_id> <run_id> [--base-run RUN] [--yes]
lawlean-cli presets save NAME --stage <stage> [--set k=v] [--law ID]
lawlean-cli presets ls
lawlean-cli legacy import [--source DIR]     # register output made before the run contract
```

`--input-run` 이 없으면 각 입력 단계의 **current** run 을 읽습니다. 단계의 첫 성공 run 은 자동으로 current 가 되고, 이후 run 은 adopt 해야 합니다.

## 결과 조회

```bash
lawlean-cli index build [--run RUN] [--no-closure]
lawlean-cli query "SELECT ... WHERE law_uid = ?" --param L011357 [--limit N] [--json]
lawlean-cli search [--include TEXT] [--exclude TEXT] [--law ID] [--norm-kind KIND] [--count]
lawlean-cli closure <term|unit|actor|act> [--depth N] [--rels a,b] [--forward] [--through-laws] [--group G]
```

`query`, `search`, `closure` 는 `index build` 가 current run 들로 만든 카탈로그를 씁니다. `query` 는 `SELECT` 한 문장을 받습니다. 테이블 이름은 [내보내기 형식](protocols/export.md)에 있습니다.

## 데이터 내보내기

```bash
lawlean-cli export --run <run_id or output dir> [--run ...] --to <dir> [--law L011357] [--out-root DIR]
```

[내보내기 형식](protocols/export.md)을 참고하세요.

## 데몬과 작업

`lawlean-cli daemon` 과 `lawlean-cli jobs` 는 [데몬과 작업](daemon.md)에서 설명합니다.

## 설정

`lawlean-cli config` 는 사용 중인 디렉터리와 파일을 출력합니다. 우선순위(낮은 것부터): 기본값, 사용자 설정(`%APPDATA%\lawlean\config.toml`, `~/.config/lawlean/config.toml`), workspace 의 `lawlean.toml`, 환경 변수.

- workspace: `LAWLEAN_WORKSPACE`, 없으면 현재 폴더에서 위로 올라가며 처음 만나는 `lawlean.toml` 폴더, 없으면 체크아웃 상위의 `data/` 가 있는 폴더.
- `LAWLEAN_DATA`, `LAWLEAN_OUT` 으로 데이터와 출력 디렉터리를 바꿀 수 있습니다.
- `ANTHROPIC_API_KEY` 같은 비밀 값은 환경 변수나 `~/.lawlean/secrets.json` 에 둡니다. 저장소 안에는 두지 않습니다.

```toml
[paths]
data = "data"
out = "out"

[presets.pilot]
stage = "01_enumerate"
params = { only = ["개인정보보호법"] }
```
