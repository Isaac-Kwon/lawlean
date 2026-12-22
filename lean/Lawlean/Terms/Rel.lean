-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Relations between term predicates

Hand-written vocabulary of the term-relations layer (`vocab/terms`, `lawlean/terms`). A relation between two terms is a
`Prop` about two predicates; the generated modules (`Lawlean.Terms.Gen.*`) state each recorded relation as a field of a
hypothesis bundle by status. Nothing here or there is an axiom.

Time mode: `Sub`, `Equal`, `Disjoint`, `Overlap` hold at each time (in one situation `w`); the `OverTime` forms talk
about one entity in two situations; the `Per` forms are for roles that are relative to a case, a business or an event
(a suspect *in a case*): both roles are taken in the same case `y`.

[한국어] 용어 술어 사이의 관계 어휘. 생성되는 모듈은 기록된 관계를 상태별 가정 묶음의 필드로 적고, 공리는 쓰지 않는다.
-/

namespace Lawlean.Terms
open Lawlean

/-- A ⊆ B at each time (in every situation). -/
def Sub (A B : Pred) : Prop := ∀ w x, A w x → B w x
/-- A and B are the same class at each time. -/
def Equal (A B : Pred) : Prop := ∀ w x, A w x ↔ B w x
/-- no entity is both at the same time -/
def Disjoint (A B : Pred) : Prop := ∀ w x, A w x → B w x → False
/-- some entity is both at the same time -/
def Overlap (A B : Pred) : Prop := ∃ w x, A w x ∧ B w x
/-- A ⊆ B and some B is not an A. -/
def StrictSub (A B : Pred) : Prop := Sub A B ∧ ∃ w x, B w x ∧ ¬ A w x
/-- mode `over_time`: one entity is A in one situation and B in another -/
def OverlapOverTime (A B : Pred) : Prop := ∃ w w' x, A w x ∧ B w' x
/-- mode `over_time`: no entity is A in one situation and B in another -/
def DisjointOverTime (A B : Pred) : Prop := ∀ w w' x, A w x → B w' x → False

/-- the entity holds the role in some case, business or event -/
def inSome (R : Rel) : Pred := fun w x => ∃ y, R w x y
/-- per case: no entity is both roles in the same case `y` -/
def DisjointPer (R S : Rel) : Prop := ∀ w x y, R w x y → S w x y → False
/-- per case: some entity is both roles in the same case `y` -/
def OverlapPer (R S : Rel) : Prop := ∃ w x y, R w x y ∧ S w x y

/-- The holder `A` of a unit is read with `B` added (an extension of the holder by a treaty unit). Left uninterpreted on purpose:
it is given a meaning only by a bridge to a formalisation of the unit, and only under the open hypothesis that the treaty
unit has domestic legal effect (`Treaty.DomesticEffect_*`, in no bundle). -/
opaque ExtendedBy (A B : Pred) : Prop

theorem Sub.refl (A : Pred) : Sub A A := fun _ _ h => h
theorem Sub.trans {A B C : Pred} (h₁ : Sub A B) (h₂ : Sub B C) : Sub A C :=
  fun w x h => h₂ w x (h₁ w x h)
theorem Equal.sub {A B : Pred} (h : Equal A B) : Sub A B := fun w x => (h w x).mp
theorem Equal.symm {A B : Pred} (h : Equal A B) : Equal B A := fun w x => (h w x).symm
theorem Equal.trans {A B C : Pred} (h₁ : Equal A B) (h₂ : Equal B C) : Equal A C :=
  fun w x => (h₁ w x).trans (h₂ w x)
theorem Disjoint.symm {A B : Pred} (h : Disjoint A B) : Disjoint B A :=
  fun w x hb ha => h w x ha hb
/-- disjointness is inherited by subclasses -/
theorem Disjoint.mono {A A' B B' : Pred} (h : Disjoint A B) (ha : Sub A' A) (hb : Sub B' B) :
    Disjoint A' B' := fun w x h₁ h₂ => h w x (ha w x h₁) (hb w x h₂)
/-- the conflict the Python check C3 looks for: disjoint and overlap in the same mode -/
theorem Disjoint.not_overlap {A B : Pred} (h : Disjoint A B) : ¬ Overlap A B :=
  fun ⟨w, x, ha, hb⟩ => h w x ha hb
/-- the Lean counterpart of check C1: no cycle of strict subsets -/
theorem StrictSub.asymm {A B : Pred} (h : StrictSub A B) : ¬ Sub B A :=
  fun hba => let ⟨w, x, hb, hna⟩ := h.2; hna (hba w x hb)
/-- `at_each_time` disjoint and `over_time` overlap are different statements: both can hold
(a suspect in a case, then the accused of the same case after the indictment). -/
example (A B : Pred) : Disjoint A B → OverlapOverTime A B → True := fun _ _ => trivial

end Lawlean.Terms
