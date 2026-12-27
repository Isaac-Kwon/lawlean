## 작업: 충돌 후보 검토 (conflict)
규칙 기반 검출기가 아래 두 조문(a, b)을 충돌 후보로 올렸다. 원문을 읽고 판단하라.

1. verdict
   - `extraction_error`: 검출기가 잘못 뽑음 (다른 조문, 다른 용어, 문맥상 무관)
   - `formalization_error`: 형식화(IR/Lean)가 원문을 잘못 옮겨서 생긴 가짜 충돌
   - `no_conflict`: 둘 다 맞게 읽었지만 적용 범위가 겹치지 않음 (정의 범위가 각 법률 안, 주체·조건이 다름 등)
   - `real_conflict`: 같은 사실관계에 두 조문이 양립할 수 없는 결론을 냄
2. resolution (real_conflict 일 때): 위에서부터 적용
   - `superior` 상위법 우선 (헌법 > 법률 > 대통령령 > 총리령·부령 > 행정규칙, 조례는 법령의 범위 안)
   - `explicit` 조문이 직접 정함 ("…에도 불구하고", "다른 법률에 특별한 규정이 있으면 그에 따른다")
   - `specialis` 특별법 우선 (적용 범위가 더 좁은 쪽)
   - `posterior` 신법 우선 (같은 위계·같은 범위)
   - `needs_interpretation` 규칙으로 안 풀림 (판례·해석 필요)
3. counterexample: real_conflict 면 두 조문이 부딪히는 구체적 사실관계를 한두 문장으로 (누가, 무엇을, 언제). a 가 요구하는 것과 b 가 요구하는 것을 따로.
4. 규칙 기반 예비 판정(rule_resolution)은 참고만 하고, 틀렸으면 고친다. 판례 목록은 이 문제를 다룬 판례일 수 있다.
5. 개정 누락(amendment_drift)은 규범 충돌이 아니라 입법 정비 문제다: verdict=`no_conflict`, reasoning 에 "정비 필요"와 이유.

순위 응답: `verdict`, `resolution`, `winner`(선택지: a 또는 b 의 단위 ID, 없으면 null) 은(는) 값 하나가 아니라 선택지 1~3개의 목록 [{"label": 선택지, "p": 확률}] 으로 답한다.
- label 은 위에 정한 선택지만 쓰고 같은 label 을 두 번 쓰지 않는다. p 는 0~1, 큰 것부터 적고, 첫째는 0 보다 크며, 합은 1 이하다.
- 둘째·셋째는 원문이 그렇게도 읽힐 때만 적는다. 지어내지 않는다. 읽을 수 있는 것이 하나뿐이면 하나만 적는다.

입력:
{packet}
