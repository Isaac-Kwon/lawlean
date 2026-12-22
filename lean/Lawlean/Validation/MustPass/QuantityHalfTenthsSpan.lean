-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! Typed quantity forms (XK6d). 반수 이상 is `shareIs .ge _ 1 2` (exactly half is enough, unlike 과반수), 3할 is
3/10 of the base (no unit conversion, no division), and 30일 이내 is `span .le` of a period of days. -/

open Lawlean Lawlean.Quantity

example (w : World) (g x : Entity) (hx : headcount w x = 3) (hg : membersOf w g .enrolled = 6) :
    shareIs .ge .enrolled 1 2 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel

example (w : World) (g x : Entity) (hx : headcount w x = 3) (hg : membersOf w g .enrolled = 10) :
    shareIs .ge .enrolled 3 10 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel

example (w : World) (g x : Entity) (hx : headcount w x = 2) (hg : membersOf w g .enrolled = 10) :
    ¬ shareIs .ge .enrolled 3 10 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel

