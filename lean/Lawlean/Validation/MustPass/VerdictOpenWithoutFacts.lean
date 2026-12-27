-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-! A holding "these facts are enough" leaves a case without those facts undetermined. -/

open Lawlean

theorem open_without_facts (i : Interpretation) (hk : i.ruleType = .sufficient) (w : World) (x : Entity)
    (hf : ¬ i.facts w x) : Judged (.ofList "one holding" [i]) i.concept w x .undetermined := by
  -- PROOF
  exact Judged.undetermined_of_sufficient _ hk hf
  -- QED
