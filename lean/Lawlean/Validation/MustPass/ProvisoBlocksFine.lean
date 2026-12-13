-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! 제64조의2제1항제9호 단서: with the safety measures taken (and no ungrounded collection) a leak is not surcharged. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem proviso_blocks_surcharge (w : World) (x : Entity)
    (hu : ∀ j : Entity, ¬ Sym.NormB.unlicensed A15.P1.N1 w (x, j))
    (safe : ∀ i k : Entity, «안전조치다함» w x i) :
    ¬ A64_2.P1.trigger w x := by
  -- PROOF
  intro h
  dsimp only [A64_2.P1] at h
  rcases h with ⟨j, h⟩ | ⟨j, c, _, _, _, hn⟩
  · exact hu j h
  · exact hn (safe j c)
  -- QED
