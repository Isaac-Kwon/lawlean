# 시작하기

## 준비물

- Python 3.10 이상, `pip install -r requirements.txt` (PyYAML 만 필요. LLM 클라이언트는 표준 라이브러리만 씁니다)
- 원천 데이터: legalize-kr 저장소
- (4단계) Ollama 서버. 원격 서버라면 Tailscale 등으로 `:11434` 에 접근할 수 있어야 합니다.
- (5단계) Lean 4 와 `lake` ([elan](https://github.com/leanprover/elan) 으로 설치)

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt
git clone --depth 1 https://github.com/legalize-kr/legalize-kr data/legalize-kr
```

## 전부 한 번에 (무인 실행) {#run-all}

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt tqdm
export OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest WORKERS=4
tmux new -s lawlean 'scripts/run_all.sh data out'     # 또는: nohup scripts/run_all.sh data out >/dev/null 2>&1 &
```

`run_all.sh` 는 원천 저장소 네 개(+ 옛 판본용 legalize-kr 전체 이력 bare clone)를 받은 뒤 18단계를 순서대로 돌립니다: 규칙 단계 01 → 03f, 충돌 수집(06), 시각화, LLM 배치(충돌 검토와 충돌 보고서 포함). 끊기면 같은 명령을 다시 실행하면 됩니다. 끝난 규칙 단계는 `out/.done/` 에 표시되고, LLM 은 jsonl 에 이미 있는 건을 건너뜁니다.

| 변수 | 뜻 |
|---|---|
| `OLLAMA_HOST`, `LAWLEAN_MODEL` | LLM 서버와 모델 (LLM 단계에 필수) |
| `WORKERS=4` | 동시 요청 수 (서버의 병렬 슬롯과 맞추기) |
| `SHARD=0/1` | 서버 여러 대일 때 `0/2`, `1/2` … |
| `SKIP_LLM=1` | 규칙 단계만 |
| `REDO=1` | 규칙 단계를 처음부터 다시 (`out/.done` 무시) |
| `UPDATE=1` | 원천 저장소 `git pull` |
| `LAWLEAN_VERBOSE=1` | 0 조용히 / 1 진행 막대 / 2 문서 / 3 해석 / 4 전부 |

- 로그 `out/logs/run_all_*.log`, LLM 진행 `out/llm/<task>/_progress.json`.
- 디스크 약 30GB (원천 7GB + 산출물 17GB+), 메모리 16GB 이상 권장. 규칙 단계는 몇 시간, LLM 단계는 서버 속도에 따라 수일~수주 ([LLM 속도와 정확도](pipeline/bench.md)).
- Lean 컴파일(5단계)은 Lean 이 설치된 머신에서 따로 돌립니다.
- 규칙 단계만 `scripts/run_rules.sh DATA OUT`, LLM 배치만 `scripts/run_llm_all.sh OUT [SHARD]`.

아래는 단계를 하나씩 손으로 돌리는 방법입니다.

## 규칙 기반 단계 (1~3) — LLM 없이 약 2분

```bash
python scripts/01_enumerate.py   --repo data/legalize-kr --out out   # 법령·조문 열거 (~1분)
python scripts/02_build_graph.py --out out                           # 참조·정의어 관계도 (~1분)
python scripts/03_analyses.py    --out out                           # 정합성 분석 → out/analysis/summary.md
```

일부 법령만 보고 싶으면 `--only` 로 `kr/` 아래 디렉터리 이름을 지정합니다 (반복 가능).

```bash
python scripts/01_enumerate.py --repo data/legalize-kr --out out_pipa --only 개인정보보호법
```

## LLM 단계 (4)

```bash
export OLLAMA_HOST=http://<tailscale-host>:11434
export LAWLEAN_MODEL=qwen4:latest

python scripts/04_llm_batch.py --out out --ping                                     # 연결·모델 확인
python scripts/04_llm_batch.py --out out --task ir --law 개인정보보호법 --dry-run    # 프롬프트만 저장
python scripts/04_llm_batch.py --out out --task classify --law 개인정보보호법 --workers 4
python scripts/04_llm_batch.py --out out --task ir   --law L011357 --articles A2,A15
python scripts/04_llm_batch.py --out out --task lean --law L011357
```

`--law` 에는 법령 uid(`L011357`), `kr/` 디렉터리명, 법령명 중 아무것이나 쓸 수 있습니다. 결과는 법령별 jsonl 에 덧붙여지고, 이미 성공한 항목은 다시 실행할 때 건너뜁니다.

## Lean 단계 (5)

```bash
cd lean && lake build && cd ..                                   # Core.lean 먼저 확인
python scripts/05_lean_check.py --out out --lean-root lean --law L011357
```

## 테스트

```bash
python tests/test_refs.py
```

## 뷰어

```bash
python viewer/indexer/build_index.py --out out
cd viewer/app && npm install && npm start -- --db ../../out/viewer.sqlite
```

[뷰어와 시각화](viewer.md) 참고.

## 이 문서 사이트를 로컬에서 보기

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
