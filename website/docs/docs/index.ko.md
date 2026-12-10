# Lawlean 문서

**한국 법령을 Lean 4 로 형식화하기 위한 방법론과 도구.**

Lawlean 은 대한민국 현행 법령 전체를 대상으로, 조문을 기계가 검증할 수 있는 논리식(Lean 4)으로 옮기는 과정을 단계별로 나눈 파이프라인입니다. 원천 데이터는 [legalize-kr](https://github.com/legalize-kr) 계열의 마크다운 파일입니다: 법령, 행정규칙, 자치법규, 판례, 그리고 git 이력에서 꺼낸 법령 옛 판본.

```mermaid
flowchart LR
  A[법령 텍스트] -->|규칙| B[열거·ID]
  B -->|규칙| C[참조·정의어<br>관계도]
  C -->|규칙| D[정합성 분석]
  C -->|LLM| E[분류]
  E -->|LLM| F[중간표현 IR]
  F -->|LLM| G[Lean 선언]
  G -->|Lean| H[컴파일·충돌 검사]
  H --> I[사람 검토]
  H -.오류 피드백.-> G
```

## 핵심 생각

- **LLM 은 규칙으로 풀 수 없는 부분만 맡깁니다.** ID, 구조, 참조 해소, 정의어 범위는 모두 결정적(재현 가능한) 스크립트로 먼저 만들고, LLM 에는 그 결과를 묶은 "입력 패킷(packet)"을 줍니다. 로컬 모델이 틀려도 어디서 틀렸는지 추적할 수 있게 하기 위해서입니다.
- **모든 단위에 변하지 않는 ASCII ID** 를 붙입니다. `L011357.A15.P1` = 개인정보 보호법 제15조제1항. 같은 ID 가 Lean 이름, 파일명, DB 키로 그대로 쓰입니다. → [ID 체계](ids.md)
- **법령 간 거대 순환을 2층 구조로 풉니다.** 법령 참조 그래프에는 2,290개 법령이 얽힌 SCC(강한 연결 요소)가 있어서 법령 단위 import 순서를 만들 수 없습니다. 정의어(어휘층)와 규범(규범층)을 나눠 이 문제를 피합니다. → [Lean 설계](lean/index.md)
- **모름은 모름으로 둡니다.** "정당한 사유", "지체 없이" 같은 불확정 개념은 임의로 구체화하지 않고 `opaque` 로 남깁니다. 판례는 새 규칙이 아니라 출처가 붙은 *해석*으로 따로 기록합니다. → [불확정 개념과 판례](lean/open-texture.md)

## 법령 코퍼스 규모 (2026-12-09 스냅샷)

<div class="stat-grid" markdown>
<div><b>5,786</b><span>법령 파일</span></div>
<div><b>208,178</b><span>조</span></div>
<div><b>422,063</b><span>항</span></div>
<div><b>502,817</b><span>호</span></div>
<div><b>53,484</b><span>목</span></div>
<div><b>97.7%</b><span>법령 참조 해소율 (781k 중 763k)</span></div>
</div>

파싱 오류 0건, 번호 역행·중복 0건. 빈 조문 258건은 대부분 삭제 조문입니다.

## 어디서부터 읽을까

| 목적 | 문서 |
|---|---|
| 직접 돌려 보기 | [시작하기](getting-started.md) |
| 전부 무인 실행 | [시작하기 › 전부 한 번에](getting-started.md#run-all) |
| 왜 이렇게 설계했는지 | [방법론](methodology.md) |
| 각 스크립트가 무엇을 만드는지 | [파이프라인](pipeline/index.md) |
| LLM 프롬프트와 서버 설정 | [4. LLM 작업](pipeline/llm.md) |
| LLM 속도·정확도 측정 | [LLM 속도와 정확도](pipeline/bench.md) |
| 행정규칙·자치법규·판례 | [확장 코퍼스](pipeline/corpora.md) |
| Lean 타입과 규약 | [Lean 설계](lean/index.md), [예시](lean/example.md), [불확정 개념과 판례](lean/open-texture.md) |
| 결과 둘러보기 | [뷰어와 시각화](viewer.md) |
| 규칙 기반으로 찾은 법령 정합성 문제 | [3. 정합성 분석](pipeline/analyses.md) |
| 다음 계획 | [로드맵](roadmap.md) |

!!! warning "현재 상태"
    규칙 기반 단계는 네 코퍼스 모두에서 돌아갑니다. LLM 단계(4)는 프롬프트·스크립트·벤치마크가 준비돼 있고, 전체 코퍼스 LLM 결과는 아직 공개되지 않았습니다. `lean/Lawlean/Core.lean` 은 아직 `lake build` 로 확인해야 합니다.
