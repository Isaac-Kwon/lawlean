-- SPDX-License-Identifier: Apache-2.0
-- law: 신용정보의 이용 및 보호에 관한 법률 (L001540, MST 285955) — corpus: legalize-kr @ 430ea6e8 (pinned 2026-12-09)
import Lawlean.PIPA.Terms

set_option linter.unusedVariables false

/-!
# Lawlean.PIPA.CreditInfo — the provisions of the Credit Information Act that PIPA conflict candidates cite

Written by hand. `06_conflicts` pairs two definitions of 개인정보 보호법 with definitions of the 신용정보의 이용 및
보호에 관한 법률 (신용정보법, L001540): "처리" (제2조제13호) and "가명처리" (제2조제15호). This module formalizes
only those units and the clause on the relation between the two Acts (제3조의2). It is not a formalization of
the whole Act.

**Text and date.** The text is the pinned corpus version, 법령MST 285955 (공포 2026-05-12, 시행 2026-08-13). The
in-force list for 2026-12-09 (run `20261213-022255-inforce-list-ee85`) names a different version as in force on
that date: MST 283841 (시행 2026-09-11, amended by 법률 제21445호 as a consequential amendment). That text is not
in the pinned corpus, so this module cannot show whether the units below read the same in it. The units below
carry no amendment mark later than 2020; the question stays open (`lean/Lawlean/PIPA/README.md`).

**Shared words.** The act kinds of 제13호 are the same words as in 개인정보 보호법 제2조제2호, so the module
reuses the PIPA vocabulary (`«수집»`, `«생성»` … `«파기»`, `«결합함»`, `«결과물»`, `«알아봄»`, `«관한»`,
`«추가정보»`). Each reuse is a claim that the word has the same sense in both Acts; it is listed in
`sharedWords`. Words that only this Act uses get English names here.
-/

namespace Lawlean.PIPA.CreditInfo
open Lawlean Lawlean.Foundation Lawlean.PIPA

/-- 신용정보의 이용 및 보호에 관한 법률 -/
def lawUid : Uid := "L001540"
/-- 법령MST of the pinned text -/
def mst : Nat := 285955

/-! ## Source text (verbatim, pinned corpus; checked by `tests/pipa/test_conflicts.py`) -/

namespace Src
def A2 : Source := ⟨"L001540.A2", "이 법에서 사용하는 용어의 뜻은 다음과 같다."⟩
def A2.I13 : Source := ⟨"L001540.A2.I13", "\"처리\"란 신용정보의 수집(조사를 포함한다. 이하 같다), 생성, 연계, 연동, 기록, 저장, 보유, 가공, 편집, 검색, 출력, 정정(訂正), 복구, 이용, 결합, 제공, 공개, 파기(破棄), 그 밖에 이와 유사한 행위를 말한다."⟩
def A2.I15 : Source := ⟨"L001540.A2.I15", "\"가명처리\"란 추가정보를 사용하지 아니하고는 특정 개인인 신용정보주체를 알아볼 수 없도록 개인신용정보를 처리(그 처리 결과가 다음 각 목의 어느 하나에 해당하는 경우로서 제40조의2제1항 및 제2항에 따라 그 추가정보를 분리하여 보관하는 등 특정 개인인 신용정보주체를 알아볼 수 없도록 개인신용정보를 처리한 경우를 포함한다)하는 것을 말한다."⟩
def A2.I15.S1 : Source := ⟨"L001540.A2.I15.S1", "어떤 신용정보주체와 다른 신용정보주체가 구별되는 경우"⟩
def A2.I15.S2 : Source := ⟨"L001540.A2.I15.S2", "하나의 정보집합물(정보를 체계적으로 관리하거나 처리할 목적으로 일정한 규칙에 따라 구성되거나 배열된 둘 이상의 정보들을 말한다. 이하 같다)에서나 서로 다른 둘 이상의 정보집합물 간에서 어떤 신용정보주체에 관한 둘 이상의 정보가 연계되거나 연동되는 경우"⟩
def A2.I15.S3 : Source := ⟨"L001540.A2.I15.S3", "가목 및 나목과 유사한 경우로서 대통령령으로 정하는 경우"⟩
def A3_2.P1 : Source := ⟨"L001540.A3_2.P1", "신용정보의 이용 및 보호에 관하여 다른 법률에 특별한 규정이 있는 경우를 제외하고는 이 법에서 정하는 바에 따른다."⟩
def A3_2.P2 : Source := ⟨"L001540.A3_2.P2", "개인정보의 보호에 관하여 이 법에 특별한 규정이 있는 경우를 제외하고는 「개인정보 보호법」에서 정하는 바에 따른다."⟩

/-- every source of this module -/
def all : List Source := [A2, A2.I13, A2.I15, A2.I15.S1, A2.I15.S2, A2.I15.S3, A3_2.P1, A3_2.P2]
end Src

/-! ## Words of this Act -/

/-- 신용정보 (제2조제1호; not formalized here): x is credit information -/
opaque creditInformation : World → Entity → Prop
/-- 개인신용정보 (제2조제2호; not formalized here): x is personal credit information -/
opaque personalCreditInformation : World → Entity → Prop
/-- 조사: an act of inquiry into facts ("수집(조사를 포함한다)") -/
opaque inquiry : World → Entity → Prop
/-- in result r, the two persons p and q are told apart (제15호가목 "구별되는") -/
opaque toldApart : World → Entity → Entity → Entity → Prop
/-- 정보집합물 (제15호나목): a set of two or more pieces of information arranged by a rule -/
opaque informationSet : World → Entity → Prop
/-- 제15호다목: a case like 가목 and 나목 that the Enforcement Decree names (delegation to 대통령령) -/
opaque decreeNamedCase : World → Entity → Prop

/-- PIPA words reused with the same sense (the "shared words" of the module doc). -/
def sharedWords : List String :=
  ["수집", "생성", "연계", "연동", "기록", "저장", "보유", "가공", "편집", "검색", "출력", "정정", "복구", "이용",
   "결합함", "제공", "공개", "파기", "결과물", "알아봄", "관한", "담김", "추가정보", "분리", "보관"]

/-! ## 제2조제13호 — "처리" -/

/-- 제2조제13호: "처리" is a class of acts. As in 개인정보 보호법 제2조제2호 (`«처리»`), the object (here 신용정보)
is attached at each use with `대상(e, i)`.
* reading: "수집(조사를 포함한다)" — collection includes inquiry, so `«수집» ∨ inquiry`.
* reading: "결합" is the act `«결합함»` (combining records), the same word as in 개인정보 보호법 제28조의3.
* "그 밖에 이와 유사한 행위" is open texture keyed to this unit; it is a different judgment from the same phrase
  in 개인정보 보호법 제2조제2호. -/
def processing : World → Entity → Prop :=
  fun w e => ((«수집» w e ∨ inquiry w e) ∨ «생성» w e ∨ «연계» w e ∨ «연동» w e ∨ «기록» w e ∨ «저장» w e
    ∨ «보유» w e ∨ «가공» w e ∨ «편집» w e ∨ «검색» w e ∨ «출력» w e ∨ «정정» w e ∨ «복구» w e ∨ «이용» w e
    ∨ «결합함» w e ∨ «제공» w e ∨ «공개» w e ∨ «파기» w e
    ∨ OT.evaluative "그 밖에 이와 유사한" "L001540.A2.I13" w e)

/-! ## 제2조제15호 — "가명처리" -/

/-- 제2조제15호가목: in result r, one credit subject and another are told apart. -/
def A2.I15.S1 : World → Entity → Prop :=
  fun w r => ∃ p q : Entity, p ≠ q ∧ «관한» w r p ∧ «관한» w r q ∧ toldApart w r p q

/-- 제2조제15호나목: in one information set, or between two or more, two pieces of information about one
credit subject are linked or interlocked. -/
def A2.I15.S2 : World → Entity → Prop :=
  fun w r => ∃ p j k e : Entity, j ≠ k ∧ «관한» w j p ∧ «관한» w k p
    ∧ (∃ s : Entity, informationSet w s ∧ «담김» w j s) ∧ (∃ t : Entity, informationSet w t ∧ «담김» w k t)
    ∧ («연계» w e ∨ «연동» w e) ∧ Sym.«대상» w e j ∧ Sym.«대상» w e k ∧ «담김» w e r

/-- 제2조제15호다목: a similar case named by the Enforcement Decree. -/
def A2.I15.S3 : World → Entity → Prop := decreeNamedCase

/-- 제2조제15호 본문: g processes personal credit information i, and its result r does not identify any
individual i is about.
* reading: "추가정보를 사용하지 아니하고는 … 알아볼 수 없도록" — the result alone identifies nobody; as in
  개인정보 보호법 제2조제1호의2 (`A2.I1_2.method`), "특정 개인인 신용정보주체" is read as an individual the
  information is about (`«관한»`).
* The text names no method; 개인정보 보호법 names "삭제 … 대체하는 등의 방법". -/
def pseudonymisation.main : World → Entity → Prop :=
  fun w g => processing w g ∧ ∃ i r : Entity, personalCreditInformation w i ∧ Sym.«대상» w g i
    ∧ «결과물» w r g ∧ ∀ p : Entity, «관한» w i p → ¬ «알아봄» w r p

/-- The additional information is kept apart ("제40조의2제1항 및 제2항에 따라 그 추가정보를 분리하여 보관하는 등").
reading: "제40조의2제1항 및 제2항에 따라" is not formalized; "등" is open texture keyed to this unit. -/
def additionalInformationKeptApart : World → Entity → Prop :=
  fun w g => ∃ j a : Entity, «추가정보» w j ∧ Sym.«대상» w a j
    ∧ ((«분리» w a ∧ «보관» w a) ∨ OT.evaluative "등" "L001540.A2.I15" w a)

/-- The case in brackets ("…처리한 경우를 포함한다"): the result falls under 가목, 나목 or 다목, the additional
information is kept apart, and the result still identifies nobody.
reading: the bracket repeats "특정 개인인 신용정보주체를 알아볼 수 없도록", so the included case still requires
that the result identifies nobody. -/
def pseudonymisation.included : World → Entity → Prop :=
  fun w g => processing w g ∧ ∃ i r : Entity, personalCreditInformation w i ∧ Sym.«대상» w g i
    ∧ «결과물» w r g ∧ (A2.I15.S1 w r ∨ A2.I15.S2 w r ∨ A2.I15.S3 w r)
    ∧ additionalInformationKeptApart w g ∧ ∀ p : Entity, «관한» w i p → ¬ «알아봄» w r p

/-- 제2조제15호: "가명처리" — the main case or the included case. -/
def pseudonymisation : World → Entity → Prop :=
  fun w g => pseudonymisation.main w g ∨ pseudonymisation.included w g

/-- Under the reading of `pseudonymisation.included`, the bracket adds no case: it confirms that results in
which subjects are told apart (가목) or records stay linked (나목) can still be pseudonymised. -/
theorem included_is_main (w : World) (g : Entity) (h : pseudonymisation.included w g) :
    pseudonymisation.main w g := by
  obtain ⟨hp, i, r, hi, ho, hr, _, _, hn⟩ := h
  exact ⟨hp, i, r, hi, ho, hr, hn⟩

theorem pseudonymisation_iff_main (w : World) (g : Entity) :
    pseudonymisation w g ↔ pseudonymisation.main w g :=
  ⟨fun h => h.elim id (included_is_main w g), Or.inl⟩

/-! ## 제3조의2 — relation to other Acts -/

/-- 제3조의2제2항 names 개인정보 보호법 as the general law for the protection of personal information; this Act
applies first where it has a special provision. Together with 개인정보 보호법 제6조제1항 (`Src.A6.P1` of PIPA)
both Acts make this Act the special one for personal credit information. Recorded, not used as a norm. -/
def relationToPIPA : Source := Src.A3_2.P2

end Lawlean.PIPA.CreditInfo
