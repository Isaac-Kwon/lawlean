-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Precedent.Reading — a reading with the factors it says do not matter

Court decisions often say that a circumstance is beside the point ("~여부와 관계없이", "~하더라도").
`ExcludedFactor` records one such circumstance as a predicate, and `Reading` pairs an `Interpretation` with
the list of them. The list is optional: the default is `[]`, which means "not recorded", not "none".

These are this project's readings of the decision text and are review candidates, not the court's words.
-/

namespace Lawlean.Precedent
open Lawlean

/-- A circumstance a reading says is irrelevant. `label` is the phrase, `factor` the circumstance as a predicate. -/
structure ExcludedFactor where
  label  : String
  factor : Pred

/-- An interpretation together with the factors it excludes (optional; default none recorded). -/
structure Reading where
  interp          : Interpretation
  excludedFactors : List ExcludedFactor := []

/-- The reading holds whether or not `f` is present: the rule still applies with `f` and with `¬ f` added to its facts. -/
def Regardless (i : Interpretation) (f : Pred) : Prop :=
  ({ i with facts := fun w x => i.facts w x ∧ f w x } : Interpretation).statement ∧
  ({ i with facts := fun w x => i.facts w x ∧ ¬ f w x } : Interpretation).statement

/-- A sufficient rule holds regardless of any factor. -/
theorem regardless_of_sufficient (i : Interpretation) (h : i.ruleType = .sufficient)
    (hs : i.statement) (f : Pred) : Regardless i f := by
  unfold Interpretation.statement at hs
  simp only [h] at hs
  constructor
  · simp only [Interpretation.statement, h]
    exact fun w x hx => hs w x hx.1
  · simp only [Interpretation.statement, h]
    exact fun w x hx => hs w x hx.1

end Lawlean.Precedent
