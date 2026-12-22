-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity

/-! Typed quantity predicates (XK6 step 2). "7일 전까지": a notice given on 31 December is in time for an event on
15 January under a 14-day period (the first day is not counted, the period ends with 14 January). "재적 3분의 2
이상": 4 of 6 enrolled members reach two thirds; 3 of 6 do not; 과반수 (more than half) needs more than 3 of 6. -/

open Lawlean Lawlean.Quantity

example (w : World) (a e : Entity) (ha : time w a = ⟨⟨2026, 1, 15⟩, 0⟩) (he : time w e = ⟨⟨2025, 12, 31⟩, 600⟩) :
    lead { days := 14 } w a e := by
  unfold lead; rw [ha, he]; decide +kernel

example (w : World) (g x : Entity) (hx : headcount w x = 4) (hg : membersOf w g .enrolled = 6) :
    shareIs .ge .enrolled 2 3 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel

example (w : World) (g x : Entity) (hx : headcount w x = 4) (hg : membersOf w g .enrolled = 6) :
    shareIs .gt .enrolled 1 2 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel

-- the base is part of the meaning: a share of 출석 is not a share of 재적
example (w : World) (g x : Entity) (hx : headcount w x = 4) (hg : membersOf w g .present = 6) :
    shareIs .ge .present 2 3 w g x := by
  unfold shareIs; rw [hx, hg]; decide +kernel
