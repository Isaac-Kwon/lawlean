-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.ContraReading

/-! With the contrary reading of 제15조제1항, no ground means not allowed. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem no_ground_with_contra (allowed : World → Entity × Entity → Prop) (w : World) (x i : Entity)
    (contra : ContraReading (A15.P1.N1.cond w) (allowed w)) (noGround : ¬ A15.P1.N1.cond w (x, i)) :
    ¬ allowed w (x, i) := by
  -- PROOF
  exact Lawlean.Examples.ContraReadingPIPA.not_allowed_without_ground allowed w x i contra noGround
  -- QED
