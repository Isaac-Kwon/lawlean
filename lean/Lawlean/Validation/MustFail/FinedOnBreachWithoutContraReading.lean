-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.ContraReading

/-! False without the contrary reading: "breach → fine" does not make a breach necessary for the fine. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem no_breach_no_fine_without_contra (fined : World → Entity → Prop) (w : World) (x : Entity)
    (rule : ∀ y, A75.P2.I17.trigger w y → fined w y) (none : ¬ A75.P2.I17.trigger w x) :
    ¬ fined w x := by
  -- PROOF
  exact fun h => none (by exact h)
  -- QED
