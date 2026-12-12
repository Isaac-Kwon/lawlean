import Lawlean.Examples.PIPA_A15_Reading

/-! False claim: the first sentence of 개인정보 보호법 제15조제1항제6호 is enough for the legitimate-interest
ground. The second sentence ("이 경우 … 에 한한다") is a further condition. -/

open Lawlean Lawlean.Examples.PIPA15

theorem legitimate_interest_without_proviso (w : World) (x i : Entity)
    (h : A15.P1.I6.main w x i) : A15.P1.I6 w x i := by
  -- PROOF
  exact ⟨h, by simp_all [A15.P1.I6.proviso]⟩
  -- QED
