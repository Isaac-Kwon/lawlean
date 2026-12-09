# Lawlean — 한국 법령 → Lean 4 형식화 도구 (v0.1)

방법론과 규약은 **[INSTRUCTIONS.md](INSTRUCTIONS.md)**, LLM 기초 instruction 은 `prompts/system_base.md`.

## 빠른 시작
```bash
pip install -r requirements.txt
git clone --depth 1 https://github.com/legalize-kr/legalize-kr data/legalize-kr

python scripts/01_enumerate.py   --repo data/legalize-kr --out out      # 법령·조문 열거 (~1분)
python scripts/02_build_graph.py --out out                              # 참조·정의어 관계도 (~1분)
python scripts/03_analyses.py    --out out                              # 정합성 분석 → out/analysis/summary.md

export OLLAMA_HOST=http://<tailscale-host>:11434  LAWLEAN_MODEL=qwen4:latest
python scripts/04_llm_batch.py --out out --ping
python scripts/04_llm_batch.py --out out --task ir --law 개인정보보호법 --dry-run   # 프롬프트 확인
python scripts/04_llm_batch.py --out out --task classify --law 개인정보보호법 --workers 4
python scripts/04_llm_batch.py --out out --task ir --law L011357 --articles A2,A15
python scripts/04_llm_batch.py --out out --task lean --law L011357
python scripts/05_lean_check.py --out out --lean-root lean --law L011357      # Lean 설치 필요

python tests/test_refs.py
```

## 구성
```
lawlean/   parse.py(마크다운 파서) ids.py(ID 규칙) refs.py(참조·정의 추출) graph.py(SCC)
           store.py(LLM 입력 묶음) ollama.py(HTTP 클라이언트, 표준 라이브러리만)
scripts/   01~05 단계
prompts/   system_base.md + task_*.md + schemas/*.json (Ollama 구조화 출력용)
lean/      Lawlean/Core.lean (공통 타입), Examples/PIPA_A15.lean (목표 출력 예시)
sample_out/  개인정보 보호법·민법 등 6개 파일로 돌린 1·2단계 결과 + 전체 코퍼스 분석 요약
```
