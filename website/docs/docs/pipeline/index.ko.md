# 파이프라인 개요

Lawlean 은 legalize-kr 계열의 네 코퍼스를 다룹니다: **법령**(legalize-kr), **행정규칙**(admrule-kr), **자치법규**(ordinance-kr), **판례**(precedent-kr). 여기에 legalize-kr 의 git 이력에서 꺼낸 **법령 옛 판본**이 더해집니다.

## 단계

| 단계 | 스크립트 | LLM | 주요 산출물 | 문서 |
|---|---|:-:|---|---|
| 1 법령 열거 | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | [1. 열거](enumerate.md) |
| 1b 확장 열거 | `01b_enumerate_ext.py --corpus admrule\|ordinance\|precedent` | ✗ | `docs_*.jsonl`, `units_*.jsonl` | [확장 코퍼스](corpora.md) |
| 1c 헌재 결정례 | `01c_ccourt.py import\|fetch` | ✗ | `ccourt.jsonl` | [법령이라서 생기는 문제](../lean/legal.md#ccourt) |
| 2a 약칭표 | `02a_alias_table.py` | ✗ | `aliases_global.json` | [확장 코퍼스](corpora.md#2a) |
| 2 법령 관계도 | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json` | [2. 관계도](graph.md) |
| 2b 행정규칙·자치법규 관계도 | `02b_ext_graph.py --corpus …` | ✗ | `edges_admrule.jsonl`, `edges_ordinance.jsonl` | [확장 코퍼스](corpora.md#2b) |
| 2c 판례 관계도 | `02c_precedent_graph.py` | ✗ | `edges_precedent.jsonl`, `versions/` | [확장 코퍼스](corpora.md#2c) |
| 3 법령 분석 | `03_analyses.py` | ✗ | `analysis/*.csv` | [3. 정합성 분석](analyses.md) |
| 3b 코퍼스 간 분석 | `03b_ext_analyses.py` | ✗ | `analysis_ext/*.csv` | [3. 정합성 분석](analyses.md#3b) |
| 3c 불확정 개념 등록부 | `03c_open_texture.py` | ✗ | `open_texture/registry.jsonl` | [불확정 개념과 판례](../lean/open-texture.md) |
| 3d 법령 특유 구조 점검 | `03d_legal_checks.py` | ✗ | `legal/*.jsonl`, `legal/*.csv` | [법령이라서 생기는 문제](../lean/legal.md#structures) |
| 3e 시간 | `03e_temporal.py drift\|snapshot\|diff` | ✗ | `temporal/` | [법령이라서 생기는 문제](../lean/legal.md#time) |
| 3f 단위별 순환 | `03f_unit_cycles.py` | ✗ | `analysis/unit_cycles.*` | [2. 관계도](graph.md#cycles) |
| 4a–d 분류·참조확정·IR·Lean | `04_llm_batch.py --task …` | ✓ | `llm/{task}/` | [4. LLM 작업](llm.md) |
| 4e 판례 해석 | `04_llm_batch.py --task holding --corpus precedent` | ✓ | `llm/holding/` | [4. LLM 작업](llm.md#holding) |
| 4f 충돌 검토 | `04_llm_batch.py --task conflict` | ✓ | `llm/conflict/` | [법령이라서 생기는 문제](../lean/legal.md#conflicts) |
| 5 컴파일 | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | [5. Lean 컴파일](lean-check.md) |
| 6 충돌 | `06_conflicts.py collect\|report` | ✗ | `conflicts/report.md`, `conflicts.json` | [법령이라서 생기는 문제](../lean/legal.md#conflicts) |
| 7 시각화 | `07_visualize.py ego\|laws\|dashboard` | ✗ | `viz/*.html` | [뷰어와 시각화](../viewer.md#visualize) |
| — 뷰어 | `viewer/indexer/build_index.py` + 앱 | ✗ | `viewer.sqlite` | [뷰어와 시각화](../viewer.md) |
| — LLM 벤치마크 | `bench_llm.py` | ✓ | `bench/*.csv`, `bench/*.md` | [LLM 속도와 정확도](bench.md) |

```mermaid
flowchart TD
  subgraph SRC[원천]
    S1[(legalize-kr)]
    S2[(admrule-kr<br>ordinance-kr)]
    S3[(precedent-kr)]
    S4[(legalize-kr.git<br>이력)]
  end
  S1 --> E1[01 열거]
  S2 --> E1b[01b 확장 열거]
  S3 --> E1b
  E1 & E1b --> A2a[02a 약칭표]
  A2a --> G2[02 법령 관계도]
  A2a --> G2b[02b 행정규칙·자치법규]
  E1b --> G2c[02c 판례 관계도]
  S4 --> G2c
  G2 & G2b & G2c --> AN[03 / 03b–03f 분석]
  G2 & G2c --> P{{입력 패킷}}
  P --> L4[04 classify · refcheck · ir · lean · holding]
  L4 --> E5[05 lean_check]
  E5 -- 오류 --> L4
  AN & L4 & E5 --> CF[06 충돌<br>+ 04 conflict 검토]
  AN & L4 & E5 & CF --> V[07 시각화 · 뷰어]
```

## 한 번에 실행

`scripts/run_all.sh` 가 전 과정을 무인으로, 끊겨도 이어서 돌립니다: [시작하기](../getting-started.md#run-all). 규칙 단계만은 `scripts/run_rules.sh`, LLM 배치만은 `scripts/run_llm_all.sh`.

## 코드 구성

```
lawlean/    corpus/parse.py           마크다운 파서
            corpus/ids.py             ID 규칙
            corpus/corpora.py         코퍼스별 어댑터, 위계(tier)
            corpus/history.py         git 이력에서 옛 판본 꺼내기
            corpus/precedent_refs.py  판례 참조조문·참조판례 파서
            graph/refs.py             참조·정의 추출
            graph/order.py            SCC(강한 연결 요소)·위상정렬
            graph/legal.py            준용·간주·경과규정·기간(deadline())
            llm/store.py              LLM 입력 패킷(packet)
            llm/ollama.py             LLM 클라이언트: Ollama 또는 OpenAI 호환(vLLM/SGLang), 표준 라이브러리만
            quality/evalmetrics.py    bench_llm 정확도 지표
            platform/log.py           출력 수준·진행 막대
scripts/    01 … 07, bench_llm.py, run_all.sh, run_rules.sh, run_llm_all.sh
prompts/    system_base.md + task_*.md + schemas/*.json
lean/       Lawlean/Core.lean, Lawlean/Legal.lean, Examples/PIPA_A15.lean, Examples/Precedent_Template.lean
viewer/     indexer/build_index.py, app/ (Electron + 웹 서버)
server/     Ollama 튜닝·vLLM 실행 스크립트
gold/       bench_llm 용 사람 정답
tests/      test_refs.py
```

## 출력 수준

모든 스크립트: `-q` 조용히, 기본은 진행 막대(경과<남은 시간, 속도), `-v` 문서마다 한 줄, `-vv` 해석(참조 해소·LLM 결과)마다 한 줄, `-vvv` 프롬프트와 JSON 원문까지. 환경변수 `LAWLEAN_VERBOSE=0..4` 로도 지정합니다.
