-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! 제15조제1항제1호: consent of the data subject is a ground. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem consent_permits (w : World) (x i y d : Entity) (hp : «개인정보» w i) (hy : «정보주체» w y i)
    (hd : «동의» w d) (ha : Sym.«행위자» w d y) (hr : Sym.«상대방» w d x) (ho : Sym.«대상» w d i) :
    A15.P1.N1.cond w (x, i) := by
  -- PROOF
  exact ⟨hp, Or.inl ⟨y, d, hy, hd, ha, hr, ho⟩⟩
  -- QED
