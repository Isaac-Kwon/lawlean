-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! False claim: "반수 이상" (half or more) already gives "과반수" (more than half). A tie separates them. -/

open Lawlean.Foundation.Quorum

theorem half_is_majority (b c : Nat) (h : halfOrMore b c) : moreThanHalf b c := by
  -- PROOF
  unfold halfOrMore atLeastFraction at h
  unfold moreThanHalf moreThanFraction
  omega
  -- QED
