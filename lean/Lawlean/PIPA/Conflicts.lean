-- SPDX-License-Identifier: Apache-2.0
-- law: 개인정보 보호법 (L011357, MST 289415) — corpus: legalize-kr @ 430ea6e8 (pinned 2026-12-09)
import Lawlean.PIPA.Registry
import Lawlean.PIPA.CreditInfo
import Lawlean.Legal

set_option linter.unusedVariables false

/-!
# Lawlean.PIPA.Conflicts — conflict candidates of 개인정보 보호법, closed in Lean

Written by hand (task L6.1). Outcome table: `lean/Lawlean/PIPA/README.md`; machine-readable copy for the export:
`lean/Lawlean/PIPA/conflicts.json` (both checked against this file by `tests/pipa/test_conflicts.py`).

## Where the candidates come from

1. **Detector candidates.** The newest `06_conflicts` output is run `20261212-184757-d4-analyses-d4a1`
   (`conflicts/conflicts.json`, 225 candidates; later analysis runs did not re-run stage 06). Two candidates touch
   개인정보 보호법 (L011357), and none lies inside the Act and its Enforcement Decree (L011468):
   * `C000021` — "처리": 제2조제2호 and 신용정보법 제2조제13호;
   * `C000023` — "가명처리": 제2조제1호의2 and 신용정보법 제2조제15호.
   Both are definitions of the same word in two Acts. The detector chose lex posterior (개인정보 보호법 wins as
   the later Act).
2. **Candidates inside the Act.** Since the detector finds none inside the Act, the "…에도 불구하고" relations of
   the PIPA IR (`Registry.relations`) are checked as well, where one side permits what the other side forbids
   or requires: 제18조제1항/제2항 (use; provision to third parties), 제22조의2제1항/제2항, 제28조의2/제28조의3.

## What is proved

* `C000021`, `C000023`: the two definitions never govern the same provision (`DefinitionsSeparate`), so the
  candidate closes without a resolution rule. The detector's lex-posterior choice is **not confirmed**: it is not
  needed, and where both Acts reach the same matter (personal credit information), 개인정보 보호법 제6조제1항
  and 신용정보법 제3조의2제2항 make 신용정보법 the special Act, the opposite winner. The theorems also show where the
  two definitions differ in content, so the candidate is not a false alarm.
* Inside the Act: for each pair, `Conflict` on a named fact pattern (the counterexample: for 제18조 and
  제22조의2, the first paragraph read without the clause "제1항에도 불구하고" of the second; for 제28조의2/제28조의3,
  the provisions as formalized), `Resolves … (.explicit …)` for the clause the Act itself states, and no
  `Conflict` once the clause is applied.

A fact pattern (`…Facts`) is a premise: Lean proves the conflict on every situation of that shape; that such a
situation can occur is a factual claim, stated in the description. No `axiom`, no `sorry`.

## Date

The pinned text of 개인정보 보호법 is the version in force from 2027-03-09 (MST 289415). The units used here carry
no amendment mark of 2026-09-08 (법률 제21910호), so their wording is read as the same on the reference date
2026-12-09 (a reading from the amendment marks; the in-force text of that date is not in the pinned corpus).
`pinned` gives each norm the validity of the pinned version.
-/

namespace Lawlean.PIPA.Conflicts
open Lawlean Lawlean.Sym Lawlean.Foundation Lawlean.PIPA

/-- The detector run the candidates come from. -/
def detectorRun : String := "20261212-184757-d4-analyses-d4a1"

/-! ## Bound norms read as `Core.Norm` (LOCAL: generic; to move next to `Sym.NormB` when another bundle needs it)

`Resolves`, `Conflict` and `Counterexample` (Core, Legal) speak of `Norm`, a norm of one addressee. The PIPA
norms are `Sym.NormB κ` over a tuple of bound variables. `asNorm n bind` reads `n` as a norm of its addressee
`x`, with the other variables fixed by `bind x`. -/

section Bridge
variable {κ κ' : Type}

/-- What counts as doing the norm's act: for a duty, the act or its alternative (`NormB.fulfilled`). -/
def performs (n : Sym.NormB κ) : World → κ → Prop :=
  match n.kind with
  | .obligation => n.fulfilled
  | _           => n.act

/-- `n` as a norm of its addressee; `bind x` fills the bound variables; `overrides` lists the provisions that
`n` sets aside ("…에도 불구하고"). -/
def asNorm (n : Sym.NormB κ) (bind : Entity → κ) (overrides : List Uid := []) : Norm where
  src       := n.src
  kind      := n.kind
  subject   := fun w x => n.subject w (bind x)
  cond      := fun w x => n.cond w (bind x)
  act       := fun w x => performs n w (bind x)
  exc       := fun w x => n.exempt w (bind x)
  overrides := overrides

theorem asNorm_applies {n : Sym.NormB κ} {bind : Entity → κ} {ov : List Uid} {w : World} {x : Entity} :
    (asNorm n bind ov).applies w x ↔ n.applies w (bind x) := by
  simp [Norm.applies, Sym.NormB.applies, asNorm]

theorem asNorm_violatedBy {n : Sym.NormB κ} {bind : Entity → κ} {ov : List Uid} {w : World} {x : Entity} :
    (asNorm n bind ov).violatedBy w x ↔ n.violatedBy w (bind x) := by
  cases hk : n.kind <;>
    simp [Norm.violatedBy, Sym.NormB.violatedBy, Norm.applies, Sym.NormB.applies, asNorm, performs, hk]

theorem asNorm_licenses {n : Sym.NormB κ} {bind : Entity → κ} {ov : List Uid} {w : World} {x : Entity} :
    (asNorm n bind ov).licenses w x ↔ n.licenses w (bind x) := by
  cases hk : n.kind <;>
    simp [Norm.licenses, Sym.NormB.licenses, Norm.applies, Sym.NormB.applies, asNorm, performs, hk]

/-- A clash of two bound norms at one addressee is a `Conflict` of their readings. -/
theorem conflict_of_bound {n : Sym.NormB κ} {m : Sym.NormB κ'} {bn : Entity → κ} {bm : Entity → κ'}
    {ovn ovm : List Uid} (w : World) (x : Entity)
    (hv : n.violatedBy w (bn x)) (hl : m.licenses w (bm x)) :
    Conflict (asNorm n bn ovn) (asNorm m bm ovm) :=
  ⟨w, x, asNorm_violatedBy.2 hv, asNorm_licenses.2 hl⟩

/-- If every situation in which `m` licenses also exempts `n`, the two never conflict. -/
theorem no_conflict_of_exempt {n : Sym.NormB κ} {m : Sym.NormB κ'} {bn : Entity → κ} {bm : Entity → κ'}
    {ovn ovm : List Uid}
    (h : ∀ w x, m.licenses w (bm x) → n.exempt w (bn x)) :
    ¬ Conflict (asNorm n bn ovn) (asNorm m bm ovm) := by
  intro ⟨w, x, hv, hl⟩
  have hv' := asNorm_violatedBy.1 hv
  have hl' := asNorm_licenses.1 hl
  have he := h w x hl'
  unfold Sym.NormB.violatedBy at hv'
  split at hv'
  · exact hv'.1.2.2 he
  · exact hv'.1.2.2 he
  · exact hv'

end Bridge

/-- A norm of the pinned version of 개인정보 보호법 (MST 289415, 공포 2026-09-08, 시행 2027-03-09). -/
def pinned (n : Norm) : VNorm :=
  { norm := n, validity := { version := "L011357@289415", effective := 20270309 }, enacted := 20260908 }

/-! ## C000021 — "처리" (제2조제2호) and 신용정보법 제2조제13호

Source: `Src.A2.I2` and `CreditInfo.Src.A2.I13`. -/

namespace Processing

/-- The seventeen act kinds that 제2조제2호 names, without its open tail "그 밖에 이와 유사한 행위". -/
def listedKinds : World → Entity → Prop :=
  fun w e => «수집» w e ∨ «생성» w e ∨ «연계» w e ∨ «연동» w e ∨ «기록» w e ∨ «저장» w e ∨ «보유» w e
    ∨ «가공» w e ∨ «편집» w e ∨ «검색» w e ∨ «출력» w e ∨ «정정» w e ∨ «복구» w e ∨ «이용» w e ∨ «제공» w e
    ∨ «공개» w e ∨ «파기» w e

/-- The open tail of 제2조제2호, a judgment keyed to that unit. -/
def similarUnderPIPA : World → Entity → Prop := OT.evaluative "그 밖에 이와 유사한" "L011357.A2.I2"

/-- The open tail of 신용정보법 제2조제13호, a separate judgment. -/
def similarUnderCreditAct : World → Entity → Prop := OT.evaluative "그 밖에 이와 유사한" "L001540.A2.I13"

/-- 제2조제2호 is the listed kinds plus the open tail. -/
theorem pipa_iff (w : World) (e : Entity) : «처리» w e ↔ listedKinds w e ∨ similarUnderPIPA w e := by
  simp only [«처리», listedKinds, similarUnderPIPA, or_assoc]

/-- Every kind that 개인정보 보호법 names is also named by 신용정보법. -/
theorem listed_is_credit_processing (w : World) (e : Entity) (h : listedKinds w e) :
    CreditInfo.processing w e := by
  unfold listedKinds at h
  unfold CreditInfo.processing
  rcases h with h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h <;> simp [h]

/-- 신용정보법 adds two named kinds: inquiry ("수집(조사를 포함한다)") and combining ("결합"). -/
theorem credit_iff (w : World) (e : Entity) :
    CreditInfo.processing w e ↔
      listedKinds w e ∨ CreditInfo.inquiry w e ∨ «결합함» w e ∨ similarUnderCreditAct w e := by
  unfold CreditInfo.processing listedKinds similarUnderCreditAct
  constructor
  · intro h
    rcases h with (h|h)|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h <;> simp [h]
  · intro h
    rcases h with (h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h|h)|h|h|h <;> simp [h]

/-- **Where the definitions differ.** An act of inquiry or of combining records that is none of the seventeen
named kinds and that is not judged "similar" under 제2조제2호 is 처리 under 신용정보법 but not under 개인정보
보호법. Whether combining falls under "그 밖에 이와 유사한 행위" (or under 연계·연동) of 개인정보 보호법 is the
open point; 개인정보 보호법 제28조의3 treats combining as a kind of processing of pseudonymised information. -/
theorem differ_on_inquiry_or_combining (w : World) (e : Entity)
    (hk : CreditInfo.inquiry w e ∨ «결합함» w e) (hn : ¬ listedKinds w e) (hs : ¬ similarUnderPIPA w e) :
    CreditInfo.processing w e ∧ ¬ «처리» w e := by
  refine ⟨(credit_iff w e).2 (Or.inr (hk.elim Or.inl (fun h => Or.inr (Or.inl h)))), ?_⟩
  intro hp
  rcases (pipa_iff w e).1 hp with h | h
  · exact hn h
  · exact hs h

/-- The two open tails are separate judgments: an act judged similar under 개인정보 보호법 and not under 신용정보법
(and of no named kind) is 처리 only under 개인정보 보호법. -/
theorem differ_on_open_tail (w : World) (e : Entity)
    (hs : similarUnderPIPA w e) (hn : ¬ listedKinds w e) (hi : ¬ CreditInfo.inquiry w e)
    (hc : ¬ «결합함» w e) (hs' : ¬ similarUnderCreditAct w e) :
    «처리» w e ∧ ¬ CreditInfo.processing w e := by
  refine ⟨(pipa_iff w e).2 (Or.inr hs), ?_⟩
  intro hp
  rcases (credit_iff w e).1 hp with h | h | h | h
  · exact hn h
  · exact hi h
  · exact hc h
  · exact hs' h

/-- 제2조제2호 as a definition of the word "처리": "이 법에서 사용하는 용어의 뜻" (제2조 본문). -/
def pipaDefinition : ScopedDefinition :=
  { src := "L011357.A2.I2", word := "처리", law := "L011357", meaning := «처리» }

/-- 신용정보법 제2조제13호, "이 법에서 사용하는 용어의 뜻" (its 제2조 본문). -/
def creditActDefinition : ScopedDefinition :=
  { src := "L001540.A2.I13", word := "처리", law := "L001540", meaning := CreditInfo.processing }

/-- **C000021 closed.** Each definition speaks for its own Act; no provision is governed by both. -/
theorem definitions_separate : DefinitionsSeparate pipaDefinition creditActDefinition :=
  DefinitionsSeparate.of_law_ne (by decide)

end Processing

/-! ## C000023 — "가명처리" (제2조제1호의2) and 신용정보법 제2조제15호

Source: `Src.A2.I1_2` and `CreditInfo.Src.A2.I15` (with 가목–다목). -/

namespace Pseudonymisation

/-- The method words of 제2조제1호의2: deleting or replacing ("삭제하거나 … 대체하는"). -/
def namedMethod : World → Entity → Prop := fun w g => «삭제» w g ∨ «대체» w g

/-- The open "등의 방법" of 제2조제1호의2, a judgment keyed to that unit. -/
def otherMethodUnderPIPA : World → Entity → Prop := OT.evaluative "등" "L011357.A2.I1_2"

/-- 개인정보 보호법 asks for a method: without deletion, replacement or a method judged alike ("등"), no result of
g is pseudonymised in its sense. -/
theorem pipa_needs_method (w : World) (g o r : Entity)
    (hm : ¬ namedMethod w g) (ho : ¬ otherMethodUnderPIPA w g) : ¬ A2.I1_2.method w g o r := by
  intro ⟨_, hk, _⟩
  rcases hk with ⟨h, _, _, hd, _⟩ | ⟨hd, _⟩ | h
  · exact hm hd
  · exact hm (Or.inr hd)
  · exact ho h

/-- Pseudonymisation under 개인정보 보호법 of personal credit information, by an act that 신용정보법 counts as 처리,
is pseudonymisation under 신용정보법: the method words only narrow. -/
theorem pipa_is_credit (w : World) (g : Entity) (hg : «가명처리» w g)
    (hp : CreditInfo.processing w g)
    (hi : ∀ i, «개인정보» w i → Sym.«대상» w g i → CreditInfo.personalCreditInformation w i) :
    CreditInfo.pseudonymisation w g := by
  obtain ⟨_, i, r, hpi, ho, hr, _, hn⟩ := hg
  exact Or.inl ⟨hp, i, r, hi i hpi ho, ho, hr, hn⟩

/-- **Where the definitions differ.** A processing of personal credit information whose result identifies nobody,
done by a method that is neither deletion nor replacement and is not judged alike, is pseudonymisation under
신용정보법 but not under 개인정보 보호법. Which methods count under "등의 방법" (for example aggregation or adding
noise) is the open point. -/
theorem differ_on_method (w : World) (g i r : Entity)
    (hp : CreditInfo.processing w g) (hi : CreditInfo.personalCreditInformation w i)
    (ho : Sym.«대상» w g i) (hr : «결과물» w r g) (hn : ∀ p, «관한» w i p → ¬ «알아봄» w r p)
    (hm : ¬ namedMethod w g) (hx : ¬ otherMethodUnderPIPA w g) :
    CreditInfo.pseudonymisation w g ∧ ¬ «가명처리» w g := by
  refine ⟨Or.inl ⟨hp, i, r, hi, ho, hr, hn⟩, ?_⟩
  intro ⟨_, o, r', _, _, hmeth⟩
  exact pipa_needs_method w g o r' hm hx hmeth

def pipaDefinition : ScopedDefinition :=
  { src := "L011357.A2.I1_2", word := "가명처리", law := "L011357", meaning := «가명처리» }

def creditActDefinition : ScopedDefinition :=
  { src := "L001540.A2.I15", word := "가명처리", law := "L001540", meaning := CreditInfo.pseudonymisation }

/-- **C000023 closed.** Each definition speaks for its own Act; no provision is governed by both. -/
theorem definitions_separate : DefinitionsSeparate pipaDefinition creditActDefinition :=
  DefinitionsSeparate.of_law_ne (by decide)

end Pseudonymisation

/-! ## 제18조제1항 and 제2항 — use beyond the purpose

제18조제2항 begins "제1항에도 불구하고": on its grounds a controller may use personal information beyond the purpose
that 제1항 forbids. The IR folds the grounds of 제2항 into the exemption of `A18.P1.use`. -/

namespace BeyondPurposeUse

/-- 제18조제1항 read alone: the prohibition with the exemption of 제15조제3항 (a cross-reference reading of the IR)
but without the grounds of 제2항. -/
def firstParagraphAlone : Sym.NormB (Entity × Entity × Entity) :=
  { A18.P1.use with exempt := fun w (x, i, e) => A15.P3.ground w x i e }

/-- The IR's 제1항 is 제1항 read alone with the grounds of 제2항 added to its exemption: the clause
"제1항에도 불구하고" is applied exactly there. -/
theorem first_paragraph_applies_override (w : World) (k : Entity × Entity × Entity) :
    A18.P1.use.exempt w k ↔ firstParagraphAlone.exempt w k ∨ A18.P2.use.cond w k := by
  obtain ⟨x, i, e⟩ := k
  exact Iff.rfl

/-- The fact pattern: a controller x uses personal information i by act e beyond the range of 제15조제1항, a
ground of 제18조제2항 holds (for example the data subject's separate consent, 제1호), and 제15조제3항 does not apply. -/
structure Facts where
  w : World
  x : Entity
  i : Entity
  e : Entity
  controller : «개인정보처리자» w x
  personal   : «개인정보» w i
  use        : «이용» w e ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i
  beyond     : ¬ A15.P1.range w x i e
  ground     : A18.P2.ground w x i e
  notA15P3   : ¬ A15.P3.ground w x i e

/-- the addressee x with the information and the act of the fact pattern -/
def Facts.bind (s : Facts) : Entity → Entity × Entity × Entity := fun x => (x, s.i, s.e)

/-- **Counterexample.** Read without "제1항에도 불구하고", 제1항 forbids what 제2항 permits. -/
theorem conflict_without_override (s : Facts) :
    Conflict (asNorm firstParagraphAlone s.bind) (asNorm A18.P2.use s.bind) := by
  refine conflict_of_bound s.w s.x ?_ ?_
  · exact ⟨⟨s.controller, trivial, s.notA15P3⟩, s.personal, s.use, s.beyond⟩
  · exact ⟨Or.inl rfl, ⟨s.controller, s.ground, fun h => h⟩, s.personal, s.use, s.beyond⟩

def counterexample (s : Facts) : Counterexample :=
  { description := "a controller uses personal information beyond the purpose on a ground of 제18조제2항 (e.g. separate consent); 제18조제1항 read alone forbids it"
    a := "L011357.A18.P1", b := "L011357.A18.P2", witness := some (s.w, s.x) }

theorem counterexample_witness (s : Facts) :
    ∃ p, (counterexample s).witness = some p ∧
      (asNorm firstParagraphAlone s.bind).violatedBy p.1 p.2 ∧ (asNorm A18.P2.use s.bind).licenses p.1 p.2 :=
  let ⟨_, _, hv, hl⟩ := conflict_without_override s
  ⟨(s.w, s.x), rfl, asNorm_violatedBy.2 ⟨⟨s.controller, trivial, s.notA15P3⟩, s.personal, s.use, s.beyond⟩,
    asNorm_licenses.2 ⟨Or.inl rfl, ⟨s.controller, s.ground, fun h => h⟩, s.personal, s.use, s.beyond⟩⟩

/-- **Resolution.** 제2항 sets 제1항 aside ("제1항에도 불구하고"). -/
theorem resolves (bind : Entity → Entity × Entity × Entity) :
    Resolves (pinned (asNorm A18.P2.use bind ["L011357.A18.P1"])) (pinned (asNorm A18.P1.use bind))
      (.explicit "L011357.A18.P2") :=
  Or.inl ⟨rfl, List.mem_singleton.2 rfl⟩

/-- With the clause applied, the two paragraphs never conflict. -/
theorem no_conflict (bind : Entity → Entity × Entity × Entity) :
    ¬ Conflict (asNorm A18.P1.use bind) (asNorm A18.P2.use bind ["L011357.A18.P1"]) :=
  no_conflict_of_exempt fun w x hl => Or.inr hl.2.1.2.1

end BeyondPurposeUse

/-! ## 제18조제1항 and 제2항 — provision to third parties beyond the purpose -/

namespace BeyondPurposeProvision

/-- 제18조제1항 read alone (provision), with the exemption of 제17조제4항 but without the grounds of 제2항. -/
def firstParagraphAlone : Sym.NormB (Entity × Entity × Entity × Entity) :=
  { A18.P1.provide with exempt := fun w (x, i, z, g) => A17.P4.ground w x i g }

theorem first_paragraph_applies_override (w : World) (k : Entity × Entity × Entity × Entity) :
    A18.P1.provide.exempt w k ↔ firstParagraphAlone.exempt w k ∨ A18.P2.provide.cond w k := by
  obtain ⟨x, i, z, g⟩ := k
  exact Iff.rfl

/-- The fact pattern: a controller x provides personal information i to a third party z by act g, beyond the
range of 제17조제1항 and not as a transfer abroad under 제28조의8제1항; a ground of 제18조제2항 holds and 제17조제4항
does not apply. -/
structure Facts where
  w : World
  x : Entity
  i : Entity
  z : Entity
  g : Entity
  controller : «개인정보처리자» w x
  personal   : «개인정보» w i
  thirdParty : «제3자» w z x i
  handover   : «제공공유» w g ∧ Sym.«행위자» w g x ∧ Sym.«대상» w g i ∧ Sym.«상대방» w g z
  beyond     : ¬ A17.P1.ground w x i g
  notAbroad  : ¬ provision "L011357.A28_8.P1" w g
  ground     : A18.P2.ground w x i g
  notA17P4   : ¬ A17.P4.ground w x i g

def Facts.bind (s : Facts) : Entity → Entity × Entity × Entity × Entity := fun x => (x, s.i, s.z, s.g)

/-- **Counterexample.** Read without "제1항에도 불구하고", 제1항 forbids the provision that 제2항 permits. -/
theorem conflict_without_override (s : Facts) :
    Conflict (asNorm firstParagraphAlone s.bind) (asNorm A18.P2.provide s.bind) := by
  refine conflict_of_bound s.w s.x ?_ ?_
  · exact ⟨⟨s.controller, trivial, s.notA17P4⟩, s.personal, s.thirdParty, s.handover, s.beyond, s.notAbroad⟩
  · exact ⟨Or.inl rfl, ⟨s.controller, s.ground, fun h => h⟩, s.personal, s.thirdParty, s.handover, s.beyond⟩

def counterexample (s : Facts) : Counterexample :=
  { description := "a controller provides personal information to a third party beyond the purpose on a ground of 제18조제2항; 제18조제1항 read alone forbids it"
    a := "L011357.A18.P1", b := "L011357.A18.P2", witness := some (s.w, s.x) }

theorem counterexample_witness (s : Facts) :
    ∃ p, (counterexample s).witness = some p ∧
      (asNorm firstParagraphAlone s.bind).violatedBy p.1 p.2 ∧ (asNorm A18.P2.provide s.bind).licenses p.1 p.2 :=
  ⟨(s.w, s.x), rfl,
    asNorm_violatedBy.2 ⟨⟨s.controller, trivial, s.notA17P4⟩, s.personal, s.thirdParty, s.handover, s.beyond, s.notAbroad⟩,
    asNorm_licenses.2 ⟨Or.inl rfl, ⟨s.controller, s.ground, fun h => h⟩, s.personal, s.thirdParty, s.handover, s.beyond⟩⟩

theorem resolves (bind : Entity → Entity × Entity × Entity × Entity) :
    Resolves (pinned (asNorm A18.P2.provide bind ["L011357.A18.P1"])) (pinned (asNorm A18.P1.provide bind))
      (.explicit "L011357.A18.P2") :=
  Or.inl ⟨rfl, List.mem_singleton.2 rfl⟩

theorem no_conflict (bind : Entity → Entity × Entity × Entity × Entity) :
    ¬ Conflict (asNorm A18.P1.provide bind) (asNorm A18.P2.provide bind ["L011357.A18.P1"]) :=
  no_conflict_of_exempt fun w x hl => Or.inr hl.2.1.2.1

end BeyondPurposeProvision

/-! ## 제22조의2제1항 and 제2항 — a child's information collected to ask the legal representative

제22조의2제2항 begins "제1항에도 불구하고": the minimum information needed to ask for the legal representative's
consent may be collected from the child without that consent. -/

namespace ChildConsent

/-- 제22조의2제1항 read alone: the duty to obtain the legal representative's consent, without the exemption of
제2항. -/
def firstParagraphAlone : Sym.NormB (Entity × Entity × Entity × Entity) :=
  { A22_2.P1.consent with exempt := fun _ _ => False }

/-- The fact pattern: a controller x collects, by act c, information j of a child a under 14 directly from the
child, as the decree allows, to ask the legal representative y for consent; the information is not collected on
a ground other than consent (so 제1항 is engaged), and the legal representative has not consented to c. -/
structure Facts where
  w : World
  x : Entity
  a : Entity
  j : Entity
  c : Entity
  controller  : «개인정보처리자» w x
  child       : «만14세미만아동» w a
  personal    : «개인정보» w j
  subject     : «정보주체» w a j
  collection  : «수집» w c ∧ Sym.«행위자» w c x ∧ Sym.«대상» w c j
  consentBased : ¬ A22.P3.noConsent w x j
  ground      : A22_2.P2.ground w x a j c
  noConsentYet : ¬ ∃ y d, Base.«법정대리인» w y a ∧ «동의받음» w x y d c

def Facts.bind (s : Facts) : Entity → Entity × Entity × Entity × Entity := fun x => (x, s.a, s.j, s.c)

/-- collection is a kind of processing (제2조제2호) -/
theorem collection_is_processing {w : World} {c : Entity} (h : «수집» w c) : «처리» w c :=
  (Processing.pipa_iff w c).2 (Or.inl (Or.inl h))

/-- **Counterexample.** Read without "제1항에도 불구하고", 제1항 requires the consent that 제2항 lets the controller
collect information to ask for. -/
theorem conflict_without_override (s : Facts) :
    Conflict (asNorm firstParagraphAlone s.bind) (asNorm A22_2.P2 s.bind) := by
  refine conflict_of_bound s.w s.x ?_ ?_
  · refine ⟨⟨s.controller, ⟨s.child, s.personal, s.subject,
      ⟨collection_is_processing s.collection.1, s.collection.2⟩, s.consentBased⟩, fun h => h⟩, ?_⟩
    intro h
    rcases h with h | h
    · exact s.noConsentYet h
    · exact h
  · exact ⟨Or.inl rfl, ⟨s.controller, ⟨s.child, s.ground⟩, fun h => h⟩, s.personal, s.subject, s.collection⟩

def counterexample (s : Facts) : Counterexample :=
  { description := "a controller collects from a child under 14 the minimum information needed to ask the legal representative for consent; 제22조의2제1항 read alone requires that consent first"
    a := "L011357.A22_2.P1", b := "L011357.A22_2.P2", witness := some (s.w, s.x) }

theorem resolves (bind : Entity → Entity × Entity × Entity × Entity) :
    Resolves (pinned (asNorm A22_2.P2 bind ["L011357.A22_2.P1"])) (pinned (asNorm A22_2.P1.consent bind))
      (.explicit "L011357.A22_2.P2") :=
  Or.inl ⟨rfl, List.mem_singleton.2 rfl⟩

theorem no_conflict (bind : Entity → Entity × Entity × Entity × Entity) :
    ¬ Conflict (asNorm A22_2.P1.consent bind) (asNorm A22_2.P2 bind ["L011357.A22_2.P1"]) :=
  no_conflict_of_exempt fun w x hl => hl.2.1.2.1.2

end ChildConsent

/-! ## 제28조의2 and 제28조의3 — combining pseudonymised information

제28조의2제1항 permits processing pseudonymised information for statistics, scientific research or archiving
without consent. 제28조의3제1항 begins "제28조의2에도 불구하고" and reserves the combination of two controllers'
pseudonymised information to a designated agency. The IR states both norms as they read; the permission keeps no
exemption, so the two norms as formalized do conflict, and the clause decides for 제28조의3. -/

namespace PseudonymisedCombination

/-- The fact pattern: controller x, not a designated agency, itself combines (act e) pseudonymised information i
with another controller's pseudonymised information for a purpose g of 제28조의2, without the data subjects'
consent. Combining counts as 처리 (`processing`; a reading: 제2조제2호 names 연계·연동 and "그 밖에 이와 유사한
행위", not 결합 — see `Processing.differ_on_inquiry_or_combining`). -/
structure Facts where
  w : World
  x : Entity
  i : Entity
  e : Entity
  g : Entity
  controller : «개인정보처리자» w x
  pseudonymised : «가명정보» w i
  purpose    : A28_2.purpose w g ∧ «위함» w e g
  processing : «처리» w e ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i
  noConsent  : ¬ ∃ y d, «정보주체» w y i ∧ («동의» w d ∧ Sym.«행위자» w d y ∧ Sym.«대상» w d e)
  combination : A28_3.P1.join w e
  notAgency  : ¬ (A28_3.agency w x ∧ «대통령령결합절차» w e)

/-- 제28조의3제1항 binds the person who combines (z) and the combining act (k). -/
def Facts.bindJoin (s : Facts) : Entity → Entity × Entity := fun z => (z, s.e)
/-- 제28조의2제1항 binds the controller (x), the information (i) and the act (e). -/
def Facts.bindProcess (s : Facts) : Entity → Entity × Entity × Entity := fun x => (x, s.i, s.e)

/-- **Counterexample on the provisions as formalized.** 제28조의3제1항 forbids the combination that 제28조의2제1항
permits as processing of pseudonymised information. -/
theorem conflict_as_formalized (s : Facts) :
    Conflict (asNorm A28_3.P1 s.bindJoin) (asNorm A28_2.P1 s.bindProcess) := by
  refine conflict_of_bound s.w s.x ?_ ?_
  · exact ⟨⟨trivial, s.combination, s.notAgency⟩, s.processing.2.1⟩
  · exact ⟨Or.inl rfl, ⟨s.controller, ⟨s.pseudonymised, s.g, s.purpose⟩, fun h => h⟩, s.processing, s.noConsent⟩

def counterexample (s : Facts) : Counterexample :=
  { description := "a controller that is not a designated agency combines its pseudonymised information with another controller's for statistics or research; 제28조의2제1항 permits the processing, 제28조의3제1항 reserves the combination"
    a := "L011357.A28_3.P1", b := "L011357.A28_2.P1", witness := some (s.w, s.x) }

/-- **Resolution.** 제28조의3제1항 sets 제28조의2 aside ("제28조의2에도 불구하고"). -/
theorem resolves (bj : Entity → Entity × Entity) (bp : Entity → Entity × Entity × Entity) :
    Resolves (pinned (asNorm A28_3.P1 bj ["L011357.A28_2.P1"])) (pinned (asNorm A28_2.P1 bp))
      (.explicit "L011357.A28_3.P1") :=
  Or.inl ⟨rfl, List.mem_singleton.2 rfl⟩

/-- 제28조의2제1항 with the clause of 제28조의3제1항 applied: the permission does not reach a combination of two
controllers' pseudonymised information by someone other than a designated agency. -/
def permissionAfterOverride : Sym.NormB (Entity × Entity × Entity) :=
  { A28_2.P1 with exempt := fun w (x, i, e) => A28_3.P1.join w e ∧ ¬ (A28_3.agency w x ∧ «대통령령결합절차» w e) }

/-- With the clause applied, the two provisions never conflict for the same person, information and act. -/
theorem no_conflict (i e : Entity) :
    ¬ Conflict (asNorm A28_3.P1 (fun z => (z, e)) ["L011357.A28_2.P1"])
      (asNorm permissionAfterOverride (fun x => (x, i, e))) := by
  intro ⟨w, x, hv, hl⟩
  obtain ⟨⟨_, hj, hna⟩, _⟩ := asNorm_violatedBy.1 hv
  obtain ⟨_, ⟨_, _, hex⟩, _⟩ := asNorm_licenses.1 hl
  exact hex ⟨hj, hna⟩

end PseudonymisedCombination

/-! ## Outcome registry

One record per candidate. `tests/pipa/test_conflicts.py` checks that `conflicts.json` and the README table
match these records and that every theorem named here is declared in this file. Candidates of the detector keep
the detector's id; candidates inside the Act are named after the IR relation (`IR:<source>-><target>`). -/

/-- the outcome of every candidate -/
def candidates : List CandidateRecord := [
  { id := "C000021", run := detectorRun, a := "L011357.A2.I2", b := "L001540.A2.I13",
    outcome := .separateDefinitions,
    theorems := ["Processing.definitions_separate", "Processing.listed_is_credit_processing",
                 "Processing.differ_on_inquiry_or_combining", "Processing.differ_on_open_tail"],
    note := "definitions of two Acts; detector rule posterior (PIPA) not confirmed: where both Acts reach, 신용정보법 is the special Act" },
  { id := "C000023", run := detectorRun, a := "L011357.A2.I1_2", b := "L001540.A2.I15",
    outcome := .separateDefinitions,
    theorems := ["Pseudonymisation.definitions_separate", "Pseudonymisation.pipa_is_credit",
                 "Pseudonymisation.differ_on_method"],
    note := "definitions of two Acts; detector rule posterior (PIPA) not confirmed: where both Acts reach, 신용정보법 is the special Act" },
  { id := "IR:A18.P2.use->A18.P1.use", run := "pipa IR", a := "L011357.A18.P2", b := "L011357.A18.P1",
    outcome := .resolved (.explicit "L011357.A18.P2"), counterexample := true,
    theorems := ["BeyondPurposeUse.conflict_without_override", "BeyondPurposeUse.counterexample_witness",
                 "BeyondPurposeUse.resolves", "BeyondPurposeUse.no_conflict"],
    note := "counterexample for 제1항 read without the clause of 제2항" },
  { id := "IR:A18.P2.provide->A18.P1.provide", run := "pipa IR", a := "L011357.A18.P2", b := "L011357.A18.P1",
    outcome := .resolved (.explicit "L011357.A18.P2"), counterexample := true,
    theorems := ["BeyondPurposeProvision.conflict_without_override", "BeyondPurposeProvision.counterexample_witness",
                 "BeyondPurposeProvision.resolves", "BeyondPurposeProvision.no_conflict"],
    note := "counterexample for 제1항 read without the clause of 제2항" },
  { id := "IR:A22_2.P2->A22_2.P1.consent", run := "pipa IR", a := "L011357.A22_2.P2", b := "L011357.A22_2.P1",
    outcome := .resolved (.explicit "L011357.A22_2.P2"), counterexample := true,
    theorems := ["ChildConsent.conflict_without_override", "ChildConsent.resolves", "ChildConsent.no_conflict"],
    note := "counterexample for 제1항 read without the clause of 제2항" },
  { id := "IR:A28_3.P1->A28_2.P1", run := "pipa IR", a := "L011357.A28_3.P1", b := "L011357.A28_2.P1",
    outcome := .resolved (.explicit "L011357.A28_3.P1"), counterexample := true,
    theorems := ["PseudonymisedCombination.conflict_as_formalized", "PseudonymisedCombination.resolves",
                 "PseudonymisedCombination.no_conflict"],
    note := "counterexample for the provisions as formalized; the clause of 제28조의3제1항 decides" }
]

end Lawlean.PIPA.Conflicts
