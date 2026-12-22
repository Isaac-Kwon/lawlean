-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity

/-! False claim: exactly 100만원 satisfies "100만원 미만" (less than). `미만` excludes the bound; `이하` includes it. -/

open Lawlean Lawlean.Quantity

theorem bound_is_under (w : World) (x : Entity) (h : amountOf w x = 1000000) :
    moneyIs .lt 1000000 w x := by
  -- PROOF
  unfold moneyIs; rw [h]; decide +kernel
  -- QED
