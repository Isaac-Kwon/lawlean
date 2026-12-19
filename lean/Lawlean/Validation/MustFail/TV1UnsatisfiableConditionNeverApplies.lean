-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Vacuity TV1 (XK10): the condition is `Q ∧ ¬ Q`. False claim: the norm applies to somebody. -/

theorem the_norm_applies_to_somebody (Person Q : World → Entity → Prop) (w : World) (a : Entity) (hp : Person w a) :
    ∃ w' k, NormB.applies { src := "", kind := .obligation, subject := Person,
                            cond := fun w x => Q w x ∧ ¬ Q w x, act := fun _ _ => True } w' k := by
  -- PROOF
  exact ⟨w, a, hp, ⟨(Classical.em (Q w a)).elim id (fun h => absurd h h), id⟩, fun h => h⟩
  -- QED
