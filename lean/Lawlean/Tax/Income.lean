-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Tax.Generated.Article55

/-!
# 소득세법: the computation of a resident's comprehensive income tax (pilot chain)

Source: 소득세법 at the corpus pin (the statute text is not yet in force at the pin, 시행일자 2027-09-09):
제14조제2항, 제15조, 제19조제2항, 제55조제1항, 제76조제1항·제3항. The rate table is the generated file
`Generated/Article55.lean`. This file states one reading of the chain, with the source text beside each unit.
It is a model for readers and drafters, not tax advice; where a court, the tax authority or a scholar reads the
text differently the result may differ.

## Readings and assumptions (each is named; none is hidden in a definition)

* **R1 whole won.** Amounts are natural numbers of won. The tax of 제55조 is computed in whole won: the part
  of the result below one won is cut off. The exact rational value is `Generated.Article55.taxExact`; both agree at
  every bound of the table. The statute text read here says nothing about the cut-off; a rule on fractions of a won
  elsewhere in the tax statutes may decide this, and it is not read in this pilot.
* **R2 floor at zero.** A subtraction that would be negative gives zero (natural-number subtraction). Where the
  text names the shortfall (결손금, 제19조제2항) it is kept as its own value.
* **R3 inputs given.** The six income amounts, 종합소득공제, the credits, the reductions, the penalties and the
  amounts already paid are inputs: each has its own articles (제16조 ~ 제21조, 제50조 ~ 제52조, 제56조 ~ 제59조의5,
  제81조 ~ 제81조의13, 국세기본법 제47조의2 ~ 제47조의4) that this pilot does not model.
* **R4 overlap exclusion.** 조세특례제한법 제127조 (중복지원의 배제) limits which reductions and credits may be
  taken together. The inputs `credits` and `reductions` are taken to be the amounts that remain after that choice.
* **R5 over-payment.** When the amounts already paid exceed the total determined tax, the difference is a refund
  (`refund`); the rules for returning it are not modelled.
* **R6 resident, 종합소득 only.** 퇴직소득, 양도소득 and non-residents are outside the pilot; 개인지방소득세
  (지방세법 제92조) is a separate table and is not modelled here.
* **R7 open texture.** What counts as 필요경비 is left open: `Recognized` is an `opaque` predicate.

## Exceptions

The exception of 제15조제2호 (배당세액공제) is written as a named rule with a priority, the same shape as
`Lawlean.Defeasible` (priority, condition, conclusion): the rule with the highest priority whose condition holds
decides. `Lawlean.Defeasible` ranges over `World` and `Entity`; the rules here range over the amounts of this model.
-/

namespace Lawlean.Tax

open Generated.Article55 (tax)


/-! ## 제19조제2항: 사업소득금액

"사업소득금액은 해당 과세기간의 총수입금액에서 이에 사용된 필요경비를 공제한 금액으로 하며, 필요경비가 총수입금액을
초과하는 경우 그 초과하는 금액을 '결손금'이라 한다." -/

/-- 필요경비 that the law recognises (제27조: the expenses that are usual and recognised): open texture (R7). -/
opaque Recognized : Nat → Prop

/-- Gross receipts (총수입금액) and the necessary expenses (필요경비) used for them. -/
structure BusinessAccounts where
  receipts : Nat
  expenses : Nat
  /-- The expenses counted are expenses the law recognises. -/
  recognized : Recognized expenses

/-- 사업소득금액 (R2). -/
def BusinessAccounts.income (a : BusinessAccounts) : Nat := a.receipts - a.expenses

/-- 결손금: the part by which the expenses exceed the receipts. -/
def BusinessAccounts.loss (a : BusinessAccounts) : Nat := a.expenses - a.receipts

/-! ## 제14조제2항: 종합소득과세표준

"종합소득에 대한 과세표준(이하 "종합소득과세표준"이라 한다)은 … 이자소득금액, 배당소득금액, 사업소득금액, 근로소득금액,
연금소득금액 및 기타소득금액의 합계액(이하 "종합소득금액"이라 한다)에서 … 종합소득공제를 적용한 금액으로 한다." -/

/-- The six income amounts (R3). -/
structure IncomeAmounts where
  interest : Nat
  dividend : Nat
  business : Nat
  earned : Nat
  pension : Nat
  other : Nat

/-- 종합소득금액: the sum of the six. -/
def aggregateIncome (i : IncomeAmounts) : Nat :=
  i.interest + i.dividend + i.business + i.earned + i.pension + i.other

/-- 종합소득과세표준: the aggregate income after the deductions (R2). -/
def taxableIncome (aggregate deductions : Nat) : Nat := aggregate - deductions

/-! ## 제55조제1항: 종합소득산출세액

"거주자의 종합소득에 대한 소득세는 해당 연도의 종합소득과세표준에 다음의 세율을 적용하여 계산한 금액(이하
"종합소득산출세액"이라 한다)을 그 세액으로 한다." The table is `Generated.Article55.tax` (R1). -/

/-- 종합소득산출세액. -/
def computedTax (taxable : Nat) : Nat := tax taxable

/-! ## 제15조제2호, 제3호: 결정세액 and 총결정세액

"2. 제1호에 따라 계산한 각 산출세액에서 … 세액공제를 적용하여 종합소득 결정세액 … 을 각각 계산한다. 이 경우 제56조에 따른
배당세액공제가 있을 때에는 산출세액에서 배당세액공제를 한 금액과 제62조제2호에 따른 금액을 비교하여 큰 금액에서 …
세액공제를 한 금액을 세액으로 하고, 제59조의5에 따라 감면되는 세액이 있을 때에는 이를 공제하여 결정세액을 각각 계산한다.
3. 제2호에 따라 계산한 결정세액에 … 가산세를 더하여 종합소득 총결정세액 … 을 각각 계산한다." -/

/-- Credits, reductions, penalties and prepayments of one taxpayer (R3, R4). -/
structure Adjustments where
  /-- 세액공제 other than the dividend credit (제56조의2, 제57조 ~ 제59조의4). -/
  credits : Nat
  /-- 배당세액공제 (제56조). -/
  dividendCredit : Nat
  /-- The amount of 제62조제2호 that 제15조제2호 compares with the tax after the dividend credit. -/
  article62Amount : Nat
  /-- 감면세액 (제59조의5 and the reductions that remain after R4). -/
  reductions : Nat
  /-- 가산세 (제81조 ~ 제81조의13, 국세기본법 제47조의2 ~ 제47조의4). -/
  penalties : Nat
  /-- 기납부세액: the amounts already paid or withheld (제76조제3항). -/
  prepaid : Nat

/-- A named rule for computing 결정세액, with the article it comes from and its priority (larger wins). -/
structure DeterminationRule where
  source : String
  priority : Nat
  applies : Adjustments → Bool
  determine : Nat → Adjustments → Nat

/-- 제15조제2호 본문: the credits and then the reductions are taken off the computed tax. -/
def baseRule : DeterminationRule where
  source := "소득세법 제15조제2호 본문"
  priority := 0
  applies := fun _ => true
  determine := fun computed a => (computed - (a.credits + a.dividendCredit)) - a.reductions

/-- 제15조제2호 후단: with a dividend credit, the larger of (tax after the dividend credit) and the amount of 제62조제2호
is the starting point; the other credits and the reductions come off it. -/
def dividendRule : DeterminationRule where
  source := "소득세법 제15조제2호 후단 (제56조, 제62조제2호)"
  priority := 1
  applies := fun a => decide (0 < a.dividendCredit)
  determine := fun computed a => (max (computed - a.dividendCredit) a.article62Amount - a.credits) - a.reductions

/-- The rules of the chain. -/
def determinationRules : List DeterminationRule := [baseRule, dividendRule]

/-- The applicable rule of the highest priority. -/
def chosenRule (a : Adjustments) : DeterminationRule :=
  (determinationRules.filter (fun r => r.applies a)).foldl (fun best r => if best.priority < r.priority then r else best) baseRule

/-- 종합소득 결정세액. -/
def determinedTax (computed : Nat) (a : Adjustments) : Nat := (chosenRule a).determine computed a

/-- 종합소득 총결정세액: the determined tax plus the penalties. -/
def totalDeterminedTax (computed : Nat) (a : Adjustments) : Nat := determinedTax computed a + a.penalties

/-! ## 제76조제1항, 제3항: the amount to pay

"거주자는 … 종합소득 산출세액 … 에서 감면세액과 세액공제액을 공제한 금액을 … 납부하여야 한다." "확정신고납부를 할 때에는
다음 각 호의 세액을 공제하여 납부한다." (R5) -/

/-- 납부할 세액. -/
def payable (computed : Nat) (a : Adjustments) : Nat := totalDeterminedTax computed a - a.prepaid

/-- The refund when the prepayments exceed the total determined tax (R5). -/
def refund (computed : Nat) (a : Adjustments) : Nat := a.prepaid - totalDeterminedTax computed a

/-- The whole chain from the six income amounts and the deductions to the amount to pay. -/
def payableFrom (i : IncomeAmounts) (deductions : Nat) (a : Adjustments) : Nat :=
  payable (computedTax (taxableIncome (aggregateIncome i) deductions)) a

end Lawlean.Tax
