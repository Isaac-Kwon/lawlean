-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! A bill re-passed under 헌법 제53조제4항 (출석의원 3분의 2 이상) also meets 제49조 (출석의원 과반수), and the
strict bound implies the non-strict one. -/

open Lawlean.Foundation.Quorum

theorem repassed_is_ordinary (t : Tally) (c : Nat) (h : Constitution.A53.P4.carries t c) :
    Constitution.A49.carries t c :=
  Constitution.A53.P4.carries_ordinary h

theorem strict_to_nonstrict (b c : Nat) (h : moreThanHalf b c) : halfOrMore b c :=
  moreThanFraction.atLeast h
