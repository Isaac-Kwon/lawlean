-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Period
import Lawlean.Foundation.Basic

/-!
# Lawlean.Foundation.Anchor — the event a period is counted from

A period in a statute is counted from an event: "통고를 받은 날로부터 … 기간이 경과하면" runs **after** the event,
"공청회 개최 14일 전까지" and "1주간전에" run **before** it. `AnchoredPeriod` records the event (as the statute
names it), the side, the length and the counting mode. The day of the event is a fact of the case.

* After the event, the counting rule and the holiday rule are those of `Foundation/Period.lean` (`Expires`,
  `expiry`). "기간이 경과하면 / 지나면" holds from the day after the expiry day (`Elapsed`).
* Before the event, the first-day rule of the mode (`CountingRule.firstDayCounted`) decides whether the event
  day is the first day counted back. What "N일 전까지" then requires is a reading (`BeforeReading`), and so is
  what happens when the latest day falls on a holiday (`BeforeHolidayReading`). Both readings of each are
  defined; none is the default.

Days are serial day numbers as in `Period.lean`; `off d = true` on Saturdays and public holidays.
-/

namespace Lawlean.Foundation

open Lawlean

/-- The event a period is counted from, as the statute names it. -/
structure AnchorEvent where
  /-- statute wording: "공청회 개최", "통고를 받은 날", "회계연도 개시" -/
  wording : String
  /-- the unit whose text names it -/
  uid     : Uid
  deriving Repr

/-- Which side of the event the period lies on. -/
inductive Side where
  /-- "…부터 N일", "N일이 지나면", "N일을 경과하면" -/
  | after
  /-- "N일 전까지", "N주간 전에" -/
  | before
  deriving Repr, DecidableEq

/-- A period as one statute states it. `mode` is `civil` unless a special counting rule applies
(민법 제155조; 행정기본법 제6조제1항). -/
structure AnchoredPeriod where
  anchor : AnchorEvent
  side   : Side
  length : DayLength
  mode   : PeriodMode := .civil
  deriving Repr

/-! ## After the event -/

/-- "N일이 경과하면 / 지나면": on day `d` the period that started with the event on day `start` has run out,
i.e. `d` comes after its expiry day (reading `P.elapsed-next-day`). -/
def Elapsed (r : CountingRule) (off : Nat → Bool) (start : Nat) (len : DayLength) (d : Nat) : Prop :=
  ∃ e, Expires r off start len e ∧ e < d

/-- With a computed expiry day `e`, the period has elapsed exactly on the days after `e`. -/
theorem elapsed_iff {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {e d : Nat}
    (h : expiry r off start len = some e) : Elapsed r off start len d ↔ e < d := by
  have he := expiry_sound h
  constructor
  · rintro ⟨e', he', hlt⟩; rw [he.unique he']; exact hlt
  · intro hlt; exact ⟨e, he, hlt⟩

/-- Once elapsed, always elapsed. -/
theorem Elapsed.mono {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {d d' : Nat}
    (h : Elapsed r off start len d) (hd : d ≤ d') : Elapsed r off start len d' := by
  obtain ⟨e, he, hlt⟩ := h; exact ⟨e, he, by omega⟩

/-- The expiry day itself is still inside the period: the period has not elapsed on it. -/
theorem not_elapsed_on_expiry {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {e : Nat}
    (h : Expires r off start len e) : ¬ Elapsed r off start len e := by
  rintro ⟨e', he', hlt⟩; rw [h.unique he'] at hlt; omega

/-! ## Before the event -/

/-- What "N일 전까지" (or "N일 전에") requires of the day of the act, once the N days are counted back from the
event. -/
inductive BeforeReading where
  /-- the N days counted back must lie wholly between the act and the event: the act is done on the day before
  the last (earliest) day counted back at the latest (`P.before-whole-period-between`) -/
  | wholePeriodBetween
  /-- the act may be done on the last (earliest) day counted back (`P.before-on-last-day`) -/
  | onLastDayOfPeriod
  deriving Repr, DecidableEq

/-- 1 when the event day is not counted (the count starts the day before it), else 0. -/
def CountingRule.skipFirst (r : CountingRule) : Nat := if r.firstDayCounted then 0 else 1

def BeforeReading.extra : BeforeReading → Nat
  | .wholePeriodBetween => 1
  | .onLastDayOfPeriod  => 0

/-- The act on day `d` is in time for a period of `n` days before the event on day `a` (no holiday rule).
Counting back, the first day is `a` (first day counted) or `a - 1`, the last is `n - 1` days earlier; the
condition is written without subtraction. `inTimeBefore_civil` gives its plain meaning. -/
def InTimeBefore (rd : BeforeReading) (r : CountingRule) (a n d : Nat) : Prop :=
  d + n + r.skipFirst + rd.extra ≤ a + 1

instance (rd : BeforeReading) (r : CountingRule) (a n d : Nat) : Decidable (InTimeBefore rd r a n d) :=
  inferInstanceAs (Decidable (_ ≤ _))

/-- Plain meaning under the civil rule (event day not counted, 민법 제157조 applied backwards):
`wholePeriodBetween` — at least `n` whole days lie strictly between the act and the event;
`onLastDayOfPeriod` — the act is at least `n` days before the event. -/
theorem inTimeBefore_civil (a n d : Nat) :
    (InTimeBefore .wholePeriodBetween (PeriodMode.civil.rule false) a n d ↔ n ≤ a - d - 1 ∧ d < a) ∧
    (InTimeBefore .onLastDayOfPeriod (PeriodMode.civil.rule false) a n d ↔ d + n ≤ a) := by
  simp only [InTimeBefore, CountingRule.skipFirst, BeforeReading.extra, PeriodMode.rule]
  simp only [Bool.false_eq_true, ↓reduceIte]
  constructor <;> constructor <;> intro h <;> omega

/-- An earlier act stays in time. -/
theorem InTimeBefore.mono {rd : BeforeReading} {r : CountingRule} {a n d d' : Nat} (hd : d' ≤ d)
    (h : InTimeBefore rd r a n d) : InTimeBefore rd r a n d' := by
  unfold InTimeBefore at *; omega

/-- `wholePeriodBetween` is the stricter reading: what is in time under it is in time under the other. -/
theorem InTimeBefore.onLastDay {r : CountingRule} {a n d : Nat}
    (h : InTimeBefore .wholePeriodBetween r a n d) : InTimeBefore .onLastDayOfPeriod r a n d := by
  simp only [InTimeBefore, BeforeReading.extra] at *; omega

/-- Not counting the event day is the stricter first-day rule for a period before the event. -/
theorem InTimeBefore.of_not_counted {rd : BeforeReading} {r r' : CountingRule} {a n d : Nat}
    (hr : r.firstDayCounted = false) (h : InTimeBefore rd r a n d) : InTimeBefore rd r' a n d := by
  unfold InTimeBefore CountingRule.skipFirst at *
  rw [hr] at h; cases r'.firstDayCounted <;> simp at * <;> omega

/-! ### Holidays on a period before the event

민법 제161조 moves the **end** of a period forward to the next working day. Applied to a period counted back,
moving the latest day forward would shorten the time the period is meant to secure, so the forward rule of
`Period.lean` (`rollOver`) is not used here. Two readings remain. -/

/-- What happens when the latest day for the act is a Saturday or public holiday. -/
inductive BeforeHolidayReading where
  /-- the latest day stays where it is (`P.before-holiday-no-shift`) -/
  | noShift
  /-- the latest day moves back to the previous working day (`P.before-holiday-shift-earlier`) -/
  | shiftEarlier
  deriving Repr, DecidableEq

/-- `e` is the last working day on or before `d`. -/
def LastWorkingUntil (off : Nat → Bool) (d e : Nat) : Prop :=
  e ≤ d ∧ off e = false ∧ ∀ k, e < k → k ≤ d → off k = true

theorem LastWorkingUntil.unique {off : Nat → Bool} {d e e' : Nat}
    (h : LastWorkingUntil off d e) (h' : LastWorkingUntil off d e') : e = e' := by
  obtain ⟨hd, he, hb⟩ := h
  obtain ⟨hd', he', hb'⟩ := h'
  rcases Nat.lt_trichotomy e e' with hlt | heq | hgt
  · have := hb e' hlt hd'; rw [he'] at this; cases this
  · exact heq
  · have := hb' e hgt hd; rw [he] at this; cases this

/-- Search back for a working day, at most `fuel` days. -/
def rollBackward (off : Nat → Bool) : Nat → Nat → Option Nat
  | 0,        _ => none
  | fuel + 1, d => if off d then (if d = 0 then none else rollBackward off fuel (d - 1)) else some d

theorem rollBackward_sound (off : Nat → Bool) :
    ∀ (fuel d e : Nat), rollBackward off fuel d = some e → LastWorkingUntil off d e := by
  intro fuel
  induction fuel with
  | zero => intro d e h; simp [rollBackward] at h
  | succ fuel ih =>
    intro d e h
    simp only [rollBackward] at h
    cases hd : off d
    · simp only [hd] at h
      cases h
      exact ⟨Nat.le_refl _, hd, fun k h1 h2 => absurd h2 (by omega)⟩
    · simp only [hd, ↓reduceIte] at h
      by_cases h0 : d = 0
      · simp [h0] at h
      · simp only [h0, ↓reduceIte] at h
        obtain ⟨h1, h2, h3⟩ := ih (d - 1) e h
        refine ⟨by omega, h2, fun k hk hkd => ?_⟩
        by_cases hkd' : k = d
        · subst hkd'; exact hd
        · exact h3 k hk (by omega)

/-- The latest day for the act, before any holiday rule (`none` when it would fall before day 0). -/
def latestBefore (rd : BeforeReading) (r : CountingRule) (a n : Nat) : Option Nat :=
  if n + r.skipFirst + rd.extra ≤ a + 1 then some (a + 1 - (n + r.skipFirst + rd.extra)) else none

/-- `latestBefore` is the last day that `InTimeBefore` accepts. -/
theorem latestBefore_spec {rd : BeforeReading} {r : CountingRule} {a n L : Nat}
    (h : latestBefore rd r a n = some L) (d : Nat) : InTimeBefore rd r a n d ↔ d ≤ L := by
  unfold latestBefore at h; unfold InTimeBefore
  split at h
  · cases h; omega
  · cases h

/-- In time under a holiday reading. With `shiftEarlier` the act must be done by the last working day on or before
the latest day. -/
def InTimeBeforeOn (hr : BeforeHolidayReading) (off : Nat → Bool) (rd : BeforeReading) (r : CountingRule)
    (a n d : Nat) : Prop :=
  match hr with
  | .noShift      => InTimeBefore rd r a n d
  | .shiftEarlier => ∃ L L', latestBefore rd r a n = some L ∧ LastWorkingUntil off L L' ∧ d ≤ L'

/-- `shiftEarlier` is the stricter holiday reading. -/
theorem InTimeBeforeOn.noShift {off : Nat → Bool} {rd : BeforeReading} {r : CountingRule} {a n d : Nat}
    (h : InTimeBeforeOn .shiftEarlier off rd r a n d) : InTimeBeforeOn .noShift off rd r a n d := by
  obtain ⟨L, L', hL, hw, hd⟩ := h
  exact (latestBefore_spec hL d).mpr (Nat.le_trans hd hw.1)

/-- The two holiday readings agree when the latest day is a working day. -/
theorem InTimeBeforeOn.agree_on_working_day {off : Nat → Bool} {rd : BeforeReading} {r : CountingRule}
    {a n L d : Nat} (hL : latestBefore rd r a n = some L) (hw : off L = false) :
    InTimeBeforeOn .shiftEarlier off rd r a n d ↔ InTimeBeforeOn .noShift off rd r a n d := by
  constructor
  · exact InTimeBeforeOn.noShift
  · intro h
    have hd := (latestBefore_spec hL d).mp h
    exact ⟨L, L, hL, ⟨Nat.le_refl _, hw, fun k h1 h2 => absurd h2 (by omega)⟩, hd⟩

/-! ## Statute periods

Each declaration records one period of one unit; the length is written once, here. -/

namespace Statutes

/-! ### 행정절차법 제38조 — notice of a public hearing -/

def AdminProcedure.A38.src : Source := ⟨"L001362.A38", "행정청은 공청회를 개최하려는 경우에는 공청회 개최 14일 전까지 다음 각 호의 사항을 당사자등에게 통지하고 관보, 공보, 인터넷 홈페이지 또는 일간신문 등에 공고하는 등의 방법으로 널리 알려야 한다. 다만, 공청회 개최를 알린 후 예정대로 개최하지 못하여 새로 일시 및 장소 등을 정한 경우에는 공청회 개최 7일 전까지 알려야 한다."⟩

/-- 본문: 공청회 개최 14일 전까지 (행정기본법 제6조제1항: counted as in the Civil Act) -/
def AdminProcedure.A38.notice : AnchoredPeriod :=
  { anchor := ⟨"공청회 개최", "L001362.A38"⟩, side := .before, length := .days 14 }

/-- 단서: 공청회 개최 7일 전까지 (a hearing rescheduled after it was announced) -/
def AdminProcedure.A38.renotice : AnchoredPeriod :=
  { anchor := ⟨"공청회 개최", "L001362.A38"⟩, side := .before, length := .days 7 }

/-! ### 헌법 제54조제2항 — the budget bill -/

def Constitution.A54.P2.src : Source := ⟨"L001444.A54.P2", "정부는 회계연도마다 예산안을 편성하여 회계연도 개시 90일 전까지 국회에 제출하고, 국회는 회계연도 개시 30일 전까지 이를 의결하여야 한다."⟩

/-- 회계연도 개시 90일 전까지 (submission by the Government) -/
def Constitution.A54.P2.submission : AnchoredPeriod :=
  { anchor := ⟨"회계연도 개시", "L001444.A54.P2"⟩, side := .before, length := .days 90 }

/-- 회계연도 개시 30일 전까지 (resolution by the Assembly) -/
def Constitution.A54.P2.resolution : AnchoredPeriod :=
  { anchor := ⟨"회계연도 개시", "L001444.A54.P2"⟩, side := .before, length := .days 30 }

/-! ### 민법 제71조 — calling a general meeting -/

def CivilAct.A71.src : Source := ⟨"L001706.A71", "총회의 소집은 1주간전에 그 회의의 목적사항을 기재한 통지를 발하고 기타 정관에 정한 방법에 의하여야 한다."⟩

/-- 1주간전에 (the notice is sent; a week is seven days, 민법 제160조) -/
def CivilAct.A71.notice : AnchoredPeriod :=
  { anchor := ⟨"총회", "L001706.A71"⟩, side := .before, length := .weeks 1 }

/-! ### 민법 제635조제2항제2호 — notice to end a lease of movables with no fixed term -/

def CivilAct.A635.P2.src : Source := ⟨"L001706.A635.P2", "상대방이 전항의 통고를 받은 날로부터 다음 각호의 기간이 경과하면 해지의 효력이 생긴다."⟩
def CivilAct.A635.P2.I2.src : Source := ⟨"L001706.A635.P2.I2", "동산에 대하여는 5일"⟩

/-- 통고를 받은 날로부터 5일이 경과하면 -/
def CivilAct.A635.P2.I2.period : AnchoredPeriod :=
  { anchor := ⟨"통고를 받은 날", "L001706.A635.P2"⟩, side := .after, length := .days 5 }

/-- Read through `Period.lean`: notice received on day 100 (not counted), the five days are 101–105, and the
termination takes effect from day 106 when no holiday intervenes. -/
example : Elapsed (CivilAct.A635.P2.I2.period.mode.rule) (fun _ => false) 100 CivilAct.A635.P2.I2.period.length 106 ∧
    ¬ Elapsed (CivilAct.A635.P2.I2.period.mode.rule) (fun _ => false) 100 CivilAct.A635.P2.I2.period.length 105 := by
  have h : expiry (CivilAct.A635.P2.I2.period.mode.rule) (fun _ => false) 100
      CivilAct.A635.P2.I2.period.length = some 105 := by decide
  exact ⟨(elapsed_iff h).mpr (by decide), fun h' => absurd ((elapsed_iff h).mp h') (by decide)⟩

end Statutes

/-! ## Regression checks -/

/-- 공청회 on day 100: notice on day 85 is in time under both readings, on day 86 only under
`onLastDayOfPeriod`, on day 87 under neither. -/
example :
    let r := Statutes.AdminProcedure.A38.notice.mode.rule
    let n := Statutes.AdminProcedure.A38.notice.length.toDays
    InTimeBefore .wholePeriodBetween r 100 n 85 ∧ ¬ InTimeBefore .wholePeriodBetween r 100 n 86 ∧
    InTimeBefore .onLastDayOfPeriod r 100 n 86 ∧ ¬ InTimeBefore .onLastDayOfPeriod r 100 n 87 := by
  decide

/-- If day 85 is a holiday, `shiftEarlier` moves the latest day of the whole-period reading back to day 84. -/
example : rollBackward (fun d => d == 85) 30 85 = some 84 := by decide

end Lawlean.Foundation
