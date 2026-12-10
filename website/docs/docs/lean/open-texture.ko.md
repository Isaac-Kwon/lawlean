# 불확정 개념과 판례

"정당한 사유", "지체 없이", "상당한 기간", "필요하다고 인정하는" 같은 표현은 판단을 법원·행정청에 맡깁니다. Lawlean 은 이를 채워 넣지도, 무시하지도 않고 네 겹으로 다룹니다. 모두 `Core.lean` 에 정의돼 있습니다.

## 1. 조문별 opaque 술어 (`OT`)

같은 표현이라도 조문마다 뜻이 다를 수 있으므로 표현**과** 단위 ID 를 인자로 받습니다.

```lean
OT.evaluative "정당한 사유" "L011357.A15.P1"   -- 평가 개념: 정당한 사유, 현저히, 중대한, 부득이한 …
OT.discretion "필요하다고 인정" "L…"          -- 행정청의 재량 판단
```

형식화는 이 술어를 조건으로만 쓰고 내용을 정의하지 않습니다.

## 2. 시간·양 개념 = 임계값

```lean
OT.timely "지체 없이" uid "통지"   -- := elapsed "통지" w x ≤ OT.threshold "지체 없이" uid
```

임계값(일)은 `opaque` 입니다. 판례가 "7일이 지나 통지한 것은 지체 없이 한 것이 아니다" 라고 하면 `ThresholdBound` 로 상한만 기록합니다 (`hi := 6`).

## 3. 해석 묶음 (`InterpSet`)

판례는 **규범이 아니라 해석**입니다. `Interpretation` 은 판시사항을 출처와 함께 기록합니다.

| 필드 | 뜻 |
|---|---|
| `src` | 판시사항 ID, 예: `"J219891.H1"` |
| `articles` | 해석 대상 조문 (옛 판본이면 `"L001706@58435.A568"`) |
| `ruleType` | `sufficient` (사실 → 개념), `necessary` (개념 → 사실), `notSufficient` (반례), `definition` (↔) |
| `concept`, `facts` | 술어 |

`Interpretation.statement` 가 명제로 바꿉니다. 해석은 `InterpSet` 으로 묶고(`InterpSet.ofList`, `InterpSet.and`), 정리는 `I.holds → …` 꼴이라 어떤 해석을 가정했는지가 드러납니다. 묶음을 바꿔 끼우면 (대법원만 / 하급심 포함 / 특정 시점 이전 판례만) 결론이 어떻게 달라지는지 비교할 수 있습니다.

## 4. 3값 판정 (`Verdict`)

`Judged I c w x v` 는 해석 묶음 `I` 아래에서 개념 `c` 가 상황 `(w, x)` 에서 성립하는지를 `.yes`, `.no`, 또는 `I` 가 어느 쪽도 함의하지 않는 `.undetermined` 로 명세합니다. **미정 지점이 곧 재량·사법 판단 지점**이고, 전체 법령에서 이런 지점을 세는 것 자체가 분석 결과가 됩니다.

## 위계와 지역

`Norm` 에는 `tier` (`Tier`: 헌법 > 법률 > 대통령령 > 총리령·부령 > 행정규칙 > 조례 > 자치규칙) 와 `jurisdiction` 술어(조례의 적용 지역, 국가 법령은 모든 곳)가 있습니다. `Norm.applies` 는 지역 조건을 포함합니다. `HierarchyConflict upper lower` 는 하위 규범이 상위 규범과 충돌하는 경우로, 위법성 검토 후보입니다.

## 3c. 불확정 개념 등록부 {#3c}

`scripts/03c_open_texture.py --out out [--corpus law --corpus admrule --corpus ordinance]` → `out/open_texture/`

법령·행정규칙·자치법규의 모든 출현을 찾아 `OT.*` 와 1:1 로 대응시킵니다.

| 카테고리 | 예 | Lean |
|---|---|---|
| evaluative | 정당한 사유, 현저히, 중대한, 부득이한 | `OT.evaluative "표현" "단위ID"` |
| temporal | 지체 없이, 즉시, 상당한 기간 | `OT.timely "표현" "단위ID" "사건"` |
| discretion | 필요하다고 인정하는, 적절한 조치 | `OT.discretion "표현" "단위ID"` |

등록부 항목(`registry.jsonl`: `id, phrase, category, unit, doc, lean, precedents`)마다, 같은 조문을 참조조문으로 들면서 판시사항에 같은 표현이 나오는 판례를 해석 후보로 붙입니다. `by_phrase.csv` 는 표현별 출현 수와 판례가 붙은 비율입니다. `holding` 작업이 `threshold` 를 뽑으면 `ThresholdBound` 로 옮깁니다.

## 판례 회귀 테스트

`lean/Lawlean/Examples/Precedent_Template.lean` 이 의도한 흐름을 보여 줍니다: 판시사항을 `Interpretation` 으로 기록하고, 사람이 승인한 뒤에만 `axiom` 으로 올리고, 판례의 사실관계와 결론을 형식화된 법령이 재현해야 하는 `example` 로 적습니다.

```lean
--8<-- "lean/Lawlean/Examples/Precedent_Template.lean"
```
