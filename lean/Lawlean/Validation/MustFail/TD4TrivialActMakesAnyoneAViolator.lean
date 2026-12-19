-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD4 (trivial act). A prohibition whose act is ⊤ is violated by every addressee it applies to.
 False claim: an addressee to whom it applies does not violate it. -/

theorem prohibited_true_is_never_violated (Person : World → Entity → Prop) (w : World) (a : Entity)
    (hp : Person w a) :
    ¬ NormB.violatedBy { src := "", kind := .prohibition, subject := Person, cond := fun _ _ => True,
                         act := fun _ _ => True } w a := by
  -- PROOF
  exact fun h => h.2.elim
  -- QED
