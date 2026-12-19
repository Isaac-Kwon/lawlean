-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Vacuity TV2 (XK10): the act is `Q ∧ ¬ Q`, so the prohibition cannot be violated. False claim: somebody violates it. -/

theorem somebody_violates_it (Person : World → Entity → Prop) (Q : World → Entity → Prop) (w : World) (a : Entity)
    (hp : Person w a) :
    ∃ w' k, NormB.violatedBy { src := "", kind := .prohibition, subject := Person, cond := fun _ _ => True,
                               act := fun w x => Q w x ∧ ¬ Q w x } w' k := by
  -- PROOF
  exact ⟨w, a, ⟨hp, trivial, fun h => h⟩, ⟨(Classical.em (Q w a)).elim id (fun h => absurd h h), id⟩⟩
  -- QED
