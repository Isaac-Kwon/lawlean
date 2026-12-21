-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! Mutant: 헌법 제130조제1항 with "과반수" in place of "3분의 2 이상". The claim that the mutant states the same
requirement is false (151 of 300 meets the mutant, not the statute). -/

open Lawlean.Foundation.Quorum

def mutant : Threshold := { Constitution.A130.P1.vote with bound := .moreThan, num := 1, den := 2 }

theorem mutant_same (t : Tally) (c : Nat) : mutant.Met t c ↔ Constitution.A130.P1.vote.Met t c := by
  -- PROOF
  simp only [mutant, Constitution.A130.P1.vote, Threshold.Met, Bound.holds, atLeastFraction,
    moreThanFraction]
  omega
  -- QED
