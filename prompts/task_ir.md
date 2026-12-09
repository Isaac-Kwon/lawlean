## 작업: 중간표현(IR) 추출
아래 조문을 규범 단위로 분해해 IR JSON 으로 옮겨라. IR 은 Lean 코드 생성의 유일한 입력이 되므로 원문 정보를 빠뜨리지 말 것.

규칙
- 규범 하나 = 주체 + (조건) + 양태(kind) + 행위. 한 항에 규범이 여러 개면 나눈다. 각 규범의 `source` 는 가장 작은 단위 ID.
- `conditions` 는 원자 조건 목록(c1, c2 …), `condition_logic` 은 그 조합식. 예: "c1 ∧ (c2 ∨ c3)". "다음 각 호의 어느 하나" 는 ∨, "모두" 는 ∧.
- 원자 조건이나 행위가 다른 조문을 가리키면 `refs` 에 그 ID 를 넣는다 ([참조] 목록 사용).
- `exceptions`: "다만 … 그러하지 아니하다" 처럼 이 규범을 깨는 조건. 다른 조문에 있는 예외면 그 ID.
- `overrides`: "…에도 불구하고" 로 배제하는 조문 ID.
- 정의 조문이면 `definitions` 를 채운다: definiendum(용어), genus(상위 개념: "정보", "장치", "자" 등), differentia(구별 조건 목록), refs.
- 위임("대통령령으로 정하는 X")은 X 를 미정의 상수로 두고 `delegations` 에 적는다. 내용을 상상하지 않는다.
- 제재 조문이면 `sanction` 에 형벌/과태료와 `for_violation_of` (위반 대상 의무 규범 ID) 를 넣는다.
- 확신이 낮은 부분은 confidence 를 낮추고 issues 에 이유를 쓴다.

입력:
{packet}
