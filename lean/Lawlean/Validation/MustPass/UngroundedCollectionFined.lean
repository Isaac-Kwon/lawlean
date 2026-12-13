-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! 제64조의2제1항제1호: collecting without any ground of 제15조제1항 can be surcharged. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem ungrounded_collection_fined (w : World) (x i e : Entity) (hs : «개인정보처리자» w x)
    (hc : «수집» w e) (ha : Sym.«행위자» w e x) (ho : Sym.«대상» w e i) (none : ¬ A15.P1.N1.cond w (x, i)) :
    A64_2.P1.trigger w x := by
  -- PROOF
  dsimp only [A64_2.P1]
  exact Or.inl ⟨i, hs, ⟨e, hc, ha, ho⟩, fun h => none h.1⟩
  -- QED
