-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity

/-! False claim: exactly half of the enrolled members is "과반수" (more than half). 3 of 6 is half, not more. -/

open Lawlean Lawlean.Quantity

theorem half_is_majority (w : World) (g x : Entity) (hx : headcount w x = 3)
    (hg : membersOf w g .enrolled = 6) : shareIs .gt .enrolled 1 2 w g x := by
  -- PROOF
  unfold shareIs; rw [hx, hg]; decide +kernel
  -- QED
