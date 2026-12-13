-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! 제64조의2제1항제9호: a leak without the safety measures can be surcharged. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem unsafe_leak_fined (w : World) (x i k : Entity)
    (hs : «개인정보처리자» w x) (hp : «개인정보» w i) (hh : «처리» w x i) (hl : «유출등» w k i)
    (unsafe_ : ¬ «안전조치다함» w x i) :
    A64_2.P1.trigger w x := by
  -- PROOF
  dsimp only [A64_2.P1]
  exact Or.inr ⟨i, k, hp, hh, hl, unsafe_⟩
  -- QED
