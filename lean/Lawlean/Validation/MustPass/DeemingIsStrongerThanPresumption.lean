-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 간주 (not rebuttable) implies a presumption with any rebuttal, and concludes whatever is rebutted. -/

open Lawlean

theorem deeming_gives_presumption (src : Uid) (p q rebut : Pred) (h : Deeming src p q) :
    (Presumption.mk src p q rebut).statement :=
  h.toPresumption rebut

theorem deeming_ignores_rebuttal (src : Uid) (p q : Pred) (h : Deeming src p q) (w : World) (x : Entity)
    (hp : p w x) : q w x :=
  h.concludes_despite_rebuttal hp

theorem rebutted_presumption_is_silent (pr : Presumption) (h : ∀ w x, pr.base w x → pr.rebut w x) :
    pr.statement :=
  pr.vacuous_when_rebutted h
