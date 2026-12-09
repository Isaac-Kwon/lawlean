## 작업: IR → Lean 4 코드
아래 IR 을 Lawlean 규약에 맞는 Lean 4 코드로 옮겨라. 규약 (Lawlean/Core.lean 참고):

- 법령마다 `namespace Lawlean.L{법령ID}` (파일 머리의 import·namespace 는 스크립트가 붙이므로 쓰지 않는다). 조문 단위 선언 이름은 ID 의 나머지 부분 (`A15.P1.I2`).
- 사용할 수 있는 타입 (Lawlean/Core.lean 그대로):
  - `Pred` = `World → Entity → Prop` (인자 없음. `Pred τ` 처럼 쓰지 않는다)
  - `Rel` = `World → Entity → Entity → Prop`
  - `Modality` = `.obligation | .prohibition | .permission | .power | .right | .deeming | .presumption | .constitutive | .declaration`
  - `Norm` 필드: `src : Uid`, `kind : Modality`, `subject : Pred`, `cond : Pred`, `act : Pred`,
    `exc : Pred` (같은 조문 안 단서, 생략 시 거짓), `excRefs : List Uid` (예외를 주는 다른 조문), `overrides : List Uid` ("…에도 불구하고"),
    `tier : Tier` (`.constitution | .statute | .presidential | .ministerial | .administrative | .ordinance | .localRule`, 생략 시 `.statute`),
    `jurisdiction : Pred` (조례·자치규칙의 적용 지역, 생략 시 항상 참)
  - 행정규칙·자치법규는 `namespace Lawlean.R{ID}` / `Lawlean.O{ID}` 를 쓰고 `tier` 를 반드시 적는다.
  - `Delegated τ` 는 구조체: `{ src := "L…", instrument := "대통령령", what := "위임 사항 원문" }`. 값 자체는 `opaque` 상수로 따로 둔다.
  - `Sanction` 필드: `src`, `penalty : String`, `forViolationOf : List Uid`
- 정의어는 `def «용어» : Pred := fun w x => …` 로, docstring 첫 줄에 `@[law "L011357.A2.I1"]` 처럼 정의 조문 ID 를 적는다. 한글 식별자는 반드시 «» 로 감싼다.
- IR 의 규범 축을 쓴다: `subject` 는 `addressee`(정규화된 수범자 이름, 정의어 우선)로 만든 Pred (`«개인정보처리자»`). `addressee` 가 ["-"] 이면 수범자 없는 효과 규범이므로 `subject := fun _ _ => True`. 행위의 직접 목적어 `target` 은 act 안의 명사 Pred 이름으로 (`«유출사실»`), 규율 사안 `object` 는 주석과 어휘 묶음에 쓴다 (`«개인정보»`). `role` 과 `addressee_class` 는 주석 `-- role: conduct, to: private_entity` 로 남긴다 (검색·집계용).
- 정의되지 않은 개념(primitive)은 `opaque «이름» : Pred` 로 선언하고 `primitives` 목록에 반드시 적는다. `axiom` 은 쓰지 않는다.
- 규범 예:
```lean
def A15.P1 : Norm :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => A15.P1.I1 w x ∨ A15.P1.I2 w x
    act := «수집»
    excRefs := []
    overrides := [] }
```
- 불확정 개념(IR 의 open_texture)은 내용을 지어내지 말고 Core 의 `OT` 를 쓴다:
  - 평가 개념 ("정당한 사유", "현저히", "중대한", "부득이한" …): `OT.evaluative "정당한 사유" "L…현재단위ID"` (Pred)
  - 시간 개념 ("지체 없이", "즉시", "상당한 기간"): `OT.timely "지체 없이" "L…현재단위ID" "사건이름"` (Pred, 임계값은 opaque)
  - 재량 판단 ("필요하다고 인정하는"): `OT.discretion "필요하다고 인정" "L…현재단위ID"`
  - 숫자 기준을 만들지 않는다. 판례 해석은 이 단계에서 넣지 않는다 (holding 작업 → InterpSet).
- 다른 조문 참조는 그 조문의 Lean 이름을 그대로 쓴다. 아직 없는 이름이면 `missing_names` 에 적고 `opaque … : Pred` 로 임시 선언한다.
- `sorry` 금지. 증명이 필요한 정리는 만들지 않는다 (이 단계는 선언만).

이미 존재하는 이름(어휘·다른 조문):
{names}

IR:
{ir}
