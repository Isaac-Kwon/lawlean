-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Civil.Minor

/-!
# The questions of the self-check: facts as numbered answers, with the condition under which each is relevant

Each fact of `Minor.Facts` is one question with a finite list of answers (numbered from 0). `Fid.relevant` says
under which earlier answers the question can change the result; a question that is not relevant is skipped and
keeps its default answer 0. The page that shows the questions needs no legal logic of its own: it evaluates these
conditions. `MinorTable.lean` checks them against `decideWith` (a skipped question never changes the result, and a
relevant question can).
-/

namespace Lawlean.Civil.Minor

/-- The questions, in the order they are asked. -/
inductive Fid
  | adultAtAct | marriedAtAct | benefitOnly | consentGiven | consentRevoked
  | disposalPermitted | disposalWithinScope | disposalRevoked
  | businessPermitted | actInBusiness | businessRevokedBeforeAct | counterpartyGoodFaith
  | deception | ratifier | ratifiedAfterCapacity | statutoryAct | statutoryActAfterRatifiable | objectionReserved
  | threeYearsPassed | tenYearsPassed | rescissionExercised
deriving DecidableEq, Repr

def Fid.all : List Fid :=
  [.adultAtAct, .marriedAtAct, .benefitOnly, .consentGiven, .consentRevoked, .disposalPermitted,
   .disposalWithinScope, .disposalRevoked, .businessPermitted, .actInBusiness, .businessRevokedBeforeAct,
   .counterpartyGoodFaith, .deception, .ratifier, .ratifiedAfterCapacity, .statutoryAct,
   .statutoryActAfterRatifiable, .objectionReserved, .threeYearsPassed, .tenYearsPassed, .rescissionExercised]

/-- The identifier used in the exported files. -/
def Fid.id : Fid → String
  | .adultAtAct => "adultAtAct" | .marriedAtAct => "marriedAtAct" | .benefitOnly => "benefitOnly"
  | .consentGiven => "consentGiven" | .consentRevoked => "consentRevoked"
  | .disposalPermitted => "disposalPermitted" | .disposalWithinScope => "disposalWithinScope"
  | .disposalRevoked => "disposalRevoked" | .businessPermitted => "businessPermitted"
  | .actInBusiness => "actInBusiness" | .businessRevokedBeforeAct => "businessRevokedBeforeAct"
  | .counterpartyGoodFaith => "counterpartyGoodFaith" | .deception => "deception" | .ratifier => "ratifier"
  | .ratifiedAfterCapacity => "ratifiedAfterCapacity" | .statutoryAct => "statutoryAct"
  | .statutoryActAfterRatifiable => "statutoryActAfterRatifiable" | .objectionReserved => "objectionReserved"
  | .threeYearsPassed => "threeYearsPassed" | .tenYearsPassed => "tenYearsPassed"
  | .rescissionExercised => "rescissionExercised"

def b2n (b : Bool) : Nat := if b then 1 else 0

/-- The answer of a fact, as a number. -/
def Fid.get : Fid → Facts → Nat
  | .adultAtAct, f => b2n f.adultAtAct
  | .marriedAtAct, f => b2n f.marriedAtAct
  | .benefitOnly, f => b2n f.benefitOnly
  | .consentGiven, f => b2n f.consentGiven
  | .consentRevoked, f => match f.consentRevoked with | .notRevoked => 0 | .beforeAct => 1 | .afterAct => 2
  | .disposalPermitted, f => b2n f.disposalPermitted
  | .disposalWithinScope, f => b2n f.disposalWithinScope
  | .disposalRevoked, f => match f.disposalRevoked with | .notRevoked => 0 | .beforeAct => 1 | .afterAct => 2
  | .businessPermitted, f => b2n f.businessPermitted
  | .actInBusiness, f => b2n f.actInBusiness
  | .businessRevokedBeforeAct, f => b2n f.businessRevokedBeforeAct
  | .counterpartyGoodFaith, f => b2n f.counterpartyGoodFaith
  | .deception, f => match f.deception with | .no => 0 | .asCapable => 1 | .asConsented => 2
  | .ratifier, f => match f.ratifier with | .no => 0 | .actor => 1 | .legalRep => 2
  | .ratifiedAfterCapacity, f => b2n f.ratifiedAfterCapacity
  | .statutoryAct, f => match f.statutoryAct with
    | .no => 0 | .performance => 1 | .demand => 2 | .novation => 3 | .security => 4 | .transfer => 5 | .execution => 6
  | .statutoryActAfterRatifiable, f => b2n f.statutoryActAfterRatifiable
  | .objectionReserved, f => b2n f.objectionReserved
  | .threeYearsPassed, f => b2n f.threeYearsPassed
  | .tenYearsPassed, f => b2n f.tenYearsPassed
  | .rescissionExercised, f => b2n f.rescissionExercised

def revOf (n : Nat) : Rev := if n == 1 then .beforeAct else if n == 2 then .afterAct else .notRevoked

/-- Set a fact from its numbered answer. -/
def Fid.set : Fid → Facts → Nat → Facts
  | .adultAtAct, f, n => { f with adultAtAct := n != 0 }
  | .marriedAtAct, f, n => { f with marriedAtAct := n != 0 }
  | .benefitOnly, f, n => { f with benefitOnly := n != 0 }
  | .consentGiven, f, n => { f with consentGiven := n != 0 }
  | .consentRevoked, f, n => { f with consentRevoked := revOf n }
  | .disposalPermitted, f, n => { f with disposalPermitted := n != 0 }
  | .disposalWithinScope, f, n => { f with disposalWithinScope := n != 0 }
  | .disposalRevoked, f, n => { f with disposalRevoked := revOf n }
  | .businessPermitted, f, n => { f with businessPermitted := n != 0 }
  | .actInBusiness, f, n => { f with actInBusiness := n != 0 }
  | .businessRevokedBeforeAct, f, n => { f with businessRevokedBeforeAct := n != 0 }
  | .counterpartyGoodFaith, f, n => { f with counterpartyGoodFaith := n != 0 }
  | .deception, f, n => { f with deception := if n == 1 then .asCapable else if n == 2 then .asConsented else .no }
  | .ratifier, f, n => { f with ratifier := if n == 1 then .actor else if n == 2 then .legalRep else .no }
  | .ratifiedAfterCapacity, f, n => { f with ratifiedAfterCapacity := n != 0 }
  | .statutoryAct, f, n => { f with statutoryAct :=
      if n == 1 then .performance else if n == 2 then .demand else if n == 3 then .novation
      else if n == 4 then .security else if n == 5 then .transfer else if n == 6 then .execution else .no }
  | .statutoryActAfterRatifiable, f, n => { f with statutoryActAfterRatifiable := n != 0 }
  | .objectionReserved, f, n => { f with objectionReserved := n != 0 }
  | .threeYearsPassed, f, n => { f with threeYearsPassed := n != 0 }
  | .tenYearsPassed, f, n => { f with tenYearsPassed := n != 0 }
  | .rescissionExercised, f, n => { f with rescissionExercised := n != 0 }

/-- Number of answers. -/
def Fid.card : Fid → Nat
  | .consentRevoked | .disposalRevoked | .deception | .ratifier => 3
  | .statutoryAct => 7
  | _ => 2

/-! ## Conditions -/

/-- A condition on earlier answers. -/
inductive Cond
  | tt
  | eq (x : Fid) (v : Nat)
  | ne (x : Fid) (v : Nat)
  | and (a b : Cond)
  | or (a b : Cond)
  | not (a : Cond)

def Cond.eval (f : Facts) : Cond → Bool
  | .tt => true
  | .eq x v => x.get f == v
  | .ne x v => x.get f != v
  | .and a b => a.eval f && b.eval f
  | .or a b => a.eval f || b.eval f
  | .not a => !a.eval f

open Cond in
/-- The person was not an adult by age and not married: the minor rules apply. -/
def cMinor : Cond := .and (eq .adultAtAct 0) (eq .marriedAtAct 0)
open Cond in
def cM1 : Cond := .and cMinor (eq .benefitOnly 0)
open Cond in
/-- Consent stands (default reading: a revocation after the act does not count). -/
def cConsentOk : Cond := .and (eq .consentGiven 1) (ne .consentRevoked 1)
open Cond in
def cO6 : Cond := .and cM1 (.not cConsentOk)
open Cond in
def cO7 : Cond := .and cO6 (eq .disposalPermitted 1)
open Cond in
def cDispOk : Cond := .and (.and (eq .disposalPermitted 1) (eq .disposalWithinScope 1)) (ne .disposalRevoked 1)
open Cond in
def cO9 : Cond := .and cO6 (.not cDispOk)
open Cond in
def cO10 : Cond := .and cO9 (eq .businessPermitted 1)
open Cond in
def cO11 : Cond := .and cO10 (eq .actInBusiness 1)
open Cond in
def cO12 : Cond := .and cO11 (eq .businessRevokedBeforeAct 1)
open Cond in
def cBizOk : Cond :=
  .and (.and (eq .businessPermitted 1) (eq .actInBusiness 1))
    (.or (eq .businessRevokedBeforeAct 0) (eq .counterpartyGoodFaith 1))
open Cond in
/-- The act is voidable so far: no stage-1 exception applies. -/
def cR : Cond := .and (.and cO9 (.not cBizOk)) (eq .deception 0)
open Cond in
def cRatOk : Cond := .or (eq .ratifier 2) (.and (eq .ratifier 1) (eq .ratifiedAfterCapacity 1))
open Cond in
def cStatOk : Cond := .and (.and (ne .statutoryAct 0) (eq .statutoryActAfterRatifiable 1)) (eq .objectionReserved 0)
open Cond in
def cOpen19 : Cond := .and (.and cR (.not cRatOk)) (.not cStatOk)
open Cond in
def cExtOk : Cond := .or (eq .threeYearsPassed 1) (eq .tenYearsPassed 1)

open Cond in
/-- When the question is relevant (under the default parameters), given the answers to the earlier questions. -/
def Fid.relevant : Fid → Cond
  | .adultAtAct => tt
  | .marriedAtAct => eq .adultAtAct 0
  | .benefitOnly => cMinor
  | .consentGiven => cM1
  | .consentRevoked => .and cM1 (eq .consentGiven 1)
  | .disposalPermitted => cO6
  | .disposalWithinScope => cO7
  | .disposalRevoked => .and cO7 (eq .disposalWithinScope 1)
  | .businessPermitted => cO9
  | .actInBusiness => cO10
  | .businessRevokedBeforeAct => cO11
  | .counterpartyGoodFaith => cO12
  | .deception => .and cO9 (.not cBizOk)
  | .ratifier => cR
  | .ratifiedAfterCapacity => .and cR (eq .ratifier 1)
  | .statutoryAct => .and cR (.not cRatOk)
  | .statutoryActAfterRatifiable => .and (.and cR (.not cRatOk)) (ne .statutoryAct 0)
  | .objectionReserved => .and (.and (.and cR (.not cRatOk)) (ne .statutoryAct 0)) (eq .statutoryActAfterRatifiable 1)
  | .threeYearsPassed => cOpen19
  | .tenYearsPassed => .and cOpen19 (eq .threeYearsPassed 0)
  | .rescissionExercised => .and cOpen19 (.not cExtOk)

/-- The article the question comes from. -/
def Fid.article : Fid → String
  | .adultAtAct => "제4조"
  | .marriedAtAct => "제826조의2"
  | .benefitOnly => "제5조제1항 단서"
  | .consentGiven => "제5조제1항"
  | .consentRevoked => "제7조"
  | .disposalPermitted => "제6조"
  | .disposalWithinScope => "제6조"
  | .disposalRevoked => "제7조"
  | .businessPermitted => "제8조제1항"
  | .actInBusiness => "제8조제1항"
  | .businessRevokedBeforeAct => "제8조제2항"
  | .counterpartyGoodFaith => "제8조제2항"
  | .deception => "제17조"
  | .ratifier => "제143조, 제144조"
  | .ratifiedAfterCapacity => "제144조제1항"
  | .statutoryAct => "제145조"
  | .statutoryActAfterRatifiable => "제145조"
  | .objectionReserved => "제145조 단서"
  | .threeYearsPassed => "제146조"
  | .tenYearsPassed => "제146조"
  | .rescissionExercised => "제140조, 제141조"

/-- Question, plain Korean. -/
def Fid.ko : Fid → String
  | .adultAtAct => "법률행위를 한 때에 19세 이상이었습니까?"
  | .marriedAtAct => "법률행위를 한 때에 이미 혼인한 상태였습니까?"
  | .benefitOnly => "그 행위는 권리만 얻거나 의무만 면하는 행위입니까? (예: 대가 없이 선물을 받음)"
  | .consentGiven => "부모 등 법정대리인이 그 행위에 동의했습니까?"
  | .consentRevoked => "법정대리인이 그 동의를 취소한 적이 있습니까?"
  | .disposalPermitted => "법정대리인이 범위를 정하여 처분을 허락한 재산에 관한 행위입니까? (예: 용돈)"
  | .disposalWithinScope => "그 행위는 허락한 범위 안에 있습니까?"
  | .disposalRevoked => "법정대리인이 그 허락을 취소한 적이 있습니까?"
  | .businessPermitted => "법정대리인이 특정한 영업을 허락했습니까?"
  | .actInBusiness => "그 행위는 허락받은 영업에 관한 것입니까?"
  | .businessRevokedBeforeAct => "법정대리인이 행위 전에 그 영업의 허락을 취소하거나 제한했습니까?"
  | .counterpartyGoodFaith => "상대방은 그 취소 또는 제한을 몰랐습니까?"
  | .deception => "미성년자가 속임수를 써서 상대방이 성년자라고 또는 법정대리인의 동의가 있다고 믿게 했습니까?"
  | .ratifier => "그 행위를 추인(나중에 그대로 인정)한 사람이 있습니까?"
  | .ratifiedAfterCapacity => "본인이 19세가 되거나 혼인한 뒤에 추인했습니까?"
  | .statutoryAct => "취소할 수 있는 행위에 관하여 다음 중 해당하는 일이 있었습니까?"
  | .statutoryActAfterRatifiable => "그 일은 추인할 수 있게 된 뒤에 있었습니까?"
  | .objectionReserved => "그 때 이의를 보류했습니까?"
  | .threeYearsPassed => "추인할 수 있게 된 날부터 3년이 지났습니까?"
  | .tenYearsPassed => "법률행위를 한 날부터 10년이 지났습니까?"
  | .rescissionExercised => "이미 취소의 의사표시를 했습니까?"

/-- Question, English. -/
def Fid.en : Fid → String
  | .adultAtAct => "Was the person who acted 19 or older when the act was done?"
  | .marriedAtAct => "Was the person already married when the act was done?"
  | .benefitOnly => "Does the act only gain a right or only free the person from a duty? (e.g. receiving a gift)"
  | .consentGiven => "Did the legal representative (e.g. a parent) consent to the act?"
  | .consentRevoked => "Did the legal representative ever revoke that consent?"
  | .disposalPermitted => "Does the act concern property the legal representative permitted the minor to dispose of, with a scope? (e.g. an allowance)"
  | .disposalWithinScope => "Is the act within the permitted scope?"
  | .disposalRevoked => "Did the legal representative ever revoke that permission?"
  | .businessPermitted => "Did the legal representative permit a specific business?"
  | .actInBusiness => "Does the act belong to the permitted business?"
  | .businessRevokedBeforeAct => "Did the legal representative revoke or limit the permission before the act?"
  | .counterpartyGoodFaith => "Was the other party unaware of the revocation or limit?"
  | .deception => "Did the minor use deceit to make the other party believe the minor was an adult, or that the representative had consented?"
  | .ratifier => "Did anyone ratify the act (accept it afterwards)?"
  | .ratifiedAfterCapacity => "Did the person ratify after turning 19 or marrying?"
  | .statutoryAct => "Did any of the following happen concerning the voidable act?"
  | .statutoryActAfterRatifiable => "Did it happen after ratification had become possible?"
  | .objectionReserved => "Was an objection reserved at that time?"
  | .threeYearsPassed => "Have three years passed since ratification became possible?"
  | .tenYearsPassed => "Have ten years passed since the act was done?"
  | .rescissionExercised => "Has a rescission already been declared?"

/-- Answer labels (Korean, English) for answer number `v`. -/
def Fid.label (x : Fid) (v : Nat) : String × String :=
  match x, v with
  | .consentRevoked, 0 | .disposalRevoked, 0 => ("아니요", "No")
  | .consentRevoked, 1 | .disposalRevoked, 1 => ("예, 행위를 하기 전에", "Yes, before the act")
  | .consentRevoked, _ | .disposalRevoked, _ => ("예, 행위를 한 뒤에", "Yes, after the act")
  | .deception, 0 => ("아니요", "No")
  | .deception, 1 => ("예, 성년자라고 믿게 했음", "Yes, made the other party believe the person was an adult")
  | .deception, _ => ("예, 동의가 있다고 믿게 했음", "Yes, made the other party believe there was consent")
  | .ratifier, 0 => ("아니요", "No")
  | .ratifier, 1 => ("예, 본인이", "Yes, the person themselves")
  | .ratifier, _ => ("예, 법정대리인이", "Yes, the legal representative")
  | .statutoryAct, 0 => ("해당 없음", "None of these")
  | .statutoryAct, 1 => ("전부나 일부의 이행", "Performance in whole or in part")
  | .statutoryAct, 2 => ("이행의 청구", "A demand for performance")
  | .statutoryAct, 3 => ("경개", "Novation (경개)")
  | .statutoryAct, 4 => ("담보의 제공", "Providing security")
  | .statutoryAct, 5 => ("취소할 수 있는 행위로 취득한 권리의 전부나 일부의 양도", "Transfer of a right acquired by the act, in whole or in part")
  | .statutoryAct, _ => ("강제집행", "Compulsory execution")
  | _, 0 => ("아니요", "No")
  | _, _ => ("예", "Yes")

/-! ## How a caller derives the date-based answers -/

/-- How a date-based answer is derived from dates. The numbers are the model's constants. -/
structure Derivation where
  /-- `ageAtDate`, `dateOrder` or `yearsSinceEvent`. -/
  kind : String
  /-- The threshold in whole years, if there is one (`none` for a plain order of dates). -/
  years : Option Nat
  /-- The event the elapsed time or order starts from. -/
  fromEvent : String
  /-- The event it is compared with. -/
  toEvent : String
  /-- The answer is yes when ... (plain English). -/
  yesWhen : String
  /-- Which day counts. -/
  boundary : String
  /-- Articles of the model that give the number, and of the counting rule. -/
  articles : List String

/-- The capacity regained: the day the person turns `ageOfMajority`, or marries (제826조의2), if earlier. -/
def capacityEvent : String := "capacityRegained"

def Fid.derivation : Fid → Option Derivation
  | .adultAtAct => some
    { kind := "ageAtDate", years := (some ageOfMajority), fromEvent := "birthDate", toEvent := "actDate",
      yesWhen := "the age in whole years on the act date is at least the threshold",
      boundary := "age counts the birth day and whole years only (제158조): the threshold age is reached on the anniversary of the birth date",
      articles := ["제4조", "제158조"] }
  | .marriedAtAct => some
    { kind := "dateOrder", years := none, fromEvent := "marriageDate", toEvent := "actDate",
      yesWhen := "the person married on or before the act date",
      boundary := "the day of the act counts as after the marriage if the marriage was that day or earlier",
      articles := ["제826조의2"] }
  | .consentRevoked => some
    { kind := "dateOrder", years := none, fromEvent := "revocationDate", toEvent := "actDate",
      yesWhen := "answer 1 (before the act) when the revocation is earlier than the act date, answer 2 (after the act) when it is later",
      boundary := "a revocation on the day of the act is treated as before the act (the minor has not acted before it is revoked); the caller may ask for the time of day",
      articles := ["제7조"] }
  | .disposalRevoked => some
    { kind := "dateOrder", years := none, fromEvent := "revocationDate", toEvent := "actDate",
      yesWhen := "answer 1 (before the act) when the revocation is earlier than the act date, answer 2 (after the act) when it is later",
      boundary := "a revocation on the day of the act is treated as before the act; the caller may ask for the time of day",
      articles := ["제7조"] }
  | .businessRevokedBeforeAct => some
    { kind := "dateOrder", years := none, fromEvent := "revocationDate", toEvent := "actDate",
      yesWhen := "the permission was revoked or limited before the act date",
      boundary := "a revocation on the day of the act is treated as before the act",
      articles := ["제8조제2항"] }
  | .ratifiedAfterCapacity => some
    { kind := "dateOrder", years := (some ageOfMajority), fromEvent := capacityEvent,
      toEvent := "ratificationDate",
      yesWhen := "the ratification date is after the day capacity was regained: the day the person turned the threshold age (제4조) or married (제826조의2), whichever is earlier",
      boundary := "the day capacity is regained counts as the first day of capacity",
      articles := ["제144조제1항", "제4조", "제826조의2"] }
  | .statutoryActAfterRatifiable => some
    { kind := "dateOrder", years := (some ageOfMajority), fromEvent := capacityEvent,
      toEvent := "listedActDate",
      yesWhen := "the date of the listed act is after the day ratification became possible (capacity regained as above)",
      boundary := "the day ratification becomes possible counts as the first day it is possible",
      articles := ["제145조", "제4조", "제826조의2"] }
  | .threeYearsPassed => some
    { kind := "yearsSinceEvent", years := (some ratifiablePeriodYears), fromEvent := capacityEvent,
      toEvent := "rescissionDateOrToday",
      yesWhen := "the whole years from the day ratification became possible to the rescission date (or today if none) are at least the threshold",
      boundary := "the first day is not counted and the period ends at the end of the day before the corresponding day (제157조, 제159조, 제160조)",
      articles := ["제146조", "제157조", "제159조", "제160조"] }
  | .tenYearsPassed => some
    { kind := "yearsSinceEvent", years := (some actPeriodYears), fromEvent := "actDate",
      toEvent := "rescissionDateOrToday",
      yesWhen := "the whole years from the act date to the rescission date (or today if none) are at least the threshold",
      boundary := "the first day is not counted and the period ends at the end of the day before the corresponding day (제157조, 제159조, 제160조)",
      articles := ["제146조", "제157조", "제159조", "제160조"] }
  | _ => none

/-- The Boolean the model derives from the threshold number itself, where the model has one:
(answer one whole year below the threshold, answer at the threshold). -/
def Fid.boundaryAnswers : Fid → Option (Bool × Bool)
  | .adultAtAct => some (adultAtActOf (ageOfMajority - 1), adultAtActOf ageOfMajority)
  | .threeYearsPassed => some (threeYearsPassedOf (ratifiablePeriodYears - 1), threeYearsPassedOf ratifiablePeriodYears)
  | .tenYearsPassed => some (tenYearsPassedOf (actPeriodYears - 1), tenYearsPassedOf actPeriodYears)
  | _ => none

end Lawlean.Civil.Minor
