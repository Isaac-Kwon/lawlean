-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.ContraReading

/-! With the contrary reading of 제75조제2항제17호, no breach of 제34조제1항 means no such fine. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem no_breach_no_fine_with_contra (fined : World → Entity → Prop) (w : World) (x : Entity)
    (contra : ContraReading (A75.P2.I17.trigger w) (fined w)) (none : ¬ A75.P2.I17.trigger w x) :
    ¬ fined w x := by
  -- PROOF
  exact contra x none
  -- QED
