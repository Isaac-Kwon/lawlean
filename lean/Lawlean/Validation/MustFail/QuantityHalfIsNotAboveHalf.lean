-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity

/-! False claim: "반수 초과" read as "반수 이상" would accept exactly half; `.gt` 1/2 of 6 enrolled is not met by 3. -/

open Lawlean Lawlean.Quantity

theorem half_exceeds_half (w : World) (g x : Entity) (hx : headcount w x = 3)
    (hg : membersOf w g .enrolled = 6) : shareIs .gt .enrolled 1 2 w g x := by
  -- PROOF
  unfold shareIs; rw [hx, hg]; decide +kernel
  -- QED
