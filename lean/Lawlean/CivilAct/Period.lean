-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation

/-!
# 민법 제6장 기간 (제155조 ~ 제161조) — hand-written

Source: legalize-kr `kr/민법/법률.md` (L001706, MST 284415) at the pinned commit; each `src` is checked against it
by `tests/lean/test_foundation_sources.py`.

The counting rule itself lives in `Lawlean.Foundation.Period` (`PeriodMode.civil`); this module ties each
switch of that rule to its article, so a change to either shows up here. 제160조 (weeks, months, years by
the calendar) is recorded but computed only for weeks (`DayLength.weeks`); months and years need calendar
arithmetic and stay outside Lean (`lawlean/graph/legal.py`). 제156조 (hours) is recorded only.
-/

namespace Lawlean.CivilAct

open Lawlean Lawlean.Foundation

def lawUid : Uid := "L001706"
def mst : Nat := 284415

def A155.src : Source := ⟨"L001706.A155", "기간의 계산은 법령, 재판상의 처분 또는 법률행위에 다른 정한 바가 없으면 본장의 규정에 의한다."⟩
def A156.src : Source := ⟨"L001706.A156", "기간을 시, 분, 초로 정한 때에는 즉시로부터 기산한다."⟩
def A157.src : Source := ⟨"L001706.A157", "기간을 일, 주, 월 또는 연으로 정한 때에는 기간의 초일은 산입하지 아니한다. 그러나 그 기간이 오전 영시로부터 시작하는 때에는 그러하지 아니하다."⟩
def A158.src : Source := ⟨"L001706.A158", "나이는 출생일을 산입하여 만(滿) 나이로 계산하고, 연수(年數)로 표시한다. 다만, 1세에 이르지 아니한 경우에는 월수(月數)로 표시할 수 있다."⟩
def A159.src : Source := ⟨"L001706.A159", "기간을 일, 주, 월 또는 연으로 정한 때에는 기간말일의 종료로 기간이 만료한다."⟩
def A160.P1.src : Source := ⟨"L001706.A160.P1", "기간을 주, 월 또는 연으로 정한 때에는 역에 의하여 계산한다."⟩
def A160.P2.src : Source := ⟨"L001706.A160.P2", "주, 월 또는 연의 처음으로부터 기간을 기산하지 아니하는 때에는 최후의 주, 월 또는 연에서 그 기산일에 해당한 날의 전일로 기간이 만료한다."⟩
def A160.P3.src : Source := ⟨"L001706.A160.P3", "월 또는 연으로 정한 경우에 최종의 월에 해당일이 없는 때에는 그 월의 말일로 기간이 만료한다."⟩
def A161.src : Source := ⟨"L001706.A161", "기간의 말일이 토요일 또는 공휴일에 해당한 때에는 기간은 그 익일로 만료한다."⟩

/-- 제155조: the civil rule applies unless a statute, a court order or the act itself says otherwise. -/
def periodModeUnless (otherRule : Option PeriodMode) : PeriodMode := otherRule.getD .civil

/-- 제157조 본문: the first day is not counted. -/
theorem A157.first_day_not_counted : (PeriodMode.civil.rule false).firstDayCounted = false := rfl

/-- 제157조 단서: it is counted when the period starts at 00:00. -/
theorem A157.midnight_counts : (PeriodMode.civil.rule true).firstDayCounted = true := rfl

/-- 제161조: a last day on a Saturday or public holiday moves to the next day, whatever the start. -/
theorem A161.rolls_over (m : Bool) : (PeriodMode.civil.rule m).rollOver = true := by cases m <;> rfl

/-- 제160조제1항·제2항 for weeks: a period of `n` weeks equals one of `7n` days (the week is counted by the
calendar and ends the day before the corresponding weekday). -/
theorem A160.weeks_as_days (off : Nat → Bool) (start n : Nat) (m : Bool) :
    expiry (PeriodMode.civil.rule m) off start (.weeks n) = expiry (PeriodMode.civil.rule m) off start (.days (7 * n)) :=
  rfl

/-- 제158조: age counts the day of birth (first day counted) and is given in completed years. The counting rule
is the one with the first day counted and no holiday shift. -/
def A158.ageRule : CountingRule := ⟨true, false⟩

/-- Example: a 2-week civil period starting on day 0 (not at midnight), no holidays: ends on day 14. -/
example : expiry (PeriodMode.civil.rule false) (fun _ => false) 0 (.weeks 2) = some 14 := by decide

end Lawlean.CivilAct
