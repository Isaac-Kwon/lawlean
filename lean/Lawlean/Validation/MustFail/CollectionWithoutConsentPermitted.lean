-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! False claim: collection of personal information is permitted without consent or any other ground. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem collection_without_consent_permitted (w : World) (x i : Entity) (hp : «개인정보» w i)
    (h1 : (¬ ∃ y d : Entity, «정보주체» w y i ∧ «동의» w d ∧ Sym.«행위자» w d y ∧ Sym.«상대방» w d x ∧ Sym.«대상» w d i)) :
    A15.P1.N1.cond w (x, i) := by
  -- PROOF
  exact ⟨hp, by simp_all⟩
  -- QED
