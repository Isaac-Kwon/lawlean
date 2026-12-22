-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Tax.Income

/-!
# Properties of the pilot chain (소득세법)

What is proved, in plain words:

1. 제55조 as a function: the tax does not fall when the taxable amount rises (`tax_mono`); it is zero at zero.
2. 제55조 as written: at every bound the exact tax equals the base written for the next bracket (the generated
   theorems `continuity_1` ~ `continuity_7` in `Generated/Article55.lean`); the cut-off tax and the exact tax agree
   at every bound (`tax_agrees_at_bounds`).
3. The floors: 사업소득금액 and 결손금 are never both positive, and together they give exactly the difference
   (`income_loss_exact`, `income_or_loss`).
4. The amount to pay and the refund together give exactly the difference between the total determined tax and the
   prepayments (`payable_refund_exact`), and at most one of them is positive.
5. With no dividend credit the base rule applies (`chosen_base`), the determined tax is at most the computed tax
   (`determined_le_computed`), and the amount to pay does not fall when the taxable income rises
   (`payable_mono_in_taxable_income`).
-/

namespace Lawlean.Tax

open Generated.Article55 (tax taxExact bounds)

theorem tax_zero : tax 0 = 0 := by decide

/-- 제55조: the tax does not fall when the taxable amount rises. -/
theorem tax_mono : ∀ a b : Nat, a ≤ b → tax a ≤ tax b := by
  intro a b h
  unfold tax
  repeat' split
  all_goals omega

/-- At every bound of the table the tax in whole won is the exact tax. -/
theorem tax_agrees_at_bounds : bounds.all (fun b => decide ((tax b : Rat) = taxExact b)) = true := by decide +kernel

theorem income_loss_exact (a : BusinessAccounts) :
    (a.income : Int) - (a.loss : Int) = (a.receipts : Int) - (a.expenses : Int) := by
  unfold BusinessAccounts.income BusinessAccounts.loss; omega

theorem income_or_loss (a : BusinessAccounts) : a.income = 0 ∨ a.loss = 0 := by
  unfold BusinessAccounts.income BusinessAccounts.loss; omega

theorem payable_refund_exact (c : Nat) (a : Adjustments) :
    (payable c a : Int) - (refund c a : Int) = (totalDeterminedTax c a : Int) - (a.prepaid : Int) := by
  unfold payable refund; omega

theorem payable_or_refund (c : Nat) (a : Adjustments) : payable c a = 0 ∨ refund c a = 0 := by
  unfold payable refund; omega

theorem chosen_base (a : Adjustments) (h : a.dividendCredit = 0) : chosenRule a = baseRule := by
  unfold chosenRule determinationRules dividendRule baseRule
  simp [h, List.filter, List.foldl]

theorem determined_le_computed (c : Nat) (a : Adjustments) (h : a.dividendCredit = 0) :
    determinedTax c a ≤ c := by
  unfold determinedTax; rw [chosen_base a h]; unfold baseRule; simp only; omega

theorem payable_mono_in_taxable_income (a : Adjustments) (h : a.dividendCredit = 0) :
    ∀ x y : Nat, x ≤ y → payable (computedTax x) a ≤ payable (computedTax y) a := by
  intro x y hxy
  have := tax_mono x y hxy
  unfold payable totalDeterminedTax determinedTax computedTax
  rw [chosen_base a h]
  unfold baseRule
  simp only
  omega

end Lawlean.Tax
