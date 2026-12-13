-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Precedent.Basic
import Lawlean.Precedent.Reading

/-!
# Three decisions on who is a 개인정보처리자

* 대법원 2024. 12. 12. 선고 2021도12868 — a court handling an individual case is not a controller
* 대법원 2025. 3. 13. 선고 2025도266  — so access to the trial record is not a provision by a controller
* 대법원 2026. 2. 26. 선고 2024도14998 — processing alone does not make someone a controller

Each `Interpretation` is this project's reading. The theorems are regression checks: assume the reading and
the facts, and the statute formalisation gives the outcome of the decision.
-/

set_option linter.unusedVariables false

namespace Lawlean.Precedent.PIPA
open Lawlean Lawlean.Sym Lawlean.Sym.L011357 Lawlean.Precedent

/-- 개인정보처리에 관한 사항을 종국적으로 결정하는 권한 (the court's criterion; open texture) -/
opaque «종국적결정권한» : Pred
/-- 개인정보 처리를 실제로 함 -/
def «실제처리» : Pred := fun w x => ∃ i, «처리» w x i
/-- 개개의 사건에 대하여 재판사무를 담당하는 법원 (수소법원). A distinct entity from the court's
administrative organ, which 제2조제6호 lists as a public institution. -/
opaque «수소법원» : Pred
/-- 재판 과정에서 증거나 서면의 일부 등으로 개인정보를 처리함 (2021도12868 and 2025도266: not a factor) -/
opaque «재판중처리» : Pred

-- BEGIN J2024do14998
/-- [1] 처리 행위만으로는 당연히 개인정보처리자가 아니다. -/
def J2024do14998.H1 : Interpretation :=
  { src := "J2024do14998.H1", articles := ["L011357.A2.I5"], ruleType := .notSufficient
    concept := «개인정보처리자», facts := «실제처리» }

/-- [1] 처리자인지는 종국적 결정 권한이 누구에게 있는지에 따라 판단한다 (read as a necessary condition). -/
def J2024do14998.H2 : Interpretation :=
  { src := "J2024do14998.H2", articles := ["L011357.A2.I5", "L011357.A18.P1"], ruleType := .necessary
    concept := «개인정보처리자», facts := «종국적결정권한» }

/-- Under H1, "whoever processes is a controller" is false. -/
theorem J2024do14998.processing_not_enough (h : J2024do14998.H1.statement) :
    ¬ ∀ w x, «실제처리» w x → «개인정보처리자» w x := by
  intro all
  obtain ⟨w, x, hf, hn⟩ := h
  exact hn (all w x hf)

/-- Under H2, a person without the final decision authority cannot violate 제18조제1항. -/
theorem J2024do14998.no_authority_no_violation (h : J2024do14998.H2.statement)
    (w : World) (x i : Entity) (noAuth : ¬ «종국적결정권한» w x) : ¬ A18.P1.violatedBy w (x, i) :=
  fun hv => noAuth (h w x hv.1.1)

/-- H1 with the factor it sets aside: that the person actually processed personal information for work. -/
def J2024do14998.R1 : Reading :=
  { interp := J2024do14998.H1
    excludedFactors := [{ label := "개인정보처리에 해당하는 행위를 실제로 하였다는 사정만으로", factor := «실제처리» }] }

/-- H2: actual processing is not the test, the final decision authority is. -/
def J2024do14998.R2 : Reading :=
  { interp := J2024do14998.H2
    excludedFactors := [{ label := "개인정보처리에 해당하는 행위를 실제로 하였다는 사정만으로", factor := «실제처리» }] }
-- END J2024do14998

-- BEGIN J2021do12868
/-- 수소법원은 개인정보처리자에서 제외된다. -/
def J2021do12868.H1 : Interpretation :=
  { src := "J2021do12868.H1", articles := ["L011357.A2.I5", "L011357.A19"], ruleType := .sufficient
    concept := fun w x => ¬ «개인정보처리자» w x, facts := «수소법원» }

/-- Documents served by the trial court: 제19조 does not reach the recipient, whatever he does with them. -/
theorem J2021do12868.served_recipient_not_bound (h : J2021do12868.H1.statement)
    (w : World) (r court i : Entity) (hc : «수소법원» w court) : ¬ A19.violatedBy w (r, court, i) :=
  fun hv => h w court hc hv.1.1.1

/-- H1 with the factor it sets aside: that the court processes personal information in the trial as evidence or documents. -/
def J2021do12868.R1 : Reading :=
  { interp := J2021do12868.H1
    excludedFactors := [{ label := "증거나 서면의 일부 등으로 개인정보를 처리하더라도", factor := «재판중처리» }] }

/-- Under H1 the court is outside "개인정보처리자" whether or not it processes personal information in the trial. -/
theorem J2021do12868.regardless_of_trial_processing (h : J2021do12868.H1.statement) :
    Regardless J2021do12868.H1 «재판중처리» :=
  regardless_of_sufficient _ rfl h _
-- END J2021do12868

-- BEGIN J2025do266
/-- 수소법원이 피고인의 신청에 따라 재판기록을 열람·복사하게 한 것은 개인정보처리자의 제공이 아니다.
Applies the 2021도12868 reading to access to the record (형사소송법 제35조제1항, not formalised). -/
theorem J2025do266.record_access_not_bound (h : J2021do12868.H1.statement)
    (w : World) (defendant court i : Entity) (hc : «수소법원» w court)
    (got : «제공받음» w defendant court i) : ¬ A19.violatedBy w (defendant, court, i) :=
  J2021do12868.served_recipient_not_bound h w defendant court i hc

/-- The reading used here is 2021도12868's, with the same excluded factor. -/
def J2025do266.R1 : Reading := J2021do12868.R1
-- END J2025do266

end Lawlean.Precedent.PIPA
