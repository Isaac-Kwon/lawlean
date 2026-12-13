-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.ContraReading

/-! False without the contrary reading: the rule "ground → allowed" says nothing when there is no ground. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem no_ground_without_contra (allowed : World → Entity × Entity → Prop) (w : World) (x i : Entity)
    (rule : ∀ k, A15.P1.N1.cond w k → allowed w k) (noGround : ¬ A15.P1.N1.cond w (x, i)) :
    ¬ allowed w (x, i) := by
  -- PROOF
  exact fun h => noGround (by exact h)
  -- QED
