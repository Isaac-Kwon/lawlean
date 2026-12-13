-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: the main rule's conclusion is still the outcome although a top proviso concludes otherwise. -/

open Lawlean

theorem main_survives (rs : List Defeasible) (w : World) (x : Entity) (main prov : Defeasible)
    (hp : prov ∈ rs) (hc : prov.cond w x)
    (htop : ∀ r' ∈ rs, r'.cond w x → r' ≠ prov → r'.priority < prov.priority)
    (hdiff : main.holds ≠ prov.holds) : Defeasible.Outcome rs w x main.holds := by
  -- PROOF
  exact (Defeasible.outcome_of_unique_top hp hc htop).2 hdiff
  -- QED
