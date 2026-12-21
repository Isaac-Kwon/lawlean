-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! False claim: a majority of the members present (출석의원 과반수) is a majority of the members in office
(재적의원 과반수). The base matters. -/

open Lawlean.Foundation.Quorum

theorem present_majority_is_enrolled_majority (t : Tally) (c : Nat) (hp : t.present ≤ t.enrolled)
    (h : Constitution.A49.vote.Met t c) : Constitution.A65.P2.vote.Met t c := by
  -- PROOF
  simp only [Constitution.A49.vote, Constitution.A65.P2.vote, Threshold.Met, Tally.size, Bound.holds,
    moreThanFraction] at *
  omega
  -- QED
