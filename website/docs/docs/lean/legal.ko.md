# 법령이라서 생기는 문제

법령은 규칙 목록만으로는 다루기 어렵습니다. 서로 충돌하고 메타 규칙으로 해소되며, 시간에 따라 바뀌고, 다른 조문을 준용하고, 간주·추정하고, 한계 안에서 위임하고, 기간을 특유의 방식으로 세고, 헌법재판소가 효력을 없애기도 합니다. 이 페이지는 Lawlean 이 각각을 어떻게 다루는지 설명합니다.

- Lean: `lean/Lawlean/Legal.lean` (초안, 컴파일 전)
- Python: `lawlean/graph/legal.py`, `scripts/03d_legal_checks.py`, `scripts/03e_temporal.py`, `scripts/06_conflicts.py`, `scripts/01c_ccourt.py`

## 충돌을 찾은 다음 {#conflicts}

찾는 것으로 끝나지 않습니다. 모든 후보가 세 단계를 거칩니다.

```bash
python scripts/06_conflicts.py collect --out out        # 후보 수집, 규칙 기반 해소, 판례 연결
python scripts/04_llm_batch.py --out out --task conflict --all   # LLM 검토
python scripts/06_conflicts.py report --out out         # 읽기 쉬운 목록
```

```mermaid
flowchart LR
  D1[03d 정의 범위 충돌] --> C
  D2[03d 위임 근거 없음] --> C
  D3[03e 개정 누락] --> C
  D4[LLM ir issues] --> C
  D5[Lean Conflict 증명] --> C
  C[06 collect<br>candidates.jsonl] --> L[04 --task conflict]
  L --> R[06 report<br>report.md · report.csv · conflicts.json]
```

1. **분류**: 추출 오류, 형식화 오류(IR·Lean 이 원문을 잘못 옮김), 충돌 아님(적용 범위가 안 겹침), 실제 충돌. 오류는 IR·Lean 재생성으로 돌려보냅니다.
2. **해소 규칙 순서**: 상위법 우선(`Tier`) → 명시적 배제("…에도 불구하고", "다른 법률에 특별한 규정이 있는 경우") → 특별법 우선(적용 범위가 더 좁은 쪽, `MoreSpecific`) → 신법 우선(나중 공포). `Resolves a b r` 은 규칙 `r` 이 맞게 적용됐다는 것이 무슨 뜻인지 진술합니다.
3. **안 풀리면 → 해석 필요**: 두 조문 중 하나를 인용한 판례를 같이 묶습니다.
4. **반례**: LLM 이 두 조문이 양립할 수 없는 구체적 사실관계를 쓴다 (`Counterexample`).
5. **출력**: `conflicts/report.md`, `report.csv`, `conflicts.json` (스키마 `lawlean.conflicts/v1`, 뷰어용).

개정 누락(drift)은 규범 충돌이 아니라 입법 정비 문제입니다. 검토에서 `no_conflict` 로 두고 이유에 "정비 필요" 를 적습니다.

## 시간: 판본과 시점 {#time}

- legalize-kr 의 git 이력이 법령별 판본 체인입니다. 커밋 날짜는 공포일이고, 시행일은 판본마다 frontmatter 에 있습니다. 1970년 이전은 git 날짜가 뭉개져 `ambiguous` 로 표시합니다.
- Lean 에서 `Validity` 는 규범의 효력 기간, `VNorm` 은 규범과 효력 기간의 쌍입니다. `inForceAt ns d` 가 날짜 `d` 에 유효한 규범을 고르고, `ConsistentAt ns d` 는 그것들이 충돌하지 않는다는 명제입니다.

| 명령 | 하는 일 | 출력 |
|---|---|---|
| `03e_temporal.py drift` | 지금 없는 단위를 가리키는 참조마다 대상 법령의 판본 체인을 거슬러 그 조문을 없앤 개정을 찾고, 인용하는 법령이 그 뒤에 개정됐는지 확인 | `temporal/drift.csv`, `drift_summary.md` (`drift_src_not_updated` = 정비 누락) |
| `03e_temporal.py snapshot --at 날짜` | 그 날 유효했던 판본 목록 | `temporal/in_force_<날짜>.jsonl` → `ConsistentAt` 입력 |
| `03e_temporal.py diff --at A --at2 B [--law X]` | 두 시점 사이 바뀐 것, `--law` 면 조문 단위 | `temporal/diff_<A>_<B>.csv` — 충돌을 만든 개정 찾기 |

세 명령 모두 `--history-git data/legalize-kr.git` 이 필요합니다. 판례는 선고일에 유효했던 판본에 묶이고(2c 단계), 판본을 못 찾으면 `version_note` 를 붙일 뿐 현행본으로 몰래 바꾸지 않습니다. 부칙의 경과규정("종전의 규정에 따른다")은 `legal/transitional.jsonl` → `Transitional` (기준 시점 이전 사실엔 옛 규정, 이후엔 새 규정).

## 법령 특유 구조 {#structures}

`scripts/03d_legal_checks.py --out out --repo data/legalize-kr` → `out/legal/`

| 구조 | 한국어 | 추출 결과 | Lean |
|---|---|---|---|
| 준용 | 준용 (+ "이 경우 'A'는 'B'로 본다" 치환) | `mutatis.jsonl` | `Mutatis.toNorm` |
| 간주 (반증 불가) | "…로 본다" | `deeming.jsonl`, kind=deeming | `Deeming` |
| 추정 (반증 가능) | "…로 추정한다" | `deeming.jsonl`, kind=presumption | `Presumption` (`rebut` 포함) |
| 겹친 예외 | 본문 < 단서 < 단서의 단서 | IR `exceptions` | `Defeasible.Outcome` |
| 위임 한계 | 위임입법의 한계 | `ultra_vires.csv` | `DelegationScope`, `UltraVires` |
| 기간 | 민법 §157 초일 불산입, §160, §161 공휴일 순연 | `periods.jsonl`, `lawlean.graph.legal.deadline()` | `Period`, `WithinPeriod` |
| 정의 범위 | 이 법/장/조에서 | `term_scope_conflicts.csv` | 법령별 어휘 네임스페이스 |
| 헌재 결정 | 위헌 · 헌법불합치 · 한정위헌 | `cc_decisions.jsonl` (+ `01c_ccourt.py`) | `CCDecision.voidFrom` |
| 일반 원칙 | 신의칙 · 권리남용 · 비례원칙 | 결론에 단서 | `GeneralPrincipleCaveat` |
| 지역 범위 | 조례의 지역 | `Norm.jurisdiction` | `Norm.jurisdiction` |

`term_scope_conflicts.csv` 는 서로 인용하는 법령(법-시행령 등) 사이의 다른 정의만 남긴다 (실제 충돌 후보). `ultra_vires.csv` 는 시행령·시행규칙이 "법 제N조에 따라 …령으로 정하는" 이라 하는데 그 조문에 위임 문구가 없는 경우입니다.

### 헌재 결정례 {#ccourt}

legalize-kr·precedent-kr 에는 없고, 법령 본문의 위헌 표시는 13건 정도뿐이다 (03d 가 잡음). 전체를 다루려면:

```bash
python scripts/01c_ccourt.py import --file decisions.csv   # case_no, decided, result, law, article, deadline
python scripts/01c_ccourt.py fetch --oc <OC 아이디>        # open.law.go.kr API (엔드포인트 미검증)
```

결과(`unconstitutional`, `nonconforming`, `limited_unconstitutional`, `limited_constitutional`, `constitutional`, `dismissed`, 불합치면 시한)는 03d 가 `legal/cc_decisions.jsonl` 로 합칩니다. `CCDecision.voidFrom` 이 조문이 효력을 잃는 날짜를 줍니다.

!!! warning "형식적 결론"
    형식적 결론은 형식적일 뿐입니다. 신의성실 같은 일반 원칙이 개별 사건의 결과를 바꿀 수 있고, 보고서에도 그렇게 적습니다.

## 전문

??? abstract "lean/Lawlean/Legal.lean"
    ```lean
    --8<-- "lean/Lawlean/Legal.lean"
    ```
