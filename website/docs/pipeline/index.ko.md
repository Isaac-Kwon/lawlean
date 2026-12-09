# 파이프라인 개요

| 단계 | 스크립트 | LLM | 산출물 | 소요 (전체 코퍼스) |
|---|---|:-:|---|---|
| 1 열거 | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | 약 1분 |
| 2 관계도 | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json`, `article_order/` | 약 1분 |
| 3 정합성 분석 | `03_analyses.py` | ✗ | `analysis/*.csv`, `summary.md` | 약 20초 |
| 4a 분류 | `04_llm_batch.py --task classify` | ✓ | `llm/classify/` | 조문당 1회 |
| 4b 참조 확정 | `04_llm_batch.py --task refcheck` | ✓ | `llm/refcheck/` | 애매·깨진 참조가 있는 조문만 |
| 4c IR | `04_llm_batch.py --task ir` | ✓ | `llm/ir/` | 핵심 단계 |
| 4d Lean 초안 | `04_llm_batch.py --task lean` | ✓ | `llm/lean/` | IR 만 입력 |
| 5 컴파일 | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | 오류를 4d 로 되먹임 |
| 6 검토 | (사람) | | primitive·axiom·open texture 목록 | |

```mermaid
flowchart TD
  R[(legalize-kr<br>kr/**/*.md)] --> E1[01_enumerate]
  E1 --> L[laws.jsonl<br>units.jsonl<br>parsed/]
  L --> E2[02_build_graph]
  E2 --> G[edges · terms · term_uses<br>law_order · article_order]
  G --> E3[03_analyses] --> AN[analysis/*.csv<br>summary.md]
  G --> P{{store.article_packet}}
  P --> C[4a classify]
  P --> RC[4b refcheck]
  P --> IR[4c ir]
  IR --> LE[4d lean]
  LE --> E5[05_lean_check]
  E5 -- 컴파일 오류 --> LE
  E5 --> GEN[lean/Lawlean/Gen/*.lean]
```

## 코드 구성

```
lawlean/   parse.py   마크다운 파서
           ids.py     ID 규칙
           refs.py    참조·정의 추출
           graph.py   강연결요소(SCC)·위상정렬
           store.py   LLM 입력 묶음(packet)
           ollama.py  HTTP 클라이언트 (표준 라이브러리만)
scripts/   01~05 단계
prompts/   system_base.md + task_*.md + schemas/*.json (Ollama 구조화 출력용)
lean/      Lawlean/Core.lean (공통 타입), Examples/PIPA_A15.lean (목표 출력 예시)
tests/     test_refs.py
```

전체 법령에 4a 를 돌리기 전에 **시범 법령 3~5개로 4a~5 를 끝까지** 돌려 IR 스키마를 고정하는 것을 권장합니다.
