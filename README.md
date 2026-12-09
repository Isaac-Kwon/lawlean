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

## 전부 한 번에 (무인 실행)

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt tqdm
export OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest WORKERS=4
tmux new -s lawlean 'scripts/run_all.sh data out'     # 또는: nohup scripts/run_all.sh data out >/dev/null 2>&1 &
```

- 원본 clone → 01~03c 규칙 단계 → 시각화 → 04 LLM 배치까지 순서대로. 끊겨도 같은 명령으로 이어서 실행 (끝난 규칙 단계는 `out/.done/`, LLM 은 jsonl 에 있는 건 건너뜀).
- 로그 `out/logs/run_all_*.log`, LLM 진행 `out/llm/<task>/_progress.json`. 옵션은 `scripts/run_all.sh` 머리말 참고 (`SKIP_LLM`, `SHARD`, `REDO`, `UPDATE`).
- 디스크 약 30GB (원본 7GB + 산출물 17GB+), 메모리 16GB 이상 권장. 규칙 단계만 몇 시간, LLM 단계는 서버 속도에 따라 수일~수주.

## LLM 속도

`scripts/bench_llm.py` 로 동시 요청 수×thinking 별 처리량과 정확도(스키마 오류·언어 섞임·지어낸 ID·규칙 기반 참조 일치도·설정 간 일치도, gold 정답 대비 — [gold/README.md](gold/README.md))를 재고, `server/` 의 스크립트로 Ollama 를 튜닝하거나 vLLM(OpenAI 호환, `LAWLEAN_BACKEND=openai`)으로 바꾼다. 자세한 건 [server/README.md](server/README.md).

## 출력 수준 · 진행 막대

모든 스크립트: `-q` 조용히, 기본은 진행 막대(경과<남은 시간, 속도), `-v` 문서마다, `-vv` 해석(참조 해소·LLM 결과)마다 한 줄, `-vvv` 프롬프트와 JSON 원문까지. 환경변수 `LAWLEAN_VERBOSE=0..4` 로도 지정.

## 시각화

```bash
python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1 --html out/viz/pipa15.html   # 조문 중심 관계망
python scripts/07_visualize.py laws --out out --top 150 --html out/viz/laws.html                       # 법령 인용망
python scripts/07_visualize.py dashboard --out out --html out/viz/dashboard.html                       # 분석 요약 차트
```
관계망은 vis-network 를 CDN 에서 불러오므로 인터넷 되는 브라우저로 연다.

## 구성
```
lawlean/   parse.py(마크다운 파서) ids.py(ID 규칙) refs.py(참조·정의 추출) graph.py(SCC)
           store.py(LLM 입력 묶음) ollama.py(HTTP 클라이언트, 표준 라이브러리만)
scripts/   01~05 단계
prompts/   system_base.md + task_*.md + schemas/*.json (Ollama 구조화 출력용)
lean/      Lawlean/Core.lean (공통 타입), Examples/PIPA_A15.lean (목표 출력 예시)
sample_out/  개인정보 보호법·민법 등 6개 파일로 돌린 1·2단계 결과 + 전체 코퍼스 분석 요약
```
