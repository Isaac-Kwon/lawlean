-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! False claim: removing the hypothesis of the 제9호 단서 keeps the conclusion (no surcharge). -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem leak_without_proviso_not_fined (w : World) (x : Entity)
    (hu : ∀ j : Entity, ¬ Sym.NormB.unlicensed A15.P1.N1 w (x, j)) :
    ¬ A64_2.P1.trigger w x := by
  -- PROOF
  intro h
  dsimp only [A64_2.P1] at h
  rcases h with ⟨j, h⟩ | ⟨j, c, _, _, _, hn⟩
  · exact hu j h
  · exact hn (by assumption)
  -- QED
