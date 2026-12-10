# Lean 설계

공통 타입은 `lean/Lawlean/Core.lean` 에 있습니다.

!!! warning
    v0.1 의 `Core.lean` 은 아직 `lake build` 로 검증하지 않은 초안입니다.

## 기본 타입

| 이름 | 정의 | 뜻 |
|---|---|---|
| `Uid` | `String` | 법령 단위 ID (`"L011357.A15.P1.I2"`) |
| `World` | `opaque` | 상황(사실관계). 시간이 필요하면 World 안에 넣는다 |
| `Entity` | `opaque` | 사람·기관·정보·물건 등 모든 개체 (단일 정렬) |
| `Pred` | `World → Entity → Prop` | 정의어·조건·행위의 기본형 |
| `Rel` | `World → Entity → Entity → Prop` | 2항 관계 (예: x 가 y 의 정보주체) |
| `Modality` | inductive | 의무·금지·허용·권한·권리·간주·추정·설치·선언 |
| `Tier` | inductive | 위계: 헌법, 법률, 대통령령, 총리령·부령, 행정규칙, 조례, 자치규칙 |
| `Norm` | structure | 규범 하나 |
| `Delegated τ` | structure | 하위법령에 위임된 내용의 플레이스홀더 |
| `Sanction` | structure | 제재 규정과 위반 대상 조문 |

**단일 정렬(one-sorted)** 을 택한 이유: 법령마다 "자", "기관", "정보", "물건" 의 경계가 다르고 정의어가 여러 종류를 넘나듭니다 (예: "개인정보처리자"는 공공기관·법인·단체·개인을 모두 포함). 정렬을 나누면 법령 간 어휘를 합칠 때 타입 변환이 폭발합니다. 대신 종류는 술어(`Pred`)로 표현합니다.

## 규범 (`Norm`)

규범 = **주체 · 조건 · 양태 · 행위** + 예외·배제 목록입니다. `cond` 가 성립하고 `exc` 가 성립하지 않을 때 `subject` 에게 `act` 에 관한 양태가 걸립니다.

| 필드 | 뜻 |
|---|---|
| `src` | 출처 단위 ID |
| `kind` | `Modality` |
| `tier` | `Tier` (기본 `.statute`) |
| `jurisdiction` | 적용 지역 (조례). 국가 법령은 모든 곳 |
| `subject`, `cond`, `act` | 주체·조건·행위 술어 |
| `exc` | 같은 조문 안의 단서("다만 …") |
| `excRefs` | 예외를 주는 다른 조문 ID |
| `overrides` | "…에도 불구하고" 로 배제하는 조문 ID |

파생 개념:

- `Norm.applies n w x` — 적용 지역 안이고, 주체이고, 조건이 성립하고, 예외가 아님
- `Norm.violatedBy n w x` — 의무인데 하지 않음, 또는 금지인데 함
- `Norm.licenses n w x` — 허용·권한·권리 규범이 그 행위를 정당화함
- `Conflict n m` — 어떤 상황에서 `n` 이 위반으로 만드는 행위를 `m` 이 허용함
- `HierarchyConflict upper lower` — 하위 규범이 상위 규범과 충돌 (위법성 검토 후보)

불확정 개념(`OT`), 판례 해석(`Interpretation`, `InterpSet`), 3값 판정(`Verdict`)은 [불확정 개념과 판례](open-texture.md), 시간에 따른 효력·충돌 해소·준용·간주와 추정·위임 한계·기간·헌재 결정(`Legal.lean`)은 [법령이라서 생기는 문제](legal.md) 에서 설명합니다.

## 2층 구조 {#two-layer}

법령 참조 그래프에 2,290개 법령짜리 순환이 있어서, 법령 하나를 Lean 파일 하나로 두고 서로 import 하게 만들 수 없습니다. 그래서 층을 나눕니다.

```mermaid
flowchart TB
  subgraph V[어휘층 Lawlean/Vocab/L{id}.lean]
    v1[정의어 def]
    v2[primitive opaque]
    v3[위임 플레이스홀더]
  end
  subgraph N[규범층 Lawlean/Norms/L{id}.lean]
    n1[Norm 값]
  end
  subgraph C[분석층 Lawlean/Checks/]
    c1[Conflict 등 성질 진술·증명]
  end
  V --> N --> C
  N -. 다른 규범은 Uid 문자열로만 .-> N
```

1. **어휘층** — 정의어(`def`), primitive(`opaque`), 위임 플레이스홀더. 정의어끼리만 참조하고, 정의어 의존은 대체로 비순환입니다 *[추정: 순환 정의는 refcheck 로 확인]*.
2. **규범층** — `Norm` 값. 다른 조문을 참조할 때는 상대 조문의 *조건·행위 술어* (어휘층)를 쓰거나, 규범 자체는 `Uid` 문자열로만 가리킵니다 (`excRefs`, `overrides`, `forViolationOf`). 그래서 규범층 파일끼리는 import 하지 않아도 됩니다.
3. **분석층** — 여러 법령의 규범을 모아 `Conflict` 같은 성질을 진술하고 증명합니다.

이 순서를 어느 정도로 지켜야 하는지는 참조의 종류에 따라 다릅니다. 규범은 다른 조문을 `Uid` 로만 가리키므로 참조 순환은 컴파일을 막지 않습니다. 막는 것은 정의어 의존인데, [3f 단계](../pipeline/graph.md#cycles) 결과 **정의어 순환은 작은 것 61개뿐(최대 조 8개, 항상 한 법령 안)** 이었습니다. 그래서 어휘층은 조문 단위로(정의어 그래프의 위상 순서로) 정렬하고 61개 묶음만 각각 `mutual` 블록에 넣으면 됩니다. 2층 분리는 유지하되 2,290개 법령 묶음을 따를 필요는 없어집니다.

## 이름 규약

- 규범·조문 단위: ID 의 법령 뒤 부분. `namespace Lawlean.L011357`, `def A15.P1 : Norm`.
- 정의어·primitive: 한글 그대로 `«개인정보처리자»`.
- 정의어 docstring 첫 줄에 출처를 `@[law "L011357.A2.I1"]` 형태로 남깁니다.
- *[결정 필요]* 한글 식별자 대신 로마자·영문 번역 이름을 쓸지. 현재안은 원문 보존 우선.

## 준용·간주·위임

| 장치 | Lean 표현 |
|---|---|
| 준용 | 대상 규범을 복제하고 읽기 변경(주체·기관명 치환)을 적용: `{ base with subject := …, src := "준용한 조문" }`. 읽기 변경은 IR 의 `issues` 에 명시 |
| 간주 (`deeming`) | 조건 성립 시 술어를 참으로 *정의* → 어휘층 `def` 의 선언을 ∨ 로 확장 |
| 위임 | 하위법령 형식화 전까지 `opaque`. 하위법령의 `delegation_fill` 정의문이 있으면 그 정의로 교체 |

## 금지 사항

- `sorry`, 근거 없는 `axiom`. 새 axiom 은 반드시 primitives 목록에 올리고 사람 승인을 받습니다.
- 불확정 개념("정당한 사유", "상당한 기간")을 임의의 수치·조건으로 구체화하는 것 → `opaque` 로 두고 `open_texture` 목록에 기록.

## 전문

??? abstract "lean/Lawlean/Core.lean"
    ```lean
    --8<-- "lean/Lawlean/Core.lean"
    ```
