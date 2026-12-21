-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Quantity
import Lawlean.Meta
import Lawlean.Foundation.Basic

/-!
# Lawlean.Foundation.Quorum — fraction thresholds of votes (과반수, 3분의 2 이상, 반수 이상)

A statute that requires a share of votes names three things: the fraction (과반수, 3분의 2, 4분의 3), whether the
bound is reached exactly (이상) or must be exceeded (과반수 = more than half), and the group the share is taken of
(재적의원 / 출석의원 / 투표자: the **base**). This module keeps all three explicit.

* Thresholds are compared without division, over `Nat`: "`count` is at least `p/q` of `base`" is
  `base * p ≤ count * q` (`atLeastFraction`), "more than `p/q`" is `base * p < count * q` (`moreThanFraction`).
  `atLeastFraction_iff_rat` and `moreThanFraction_iff_rat` show that this is the division statement on ℚ when the
  base is not zero.
* `Base` says of whom the share is taken; `Tally` holds the three sizes of one decision.
* A `Threshold` is one statute requirement (bound, fraction, base). `Threshold.value` is the same requirement as the
  quantity value (`Lawlean.Quantity.Value`) that the quantity parser writes for the wording, and `Threshold.ofValue`
  reads it back, so a fraction is written once: in the statute declaration below, or in the extracted value.
* Base zero (no member at all) is not excluded by the types. What the definitions then say is stated and proved
  (`atLeastFraction_base_zero`, `moreThanFraction_base_zero`) and differs from the division form
  (`base_zero_division_disagrees`); see the reading `Q.base-nonzero` in the README.

Statute rules recorded here (one declaration per requirement, the text beside it): 헌법 제49조, 제53조제4항,
제64조제3항, 제65조제2항, 제130조제1항·제2항; 민법 제42조제1항, 제75조제1항, 제78조. Which persons are counted in
a base (vacant seats, abstentions, invalid ballots) is a reading of the facts fed in, named in the README; the
definitions only take the numbers.
-/

namespace Lawlean.Foundation.Quorum

open Lawlean Lawlean.Foundation

/-! ## The comparison, without division -/

/-- `count` is at least the fraction `p/q` of `base` (N분의 M 이상): `base * p ≤ count * q`. -/
def atLeastFraction (p q base count : Nat) : Prop := base * p ≤ count * q

/-- `count` is more than the fraction `p/q` of `base` (N분의 M 초과; 과반수 for `1/2`): `base * p < count * q`. -/
def moreThanFraction (p q base count : Nat) : Prop := base * p < count * q

instance (p q base count : Nat) : Decidable (atLeastFraction p q base count) :=
  inferInstanceAs (Decidable (base * p ≤ count * q))

instance (p q base count : Nat) : Decidable (moreThanFraction p q base count) :=
  inferInstanceAs (Decidable (base * p < count * q))

/-- 과반수: more than half (過半數; "과" = exceeding). A tie is not a majority. -/
abbrev moreThanHalf (base count : Nat) : Prop := moreThanFraction 1 2 base count

/-- 반수 이상 / 5할 이상: half or more. A tie reaches it. -/
abbrev halfOrMore (base count : Nat) : Prop := atLeastFraction 1 2 base count

/-- 3분의 2 이상: two thirds or more. -/
abbrev atLeastTwoThirds (base count : Nat) : Prop := atLeastFraction 2 3 base count

/-! ## Facts that make the comparison trustworthy -/

/-- More votes never lose a threshold that fewer votes reached. -/
theorem atLeastFraction_mono_count {p q b c c' : Nat} (hc : c ≤ c') (h : atLeastFraction p q b c) :
    atLeastFraction p q b c' :=
  Nat.le_trans h (Nat.mul_le_mul_right q hc)

theorem moreThanFraction_mono_count {p q b c c' : Nat} (hc : c ≤ c') (h : moreThanFraction p q b c) :
    moreThanFraction p q b c' :=
  Nat.lt_of_lt_of_le h (Nat.mul_le_mul_right q hc)

/-- A smaller base never makes a reached threshold fail. -/
theorem atLeastFraction_anti_base {p q b b' c : Nat} (hb : b' ≤ b) (h : atLeastFraction p q b c) :
    atLeastFraction p q b' c :=
  Nat.le_trans (Nat.mul_le_mul_right p hb) h

theorem moreThanFraction_anti_base {p q b b' c : Nat} (hb : b' ≤ b) (h : moreThanFraction p q b c) :
    moreThanFraction p q b' c :=
  Nat.lt_of_le_of_lt (Nat.mul_le_mul_right p hb) h

/-- The strict bound implies the non-strict one (초과 → 이상; 과반수 → 반수 이상). -/
theorem moreThanFraction.atLeast {p q b c : Nat} (h : moreThanFraction p q b c) : atLeastFraction p q b c :=
  Nat.le_of_lt h

/-- 과반수 is exactly `Lawlean.Meta.majority` (strictly more than half of the votes in favour). -/
theorem majority_eq_moreThanHalf (votes : List Bool) :
    Lawlean.Meta.majority votes = decide (moreThanHalf votes.length (votes.filter id).length) := by
  unfold Lawlean.Meta.majority moreThanHalf moreThanFraction
  simp only [Nat.mul_one, Nat.mul_comm]

/-- A tie never carries a 과반수 requirement (헌법 제49조 제2문 "가부동수인 때에는 부결된 것으로 본다" is therefore
a consequence of "과반수", not an extra rule). -/
theorem not_moreThanHalf_tie (c : Nat) : ¬ moreThanHalf (2 * c) c := by
  unfold moreThanHalf moreThanFraction; omega

/-- A tie reaches 반수 이상: the two words differ exactly here. -/
theorem halfOrMore_tie (c : Nat) : halfOrMore (2 * c) c := by
  unfold halfOrMore atLeastFraction; omega

/-- 3분의 2 이상 is stronger than 과반수 for any base with at least one member. -/
theorem moreThanHalf_of_atLeastTwoThirds {b c : Nat} (hb : 0 < b) (h : atLeastTwoThirds b c) : moreThanHalf b c := by
  unfold atLeastTwoThirds atLeastFraction at h; unfold moreThanHalf moreThanFraction; omega

/-- 과반수 is stronger than 3분의 1 이상 (any base). -/
theorem atLeastOneThird_of_moreThanHalf {b c : Nat} (h : moreThanHalf b c) : atLeastFraction 1 3 b c := by
  unfold moreThanHalf moreThanFraction at h; unfold atLeastFraction; omega

/-! ### Equivalence with the division statement on ℚ -/

private theorem rat_div_mul_comm (a b c : Rat) : a / b * c = a * c / b := by
  rw [Rat.div_def, Rat.div_def, Rat.mul_assoc, Rat.mul_comm b⁻¹ c, ← Rat.mul_assoc]

private theorem rat_div_le_iff {a b c : Rat} (hb : 0 < b) : a / b ≤ c ↔ a ≤ c * b := by
  constructor
  · intro h
    exact Rat.not_lt.mp fun h' => Rat.not_lt.mpr h ((Rat.lt_div_iff hb).mpr h')
  · intro h
    exact Rat.not_lt.mp fun h' => Rat.not_lt.mpr h ((Rat.lt_div_iff hb).mp h')

private theorem rat_le_div_iff {a b c : Rat} (hc : 0 < c) : a ≤ b / c ↔ a * c ≤ b := by
  constructor
  · intro h
    exact Rat.not_lt.mp fun h' => Rat.not_lt.mpr h ((Rat.div_lt_iff hc).mpr h')
  · intro h
    exact Rat.not_lt.mp fun h' => Rat.not_lt.mpr h ((Rat.div_lt_iff hc).mp h')

/-- With a base of at least one member, `atLeastFraction p q b c` is `p/q ≤ c/b` on ℚ. -/
theorem atLeastFraction_iff_rat {p q b c : Nat} (hq : 0 < q) (hb : 0 < b) :
    atLeastFraction p q b c ↔ (p : Rat) / q ≤ (c : Rat) / b := by
  have hq' : (0 : Rat) < q := Rat.natCast_pos.mpr hq
  have hb' : (0 : Rat) < b := Rat.natCast_pos.mpr hb
  rw [rat_le_div_iff hb', rat_div_mul_comm, rat_div_le_iff hq', ← Rat.natCast_mul, ← Rat.natCast_mul,
    Rat.natCast_le_natCast, Nat.mul_comm p b]
  rfl

/-- With a base of at least one member, `moreThanFraction p q b c` is `p/q < c/b` on ℚ. -/
theorem moreThanFraction_iff_rat {p q b c : Nat} (hq : 0 < q) (hb : 0 < b) :
    moreThanFraction p q b c ↔ (p : Rat) / q < (c : Rat) / b := by
  have hq' : (0 : Rat) < q := Rat.natCast_pos.mpr hq
  have hb' : (0 : Rat) < b := Rat.natCast_pos.mpr hb
  rw [Rat.lt_div_iff hb', rat_div_mul_comm, Rat.div_lt_iff hq', ← Rat.natCast_mul, ← Rat.natCast_mul,
    Rat.natCast_lt_natCast, Nat.mul_comm p b]
  rfl

/-! ### Base zero, made explicit -/

/-- Base zero: every "이상" threshold is reached, even by zero votes (the product form reads "0 ≤ anything"). -/
theorem atLeastFraction_base_zero (p q c : Nat) : atLeastFraction p q 0 c := by
  unfold atLeastFraction; omega

/-- Base zero: a "초과" threshold is reached exactly when some vote is counted (and `q ≠ 0`). Since a count never
exceeds its base, with base zero it is never reached. -/
theorem moreThanFraction_base_zero (p q c : Nat) : moreThanFraction p q 0 c ↔ 0 < c * q := by
  unfold moreThanFraction; simp

theorem not_moreThanFraction_base_zero_of_le {p q c : Nat} (hc : c ≤ 0) : ¬ moreThanFraction p q 0 c := by
  unfold moreThanFraction; have : c = 0 := by omega
  subst this; simp

/-- The division form disagrees at base zero: in Lean `x / 0 = 0`, so "2/3 ≤ 0/0" is false while the product form
says the threshold is reached. Theorems that pass to ℚ therefore assume a nonzero base. -/
theorem base_zero_division_disagrees :
    atLeastTwoThirds 0 0 ∧ ¬ ((2 : Rat) / 3 ≤ (0 : Nat) / (0 : Nat)) := by
  refine ⟨atLeastFraction_base_zero 2 3 0, ?_⟩
  decide +kernel

/-- Where a statute pairs a vote with an attendance quorum (재적 과반수의 출석), the vote's base is never zero once
the body has a member: the quorum itself needs someone present. -/
theorem present_pos_of_quorum {enrolled present : Nat} (h : moreThanHalf enrolled present) : 0 < present := by
  unfold moreThanHalf moreThanFraction at h; omega

/-! ## Base, tally and threshold -/

/-- Of whom the share is taken. -/
inductive Base where
  /-- 재적: every member in office (재적의원, 국회재적의원, 총사원, 국회의원선거권자) -/
  | enrolled
  /-- 출석: the members present at the sitting (출석의원, 출석사원) -/
  | present
  /-- 투표: those who cast a ballot (투표자) -/
  | voting
  deriving Repr, DecidableEq

/-- The word the quantity parser records as the base of a ratio (`base` field: "재적" / "출석"), and "투표". -/
def Base.ofWord : String → Option Base
  | "재적" => some .enrolled
  | "출석" => some .present
  | "투표" => some .voting
  | _      => none

/-- The sizes of the groups in one decision. Which persons fall in each group is a fact of the case (see the
readings `Q.enrolled-seats-filled`, `Q.present-includes-abstentions`, `Q.voters-include-invalid`). -/
structure Tally where
  enrolled : Nat
  present  : Nat := 0
  voting   : Nat := 0
  deriving Repr, DecidableEq

def Tally.size (t : Tally) : Base → Nat
  | .enrolled => t.enrolled
  | .present  => t.present
  | .voting   => t.voting

/-- 이상 (the bound may be met exactly) or 초과 (it must be exceeded; 과반수). -/
inductive Bound where
  | atLeast
  | moreThan
  deriving Repr, DecidableEq

def Bound.holds : Bound → (p q base count : Nat) → Prop
  | .atLeast,  p, q, b, c => atLeastFraction p q b c
  | .moreThan, p, q, b, c => moreThanFraction p q b c

instance (k : Bound) (p q b c : Nat) : Decidable (k.holds p q b c) := by
  cases k <;> unfold Bound.holds <;> infer_instance

/-- One statute requirement: `count` must be (at least | more than) `num/den` of the group `base`. -/
structure Threshold where
  bound : Bound
  num   : Nat
  den   : Nat
  base  : Base
  deriving Repr, DecidableEq

/-- The requirement holds of `count` votes (or persons present, or movers) in tally `t`. -/
def Threshold.Met (th : Threshold) (t : Tally) (count : Nat) : Prop :=
  th.bound.holds th.num th.den (t.size th.base) count

instance (th : Threshold) (t : Tally) (c : Nat) : Decidable (th.Met t c) := by
  unfold Threshold.Met; infer_instance

/-- The fraction as an exact rational. -/
def Threshold.ratio (th : Threshold) : Rat := mkRat th.num th.den

/-- The requirement as the quantity value the parser writes for its wording (`3분의 2 이상` →
`.bound .ge (.ratio 2/3)`, `과반수` → `.bound .gt (.ratio 1/2)`). The base is metadata there. -/
def Threshold.value (th : Threshold) : Quantity.Value :=
  .bound (match th.bound with | .atLeast => .ge | .moreThan => .gt) (.ratio th.ratio)

/-- Read a requirement back from a quantity value and a base word. Other values give `none`. -/
def Threshold.ofValue (v : Quantity.Value) (base : Base) : Option Threshold :=
  match v with
  | .bound .ge (.ratio r) => if 0 ≤ r.num then some ⟨.atLeast, r.num.toNat, r.den, base⟩ else none
  | .bound .gt (.ratio r) => if 0 ≤ r.num then some ⟨.moreThan, r.num.toNat, r.den, base⟩ else none
  | _ => none

theorem Threshold.Met.mono {th : Threshold} {t : Tally} {c c' : Nat} (hc : c ≤ c') (h : th.Met t c) :
    th.Met t c' := by
  unfold Threshold.Met at *
  cases hk : th.bound <;> rw [hk] at h <;> unfold Bound.holds at * <;>
    first | exact atLeastFraction_mono_count hc h | exact moreThanFraction_mono_count hc h

/-- For a base of at least one member and `den ≠ 0`, `Met` is the comparison of the rational share with the
statute's fraction `th.ratio`. -/
theorem Threshold.met_iff_ratio {th : Threshold} {t : Tally} {c : Nat} (hq : 0 < th.den)
    (hb : 0 < t.size th.base) :
    th.Met t c ↔ match th.bound with
      | .atLeast  => th.ratio ≤ (c : Rat) / (t.size th.base)
      | .moreThan => th.ratio < (c : Rat) / (t.size th.base) := by
  have hr : th.ratio = (th.num : Rat) / th.den := by
    unfold Threshold.ratio; rw [Rat.mkRat_eq_div, Rat.intCast_natCast]
  unfold Threshold.Met; rw [hr]
  cases th.bound
  · exact atLeastFraction_iff_rat hq hb
  · exact moreThanFraction_iff_rat hq hb

/-! ## 대한민국헌법 (L001444) -/

namespace Constitution

/-! ### 제49조 — ordinary resolutions of the National Assembly -/

def A49.src : Source := ⟨"L001444.A49", "국회는 헌법 또는 법률에 특별한 규정이 없는 한 재적의원 과반수의 출석과 출석의원 과반수의 찬성으로 의결한다. 가부동수인 때에는 부결된 것으로 본다."⟩

/-- 재적의원 과반수의 출석 -/
def A49.attendance : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 출석의원 과반수의 찬성 -/
def A49.vote : Threshold := ⟨.moreThan, 1, 2, .present⟩

/-- 제49조 제1문: the default rule ("헌법 또는 법률에 특별한 규정이 없는 한"); the special rules below replace it. -/
def A49.carries (t : Tally) (inFavour : Nat) : Prop :=
  A49.attendance.Met t t.present ∧ A49.vote.Met t inFavour

/-- 제49조 제2문 follows from 제1문: with as many votes for as against (and no one abstaining), the motion fails. -/
theorem A49.tie_rejected (t : Tally) (c : Nat) (htie : t.present = 2 * c) : ¬ A49.carries t c := by
  intro h
  have := h.2
  simp only [A49.vote, Threshold.Met, Tally.size, Bound.holds, htie] at this
  exact not_moreThanHalf_tie c this

/-! ### 제53조제4항 — re-passing a bill returned by the President -/

def A53.P4.src : Source := ⟨"L001444.A53.P4", "재의의 요구가 있을 때에는 국회는 재의에 붙이고, 재적의원 과반수의 출석과 출석의원 3분의 2 이상의 찬성으로 전과 같은 의결을 하면 그 법률안은 법률로서 확정된다."⟩

/-- 재적의원 과반수의 출석 -/
def A53.P4.attendance : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 출석의원 3분의 2 이상의 찬성 -/
def A53.P4.vote : Threshold := ⟨.atLeast, 2, 3, .present⟩

def A53.P4.carries (t : Tally) (inFavour : Nat) : Prop :=
  A53.P4.attendance.Met t t.present ∧ A53.P4.vote.Met t inFavour

/-- A re-passed bill also meets the ordinary rule of 제49조. -/
theorem A53.P4.carries_ordinary {t : Tally} {c : Nat} (h : A53.P4.carries t c) : A49.carries t c := by
  obtain ⟨ha, hv⟩ := h
  refine ⟨ha, ?_⟩
  simp only [A53.P4.attendance, A49.vote, A53.P4.vote, Threshold.Met, Tally.size, Bound.holds] at *
  exact moreThanHalf_of_atLeastTwoThirds (present_pos_of_quorum ha) hv

/-! ### 제64조제3항 — expulsion of a member -/

def A64.P3.src : Source := ⟨"L001444.A64.P3", "의원을 제명하려면 국회재적의원 3분의 2 이상의 찬성이 있어야 한다."⟩

/-- 국회재적의원 3분의 2 이상의 찬성 -/
def A64.P3.vote : Threshold := ⟨.atLeast, 2, 3, .enrolled⟩

/-! ### 제65조제2항 — impeachment motion and resolution -/

def A65.P2.src : Source := ⟨"L001444.A65.P2", "제1항의 탄핵소추는 국회재적의원 3분의 1 이상의 발의가 있어야 하며, 그 의결은 국회재적의원 과반수의 찬성이 있어야 한다. 다만, 대통령에 대한 탄핵소추는 국회재적의원 과반수의 발의와 국회재적의원 3분의 2 이상의 찬성이 있어야 한다."⟩

/-- 본문: 국회재적의원 3분의 1 이상의 발의 -/
def A65.P2.motion : Threshold := ⟨.atLeast, 1, 3, .enrolled⟩
/-- 본문: 국회재적의원 과반수의 찬성 -/
def A65.P2.vote : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 단서: 국회재적의원 과반수의 발의 -/
def A65.P2.presidentMotion : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 단서: 국회재적의원 3분의 2 이상의 찬성 -/
def A65.P2.presidentVote : Threshold := ⟨.atLeast, 2, 3, .enrolled⟩

def A65.P2.carries (t : Tally) (movers inFavour : Nat) : Prop :=
  A65.P2.motion.Met t movers ∧ A65.P2.vote.Met t inFavour

def A65.P2.presidentCarries (t : Tally) (movers inFavour : Nat) : Prop :=
  A65.P2.presidentMotion.Met t movers ∧ A65.P2.presidentVote.Met t inFavour

/-- The 단서 for the President is stricter than the 본문: whatever carries under it carries under the 본문. -/
theorem A65.P2.president_stricter {t : Tally} {m c : Nat} (hb : 0 < t.enrolled)
    (h : A65.P2.presidentCarries t m c) : A65.P2.carries t m c := by
  obtain ⟨hm, hv⟩ := h
  simp only [A65.P2.carries, A65.P2.presidentMotion, A65.P2.presidentVote, A65.P2.motion, A65.P2.vote, Threshold.Met,
    Tally.size, Bound.holds] at *
  exact ⟨atLeastOneThird_of_moreThanHalf hm, moreThanHalf_of_atLeastTwoThirds hb hv⟩

/-! ### 제130조 — constitutional amendment -/

def A130.P1.src : Source := ⟨"L001444.A130.P1", "국회는 헌법개정안이 공고된 날로부터 60일 이내에 의결하여야 하며, 국회의 의결은 재적의원 3분의 2 이상의 찬성을 얻어야 한다."⟩

/-- 재적의원 3분의 2 이상의 찬성 -/
def A130.P1.vote : Threshold := ⟨.atLeast, 2, 3, .enrolled⟩

def A130.P2.src : Source := ⟨"L001444.A130.P2", "헌법개정안은 국회가 의결한 후 30일 이내에 국민투표에 붙여 국회의원선거권자 과반수의 투표와 투표자 과반수의 찬성을 얻어야 한다."⟩

/-- 국회의원선거권자 과반수의 투표 (the electorate is the `enrolled` group of the referendum) -/
def A130.P2.turnout : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 투표자 과반수의 찬성 -/
def A130.P2.vote : Threshold := ⟨.moreThan, 1, 2, .voting⟩

def A130.P2.carries (t : Tally) (inFavour : Nat) : Prop :=
  A130.P2.turnout.Met t t.voting ∧ A130.P2.vote.Met t inFavour

end Constitution

/-! ## 민법 (L001706) — incorporated associations (사단법인) -/

namespace CivilAct

def A42.P1.src : Source := ⟨"L001706.A42.P1", "사단법인의 정관은 총사원 3분의 2 이상의 동의가 있는 때에 한하여 이를 변경할 수 있다. 그러나 정수에 관하여 정관에 다른 규정이 있는 때에는 그 규정에 의한다."⟩

/-- 총사원 3분의 2 이상의 동의 (default; the articles may fix another number, 단서) -/
def A42.P1.consent : Threshold := ⟨.atLeast, 2, 3, .enrolled⟩

def A75.P1.src : Source := ⟨"L001706.A75.P1", "총회의 결의는 본법 또는 정관에 다른 규정이 없으면 사원 과반수의 출석과 출석사원의 결의권의 과반수로써 한다."⟩

/-- 사원 과반수의 출석 -/
def A75.P1.attendance : Threshold := ⟨.moreThan, 1, 2, .enrolled⟩
/-- 출석사원의 결의권의 과반수. The base is the votes of the members present; it equals their number while each
member has one vote (제73조제1항; reading `CA.A75.one-member-one-vote`). -/
def A75.P1.vote : Threshold := ⟨.moreThan, 1, 2, .present⟩

def A75.P1.carries (t : Tally) (inFavour : Nat) : Prop :=
  A75.P1.attendance.Met t t.present ∧ A75.P1.vote.Met t inFavour

def A78.src : Source := ⟨"L001706.A78", "사단법인은 총사원 4분의 3 이상의 동의가 없으면 해산을 결의하지 못한다. 그러나 정관에 다른 규정이 있는 때에는 그 규정에 의한다."⟩

/-- 총사원 4분의 3 이상의 동의 (default; 단서 lets the articles say otherwise) -/
def A78.consent : Threshold := ⟨.atLeast, 3, 4, .enrolled⟩

/-- Dissolution consent (제78조) suffices for amending the articles (제42조제1항): 3/4 ≥ 2/3. -/
theorem A78.consent_imp_A42 {t : Tally} {c : Nat} (h : A78.consent.Met t c) : A42.P1.consent.Met t c := by
  simp only [A78.consent, A42.P1.consent, Threshold.Met, Tally.size, Bound.holds, atLeastFraction] at *
  omega

end CivilAct

/-! ## Regression checks -/

/-- 200 of 300 is two thirds; 199 is not. -/
example : atLeastTwoThirds 300 200 ∧ ¬ atLeastTwoThirds 300 199 := by decide
/-- 151 of 300 is a majority; 150 is not (a tie). -/
example : moreThanHalf 300 151 ∧ ¬ moreThanHalf 300 150 := by decide
/-- 5할 이상 = 반수 이상: 150 of 300 reaches it. -/
example : halfOrMore 300 150 := by decide
/-- The fraction of 제130조제1항 as the quantity value of its wording, and back. -/
example : Constitution.A130.P1.vote.value = .bound .ge (.ratio (mkRat 2 3)) := rfl
example : Threshold.ofValue Constitution.A130.P1.vote.value .enrolled = some Constitution.A130.P1.vote := by
  decide +kernel
example : Base.ofWord "재적" = some .enrolled := rfl

end Lawlean.Foundation.Quorum
