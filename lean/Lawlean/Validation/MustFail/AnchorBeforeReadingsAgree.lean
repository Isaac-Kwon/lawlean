-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Anchor

/-! False claim: the two readings of "N일 전까지" agree. For a hearing on day 100 under 행정절차법 제38조 (14 days),
day 86 separates them. -/

open Lawlean.Foundation

theorem readings_agree (a n d : Nat) :
    InTimeBefore .onLastDayOfPeriod (PeriodMode.civil.rule false) a n d →
    InTimeBefore .wholePeriodBetween (PeriodMode.civil.rule false) a n d := by
  -- PROOF
  intro h
  simp only [InTimeBefore, CountingRule.skipFirst, BeforeReading.extra, PeriodMode.rule] at *
  omega
  -- QED
