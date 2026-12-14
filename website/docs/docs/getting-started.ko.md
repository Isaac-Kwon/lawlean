# 설치와 빠른 시작

## 필요한 것

- Python 3.11 이상과 git.
- 선택: Lean 단계에는 [elan](https://github.com/leanprover/elan) 으로 설치한 Lean 4 (버전은 `lean/lean-toolchain` 에 고정, `cd lean && lake build` 로 빌드).
- 선택: LLM 단계에는 LLM 백엔드, [데스크톱 앱](gui.md)에는 Node.js.

## 설치

**workspace** 는 저장소 체크아웃, 코퍼스(`data/`), 출력(`out/`)을 담는 폴더입니다.

```bash
mkdir workspace && cd workspace
git clone https://github.com/Isaac-Kwon/lawlean
cd lawlean
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
cd ..
```

반드시 편집 가능 모드(`-e`)로 설치합니다. 스크립트, 프롬프트, 스키마, `corpus.lock.json` 을 체크아웃에서 읽기 때문입니다. 추가 의존성: `pip install -e ".[llm]"` (Anthropic 클라이언트), `".[progress]"` (진행 막대), `".[dev]"` (테스트). Windows 에서는 `$env:PYTHONUTF8 = "1"` 을 설정합니다. 설정하지 않으면 한글 출력에서 콘솔이 오류를 낼 수 있습니다.

## 데이터 받기

결과는 `lawlean/corpus.lock.json` 에 적힌 코퍼스 커밋에 고정됩니다. 다른 커밋에서는 단계가 실행되지 않습니다.

```bash
git init data/legalize-kr
git -C data/legalize-kr config core.longpaths true      # needed on Windows
git -C data/legalize-kr fetch --depth 1 https://github.com/legalize-kr/legalize-kr 430ea6e88c58155121b8e0ea48b900a0a425aac3
git -C data/legalize-kr checkout --detach FETCH_HEAD
python lawlean/scripts/dev/check_pins.py --data data
```

행정규칙과 자치법규가 필요하면 `admrule-kr`, `ordinance-kr` 도 같은 방법으로 받습니다 (URL 과 커밋은 lock 파일에 있습니다). 점검 스크립트는 받지 않은 코퍼스까지 lock 파일의 모든 항목을 보고합니다.

## 첫 실행 (LLM 없음)

가상 환경을 켠 상태로 workspace 폴더에서 실행합니다.

```bash
lawlean-cli config                                    # workspace, data and out directories in use
lawlean-cli run 01_enumerate --set only=개인정보보호법      # one law; drop --set for every statute
lawlean-cli run 02a_alias_table
lawlean-cli run 02_build_graph
lawlean-cli run 03_analyses
lawlean-cli runs ls
```

각 명령은 run id 를 출력합니다. 결과는 `out/runs/<run_id>/` 에 있습니다. [실행 manifest](protocols/run.md) 를 참고하세요.

## 결과 보기

```bash
lawlean-cli index build                               # out/index/lawlean.duckdb
lawlean-cli search --include 동의 --limit 3
lawlean-cli query "select count(*) from laws"
lawlean-cli closure 개인정보처리자 --depth 1
```

## 다음

- [명령줄](cli.md): 전체 명령
- [데몬과 작업](daemon.md), [터미널 UI](tui.md): 여러 작업을 큐에 넣고 지켜보기. 터미널 UI 는 선택 사항입니다. `lawlean` 은 작업의 실시간 대시보드를, `lawlean --attach <run_id>` 는 어떤 run 이든 읽기 전용으로 보여 줍니다
- [파이프라인 단계](stages.md): LLM 단계를 포함한 모든 스크립트

## 이 사이트를 로컬에서 보기

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
