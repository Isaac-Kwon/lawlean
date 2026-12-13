-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! False claim: lack of consent alone forbids collection (the other grounds of 제15조제1항 remain). -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem no_consent_alone_not_permitted (w : World) (x i : Entity)
    (h1 : (¬ ∃ y d : Entity, «정보주체» w y i ∧ «동의» w d ∧ Sym.«행위자» w d y ∧ Sym.«상대방» w d x ∧ Sym.«대상» w d i)) :
    ¬ A15.P1.N1.cond w (x, i) := by
  -- PROOF
  intro h
  dsimp only [A15.P1.N1] at h
  obtain ⟨_, h⟩ := h
  rcases h with h | h | h | h | h | h | h <;> contradiction
  -- QED
