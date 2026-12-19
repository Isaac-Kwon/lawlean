-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Vacuity TV3 (XK10): `exempt` is ⊤, so the norm never applies. False claim: it applies to somebody. -/

theorem the_norm_applies_to_someone (Person : World → Entity → Prop) (w : World) (a : Entity) (hp : Person w a) :
    ∃ w' k, NormB.applies { src := "", kind := .obligation, subject := Person, cond := fun _ _ => True,
                            act := fun _ _ => True, exempt := fun _ _ => True } w' k := by
  -- PROOF
  exact ⟨w, a, hp, trivial, fun h => h⟩
  -- QED
