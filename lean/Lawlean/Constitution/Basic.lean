-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation

/-!
# Lawlean.Constitution.Basic — how a constitutional sentence is recorded

Each paragraph of the Constitution (대한민국헌법, L001444, MST 61603, in force since 1988-02-25) is kept as a
`Source` with its verbatim text. Each sentence or clause of it becomes one `Clause`: its **form**
(`ClauseKind`, read off the wording), the subject the text names (`holder`), and its statutory reservation
(`Reservation`, read off "법률이 정하는 바에 의하여" / "법률로 정한다").

The form is a surface classification, not doctrine. "국가는 … 노력하여야 한다" is `endeavour` because of
its verb; whether it grants an enforceable claim is a question of interpretation that this record does not
answer. Operative content (what a clause requires, permits or excludes) is formalised separately as
definitions and theorems next to the clause, and only where the text supports it.
-/

namespace Lawlean.Constitution

open Lawlean.Foundation

/-- Law id and version of the source text. -/
def lawUid : Uid := "L001444"
def mst : Nat := 61603

/-- The form of a constitutional sentence, from its wording. -/
inductive ClauseKind where
  /-- states a fact, principle or state aim ("대한민국은 민주공화국이다", "…로 한다") -/
  | declaration
  /-- grants a right or freedom ("…을 가진다", "…을 청구할 수 있다", "…할 수 있다" for persons) -/
  | right
  /-- protects the holder against an act done to them ("…받지 아니한다", "침해받지 아니한다") -/
  | protection
  /-- binds the State or an organ to act or to guarantee ("국가는 … 의무를 진다", "…하여야 한다", "보장한다") -/
  | stateDuty
  /-- binds the State to strive ("…노력하여야 한다", "노력할 의무를 진다") -/
  | endeavour
  /-- a duty of persons ("모든 국민은 … 의무를 진다", "정당은 … 하여야 한다") -/
  | personDuty
  /-- guarantees an institution or status ("…은 보장된다", "…은 보호를 받는다") -/
  | guarantee
  /-- rules a thing out objectively ("…은 인정되지 아니한다", "…할 수 없다", "…하여서는 아니된다") -/
  | prohibition
  /-- gives the legislature the matter ("…은 법률로 정한다") -/
  | delegation
  /-- assigns a legal effect ("…와 같은 효력을 가진다", "…에게만 효력이 있고") -/
  | effect
  /-- limits a right or allows its limitation ("…제한할 수 있으며", "…청구할 수 없다") -/
  | limitation
  /-- empowers a public body ("정부는 … 제소할 수 있고", "국가는 … 보조할 수 있다") -/
  | power
  deriving Repr, DecidableEq

/-- Statutory reservation in the wording of a clause. -/
inductive Reservation where
  | none
  /-- "법률이 정하는 바에 의하여" / "법률이 정하는 자에 한하여": the right exists as the statute shapes it -/
  | asStatuteProvides
  /-- "법률로 정한다" / "법률로써": the matter itself is for the statute -/
  | byStatute
  deriving Repr, DecidableEq

/-- One sentence or clause of a paragraph. `part` counts sentences inside the unit (본문 = 1, the next
sentence or 단서 = 2, …), and a sentence with two coordinated clauses ("…하며, …") may take two parts. -/
structure Clause where
  uid         : Uid
  part        : Nat := 1
  kind        : ClauseKind
  /-- subject named by the text for rights, protections and personal duties ("모든 국민" = national,
  "누구든지" = person) -/
  holder      : Option SubjectClass := none
  reservation : Reservation := .none
  deriving Repr

/-- Clauses of a kind. -/
def Clause.ofKind (k : ClauseKind) (cs : List Clause) : List Clause := cs.filter (·.kind == k)

/-- UIDs of the clauses whose text holder is `c`. -/
def Clause.heldBy (c : SubjectClass) (cs : List Clause) : List Uid :=
  (cs.filter (·.holder == some c)).map (·.uid)

/-- `x` may claim clause `cl` under readings `rs`: the clause names a holder, and `x`'s class is that holder
or one a reading extends the clause to. -/
def Clause.HeldUnder (rs : List HolderReading) (cl : Clause) (c : SubjectClass) : Prop :=
  match cl.holder with
  | some t => HolderUnder rs cl.uid t c
  | none   => False

instance (rs : List HolderReading) (cl : Clause) (c : SubjectClass) : Decidable (cl.HeldUnder rs c) := by
  unfold Clause.HeldUnder; split <;> exact inferInstance

end Lawlean.Constitution
