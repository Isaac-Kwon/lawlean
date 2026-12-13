-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.SymPIPA

/-! 제15조제1항: with no consent and none of the other grounds, collection is not permitted. -/

open Lawlean Lawlean.Sym Lawlean.Sym.L011357

theorem collection_without_any_ground_not_permitted (w : World) (x i : Entity)
    (h1 : (¬ ∃ y d : Entity, «정보주체» w y i ∧ «동의» w d ∧ Sym.«행위자» w d y ∧ Sym.«상대방» w d x ∧ Sym.«대상» w d i))
    (h2 : ¬ «법령상불가피» w x i)
    (h3 : ¬ («공공기관» w x ∧ «소관업무불가피» w x i))
    (h4 : ¬ «계약이행필요» w x i)
    (h5 : ¬ Sym.evaluative2 "명백히 … 급박한 … 이익을 위하여 필요" "L011357.A15.P1.I5" w x i)
    (h6 : ¬ Sym.evaluative2 "정당한 이익 … 명백하게 정보주체의 권리보다 우선" "L011357.A15.P1.I6" w x i)
    (h7 : ¬ Sym.evaluative2 "공공의 안전과 안녕을 위하여 긴급히 필요" "L011357.A15.P1.I7" w x i) :
    ¬ A15.P1.N1.cond w (x, i) := by
  -- PROOF
  intro h
  dsimp only [A15.P1.N1] at h
  obtain ⟨_, h⟩ := h
  rcases h with h | h | h | h | h | h | h <;> contradiction
  -- QED
