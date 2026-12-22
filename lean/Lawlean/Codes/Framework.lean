-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation
import Lawlean.Constitution.Basic

/-!
# Lawlean.Codes.Framework — records shared by the generated modules of the six basic codes

Hand-written. The generated modules `Lawlean.Codes.<Code>.Part*` (written by `scripts/codes_build.py` from the
interpretation IR, format in `docs/method/codes-ir.md`) are made of the records defined here, one `ArticleRecord`
per 조. Everything generated is **interpreted, unreviewed**: nothing counts as accepted foundation until the owner
has read the Lean.

Reused, never redeclared: `Source` and `Assumption` (`Lawlean.Foundation`), `Reservation`
(`Lawlean.Constitution`), `SubjectClass` (`Lawlean.Foundation`). Where a hand-written `Source` literal already
exists (for example `Lawlean.Constitution.A1.P1.src`), the generated record points at it.
-/

namespace Lawlean.Codes

open Lawlean Lawlean.Foundation

/-- Surface form of one statute unit, read off its wording. A classification, not doctrine: whether a clause
gives an enforceable claim is a question of interpretation that this record does not answer. Extends
`Lawlean.Constitution.ClauseKind` with the forms private, criminal and procedural codes need. -/
inductive Form where
  | declaration | right | protection | stateDuty | endeavour | personDuty | guarantee | prohibition
  | delegation | effect | limitation | power
  /-- "…하여야 한다" for a private or procedural actor -/
  | obligation
  /-- "…할 수 있다" for a private actor -/
  | permission
  /-- "…란 …를 말한다", "…라 함은" -/
  | definition
  /-- "…로 본다" -/
  | deeming
  /-- "…로 추정한다" -/
  | presumption
  /-- rules of procedure: who does what in which order -/
  | procedure
  /-- a penalty or sanction clause -/
  | sanction
  /-- sets up an organ, a register or a period -/
  | constitutive
  /-- heading or list intro with no operative content of its own -/
  | container
  deriving Repr, DecidableEq

/-- Kind of a link between provisions (준용, 예외, 특칙, 위임, 대항). -/
inductive XrefKind where
  /-- 준용: applies another provision with the changes the context needs -/
  | applyMutatis
  /-- 예외: carves an exception out of another provision -/
  | exception
  /-- 특칙: a special rule that goes before another one -/
  | special
  /-- 위임: hands the matter to a lower instrument -/
  | delegation
  /-- 대항: a rule about whom a legal act can be set against -/
  | opposability
  deriving Repr, DecidableEq

/-- Kind of a review candidate (never an "error": legal discretion may make the text valid as it stands). -/
inductive CandidateKind where
  | tension | gap | drafting | other
  deriving Repr, DecidableEq

/-- Whether the unit is in force at the pin or starts later (부칙). -/
inductive Status where
  | live
  /-- starts on the given day (`YYYY-MM-DD`), or by decree (`decree`) -/
  | future (since : String)
  deriving Repr, DecidableEq

/-- One 조, 항, 호 or 목 with its verbatim text and its surface form. -/
structure UnitRecord where
  source      : Source
  form        : Form
  /-- subject the text itself names (for rights, protections and personal duties) -/
  holder      : Option SubjectClass := none
  reservation : Lawlean.Constitution.Reservation := .none

/-- A chosen reading of a unit (`part` is the 항/호/목 it is about, empty for the whole 조). -/
structure Reading where
  part : String
  text : String

/-- A link to another provision; `pending` means the target lies in a part not interpreted yet. -/
structure Xref where
  kind    : XrefKind
  target  : Uid
  pending : Bool := false
  note    : String := ""

/-- A point worth a second look (a tension, a gap, odd drafting). -/
structure Candidate where
  kind    : CandidateKind
  text    : String
  related : List Uid := []

/-- An open-texture word and what a court decision would settle about it (a later check attaches here). -/
structure PrecedentHook where
  term    : String
  settles : String

/-- An alternative to a named assumption. -/
structure Alternative where
  assumption : String
  text       : String

/-- Everything recorded for one 조: interpreted, unreviewed. -/
structure ArticleRecord where
  uid          : Uid
  /-- heading in brackets after the number, empty when there is none -/
  title        : String := ""
  status       : Status := .live
  units        : List UnitRecord
  readings     : List Reading
  assumptions  : List Assumption := []
  alternatives : List Alternative := []
  questions    : List String := []
  xrefs        : List Xref := []
  candidates   : List Candidate := []
  hooks        : List PrecedentHook := []

/-- Every unit of the record belongs to the article, and the article has at least one reading. -/
def ArticleRecord.wellFormed (a : ArticleRecord) : Bool :=
  a.units.all (fun u => u.source.uid == a.uid || (u.source.uid.startsWith (a.uid ++ "."))) && !a.readings.isEmpty

end Lawlean.Codes
