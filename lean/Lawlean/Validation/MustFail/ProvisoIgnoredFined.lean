-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! False claim: a leak is surcharged even though the safety measures were taken. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem leak_fined_despite_safety_measures (w : World) (x i k : Entity)
    (hs : «개인정보처리자» w x) (hp : «개인정보» w i) (hh : «처리» w x i) (hl : «유출등» w k i)
    (safe : «안전조치다함» w x i) :
    A64_2.P1.trigger w x := by
  -- PROOF
  dsimp only [A64_2.P1]
  exact Or.inr ⟨i, k, hp, hh, hl, by simp [safe]⟩
  -- QED
