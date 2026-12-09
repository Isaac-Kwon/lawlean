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

## 이 문서 사이트를 로컬에서 보기

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
