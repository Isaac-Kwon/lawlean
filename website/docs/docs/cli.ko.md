# 명령줄 (`lawlean-cli`)

전체 옵션은 `lawlean-cli <명령> --help` 로 확인합니다. `python -m lawlean.cli.main` 도 같은 프로그램입니다. 작업을 큐에 넣고 실시간으로 지켜보려면 [터미널 UI](tui.md)(`lawlean`)를 쓰세요.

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

`--input-run` 이 없으면 각 입력 단계의 **current** run 을 읽습니다. 규칙은 모든 단계와 모든 종류의 run(전체, `--law`/`--article`/`--only` 범위 지정, 부분)에 같습니다. 성공한 run 은 그 단계의 `current/<stage>.txt` 가 없거나 이미 없어진 run 을 가리킬 때만 자동으로 current 가 되고, 그렇지 않으면 기존 current 가 유지되어 `runs adopt` 가 필요합니다. 매 실행 뒤 CLI 는 current 가 되었는지, 아니라면 이유와 adopt 방법을 한 줄로 출력합니다. `run --json` 은 `current`, `adoption_reason` 필드로, manifest 는 `adoption` 으로 같은 내용을 담습니다. 포인터가 지워진 run 을 가리키면 이후 단계는 그렇게 알리는 오류로 멈추며, `runs ls --stage <stage>` 와 `runs adopt <run_id>` 로 고칩니다.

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

`lawlean-cli config show` 는 모든 유효 값과 그 값이 어느 파일, 환경 변수, 기본값에서 왔는지를 출력합니다(스크립트용은 `--json`). `lawlean-cli config init` 는 `~/.lawlean/settings.json` 이 없을 때 설명이 달린 예시 파일을 만들며, 이미 있는 파일은 덮어쓰지 않습니다.

우선순위(낮은 것부터):

| 순서 | 층 | 위치 |
|---|---|---|
| 1 | 기본값 | 코드 안 |
| 2 | 사용자 설정 | `~/.lawlean/settings.json` (`LAWLEAN_SETTINGS_FILE`) |
| 3 | OS 사용자 설정 (이전 형식, 호환을 위해 유지) | `%APPDATA%\lawlean\config.toml`, `~/.config/lawlean/config.toml` (`LAWLEAN_USER_CONFIG`) |
| 4 | workspace 파일 | workspace 의 `lawlean.toml` |
| 5 | 환경 변수 | `LAWLEAN_DATA`, `LAWLEAN_OUT`, `LAWLEAN_BACKENDS` 등 |
| 6 | 명령줄 옵션 | `--workers`, `--backends` 등 |

- workspace: `LAWLEAN_WORKSPACE`, 없으면 현재 폴더에서 위로 올라가며 처음 만나는 `lawlean.toml` 폴더, 없으면 체크아웃 상위의 `data/` 가 있는 폴더.
- `ANTHROPIC_API_KEY` 같은 비밀 값은 환경 변수나 `~/.lawlean/secrets.json` 에 둡니다. 저장소 안에는 두지 않습니다. `settings.json` 은 이름이 비밀 값처럼 보이는 키(`..._KEY`, token, password)를 거부하고 `secrets.json` 을 안내합니다. pool 항목은 `api_key_env` 로 키 이름을 지정합니다.

`settings.json` 에는 `lawlean.toml` 과 같은 섹션(`paths`, `corpus`, `collection`, `backends`, `presets`, `daemon`)과 세 가지가 더 있습니다.

- `defaults.workers`: `--workers` 를 주지 않았을 때 쓰는 작업자 수(0이거나 없으면 min(8, CPU 수), 또는 pool 의 `workers`). `defaults.workers_max`: 실행 중인 작업에 줄 수 있는 최대 작업자 수.
- `pool`: 백엔드 풀. `LAWLEAN_BACKENDS` 파일의 내용 그대로이거나 `{"file": "pool.json"}` (settings.json 기준 상대 경로). `LAWLEAN_BACKENDS` 와 `--backends` 가 이보다 우선합니다.
- `hosts`: 별칭별 원격 호스트(`destination` 은 ssh 대상, `workspace` 는 그 호스트의 workspace 경로, `profile` 은 계산 프로필). `<workspace>/compute-profiles.local.toml` 과 `<workspace>/hosts.local.toml` (`[hosts.별칭]` 표)이 항목별로 덮어씁니다.

알 수 없는 키나 잘못된 형식의 값은 키와 파일 이름을 밝힌 오류가 됩니다. 형식은 저장소의 `docs/contracts/settings.schema.json` 에 있습니다. `~/.lawlean/settings.json` 예시:

```json
{
  "defaults": { "workers": 6, "workers_max": 16 },
  "pool": {
    "endpoints": [
      { "name": "local", "backend": "ollama", "base_url": "http://127.0.0.1:11434", "model": "qwen4:latest", "max_concurrency": 4 },
      { "name": "hosted", "backend": "openrouter", "api_key_env": "OPENROUTER_API_KEY", "model": "vendor/model:free", "max_concurrency": 2, "rpm": 20 }
    ]
  },
  "presets": { "pilot": { "stage": "01_enumerate", "params": { "only": ["개인정보보호법"] } } },
  "hosts": { "gpu1": { "destination": "gpu1-ssh", "workspace": "/data/lawlean", "profile": "large-unified" } }
}
```

이전 형식인 `config.toml` 과 workspace 의 `lawlean.toml` 은 같은 섹션을 TOML 로 씁니다.

```toml
[paths]
data = "data"
out = "out"

[presets.pilot]
stage = "01_enumerate"
params = { only = ["개인정보보호법"] }
```
