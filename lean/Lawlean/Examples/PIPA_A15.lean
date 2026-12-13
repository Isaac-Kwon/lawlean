-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# 예시: 개인정보 보호법 제2조 일부 + 제15조제1항  (손으로 쓴 목표 출력 예시)

LLM(task_lean) 이 만들어야 하는 코드의 모양을 보여주기 위한 파일이다.
Lean v4.36.0 에서 빌드됨 (1c4085a).

Known gaps, kept on purpose: `act := «수집»` has no object (tests/lean/test_backtranslate.py uses this file as
the negative example), the use limb of 제1항 and the second sentence of 제6호 are missing. The full hand-written
reading of 제15조제1항–제3항 is `Examples/PIPA_A15_Reading.lean`.
-/

namespace Lawlean.L011357
open Lawlean

/-! ## primitives — 법령이 정의하지 않은 개념 (사람 검토 대상) -/
opaque «살아있는개인에관한정보» : Pred
opaque «성명등으로개인을알아볼수있음» : Pred            -- 제2조제1호가목
opaque «다른정보와쉽게결합하여알아볼수있음» : Pred     -- 제2조제1호나목 (결합 용이성 판단은 불확정 개념)
opaque «정보주체의동의를받음» : Pred
opaque «수집» : Pred
opaque «업무를목적으로개인정보파일을운용» : Pred

/-! ## 위임 -/
/-- 제2조제6호나목: "대통령령으로 정하는 기관" -/
def A2.I6.S2.delegated : Delegated (Pred) :=
  { src := "L011357.A2.I6.S2", instrument := "대통령령", what := "그 밖의 국가기관 및 공공단체 중 대통령령으로 정하는 기관" }

/-! ## 정의어 -/
/-- @[law "L011357.A2.I1"] "개인정보"란 살아 있는 개인에 관한 정보로서 다음 각 목의 어느 하나에 해당하는 정보 -/
def «개인정보» : Pred := fun w x =>
  «살아있는개인에관한정보» w x ∧
    («성명등으로개인을알아볼수있음» w x ∨ «다른정보와쉽게결합하여알아볼수있음» w x)
    -- 다목(가명정보)은 제1호의2(가명처리) 형식화 후 추가: TODO(L011357.A2.I1.S3)

/-- @[law "L011357.A2.I5"] "개인정보처리자" -/
def «개인정보처리자» : Pred := fun w x => «업무를목적으로개인정보파일을운용» w x

/-! ## 규범 -/
/-- @[law "L011357.A15.P1"] 개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우 개인정보를 수집할 수 있다. -/
def A15.P1.I1 : Pred := «정보주체의동의를받음»
opaque A15.P1.I2 : Pred   -- 법률에 특별한 규정 / 법령상 의무 준수 불가피 (primitive)
opaque A15.P1.I3 : Pred
opaque A15.P1.I4 : Pred
opaque A15.P1.I5 : Pred
opaque A15.P1.I6 : Pred   -- "정당한 이익", "명백하게 우선" : 불확정 개념
opaque A15.P1.I7 : Pred

def A15.P1 : Norm :=
  { src := "L011357.A15.P1"
    kind := .permission
    subject := «개인정보처리자»
    cond := fun w x => A15.P1.I1 w x ∨ A15.P1.I2 w x ∨ A15.P1.I3 w x ∨ A15.P1.I4 w x
                       ∨ A15.P1.I5 w x ∨ A15.P1.I6 w x ∨ A15.P1.I7 w x
    act := «수집» }

end Lawlean.L011357
