-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# 판례 해석·회귀 테스트 틀 (예시)

판례 J{일련번호} 의 판시사항 [n] 이 조문 X 의 개념 C 에 대해 "사실 F 이면 C 이다" 라고 했다면:
1. `Interpretation` 값으로 기록하고,
2. 사람이 승인하면 `axiom` 으로 올리고,
3. 형식화된 법령이 같은 결론을 내는지 `example` 로 검사한다.
아래 이름들은 자리표시자다.
-/

namespace Lawlean.Precedent.Template
open Lawlean

opaque «정당한사유» : Pred          -- 조문의 불확정 개념 (법령 어휘층에서 가져옴)
opaque «사실_천재지변으로이행불가» : Pred  -- 판결요지에서 뽑은 사실 요건

def J000000.H1 : Interpretation :=
  { src := "J000000.H1", articles := ["L000000.A1.P1"], ruleType := .sufficient
    concept := «정당한사유», facts := «사실_천재지변으로이행불가» }

-- 승인 후:
-- axiom J000000.H1.ax : J000000.H1.statement

/-- 회귀 테스트: 해석을 가정하면, 그 사실관계에서 개념이 성립해야 한다. -/
example (h : J000000.H1.statement) (w : World) (x : Entity)
    (hf : «사실_천재지변으로이행불가» w x) : «정당한사유» w x :=
  h w x hf

end Lawlean.Precedent.Template
