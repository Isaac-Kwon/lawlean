-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 기간: whatever calendar is used, a thing done on the start day is within the period. -/

open Lawlean

theorem start_day_within (cal : Calendar) (p : Period) (start : Date) : WithinPeriod cal p start start :=
  WithinPeriod.start_day cal p start
