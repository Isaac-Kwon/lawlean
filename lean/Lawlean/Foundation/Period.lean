-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Foundation.Period — counting rules for periods (`PeriodMode`)

Korean statutes count periods in more than one way. The rules differ in two switches: is the first day
counted, and does a last day that falls on a Saturday or public holiday move to the next working day.

| `PeriodMode` | first day | last day on Sat/holiday | source |
|---|---|---|---|
| `civil`                     | not counted (counted if the period starts at 00:00) | moves to next day | 민법 제157조, 제159조, 제161조 |
| `criminalExecution`         | counted as a full day                               | stays            | 형법 제85조, 제86조; 형집행법 제124조제2항 |
| `criminalProcedure`         | not counted                                         | moves to next day | 형사소송법 제66조제1항 본문, 제3항 본문 |
| `criminalLimitationOrDetention` | counted as a full day                           | stays            | 형사소송법 제66조제1항 단서, 제3항 단서 |
| `adminBurden`               | counted                                             | stays            | 행정기본법 제6조제2항 |
| `enforcementDate`           | not counted (the day of promulgation)               | stays            | 행정기본법 제7조제2호·제3호 |

`civil` is the default: 민사소송법 제170조 and 행정기본법 제6조제1항 refer to the Civil Act, and 민법 제155조
makes it the rule wherever no other rule is given. `adminBurden` applies only to periods during which a right
is limited or a duty lasts, and 행정기본법 제6조제2항 단서 switches back when the rule is unfavourable to the
citizen (`adminMode`); whether it is unfavourable is a judgment passed in as a parameter.

Scope of this module: periods counted in days or weeks. Days are serial day numbers (`Nat`, days since a
fixed epoch); converting calendar dates happens outside Lean. Hours (민법 제156조, 형사소송법 제66조제1항
"시로 계산하는 것은 즉시부터") and months/years (민법 제160조, calendar arithmetic) are not computed in Lean;
`Lawlean.Calendar` (Legal.lean, a value that carries the deadline function) and `lawlean/graph/legal.py: deadline()` cover them. `tests/graph/test_legal_deadline.py` checks that `deadline()` and `expiry` agree for days and weeks. The holiday calendar is a
parameter `off : Nat → Bool` (true on Saturdays and public holidays).
-/

namespace Lawlean.Foundation

/-- Which counting rule a period follows. See the module table for sources. -/
inductive PeriodMode where
  | civil
  | criminalExecution
  | criminalProcedure
  | criminalLimitationOrDetention
  | adminBurden
  | enforcementDate
  deriving Repr, DecidableEq

/-- The two switches in which the modes differ. -/
structure CountingRule where
  /-- the day of the starting event is day 1 of the period -/
  firstDayCounted : Bool
  /-- a last day that is a Saturday or public holiday moves to the next working day -/
  rollOver        : Bool
  deriving Repr, DecidableEq

/-- Counting rule of a mode. `startsAtMidnight` matters only for `civil` (민법 제157조 단서: a period that
starts at 00:00 counts its first day). 형법 has no rule like 민법 제161조, and release must happen on the last day of the term (형법 제86조,
형의 집행 및 수용자의 처우에 관한 법률 제124조제2항), so `criminalExecution` does not move the last day. -/
def PeriodMode.rule (m : PeriodMode) (startsAtMidnight : Bool := false) : CountingRule :=
  match m with
  | .civil                         => ⟨startsAtMidnight, true⟩
  | .criminalExecution             => ⟨true, false⟩
  | .criminalProcedure             => ⟨false, true⟩
  | .criminalLimitationOrDetention => ⟨true, false⟩
  | .adminBurden                   => ⟨true, false⟩
  | .enforcementDate               => ⟨false, false⟩

/-- 행정기본법 제6조제2항 단서: the burden rule yields to the civil rule when it is unfavourable to the citizen.
`unfavourable` is a judgment about the concrete case, not computed here. -/
def adminMode (unfavourable : Bool) : PeriodMode :=
  if unfavourable then .civil else .adminBurden

/-- Length of a period in days or weeks (a week is seven days, 민법 제160조). -/
inductive DayLength where
  | days  (n : Nat)
  | weeks (n : Nat)
  deriving Repr, DecidableEq

def DayLength.toDays : DayLength → Nat
  | .days n  => n
  | .weeks n => 7 * n

/-- Whether a court may lengthen or shorten the period. 불변기간 (peremptory) cannot be changed
(민사소송법 제172조제1항 단서). -/
inductive PeriodNature where
  | ordinary
  | peremptory
  deriving Repr, DecidableEq

def PeriodNature.courtMayAdjust : PeriodNature → Bool
  | .ordinary   => true
  | .peremptory => false

/-- First day of the period (기산일). -/
def firstDay (r : CountingRule) (start : Nat) : Nat :=
  if r.firstDayCounted then start else start + 1

/-- Last day before any holiday rule, for a period of `n ≥ 1` days. -/
def lastDay (r : CountingRule) (start n : Nat) : Nat :=
  firstDay r start + n - 1

/-- `e` is the first working day on or after `d`. -/
def FirstWorkingFrom (off : Nat → Bool) (d e : Nat) : Prop :=
  d ≤ e ∧ off e = false ∧ ∀ k, d ≤ k → k < e → off k = true

theorem FirstWorkingFrom.unique {off : Nat → Bool} {d e e' : Nat}
    (h : FirstWorkingFrom off d e) (h' : FirstWorkingFrom off d e') : e = e' := by
  obtain ⟨hd, he, hb⟩ := h
  obtain ⟨hd', he', hb'⟩ := h'
  rcases Nat.lt_trichotomy e e' with hlt | heq | hgt
  · have := hb' e hd hlt; rw [he] at this; cases this
  · exact heq
  · have := hb e' hd' hgt; rw [he'] at this; cases this

/-- Search for the next working day, at most `fuel` days ahead. -/
def rollForward (off : Nat → Bool) : Nat → Nat → Option Nat
  | 0,        _ => none
  | fuel + 1, d => if off d then rollForward off fuel (d + 1) else some d

theorem rollForward_sound (off : Nat → Bool) :
    ∀ (fuel d e : Nat), rollForward off fuel d = some e → FirstWorkingFrom off d e := by
  intro fuel
  induction fuel with
  | zero => intro d e h; simp [rollForward] at h
  | succ fuel ih =>
    intro d e h
    simp only [rollForward] at h
    cases hd : off d
    · simp only [hd] at h
      cases h
      exact ⟨Nat.le_refl _, hd, fun k h1 h2 => absurd h2 (by omega)⟩
    · simp only [hd, ↓reduceIte] at h
      obtain ⟨h1, h2, h3⟩ := ih (d + 1) e h
      refine ⟨by omega, h2, fun k hk hke => ?_⟩
      by_cases hkd : k = d
      · subst hkd; exact hd
      · exact h3 k (by omega) hke

/-- `e` is the expiry day of a period of length `len` that starts with an event on day `start`. -/
def Expires (r : CountingRule) (off : Nat → Bool) (start : Nat) (len : DayLength) (e : Nat) : Prop :=
  if r.rollOver then FirstWorkingFrom off (lastDay r start len.toDays) e
  else e = lastDay r start len.toDays

theorem Expires.unique {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {e e' : Nat}
    (h : Expires r off start len e) (h' : Expires r off start len e') : e = e' := by
  unfold Expires at h h'
  cases hr : r.rollOver
  · simp only [hr, Bool.false_eq_true, ↓reduceIte] at h h'; rw [h, h']
  · simp only [hr, ↓reduceIte] at h h'; exact h.unique h'

/-- How far ahead `expiry` searches for a working day. -/
def rollFuel : Nat := 366

/-- Computable expiry day. `none` only if no working day comes within `rollFuel` days. -/
def expiry (r : CountingRule) (off : Nat → Bool) (start : Nat) (len : DayLength) : Option Nat :=
  if r.rollOver then rollForward off rollFuel (lastDay r start len.toDays)
  else some (lastDay r start len.toDays)

theorem expiry_sound {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {e : Nat}
    (h : expiry r off start len = some e) : Expires r off start len e := by
  unfold expiry at h; unfold Expires
  cases hr : r.rollOver
  · simp only [hr, Bool.false_eq_true, ↓reduceIte] at h ⊢; cases h; rfl
  · simp only [hr, ↓reduceIte] at h ⊢; exact rollForward_sound off _ _ _ h

/-- Expiry is never before the last day of the period. -/
theorem Expires.le {r : CountingRule} {off : Nat → Bool} {start : Nat} {len : DayLength} {e : Nat}
    (h : Expires r off start len e) : lastDay r start len.toDays ≤ e := by
  unfold Expires at h
  cases hr : r.rollOver
  · simp only [hr, Bool.false_eq_true, ↓reduceIte] at h; omega
  · simp only [hr, ↓reduceIte] at h; exact h.1

/-! ## Facts about the modes -/

/-- 형사소송법 제66조 본문 counts day periods as the Civil Act does (for a start that is not at 00:00). -/
theorem criminalProcedure_rule_eq_civil : PeriodMode.criminalProcedure.rule = PeriodMode.civil.rule false :=
  rfl

/-- 행정기본법 제6조제2항 ends a burden period strictly earlier than the civil rule would: the first day is
counted and the end does not move past holidays. This is why the rule favours the citizen when the period
limits a right or prolongs a duty, and why 제6조제2항 단서 needs to undo it in other cases. -/
theorem adminBurden_ends_before_civil {off : Nat → Bool} {start : Nat} {len : DayLength} {e₁ e₂ : Nat}
    (hn : 0 < len.toDays)
    (h₁ : Expires PeriodMode.adminBurden.rule off start len e₁)
    (h₂ : Expires (PeriodMode.civil.rule false) off start len e₂) : e₁ < e₂ := by
  have hl := h₂.le
  have h₁' := h₁.le
  have he : e₁ = lastDay PeriodMode.adminBurden.rule start len.toDays := h₁
  simp only [PeriodMode.rule, lastDay, firstDay] at hl he
  simp only [Bool.false_eq_true, ↓reduceIte] at hl he
  omega

/-- Under 형사소송법 제66조제1항 단서·제3항 단서 (limitation, detention) an `n`-day period that starts on day
`s` ends on day `s + n - 1`, whatever the holidays. -/
theorem detention_expiry (off : Nat → Bool) (s n : Nat) :
    expiry PeriodMode.criminalLimitationOrDetention.rule off s (.days n) = some (s + n - 1) := by
  simp [expiry, PeriodMode.rule, lastDay, firstDay, DayLength.toDays]

/-- With no holidays, a civil 10-day period starting on day 100 ends on day 110. -/
example : expiry (PeriodMode.civil.rule false) (fun _ => false) 100 (.days 10) = some 110 := by decide

/-- A civil period whose last day is a holiday ends on the next working day (here days 110, 111 are off). -/
example : expiry (PeriodMode.civil.rule false) (fun d => d == 110 || d == 111) 100 (.days 10) = some 112 := by
  decide

/-- The same period under the burden rule ends on day 109, holidays notwithstanding. -/
example : expiry PeriodMode.adminBurden.rule (fun d => d == 109) 100 (.days 10) = some 109 := by decide

end Lawlean.Foundation
