-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD6 (negated act under a prohibition; REPORT ONLY, the reading of `할 수 없다` is undecided, see
 lawlean/lean/transdefects.py TODO(owner)). With act `¬ Discriminates`, the prohibition is violated by someone who does NOT
 discriminate. False claim: a person who discriminates violates it. -/

theorem discriminating_person_violates (Person Discriminates : World → Entity → Prop) (w : World) (a : Entity)
    (hp : Person w a) (hd : Discriminates w a) :
    NormB.violatedBy { src := "", kind := .prohibition, subject := Person, cond := fun _ _ => True,
                       act := fun w x => ¬ Discriminates w x } w a := by
  -- PROOF
  exact ⟨⟨hp, trivial, fun h => h⟩, hd⟩
  -- QED
