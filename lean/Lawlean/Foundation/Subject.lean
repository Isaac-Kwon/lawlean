-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core
import Lawlean.Foundation.Basic
import Lawlean.Base.Common
import Lawlean.Base.Constitution
import Lawlean.Base.CriminalProcedure

/-!
# Lawlean.Foundation.Subject — who holds rights and who is bound (constitutional subject hierarchy)

The Constitution names its subjects in several ways: "모든 국민은", "누구든지", "근로자는", "공무원인 근로자는",
"군인 또는 군무원이 아닌 국민은", "형사피고인은", "국가는". Generated Lean for other laws needs one fixed set of
subject classes with known inclusions, so that "a 근로자 is a 사람" is not re-invented per law.

* `SubjectClass` — the classes (data). Two separate trees: holders of rights and duties (top `legalSubject`)
  and public authority, the addressee of most constitutional duties (top `publicAuthority`). They are not
  declared disjoint: the State also acts in private law.
* `SubjectClass.parentsWithBasis` — the inclusion edges, each with its basis in plain words.
* `Below c d` — `c` is (reflexively, transitively) included in `d`; computed, so `decide` settles it.
* `SubjectClass.holds` — the meaning of each class as a predicate, reusing the base vocabulary
  (`Lawlean.Base`) where it has the word. Two classes are *defined* by the constitutional text itself
  (`nonMilitaryNational`, `publicOfficialWorker`); their edges are theorems. The other edges are facts about
  other statutes or the nature of the class, collected in `SubjectClass.Sound`, a hypothesis like
  `Lawlean.Base.taxonomy` — never an axiom.
* Text holder vs. reading: a right clause names its holder in the text (`textHolder`). Extending it to other
  classes (for example foreigners for rights "of human beings", juristic persons for some freedoms) is an
  interpretation; `HolderReading` names it, and `HolderUnder` takes the list of readings in force.

Disjointness of 국민 and 외국인 is not built in either: it comes from 출입국관리법 제2조제2호 ("외국인"이란
대한민국의 국적을 가지지 아니한 사람), stated as the named assumption `foreignerDefinition`.
-/

namespace Lawlean.Foundation

open Lawlean.Base

/-! ## Words the base vocabulary does not have yet (primitive; candidates for vocab/base_terms.txt) -/

/-- x 는 재외국민 (외국에 거주하는 대한민국 국민). 헌법 제2조제2항 -/
opaque «재외국민» : Pred
/-- x 는 군인. 헌법 제27조제2항, 제29조제2항 -/
opaque «군인» : Pred
/-- x 는 군무원. 헌법 제27조제2항, 제29조제2항 -/
opaque «군무원» : Pred
/-- x 는 경찰공무원. 헌법 제29조제2항 -/
opaque «경찰공무원» : Pred
/-- x 는 근로자. 헌법 제33조제1항 -/
opaque «근로자» : Pred
/-- x 는 법률이 정하는 주요방위산업체에 종사하는 근로자. 헌법 제33조제3항 -/
opaque «주요방위산업체근로자» : Pred
/-- x 는 체포 또는 구속을 당한 자. 헌법 제12조제4항 -/
opaque «체포구속된자» : Pred
/-- x 는 형사피해자 (범죄로 피해를 받은 자). 헌법 제27조제5항 -/
opaque «형사피해자» : Pred
/-- x 는 공공단체. 헌법 제29조제1항 -/
opaque «공공단체» : Pred

/-- Subject classes named by the Constitution (chapters 1 and 2) and the base vocabulary. -/
inductive SubjectClass where
  | legalSubject
  | person
  | juristicPerson
  | national
  | foreigner
  | overseasNational
  | nonMilitaryNational
  | publicOfficial
  | soldier
  | militaryCivilian
  | policeOfficer
  | worker
  | publicOfficialWorker
  | defenseIndustryWorker
  | criminalSuspect
  | criminalDefendant
  | crimeVictim
  | arrestee
  | publicAuthority
  | state
  | localGovernment
  | publicBody
  deriving Repr, DecidableEq, Inhabited

namespace SubjectClass

def all : List SubjectClass :=
  [legalSubject, person, juristicPerson, national, foreigner, overseasNational, nonMilitaryNational,
   publicOfficial, soldier, militaryCivilian, policeOfficer, worker, publicOfficialWorker,
   defenseIndustryWorker, criminalSuspect, criminalDefendant, crimeVictim, arrestee, publicAuthority, state,
   localGovernment, publicBody]

theorem mem_all (c : SubjectClass) : c ∈ all := by cases c <;> simp [all]

/-- Direct inclusion edges with their basis. -/
def parentsWithBasis : SubjectClass → List (SubjectClass × String)
  | legalSubject          => []
  | person                => [(legalSubject, "민법 제3조: 사람은 권리와 의무의 주체")]
  | juristicPerson        => [(legalSubject, "민법 제34조: 법인은 정관으로 정한 목적의 범위내에서 권리와 의무의 주체")]
  | national              => [(person, "국민은 자연인 (국적법은 사람의 국적을 정한다)")]
  | foreigner             => [(person, "출입국관리법 제2조제2호: 국적을 가지지 아니한 사람")]
  | overseasNational      => [(national, "재외동포의 출입국과 법적 지위에 관한 법률 제2조제1호: 대한민국의 국민으로서 …")]
  | nonMilitaryNational   => [(national, "헌법 제27조제2항의 문언 (정의상)")]
  | publicOfficial        => [(person, "공무원은 자연인")]
  | soldier               => [(publicOfficial, "국가공무원법 제2조제2항제2호: 특정직공무원")]
  | militaryCivilian      => [(publicOfficial, "국가공무원법 제2조제2항제2호: 특정직공무원")]
  | policeOfficer         => [(publicOfficial, "국가공무원법 제2조제2항제2호: 특정직공무원")]
  | worker                => [(person, "근로자는 자연인")]
  | publicOfficialWorker  => [(worker, "헌법 제33조제2항의 문언 (정의상)"),
                              (publicOfficial, "헌법 제33조제2항의 문언 (정의상)")]
  | defenseIndustryWorker => [(worker, "헌법 제33조제3항: 종사하는 근로자")]
  | criminalSuspect       => [(legalSubject, "법인도 피의자가 될 수 있다 (양벌규정)")]
  | criminalDefendant     => [(legalSubject, "법인도 피고인이 될 수 있다 (양벌규정)")]
  | crimeVictim           => [(legalSubject, "범죄의 피해자는 권리주체")]
  | arrestee              => [(person, "체포·구속은 자연인에 대한 강제처분")]
  | publicAuthority       => []
  | state                 => [(publicAuthority, "기초어휘: 국가 isa 기관")]
  | localGovernment       => [(publicAuthority, "기초어휘: 지방자치단체 isa 기관")]
  | publicBody            => [(publicAuthority, "헌법 제29조제1항: 국가 또는 공공단체")]

def parents (c : SubjectClass) : List SubjectClass := (parentsWithBasis c).map Prod.fst

/-- `c` and its ancestors up to `fuel` levels. -/
def upTo : Nat → SubjectClass → List SubjectClass
  | 0,        c => [c]
  | fuel + 1, c => c :: (parents c).flatMap (upTo fuel)

/-- Depth bound: the hierarchy has at most four levels, so six levels of search see everything
(`upTo_saturated` checks it). -/
def ancestors (c : SubjectClass) : List SubjectClass := upTo 6 c

theorem upTo_saturated : ∀ c ∈ all, upTo 6 c = upTo 7 c := by decide

end SubjectClass

/-- `c` is included in `d` (reflexive, transitive closure of the edges). Decidable by computation. -/
def Below (c d : SubjectClass) : Prop := d ∈ c.ancestors

instance (c d : SubjectClass) : Decidable (Below c d) := inferInstanceAs (Decidable (d ∈ c.ancestors))

namespace SubjectClass

/-- Meaning of each class. -/
def holds : SubjectClass → Pred
  | legalSubject          => «권리주체»
  | person                => «사람»
  | juristicPerson        => «법인»
  | national              => «국민»
  | foreigner             => «외국인»
  | overseasNational      => «재외국민»
  | nonMilitaryNational   => fun w x => «국민» w x ∧ ¬ «군인» w x ∧ ¬ «군무원» w x
  | publicOfficial        => «공무원»
  | soldier               => «군인»
  | militaryCivilian      => «군무원»
  | policeOfficer         => «경찰공무원»
  | worker                => «근로자»
  | publicOfficialWorker  => fun w x => «공무원» w x ∧ «근로자» w x
  | defenseIndustryWorker => «주요방위산업체근로자»
  | criminalSuspect       => fun w x => ∃ y, «피의자» w x y
  | criminalDefendant     => fun w x => ∃ y, «피고인» w x y
  | crimeVictim           => «형사피해자»
  | arrestee              => «체포구속된자»
  | publicAuthority       => «기관»
  | state                 => «국가»
  | localGovernment       => «지방자치단체»
  | publicBody            => «공공단체»

/-- An interpretation `I` respects every edge. -/
def SoundFor (I : SubjectClass → Pred) : Prop :=
  ∀ c, ∀ p ∈ parents c, ∀ w x, I c w x → I p w x

/-- The hierarchy holds of the actual meanings. Assume it where a proof needs it (like `Base.taxonomy`). -/
def Sound : Prop := SoundFor holds

/-- The edge conditions are jointly satisfiable in shape (the everywhere-true interpretation meets them). -/
theorem soundFor_trivial : SoundFor (fun _ _ _ => True) := fun _ _ _ _ _ _ => trivial

theorem holds_of_upTo {I : SubjectClass → Pred} (hs : SoundFor I) :
    ∀ (n : Nat) (c d : SubjectClass), d ∈ upTo n c → ∀ w x, I c w x → I d w x := by
  intro n
  induction n with
  | zero => intro c d h w x hc; simp [upTo] at h; subst h; exact hc
  | succ n ih =>
    intro c d h w x hc
    simp only [upTo, List.mem_cons, List.mem_flatMap] at h
    rcases h with rfl | ⟨p, hp, hd⟩
    · exact hc
    · exact ih p d hd w x (hs c p hp w x hc)

/-- Inclusion of classes is inclusion of their meanings, under the sound-hierarchy hypothesis. -/
theorem holds_of_below {I : SubjectClass → Pred} (hs : SoundFor I) {c d : SubjectClass} (h : Below c d)
    {w : World} {x : Entity} (hc : I c w x) : I d w x :=
  holds_of_upTo hs 6 c d h w x hc

/-- The edges that the constitutional text itself defines need no hypothesis. -/
theorem nonMilitaryNational_national (w : World) (x : Entity) :
    nonMilitaryNational.holds w x → national.holds w x := fun h => h.1

theorem publicOfficialWorker_worker (w : World) (x : Entity) :
    publicOfficialWorker.holds w x → worker.holds w x := fun h => h.2

theorem publicOfficialWorker_publicOfficial (w : World) (x : Entity) :
    publicOfficialWorker.holds w x → publicOfficial.holds w x := fun h => h.1

end SubjectClass

/-! ## Facts about the class graph (all by computation) -/

example : Below .overseasNational .person := by decide
example : Below .publicOfficialWorker .publicOfficial := by decide
example : Below .soldier .legalSubject := by decide
/-- The text "모든 국민은" does not reach foreigners: 외국인 is not below 국민 in the class graph. -/
theorem foreigner_not_below_national : ¬ Below .foreigner .national := by decide
theorem juristicPerson_not_below_person : ¬ Below .juristicPerson .person := by decide
theorem state_not_below_legalSubject : ¬ Below .state .legalSubject := by decide

/-! ## Named assumption: who is a foreigner -/

/-- 출입국관리법 (L001707) 제2조제2호 defines 외국인 as a person without Korean nationality. Using it for the
Constitution's 외국인 (제6조제2항) is a reading, so it is a named assumption. -/
def foreignerDefinition : Assumption where
  name := "C.foreigner-definition"
  claim := ∀ w x, «외국인» w x ↔ «사람» w x ∧ ¬ «국민» w x
  basis := "출입국관리법 제2조제2호 (\"외국인\"이란 대한민국의 국적을 가지지 아니한 사람)"
  contested := false

theorem national_not_foreigner (h : foreignerDefinition.claim) {w : World} {x : Entity}
    (hn : «국민» w x) : ¬ «외국인» w x := fun hf => ((h w x).1 hf).2 hn

/-! ## Text holder and readings -/

/-- An interpretation that extends some right clauses beyond their text holder. -/
structure HolderReading where
  name      : String
  basis     : String
  /-- clause UIDs it extends -/
  clauses   : List Uid
  extendsTo : SubjectClass

/-- `c` holds the right of clause `clause` (text holder `textHolder`) under the readings `rs`. -/
def HolderUnder (rs : List HolderReading) (clause : Uid) (textHolder c : SubjectClass) : Prop :=
  Below c textHolder ∨ ∃ r ∈ rs, clause ∈ r.clauses ∧ Below c r.extendsTo

instance (rs : List HolderReading) (clause : Uid) (t c : SubjectClass) : Decidable (HolderUnder rs clause t c) := by
  unfold HolderUnder; exact inferInstance

/-- With no reading, the holder is exactly what the text says. -/
theorem holderUnder_nil (clause : Uid) (t c : SubjectClass) : HolderUnder [] clause t c ↔ Below c t := by
  simp [HolderUnder]

/-- Adding readings never removes a holder. -/
theorem HolderUnder.mono {rs rs' : List HolderReading} (hsub : ∀ r ∈ rs, r ∈ rs') {clause : Uid}
    {t c : SubjectClass} (h : HolderUnder rs clause t c) : HolderUnder rs' clause t c := by
  rcases h with h | ⟨r, hr, hc, hb⟩
  · exact Or.inl h
  · exact Or.inr ⟨r, hsub r hr, hc, hb⟩

end Lawlean.Foundation
