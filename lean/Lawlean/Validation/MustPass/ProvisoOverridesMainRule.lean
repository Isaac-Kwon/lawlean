-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 단서: when the proviso applies and is the top rule, the main rule's conclusion is not the outcome. -/

open Lawlean

theorem proviso_wins (rs : List Defeasible) (w : World) (x : Entity) (main prov : Defeasible)
    (hp : prov ∈ rs) (hc : prov.cond w x)
    (htop : ∀ r' ∈ rs, r'.cond w x → r' ≠ prov → r'.priority < prov.priority)
    (hdiff : main.holds ≠ prov.holds) : ¬ Defeasible.Outcome rs w x main.holds :=
  Defeasible.proviso_overrides hp hc htop hdiff
