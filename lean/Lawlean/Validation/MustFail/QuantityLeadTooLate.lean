-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity

/-! False claim: a notice given on 1 January is in time "14일 전까지" for an event on 15 January. The 14 days
end on 15 January itself, so the notice is one day late. -/

open Lawlean Lawlean.Quantity

theorem notice_in_time (w : World) (a e : Entity) (ha : time w a = ⟨⟨2026, 1, 15⟩, 0⟩)
    (he : time w e = ⟨⟨2026, 1, 1⟩, 600⟩) : lead { days := 14 } w a e := by
  -- PROOF
  unfold lead; rw [ha, he]; decide +kernel
  -- QED
