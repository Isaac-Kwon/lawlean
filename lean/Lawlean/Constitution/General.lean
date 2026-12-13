-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Basic

/-!
# 대한민국헌법 제1장 총강 (제1조 ~ 제9조) — hand-written

Source: legalize-kr `kr/대한민국헌법/헌법.md` (L001444, MST 61603) at the pinned commit. Every `src` below is
checked against that file by `tests/lean/test_foundation_sources.py`.

What is formalised:
* every paragraph as `Source` and its sentences as `Clause` records (`chapter1`);
* 제2조제1항 as a delegation to statute (`A2.P1.nationality`);
* 제6조제1항 with the rank of a treaty as a named reading (`TreatyRankReading`), since the text says only
  "국내법과 같은 효력".

Not formalised: the preamble (전문), the content of 민주공화국 (제1조), territory (제3조), the unification
clause (제4조), the procedure of party dissolution (제8조제4항, see 제111조 for the court's competence).
-/

namespace Lawlean.Constitution

open Lawlean Lawlean.Foundation

/-! ### 제1조 -/
def A1.P1.src : Source := ⟨"L001444.A1.P1", "대한민국은 민주공화국이다."⟩
def A1.P2.src : Source := ⟨"L001444.A1.P2", "대한민국의 주권은 국민에게 있고, 모든 권력은 국민으로부터 나온다."⟩

/-! ### 제2조 -/
def A2.P1.src : Source := ⟨"L001444.A2.P1", "대한민국의 국민이 되는 요건은 법률로 정한다."⟩
def A2.P2.src : Source := ⟨"L001444.A2.P2", "국가는 법률이 정하는 바에 의하여 재외국민을 보호할 의무를 진다."⟩

/-- 제2조제1항: who is a 국민 is for statute (today 국적법, L001435). The constitutional text gives no
criterion of its own, so `Lawlean.Base.«국민»` stays opaque here. -/
def A2.P1.nationality : Delegated Pred :=
  { src := "L001444.A2.P1", instrument := "법률", what := "대한민국의 국민이 되는 요건" }

/-! ### 제3조 -/
def A3.src : Source := ⟨"L001444.A3", "대한민국의 영토는 한반도와 그 부속도서로 한다."⟩

/-! ### 제4조 -/
def A4.src : Source := ⟨"L001444.A4", "대한민국은 통일을 지향하며, 자유민주적 기본질서에 입각한 평화적 통일정책을 수립하고 이를 추진한다."⟩

/-! ### 제5조 -/
def A5.P1.src : Source := ⟨"L001444.A5.P1", "대한민국은 국제평화의 유지에 노력하고 침략적 전쟁을 부인한다."⟩
def A5.P2.src : Source := ⟨"L001444.A5.P2", "국군은 국가의 안전보장과 국토방위의 신성한 의무를 수행함을 사명으로 하며, 그 정치적 중립성은 준수된다."⟩

/-! ### 제6조 -/
def A6.P1.src : Source := ⟨"L001444.A6.P1", "헌법에 의하여 체결ㆍ공포된 조약과 일반적으로 승인된 국제법규는 국내법과 같은 효력을 가진다."⟩
def A6.P2.src : Source := ⟨"L001444.A6.P2", "외국인은 국제법과 조약이 정하는 바에 의하여 그 지위가 보장된다."⟩

/-- The rank of a treaty among domestic norms. 제6조제1항 says "국내법과 같은 효력" and no more, so the rank
is a reading. `assemblyConsent` = the National Assembly consented to it (제60조제1항). -/
structure TreatyRankReading where
  name  : String
  basis : String
  rank  : (assemblyConsent : Bool) → Tier

/-- The common reading: a treaty with the Assembly's consent ranks as a statute, one without as a decree. -/
def A6.P1.rankByConsent : TreatyRankReading where
  name  := "C.A6.treaty-rank-by-consent"
  basis := "reading of 제6조제1항 with 제60조제1항 (treaties needing the Assembly's consent); contested for some treaties"
  rank  := fun c => if c then .statute else .presidential

/-- Under that reading no treaty ranks with the Constitution. -/
theorem A6.P1.rankByConsent_below_constitution (c : Bool) :
    Tier.rank .constitution < Tier.rank (A6.P1.rankByConsent.rank c) := by
  cases c <;> decide

/-! ### 제7조 -/
def A7.P1.src : Source := ⟨"L001444.A7.P1", "공무원은 국민전체에 대한 봉사자이며, 국민에 대하여 책임을 진다."⟩
def A7.P2.src : Source := ⟨"L001444.A7.P2", "공무원의 신분과 정치적 중립성은 법률이 정하는 바에 의하여 보장된다."⟩

/-! ### 제8조 -/
def A8.P1.src : Source := ⟨"L001444.A8.P1", "정당의 설립은 자유이며, 복수정당제는 보장된다."⟩
def A8.P2.src : Source := ⟨"L001444.A8.P2", "정당은 그 목적ㆍ조직과 활동이 민주적이어야 하며, 국민의 정치적 의사형성에 참여하는데 필요한 조직을 가져야 한다."⟩
def A8.P3.src : Source := ⟨"L001444.A8.P3", "정당은 법률이 정하는 바에 의하여 국가의 보호를 받으며, 국가는 법률이 정하는 바에 의하여 정당운영에 필요한 자금을 보조할 수 있다."⟩
def A8.P4.src : Source := ⟨"L001444.A8.P4", "정당의 목적이나 활동이 민주적 기본질서에 위배될 때에는 정부는 헌법재판소에 그 해산을 제소할 수 있고, 정당은 헌법재판소의 심판에 의하여 해산된다."⟩

/-! ### 제9조 -/
def A9.src : Source := ⟨"L001444.A9", "국가는 전통문화의 계승ㆍ발전과 민족문화의 창달에 노력하여야 한다."⟩

/-- All paragraphs of chapter 1. -/
def chapter1Sources : List Source :=
  [A1.P1.src, A1.P2.src, A2.P1.src, A2.P2.src, A3.src, A4.src, A5.P1.src, A5.P2.src, A6.P1.src, A6.P2.src,
   A7.P1.src, A7.P2.src, A8.P1.src, A8.P2.src, A8.P3.src, A8.P4.src, A9.src]

/-- Sentence forms of chapter 1 (see `ClauseKind`). Holders are recorded only where the text names one. -/
def chapter1 : List Clause := [
  { uid := "L001444.A1.P1", kind := .declaration },
  { uid := "L001444.A1.P2", kind := .declaration },
  { uid := "L001444.A2.P1", kind := .delegation, reservation := .byStatute },
  { uid := "L001444.A2.P2", kind := .stateDuty, reservation := .asStatuteProvides },
  { uid := "L001444.A3", kind := .declaration },
  { uid := "L001444.A4", kind := .declaration },
  { uid := "L001444.A5.P1", part := 1, kind := .endeavour },
  { uid := "L001444.A5.P1", part := 2, kind := .declaration },
  { uid := "L001444.A5.P2", part := 1, kind := .declaration },
  { uid := "L001444.A5.P2", part := 2, kind := .guarantee },
  { uid := "L001444.A6.P1", kind := .effect },
  { uid := "L001444.A6.P2", kind := .guarantee, holder := some .foreigner },
  { uid := "L001444.A7.P1", part := 1, kind := .declaration },
  { uid := "L001444.A7.P1", part := 2, kind := .personDuty, holder := some .publicOfficial },
  { uid := "L001444.A7.P2", kind := .guarantee, holder := some .publicOfficial,
    reservation := .asStatuteProvides },
  { uid := "L001444.A8.P1", part := 1, kind := .right },
  { uid := "L001444.A8.P1", part := 2, kind := .guarantee },
  { uid := "L001444.A8.P2", kind := .personDuty },
  { uid := "L001444.A8.P3", part := 1, kind := .guarantee, reservation := .asStatuteProvides },
  { uid := "L001444.A8.P3", part := 2, kind := .power, reservation := .asStatuteProvides },
  { uid := "L001444.A8.P4", part := 1, kind := .power },
  { uid := "L001444.A8.P4", part := 2, kind := .effect },
  { uid := "L001444.A9", kind := .endeavour }
]

/-- Every clause of chapter 1 points at a recorded paragraph. -/
theorem chapter1_clauses_have_sources :
    chapter1.all (fun c => chapter1Sources.any (·.uid == c.uid)) = true := by decide

end Lawlean.Constitution
