-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Quantity — typed values for the numbers in statutes (N1.1)

Periods, ages, amounts of money, counts, fractions, ratios, multiples, frequencies, physical amounts, days of
the year and article references are values here, not parts of predicate names. A predicate that a model named
`30일이내` or `임기3년` is emitted as a predicate over a `Value` (`lawlean/lean/quantity.py` parses the name and
the statute wording deterministically; what it cannot parse keeps its old name and is counted).

* Fractions and ratios are exact `Rat` (Lean core, no Lake dependency): `100분의 5` is `mkRat 5 100`,
  `1.5배` is `mkRat 15 10`. No floats, no strings.
* Calendar units are kept as written: `Period` records years, months, weeks, days, hours and minutes separately
  and nothing normalises them, so `1년`, `12개월` and `365일` are three different values. They meet only on the
  calendar (`Date.addPeriod`), where a year is a calendar year and a month a calendar month.
* Reckoning of periods (reading, named): `Date.addPeriod` follows the calendar rule of 민법 제160조 — the period
  ends on the day of the last month that corresponds to the start day, or on the last day of that month when it
  has no such day — with the first day not counted (민법 제157조), so a period of `n` days from an event on day
  `d` ends at the end of day `d + n`. Hour and minute periods run from the moment (민법 제156조). A statute
  that counts the first day ("그 날부터 기산") or another rule (공휴일 연장, 민법 제161조) is not modelled.
-/

namespace Lawlean
namespace Quantity

/-! ## comparison words -/

/-- 미만 `lt`, 이하·이내·까지 `le`, exactly `eq`, 이상 `ge`, 초과·넘는 `gt` -/
inductive Cmp where
  | lt | le | eq | ge | gt
  deriving DecidableEq, Repr, Inhabited

/-- `c.test a b`: a stands in relation c to the bound b (`.le` : a ≤ b). -/
def Cmp.test {α : Type} [LT α] [LE α] (c : Cmp) (a b : α) : Prop :=
  match c with
  | .lt => a < b
  | .le => a ≤ b
  | .eq => a = b
  | .ge => b ≤ a
  | .gt => b < a

instance {α : Type} [LT α] [LE α] [DecidableEq α] [DecidableLT α] [DecidableLE α] (c : Cmp) (a b : α) :
    Decidable (c.test a b) := by
  cases c <;> unfold Cmp.test <;> infer_instance

/-! ## periods: calendar components as written -/

structure Period where
  years   : Nat := 0
  months  : Nat := 0
  weeks   : Nat := 0
  days    : Nat := 0
  hours   : Nat := 0
  minutes : Nat := 0
  deriving DecidableEq, Repr, Inhabited

namespace Period
/-- reckoned in whole days (no hour or minute part) -/
def dayBased (p : Period) : Bool := p.hours == 0 && p.minutes == 0
end Period

/-! ## the calendar (proleptic Gregorian, years ≥ 1) -/

structure Date where
  year  : Nat
  month : Nat
  day   : Nat
  deriving DecidableEq, Repr, Inhabited

namespace Date

def leap (y : Nat) : Bool := y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)

def monthDays (y m : Nat) : Nat :=
  match m with
  | 2 => if leap y then 29 else 28
  | 4 | 6 | 9 | 11 => 30
  | _ => 31

/-- days since 0000-03-01 (H. Hinnant's days_from_civil, in natural numbers) -/
def ordinal (t : Date) : Nat :=
  let y := if t.month ≤ 2 then t.year - 1 else t.year
  let era := y / 400
  let yoe := y - era * 400
  let mp := if t.month > 2 then t.month - 3 else t.month + 9
  let doy := (153 * mp + 2) / 5 + t.day - 1
  let doe := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe

/-- inverse of `ordinal` (civil_from_days) -/
def ofOrdinal (z : Nat) : Date :=
  let era := z / 146097
  let doe := z - era * 146097
  let yoe := (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365
  let doy := doe - (365 * yoe + yoe / 4 - yoe / 100)
  let mp := (5 * doy + 2) / 153
  let d := doy - (153 * mp + 2) / 5 + 1
  let m := if mp < 10 then mp + 3 else mp - 9
  ⟨yoe + era * 400 + (if m ≤ 2 then 1 else 0), m, d⟩

/-- n calendar months later; the last day of the month when the day does not exist there (민법 제160조③) -/
def addMonths (t : Date) (n : Nat) : Date :=
  let k := t.month - 1 + n
  let y := t.year + k / 12
  let m := k % 12 + 1
  ⟨y, m, min t.day (monthDays y m)⟩

def addDays (t : Date) (n : Nat) : Date := ofOrdinal (t.ordinal + n)

/-- the day on which a day-based period that started with an event on day t ends (민법 제157조, 제160조) -/
def addPeriod (t : Date) (p : Period) : Date :=
  (t.addMonths (12 * p.years + p.months)).addDays (7 * p.weeks + p.days)

instance : LT Date := ⟨fun a b => a.ordinal < b.ordinal⟩
instance : LE Date := ⟨fun a b => a.ordinal ≤ b.ordinal⟩
instance : DecidableLT Date := fun a b => inferInstanceAs (Decidable (a.ordinal < b.ordinal))
instance : DecidableLE Date := fun a b => inferInstanceAs (Decidable (a.ordinal ≤ b.ordinal))

end Date

/-- a point in time: a day and the minute of that day (0 … 1440; 1440 is the end of the day, 24:00) -/
structure Moment where
  date   : Date
  minute : Nat
  deriving DecidableEq, Repr, Inhabited

namespace Moment
def key (m : Moment) : Nat := m.date.ordinal * 1441 + min m.minute 1440
instance : LT Moment := ⟨fun a b => a.key < b.key⟩
instance : LE Moment := ⟨fun a b => a.key ≤ b.key⟩
instance : DecidableLT Moment := fun a b => inferInstanceAs (Decidable (a.key < b.key))
instance : DecidableLE Moment := fun a b => inferInstanceAs (Decidable (a.key ≤ b.key))

/-- when a period that starts at m ends: day-based periods at the end (24:00) of their last day, hour and minute
periods at the moment (minutes past the day carry into the following days) -/
def deadline (m : Moment) (p : Period) : Moment :=
  if p.dayBased then ⟨m.date.addPeriod p, 1440⟩
  else
    let t := min m.minute 1440 + 60 * p.hours + p.minutes
    ⟨(m.date.addPeriod { p with hours := 0, minutes := 0 }).addDays (t / 1440), t % 1440⟩
end Moment

/-! ## values -/

/-- A number with its unit, as the statute states it. `bound` attaches a comparison word to a value
(`30일 이내` = `.bound .le (.period { days := 30 })`). `ref` is an article reference (a `Uid`). -/
inductive Value where
  | period (p : Period)
  /-- age in full years (만 나이) -/
  | age (years : Nat)
  /-- won -/
  | money (won : Nat)
  /-- a number of persons, times, cases … with the counting word (명, 회, 건, …) -/
  | count (n : Nat) (unit : String)
  /-- a share: N분의 M, percent -/
  | ratio (q : Rat)
  /-- N배 -/
  | times (q : Rat)
  /-- n times per period (연 1회) -/
  | freq (n : Nat) (per : Period)
  /-- a physical amount with its unit as written (㎡, km, kg, …) -/
  | amount (q : Rat) (unit : String)
  /-- a day of the year (3월 31일); day 0 = the last day of the month (3월 말) -/
  | dayOfYear (month day : Nat)
  /-- a calendar date (2027년 12월 31일) -/
  | date (d : Date)
  | ref (uid : Uid)
  | bound (c : Cmp) (v : Value)
  deriving Repr, Inhabited, BEq

/-! ## meanings used by the emitter -/

/-- when an event happens (facts of the world) -/
opaque time : World → Entity → Moment
/-- age in full years (만 나이, 민법 제158조) of a person (facts of the world) -/
opaque age : World → Entity → Nat
/-- entity c stands for the value v (a constant such as `30일` written as an argument) -/
opaque denotes : World → Entity → Value → Prop

/-- event e happens, measured from event a, in relation c to the end of period p:
`.le` within p (이내), `.lt` before its end, `.ge` once p has run (경과) -/
def span (c : Cmp) (p : Period) : World → Entity → Entity → Prop :=
  fun w a e => c.test (time w e) ((time w a).deadline p)

/-- event e happens at least p before event a (7일 전까지): the period p, started by e, has run out when a happens.
It is the `span` of the reverse direction: `lead p w a e` is `Cmp.le (deadline of e + p) (time of a)`. -/
def lead (p : Period) : World → Entity → Entity → Prop :=
  fun w a e => ((time w e).deadline p) ≤ time w a

/-- The group a share is taken of: 재적 (all members in office) or 출석 (the members present). -/
inductive ShareBase where
  | enrolled | present
  deriving DecidableEq, Repr, Inhabited

/-- how many persons an entity stands for (a group of voters, a set of members) -/
opaque headcount : World → Entity → Nat
/-- how many persons of the body `g` belong to the base b (재적 / 출석) -/
opaque membersOf : World → Entity → ShareBase → Nat

/-- the persons x stand in relation c to num/den of the base b of body g, without division:
`x` is `.ge` 2/3 of 재적 of `g` when `headcount x * 3 ≥ membersOf g .enrolled * 2` -/
def shareIs (c : Cmp) (b : ShareBase) (num den : Nat) : World → Entity → Entity → Prop :=
  fun w g x => c.test (headcount w x * den) (membersOf w g b * num)

/-- the age of x stands in relation c to n years (18세 미만 = `ageIs .lt 18`) -/
def ageIs (c : Cmp) (n : Nat) : World → Entity → Prop :=
  fun w x => c.test (age w x) n

/-- the amount of money (in won, as written: no conversion of 천원, 만원 …) an entity stands for (facts of the world) -/
opaque amountOf : World → Entity → Nat

/-- the amount of x stands in relation c to `won` won (100만원 이하 = `moneyIs .le 1000000`) -/
def moneyIs (c : Cmp) (won : Nat) : World → Entity → Prop :=
  fun w x => c.test (amountOf w x) won

/-! ## regression checks: exact values, calendar not converted -/

example : mkRat 5 100 = mkRat 1 20 := by decide +kernel
example : mkRat 2 3 < mkRat 3 4 := by decide +kernel
example : (mkRat 15 10 : Rat) = 1.5 := by decide +kernel
example : ({ years := 1 } : Period) ≠ { months := 12 } := by decide +kernel
example : (Date.mk 2024 1 31).addPeriod { months := 1 } = ⟨2024, 2, 29⟩ := by decide +kernel
example : (Date.mk 2023 1 31).addPeriod { months := 1 } = ⟨2023, 2, 28⟩ := by decide +kernel
example : (Date.mk 2024 2 29).addPeriod { years := 1 } = ⟨2025, 2, 28⟩ := by decide +kernel
example : (Date.mk 2024 12 20).addPeriod { days := 30 } = ⟨2025, 1, 19⟩ := by decide +kernel
example : (Date.mk 2024 3 1).addPeriod { weeks := 2 } = ⟨2024, 3, 15⟩ := by decide +kernel
example : Date.ofOrdinal (Date.mk 2026 12 13).ordinal = ⟨2026, 12, 13⟩ := by decide +kernel
-- 1 month and 30 days end on different days when the month has 31 days
example : (Date.mk 2024 1 1).addPeriod { months := 1 } ≠ (Date.mk 2024 1 1).addPeriod { days := 30 } := by decide +kernel
example : (Moment.mk ⟨2024, 1, 1⟩ 1380).deadline { hours := 2 } = ⟨⟨2024, 1, 2⟩, 60⟩ := by decide +kernel
example : Cmp.test .le (3 : Nat) 3 ∧ ¬ Cmp.test .lt (3 : Nat) 3 := by decide +kernel
-- the shares: no division, so 1/2 of 재적 is exact; the bound of 과반수 (gt) is not met by exactly half
example : Cmp.test .ge (4 * 3) (6 * 2) := by decide +kernel
example : ¬ Cmp.test .ge (3 * 3) (6 * 2) := by decide +kernel
example : ¬ Cmp.test .gt (3 * 2) (6 * 1) := by decide +kernel

end Quantity
end Lawlean
