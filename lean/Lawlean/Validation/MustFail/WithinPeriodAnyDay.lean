-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: every day is within the period. -/

open Lawlean

theorem any_day_within (cal : Calendar) (p : Period) (start done : Date) : WithinPeriod cal p start done := by
  -- PROOF
  exact cal.deadline_ge p start
  -- QED
