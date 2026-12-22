-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! Typed quantity forms (XK6c). 과반수 of 재적 is `shareIs .gt .enrolled 1 2`, and it is exactly the existing
`Quorum.moreThanHalf` over the counts (reused, not restated). An amount of won with a comparison word is `moneyIs`. -/

open Lawlean Lawlean.Quantity

theorem majority_is_moreThanHalf (w : World) (g x : Entity) :
    shareIs .gt .enrolled 1 2 w g x ↔
      Lawlean.Foundation.Quorum.moreThanHalf (membersOf w g .enrolled) (headcount w x) := Iff.rfl

theorem twoThirds_is_atLeastTwoThirds (w : World) (g x : Entity) :
    shareIs .ge .present 2 3 w g x ↔
      Lawlean.Foundation.Quorum.atLeastTwoThirds (membersOf w g .present) (headcount w x) := Iff.rfl

example (w : World) (x : Entity) (h : amountOf w x = 900000) : moneyIs .le 1000000 w x := by
  unfold moneyIs; rw [h]; decide +kernel

example (w : World) (x : Entity) (h : amountOf w x = 1000000) : moneyIs .ge 1000000 w x := by
  unfold moneyIs; rw [h]; decide +kernel
