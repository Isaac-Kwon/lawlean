-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-! False claim: a holding "these facts are enough" decides against the concept when the facts are absent. -/

open Lawlean

theorem no_without_facts (i : Interpretation) (hk : i.ruleType = .sufficient) (w : World) (x : Entity)
    (hf : ¬ i.facts w x) : Judged (.ofList "one holding" [i]) i.concept w x .no := by
  -- PROOF
  exact Judged.undetermined_of_sufficient _ hk hf
  -- QED
