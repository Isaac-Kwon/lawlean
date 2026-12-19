-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD1 (repeated variable in one atom). The norm's condition is `owns w x x` where the text relates two
 different things. False claim: a person who owns something is covered. -/

theorem owner_of_something_is_covered (Person : World → Entity → Prop) (owns : World → Entity → Entity → Prop)
    (w : World) (x y : Entity) (hp : Person w x) (ho : owns w x y) :
    NormB.applies { src := "", kind := .prohibition, subject := Person, cond := fun w x => owns w x x,
                    act := fun _ _ => True } w x := by
  -- PROOF
  exact ⟨hp, ho, fun h => h⟩
  -- QED
