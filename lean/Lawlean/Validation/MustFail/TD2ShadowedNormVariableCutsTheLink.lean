-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD2 (quantifier shadows a norm variable). The bound `x` in the condition is not the addressee.
 False claim: the condition holding for the addressee follows from the norm applying to them. -/

theorem shadowed_condition_speaks_of_the_addressee (Person Ill : World → Entity → Prop) (w : World) (a : Entity)
    (h : NormB.applies { src := "", kind := .obligation, subject := Person,
                         cond := fun w _ => ∃ x, Ill w x, act := fun _ _ => True } w a) :
    Ill w a := by
  -- PROOF
  exact h.2.1
  -- QED
