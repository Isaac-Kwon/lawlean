## 작업: IR → Lean 4 코드
아래 IR 을 Lawlean 규약에 맞는 Lean 4 코드로 옮겨라. 규약 (Lawlean/Core.lean 참고):

- 법령마다 `namespace Lawlean.L{법령ID}`. 조문 단위 선언 이름은 ID 의 나머지 부분 (`A15.P1.I2`).
- 정의어는 `def «용어» : Pred τ := …` 로, 정의 조문 ID 를 docstring 첫 줄에 `@[law "L011357.A2.I1"]` 형태 주석으로 남긴다.
- 정의되지 않은 개념(primitive)은 `opaque` 또는 `axiom` 으로 선언하고 `primitives` 목록에 반드시 적는다. 새로운 공리(axiom)는 사람 검토 대상이다.
- 규범은 `Norm` 구조체 값: `{ src := "L…", kind := .obligation, subject := …, cond := …, act := …, exceptions := […], overrides := […] }`.
- 위임 사항은 `Delegated "L…" τ` 형태의 매개 상수로 둔다 (하위법령 형식화 때 구체화).
- 다른 조문 참조는 그 조문의 Lean 이름을 그대로 쓴다. 아직 없는 이름이면 `missing_names` 에 적는다.
- `sorry` 금지. 증명이 필요한 정리는 만들지 않는다 (이 단계는 선언만).
- 한글 식별자는 반드시 «» 로 감싼다.

IR:
{ir}

이미 존재하는 이름(어휘·다른 조문):
{names}
