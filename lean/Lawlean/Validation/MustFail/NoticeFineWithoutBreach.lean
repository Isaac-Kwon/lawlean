-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! False claim: the 제75조 administrative fine applies to any processor, without a breach of 제34조제1항. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem notice_fine_without_breach (w : World) (x : Entity) (hs : «개인정보처리자» w x) :
    A75.P2.I17.trigger w x := by
  -- PROOF
  dsimp only [A75.P2.I17]
  exact ⟨x, x, x, Or.inl (by simp [Sym.NormB.violatedBy, A34.P1.I1])⟩
  -- QED
