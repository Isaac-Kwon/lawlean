-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD5 (cond contained in exempt; the 단서 emitted as its own norm). False claim: a case that meets the
 condition is covered by the norm. -/

theorem condition_met_means_applies (Person Late : World → Entity → Prop) (w : World) (a : Entity)
    (hp : Person w a) (hl : Late w a) :
    NormB.applies { src := "", kind := .obligation, subject := Person, cond := Late, act := fun _ _ => True,
                    exempt := Late } w a := by
  -- PROOF
  exact ⟨hp, hl, fun h => h⟩
  -- QED
