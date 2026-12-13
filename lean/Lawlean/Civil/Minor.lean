-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-!
# 민법: a minor's legal acts and the right of rescission (self-check model)

Source: 민법 (공포 2026-03-17, the corpus pin), 제4조, 제5조, 제6조, 제7조, 제8조, 제17조, 제140조, 제141조,
제143조 ~ 제146조 and 제826조의2. Aim: a lay reader answers a short list of questions about one act and sees
the result with the articles behind it. This file models one stated reading, it does not find fault with the law.

## How the defeasible structure is written

* **Default** (제5조제2항): a minor's act done without the legal representative's consent is voidable (취소할 수 있다).
* **Stage 1, exceptions that leave the act standing** (`validityExceptions`), tried in the stated priority
  (priority 1 first; the first that applies is the reason reported):
  1. 제4조 adult at the act, 2. 제826조의2 marriage (성년의제), 3. 제5조제1항 단서 benefit-only act,
  4. 제5조제1항 consent not revoked before the act (제7조), 5. 제6조 처분허락 within its scope (제7조),
  6. 제8조 영업허락 for that business (제8조제2항: a revocation does not bind a good-faith third party),
  7. 제17조 deception.
  The exceptions do not conflict (each one makes the act stand), so the order only fixes the reported reason.
* **Stage 2, exceptions that end the right** (`extinctionExceptions`): 1. 추인 by the legal representative
  (제143조제1항, 제144조제2항), 2. 추인 by the person after capacity (제144조제1항), 3. 법정추인 (제145조),
  4. 제146조 three years, 5. 제146조 ten years.
* **Stage 3**: what is left is voidable (who may rescind: 제140조), or rescinded when a rescission was made
  (effect: 제141조).

A **contrary reading** (반대해석: from "if A then B" to "if not A then not B") is not a rule of logic. It is used
only through `Lawlean.ContraReading`, as a named hypothesis: `contra7` (제7조: a grant can be revoked only
before the act), `contra6` (제6조: only a grant with a defined scope lets the minor dispose alone) and
`contra8` (제8조제1항: only the permitted business). Each use is tied to a parameter in `Params`.
-/

namespace Lawlean.Civil.Minor

/-! ## 1. Parameters: choices the text leaves open -/

/-- Interpretive choices. Each field has the reading it models as its default. -/
structure Params where
  /-- 제7조 lets the legal representative revoke consent or permission "before the minor acts". Choice: does a
  revocation made after the act reach back to it? Default `false` (it does not): this is the contrary reading of
  제7조 (`contra7`). -/
  lateRevocationEffective : Bool := false
  /-- 제6조 and 제8조제1항 say what the minor may do within the permitted property or business. Choice: is an act
  outside that scope covered? Default `true` (it is not covered): the contrary reading of 제6조 and 제8조제1항
  (`contra6`, `contra8`). `false` treats a permission as covering the act even outside its scope. -/
  outsideScopeIsNotCovered : Bool := true
  /-- 제146조 sets two periods (three years from the day ratification is possible, ten years from the act).
  Choice: does either period alone end the right? Default `true` (whichever ends first). `false` needs both. -/
  eitherPeriodExtinguishes : Bool := true
deriving DecidableEq, Repr

/-! ## 1b. Numbers of the model

The only legal numbers of the model. A caller that derives the date-based answers of `Facts` takes them from here
(`MinorFacts.lean` exports them with the rules for counting). -/

/-- 제4조: "사람은 19세로 성년에 이르게 된다". -/
def ageOfMajority : Nat := 19

/-- 제146조: the right must be exercised within three years from the day ratification is possible. -/
def ratifiablePeriodYears : Nat := 3

/-- 제146조: and within ten years from the day of the act. -/
def actPeriodYears : Nat := 10

/-- A threshold in whole years is reached when the elapsed whole years are at least the threshold. -/
def reachedYears (threshold elapsed : Nat) : Bool := threshold ≤ elapsed

/-- 제4조: the `adultAtAct` answer from the age in whole years at the act. -/
def adultAtActOf (ageAtAct : Nat) : Bool := reachedYears ageOfMajority ageAtAct

/-- 제146조: the `threeYearsPassed` answer from the whole years since ratification became possible. -/
def threeYearsPassedOf (years : Nat) : Bool := reachedYears ratifiablePeriodYears years

/-- 제146조: the `tenYearsPassed` answer from the whole years since the act. -/
def tenYearsPassedOf (years : Nat) : Bool := reachedYears actPeriodYears years

theorem adult_boundary : adultAtActOf 18 = false ∧ adultAtActOf 19 = true := by decide
theorem three_years_boundary : threeYearsPassedOf 2 = false ∧ threeYearsPassedOf 3 = true := by decide
theorem ten_years_boundary : tenYearsPassedOf 9 = false ∧ tenYearsPassedOf 10 = true := by decide

/-! ## 2. Facts: finite answers about one act -/

/-- When a representative's grant was revoked, relative to the act (제7조). -/
inductive Rev | notRevoked | beforeAct | afterAct deriving DecidableEq, Repr

/-- 제17조: how the minor deceived the other party. -/
inductive Deception
  | no
  /-- 제17조제1항: by deceit the other party came to believe the person had capacity. -/
  | asCapable
  /-- 제17조제2항: by deceit the other party came to believe the representative had consented. -/
  | asConsented
deriving DecidableEq, Repr

/-- 제143조: who ratified. -/
inductive Ratifier | no | actor | legalRep deriving DecidableEq, Repr

/-- 제145조: the listed acts (items 1 to 6). -/
inductive StatutoryAct | no | performance | demand | novation | security | transfer | execution
deriving DecidableEq, Repr

/-- Everything the self-check asks. Every Boolean that stands for elapsed time or an order of dates is
"derived from dates by the caller": this model never reads a date. The default of every field is the
answer "no" (used for a question that is skipped). -/
structure Facts where
  /-- 제4조: the person was 19 or older when the act was done (derived from dates by the caller). -/
  adultAtAct : Bool := false
  /-- 제826조의2: the person was married when the act was done (derived from dates by the caller). -/
  marriedAtAct : Bool := false
  /-- 제5조제1항 단서: the act only gains a right or only frees from a duty. -/
  benefitOnly : Bool := false
  /-- 제5조제1항: the legal representative consented to the act. -/
  consentGiven : Bool := false
  /-- 제7조: when that consent was revoked (derived from dates by the caller). -/
  consentRevoked : Rev := .notRevoked
  /-- 제6조: the act disposes of property the representative permitted the minor to dispose of, with a scope. -/
  disposalPermitted : Bool := false
  /-- 제6조: the act is within that scope. -/
  disposalWithinScope : Bool := false
  /-- 제7조: when that permission was revoked (derived from dates by the caller). -/
  disposalRevoked : Rev := .notRevoked
  /-- 제8조제1항: the representative permitted a specific business. -/
  businessPermitted : Bool := false
  /-- 제8조제1항: the act belongs to that business. -/
  actInBusiness : Bool := false
  /-- 제8조제2항: the permission was revoked or limited before the act (derived from dates by the caller). -/
  businessRevokedBeforeAct : Bool := false
  /-- 제8조제2항: the other party did not know of the revocation (good faith). -/
  counterpartyGoodFaith : Bool := false
  /-- 제17조: deception by the minor. -/
  deception : Deception := .no
  /-- 제143조: who ratified, if anyone. -/
  ratifier : Ratifier := .no
  /-- 제144조제1항: the person ratified after the cause of rescission ended (after reaching 19 or marrying);
  derived from dates by the caller. -/
  ratifiedAfterCapacity : Bool := false
  /-- 제145조: one of the listed acts took place. -/
  statutoryAct : StatutoryAct := .no
  /-- 제145조: that act took place after ratification became possible (derived from dates by the caller). -/
  statutoryActAfterRatifiable : Bool := false
  /-- 제145조 단서: an objection was reserved (이의를 보류). -/
  objectionReserved : Bool := false
  /-- 제146조: three years have passed since the day ratification became possible (derived from dates by the
  caller; as at the day of the rescission if one was made, else today). -/
  threeYearsPassed : Bool := false
  /-- 제146조: ten years have passed since the act (derived from dates by the caller; same convention). -/
  tenYearsPassed : Bool := false
  /-- 제140조, 제141조: a rescission has been declared. -/
  rescissionExercised : Bool := false
deriving DecidableEq, Repr

/-! ## 3. Rules, outcomes, trace -/

/-- The rules that can appear in a trace. -/
inductive Rule
  | capacityByAge | marriageDeemedAdult | benefitOnlyAct | consentStands | consentRevoked
  | lateRevocationIgnored | lateRevocationApplied | disposalPermitted | disposalPermitRevoked
  | outsideDisposalScope | businessPermitted | businessPermitRevokedGoodFaith | businessPermitRevoked
  | outsideBusiness | deception | defaultVoidable | ratifiedByLegalRep | ratifiedByActor
  | ratificationBeforeCapacity | statutoryRatification | statutoryActBeforeRatifiable
  | objectionReserved | threeYears | tenYears | whoMayRescind | rescissionEffect
deriving DecidableEq, Repr

/-- The article a rule comes from, as written in the pin. -/
def Rule.article : Rule → String
  | .capacityByAge => "제4조"
  | .marriageDeemedAdult => "제826조의2"
  | .benefitOnlyAct => "제5조제1항 단서"
  | .consentStands => "제5조제1항"
  | .consentRevoked => "제7조"
  | .lateRevocationIgnored => "제7조"
  | .lateRevocationApplied => "제7조"
  | .disposalPermitted => "제6조"
  | .disposalPermitRevoked => "제7조"
  | .outsideDisposalScope => "제6조"
  | .businessPermitted => "제8조제1항"
  | .businessPermitRevokedGoodFaith => "제8조제2항"
  | .businessPermitRevoked => "제8조제2항"
  | .outsideBusiness => "제8조제1항"
  | .deception => "제17조"
  | .defaultVoidable => "제5조제2항"
  | .ratifiedByLegalRep => "제143조제1항, 제144조제2항"
  | .ratifiedByActor => "제143조제1항, 제144조제1항"
  | .ratificationBeforeCapacity => "제144조제1항"
  | .statutoryRatification => "제145조"
  | .statutoryActBeforeRatifiable => "제145조"
  | .objectionReserved => "제145조 단서"
  | .threeYears => "제146조"
  | .tenYears => "제146조"
  | .whoMayRescind => "제140조"
  | .rescissionEffect => "제141조"

/-- Rule name in Korean (plain). -/
def Rule.ko : Rule → String
  | .capacityByAge => "19세 이상이면 성년이므로 미성년자에 관한 제한이 적용되지 않음"
  | .marriageDeemedAdult => "미성년자가 혼인을 하면 성년자로 보므로 제한이 적용되지 않음"
  | .benefitOnlyAct => "권리만 얻거나 의무만 면하는 행위는 동의가 필요하지 않음"
  | .consentStands => "법정대리인의 동의가 있었고 행위 전에 취소되지 않았음"
  | .consentRevoked => "법정대리인이 행위 전에 동의를 취소하여 동의가 없는 것과 같음"
  | .lateRevocationIgnored => "행위 뒤의 동의 또는 허락의 취소는 그 행위에 영향이 없음 (제7조의 반대해석)"
  | .lateRevocationApplied => "행위 뒤의 동의 또는 허락의 취소도 그 행위에 영향이 있는 것으로 봄 (선택 가능한 해석)"
  | .disposalPermitted => "범위를 정하여 처분을 허락한 재산을 그 범위에서 처분함"
  | .disposalPermitRevoked => "법정대리인이 행위 전에 처분의 허락을 취소함"
  | .outsideDisposalScope => "허락한 범위를 벗어난 처분이므로 제6조가 적용되지 않음 (제6조의 반대해석)"
  | .businessPermitted => "허락을 얻은 특정한 영업에 관한 행위이므로 성년자와 동일한 행위능력이 있음"
  | .businessPermitRevokedGoodFaith => "영업의 허락이 취소되었으나 선의의 제삼자에게는 대항하지 못함"
  | .businessPermitRevoked => "영업의 허락이 행위 전에 취소 또는 제한되었고 상대방이 선의가 아님"
  | .outsideBusiness => "허락을 얻은 영업이 아니므로 제8조제1항이 적용되지 않음 (제8조제1항의 반대해석)"
  | .deception => "속임수로 능력자 또는 동의가 있는 것으로 믿게 하였으므로 취소할 수 없음"
  | .defaultVoidable => "동의 없는 미성년자의 행위는 취소할 수 있음"
  | .ratifiedByLegalRep => "법정대리인이 추인하여 더 이상 취소할 수 없음"
  | .ratifiedByActor => "취소의 원인이 소멸된 후에 본인이 추인하여 더 이상 취소할 수 없음"
  | .ratificationBeforeCapacity => "취소의 원인이 소멸되기 전의 본인의 추인은 효력이 없음"
  | .statutoryRatification => "추인할 수 있는 후에 제145조의 사유가 있어 추인한 것으로 봄"
  | .statutoryActBeforeRatifiable => "추인할 수 있기 전의 이행 등은 법정추인이 되지 않음"
  | .objectionReserved => "이의를 보류하였으므로 법정추인이 되지 않음"
  | .threeYears => "추인할 수 있는 날부터 3년이 지나 취소권이 소멸함"
  | .tenYears => "법률행위를 한 날부터 10년이 지나 취소권이 소멸함"
  | .whoMayRescind => "취소할 수 있는 사람은 제한능력자, 그의 대리인, 승계인"
  | .rescissionEffect => "취소된 행위는 처음부터 무효, 제한능력자는 현존하는 이익의 한도에서 상환"

/-- Rule name in English (plain). -/
def Rule.en : Rule → String
  | .capacityByAge => "A person aged 19 or older is an adult, so the minor rules do not apply"
  | .marriageDeemedAdult => "A minor who marries is treated as an adult, so the minor rules do not apply"
  | .benefitOnlyAct => "An act that only gains a right or only frees from a duty needs no consent"
  | .consentStands => "The legal representative consented and did not revoke before the act"
  | .consentRevoked => "The legal representative revoked the consent before the act, so there was no consent"
  | .lateRevocationIgnored => "A revocation after the act does not affect it (contrary reading of Art. 7)"
  | .lateRevocationApplied => "A revocation after the act is treated as affecting it (selectable reading)"
  | .disposalPermitted => "Property the representative permitted, with a scope, was disposed of within that scope"
  | .disposalPermitRevoked => "The legal representative revoked the permission before the act"
  | .outsideDisposalScope => "The disposal is outside the permitted scope, so Art. 6 does not apply (contrary reading of Art. 6)"
  | .businessPermitted => "The act belongs to a business the representative permitted: capacity equal to an adult"
  | .businessPermitRevokedGoodFaith => "The permission was revoked, but this does not bind a good-faith third party"
  | .businessPermitRevoked => "The permission was revoked or limited before the act and the other party was not in good faith"
  | .outsideBusiness => "The act is outside the permitted business, so Art. 8(1) does not apply (contrary reading of Art. 8(1))"
  | .deception => "The minor deceived the other party into believing in capacity or consent, so the act cannot be rescinded"
  | .defaultVoidable => "A minor's act without the representative's consent is voidable"
  | .ratifiedByLegalRep => "The legal representative ratified, so the act can no longer be rescinded"
  | .ratifiedByActor => "The person ratified after the cause of rescission ended, so it can no longer be rescinded"
  | .ratificationBeforeCapacity => "A ratification by the person before the cause of rescission ended has no effect"
  | .statutoryRatification => "After ratification became possible, an act listed in Art. 145 is deemed a ratification"
  | .statutoryActBeforeRatifiable => "Performance or the like before ratification was possible is not a deemed ratification"
  | .objectionReserved => "An objection was reserved, so there is no deemed ratification"
  | .threeYears => "Three years passed since ratification became possible: the right of rescission is extinguished"
  | .tenYears => "Ten years passed since the act: the right of rescission is extinguished"
  | .whoMayRescind => "Who may rescind: the person lacking capacity, a representative, or a successor"
  | .rescissionEffect => "A rescinded act is void from the start; the person lacking capacity returns only the benefit that still exists"

/-- Why the act stands (no right of rescission). -/
inductive ValidReason | adult | marriage | benefitOnly | consent | disposalPermit | businessPermit | deception
deriving DecidableEq, Repr

/-- Why the right of rescission ended. -/
inductive ExtCause | ratifiedByLegalRep | ratifiedByActor | statutory | threeYears | tenYears
deriving DecidableEq, Repr

/-- 제140조: who may rescind. -/
inductive Who | actor | legalRep | successor deriving DecidableEq, Repr

/-- 제141조: the effect of a rescission. -/
structure RescissionEffect where
  /-- "처음부터 무효인 것으로 본다". -/
  voidFromStart : Bool
  /-- "제한능력자는 현존하는 이익의 한도에서 상환할 책임". -/
  restitutionLimitedToExistingBenefit : Bool
deriving DecidableEq, Repr

inductive Outcome
  | valid (reason : ValidReason)
  | voidable (who : List Who)
  | extinguished (cause : ExtCause)
  | rescinded (effect : RescissionEffect)
deriving DecidableEq, Repr

/-- Result with its trace (the rules used, in order). -/
structure Decision where
  outcome : Outcome
  trace : List Rule
deriving DecidableEq, Repr

/-- 제140조: the persons who may rescind (the person lacking capacity, a representative, a successor). -/
def whoMayRescind : List Who := [.actor, .legalRep, .successor]

/-- 제141조. -/
def effect141 : RescissionEffect := ⟨true, true⟩

/-! ## 4. Exceptions with a stated priority -/

/-- A named exception: it `fires` (naming the rule used) or not; `notes` are the rules it passes through
without firing (a revoked consent, an act outside the scope, ...), recorded in the trace. A lower `priority`
number is tried first. -/
structure Exception (α : Type) where
  priority : Nat
  result : α
  fires : Params → Facts → Option Rule
  notes : Params → Facts → List Rule

/-- Does a grant (consent, permission) still stand at the act, given when it was revoked? -/
def Rev.stands (p : Params) : Rev → Bool
  | .notRevoked => true
  | .beforeAct => false
  | .afterAct => !p.lateRevocationEffective

/-- Notes for a grant that was revoked. -/
def Rev.notes (p : Params) (before : Rule) : Rev → List Rule
  | .notRevoked => []
  | .beforeAct => [before]
  | .afterAct => if p.lateRevocationEffective then [.lateRevocationApplied] else [.lateRevocationIgnored]

/-- Does the disposal permission cover the act? -/
def disposalCovered (p : Params) (f : Facts) : Bool :=
  f.disposalPermitted && (f.disposalWithinScope || !p.outsideScopeIsNotCovered)

/-- Does the business permission cover the act? -/
def businessCovered (p : Params) (f : Facts) : Bool :=
  f.businessPermitted && (f.actInBusiness || !p.outsideScopeIsNotCovered)

/-- Priority 1: 제4조. -/
def exAdult : Exception ValidReason :=
  { priority := 1, result := .adult, fires := fun _ f => if f.adultAtAct then some .capacityByAge else none,
    notes := fun _ _ => [] }

/-- Priority 2: 제826조의2. -/
def exMarriage : Exception ValidReason :=
  { priority := 2, result := .marriage,
    fires := fun _ f => if f.marriedAtAct then some .marriageDeemedAdult else none, notes := fun _ _ => [] }

/-- Priority 3: 제5조제1항 단서. -/
def exBenefitOnly : Exception ValidReason :=
  { priority := 3, result := .benefitOnly,
    fires := fun _ f => if f.benefitOnly then some .benefitOnlyAct else none, notes := fun _ _ => [] }

/-- Priority 4: 제5조제1항 consent, with 제7조. -/
def exConsent : Exception ValidReason :=
  { priority := 4, result := .consent,
    fires := fun p f => if f.consentGiven && f.consentRevoked.stands p then some .consentStands else none,
    notes := fun p f => if f.consentGiven then f.consentRevoked.notes p .consentRevoked else [] }

/-- Priority 5: 제6조 처분허락 within its scope, with 제7조. -/
def exDisposal : Exception ValidReason :=
  { priority := 5, result := .disposalPermit,
    fires := fun p f =>
      if disposalCovered p f && f.disposalRevoked.stands p then some .disposalPermitted else none,
    notes := fun p f =>
      (if f.disposalPermitted && !disposalCovered p f then [Rule.outsideDisposalScope] else [])
      ++ (if disposalCovered p f then f.disposalRevoked.notes p .disposalPermitRevoked else []) }

/-- Priority 6: 제8조 영업허락 for that business; a revocation does not bind a good-faith third party. -/
def exBusiness : Exception ValidReason :=
  { priority := 6, result := .businessPermit,
    fires := fun p f =>
      if businessCovered p f then
        (if !f.businessRevokedBeforeAct then some .businessPermitted
         else if f.counterpartyGoodFaith then some .businessPermitRevokedGoodFaith else none)
      else none,
    notes := fun p f =>
      (if f.businessPermitted && !businessCovered p f then [Rule.outsideBusiness] else [])
      ++ (if businessCovered p f && f.businessRevokedBeforeAct && !f.counterpartyGoodFaith
          then [Rule.businessPermitRevoked] else []) }

/-- Priority 7: 제17조 deception. -/
def exDeception : Exception ValidReason :=
  { priority := 7, result := .deception,
    fires := fun _ f => if f.deception != .no then some .deception else none, notes := fun _ _ => [] }

/-- Stage 1, in priority order. -/
def validityExceptions : List (Exception ValidReason) :=
  [exAdult, exMarriage, exBenefitOnly, exConsent, exDisposal, exBusiness, exDeception]

/-- Priority 1 (stage 2): 추인 by the legal representative; 제144조제2항 lifts the capacity requirement. -/
def exRatLegalRep : Exception ExtCause :=
  { priority := 1, result := .ratifiedByLegalRep,
    fires := fun _ f => if f.ratifier == .legalRep then some .ratifiedByLegalRep else none,
    notes := fun _ _ => [] }

/-- Priority 2: 추인 by the person, only after the cause ended (제144조제1항). -/
def exRatActor : Exception ExtCause :=
  { priority := 2, result := .ratifiedByActor,
    fires := fun _ f =>
      if f.ratifier == .actor && f.ratifiedAfterCapacity then some .ratifiedByActor else none,
    notes := fun _ f =>
      if f.ratifier == .actor && !f.ratifiedAfterCapacity then [Rule.ratificationBeforeCapacity] else [] }

/-- Priority 3: 법정추인 (제145조). -/
def exStatutory : Exception ExtCause :=
  { priority := 3, result := .statutory,
    fires := fun _ f =>
      if f.statutoryAct != .no && f.statutoryActAfterRatifiable && !f.objectionReserved
      then some .statutoryRatification else none,
    notes := fun _ f =>
      if f.statutoryAct == .no then []
      else if !f.statutoryActAfterRatifiable then [Rule.statutoryActBeforeRatifiable]
      else if f.objectionReserved then [Rule.objectionReserved] else [] }

/-- Priority 4: 제146조, three years. With `eitherPeriodExtinguishes := false` both periods are needed. -/
def exThreeYears : Exception ExtCause :=
  { priority := 4, result := .threeYears,
    fires := fun p f =>
      if f.threeYearsPassed && (p.eitherPeriodExtinguishes || f.tenYearsPassed) then some .threeYears else none,
    notes := fun _ _ => [] }

/-- Priority 5: 제146조, ten years. -/
def exTenYears : Exception ExtCause :=
  { priority := 5, result := .tenYears,
    fires := fun p f => if f.tenYearsPassed && p.eitherPeriodExtinguishes then some .tenYears else none,
    notes := fun _ _ => [] }

/-- Stage 2, in priority order. -/
def extinctionExceptions : List (Exception ExtCause) :=
  [exRatLegalRep, exRatActor, exStatutory, exThreeYears, exTenYears]

/-- The first exception that fires wins. Returns its result and the trace (notes of every exception tried,
then the rule that fired). -/
def scan {α : Type} : List (Exception α) → Params → Facts → Option α × List Rule
  | [], _, _ => (none, [])
  | e :: es, p, f =>
    match e.fires p f with
    | some r => (some e.result, e.notes p f ++ [r])
    | none => ((scan es p f).1, e.notes p f ++ (scan es p f).2)

/-! ## 5. The decision -/

/-- The decision under chosen parameters. -/
def decideWith (p : Params) (f : Facts) : Decision :=
  match (scan validityExceptions p f).1 with
  | some r => ⟨.valid r, (scan validityExceptions p f).2⟩
  | none =>
    let t1 := (scan validityExceptions p f).2 ++ [Rule.defaultVoidable]
    match (scan extinctionExceptions p f).1 with
    | some c => ⟨.extinguished c, t1 ++ (scan extinctionExceptions p f).2⟩
    | none =>
      if f.rescissionExercised then
        ⟨.rescinded effect141, t1 ++ (scan extinctionExceptions p f).2 ++ [.whoMayRescind, .rescissionEffect]⟩
      else ⟨.voidable whoMayRescind, t1 ++ (scan extinctionExceptions p f).2 ++ [.whoMayRescind]⟩

/-- The outcome under the default parameters. -/
def decide (f : Facts) : Outcome := (decideWith {} f).outcome

/-- The trace (rules used, in order) under the default parameters. -/
def trace (f : Facts) : List Rule := (decideWith {} f).trace

/-- Boolean: the act stands and cannot be rescinded under the minor rules. -/
def Outcome.isValid : Outcome → Bool
  | .valid _ => true
  | _ => false

/-- Boolean: the right of rescission is extinguished. -/
def Outcome.isExtinguished : Outcome → Bool
  | .extinguished _ => true
  | _ => false

/-- Boolean: someone may still rescind (not yet rescinded). -/
def Outcome.isVoidable : Outcome → Bool
  | .voidable _ => true
  | _ => false

/-! ## 6. Properties -/

/-- Priorities are 1, 2, 3, ... in list order (stage 1). -/
theorem validity_priorities : validityExceptions.map (·.priority) = [1, 2, 3, 4, 5, 6, 7] := rfl

/-- Priorities are 1, 2, 3, ... in list order (stage 2). -/
theorem extinction_priorities : extinctionExceptions.map (·.priority) = [1, 2, 3, 4, 5] := rfl

/-- If some exception of the list fires, the scan finds a result. -/
theorem scan_isSome {α : Type} (p : Params) (f : Facts) :
    ∀ es : List (Exception α), (∃ e ∈ es, (e.fires p f).isSome = true) → ((scan es p f).1).isSome = true
  | [], ⟨e, he, _⟩ => by simp at he
  | e :: es, ⟨x, hx, hf⟩ => by
    simp only [scan]
    cases h : e.fires p f with
    | some r => simp
    | none =>
      simp only
      apply scan_isSome p f es
      rcases List.mem_cons.mp hx with rfl | hx'
      · rw [h] at hf; simp at hf
      · exact ⟨x, hx', hf⟩

/-- A scan that finds a result has a non-empty trace. -/
theorem scan_snd_ne_nil {α : Type} (p : Params) (f : Facts) :
    ∀ es : List (Exception α), ((scan es p f).1).isSome = true → (scan es p f).2 ≠ []
  | [], h => by simp [scan] at h
  | e :: es, h => by
    simp only [scan] at h ⊢
    cases hf : e.fires p f with
    | some r => simp
    | none =>
      simp only [hf] at h ⊢
      intro hh
      exact scan_snd_ne_nil p f es h (List.append_eq_nil_iff.mp hh).2

/-- The trace is never empty. -/
theorem trace_ne_nil (p : Params) (f : Facts) : (decideWith p f).trace ≠ [] := by
  unfold decideWith
  cases h : (scan validityExceptions p f).1 with
  | some r => simpa using scan_snd_ne_nil p f validityExceptions (by simp [h])
  | none =>
    simp only
    split
    · simp
    · split <;> simp

/-- Whether the act stands, as a Boolean test of stage 1. -/
theorem valid_of_fires (p : Params) (f : Facts) (e : Exception ValidReason)
    (he : e ∈ validityExceptions) (hf : (e.fires p f).isSome = true) :
    ((decideWith p f).outcome).isValid = true := by
  have := scan_isSome p f validityExceptions ⟨e, he, hf⟩
  unfold decideWith
  cases h : (scan validityExceptions p f).1 with
  | none => rw [h] at this; simp at this
  | some r => simp [Outcome.isValid]

/-- Consent not revoked before the act: the act stands, so there is no right of rescission from 제5조.
(Under the default parameters; with `lateRevocationEffective := true` only a revocation before the act is allowed
here by the hypothesis `hrev`.) -/
theorem consent_not_revoked_no_rescission (p : Params) (f : Facts) (hc : f.consentGiven = true)
    (hrev : f.consentRevoked ≠ .beforeAct) (hlate : f.consentRevoked = .afterAct → p.lateRevocationEffective = false) :
    (decideWith p f).outcome.isValid = true := by
  apply valid_of_fires p f exConsent (by simp [validityExceptions])
  cases h : f.consentRevoked <;> simp_all [exConsent, Rev.stands]

/-- Under the default parameters: consent given and not revoked before the act → valid. -/
theorem consent_default (f : Facts) (hc : f.consentGiven = true) (hrev : f.consentRevoked ≠ .beforeAct) :
    (decide f).isValid = true :=
  consent_not_revoked_no_rescission {} f hc hrev (by intro _; rfl)

/-- 제17조: deception → the act cannot be rescinded (it stands). -/
theorem deception_no_rescission (p : Params) (f : Facts) (h : f.deception ≠ .no) :
    (decideWith p f).outcome.isValid = true := by
  apply valid_of_fires p f exDeception (by simp [validityExceptions])
  simp [exDeception, h]

/-- 성년의제 by marriage: the 제5조 limit does not apply (the act stands), whatever else was answered, when
the person was not an adult by age. -/
theorem marriage_limit_not_applicable (p : Params) (f : Facts) (h1 : f.adultAtAct = false)
    (h2 : f.marriedAtAct = true) : (decideWith p f).outcome = .valid .marriage := by
  simp [decideWith, scan, validityExceptions, exAdult, exMarriage, h1, h2]

/-- 제4조: an adult at the act. -/
theorem adult_not_limited (p : Params) (f : Facts) (h : f.adultAtAct = true) :
    (decideWith p f).outcome = .valid .adult := by
  simp [decideWith, scan, validityExceptions, exAdult, h]

theorem scan_cons_none {α : Type} (e : Exception α) (es : List (Exception α)) (p : Params) (f : Facts)
    (h : e.fires p f = none) : scan (e :: es) p f = ((scan es p f).1, e.notes p f ++ (scan es p f).2) := by
  simp [scan, h]

/-- Two facts that the exceptions read alike give the same scan. -/
theorem scan_congr {α : Type} (p : Params) (f g : Facts) :
    ∀ es : List (Exception α), (∀ e ∈ es, e.fires p f = e.fires p g ∧ e.notes p f = e.notes p g) →
      scan es p f = scan es p g
  | [], _ => rfl
  | e :: es, h => by
    have h1 := h e (List.mem_cons_self ..)
    have h2 := scan_congr p f g es (fun x hx => h x (List.mem_cons_of_mem _ hx))
    simp only [scan, h1.1, h1.2, h2]

/-- Stage 1 does not read the ratification facts. -/
theorem validity_ignores_ratification (p : Params) (f : Facts) (r : Ratifier) (b : Bool) :
    scan validityExceptions p { f with ratifier := r, ratifiedAfterCapacity := b } = scan validityExceptions p f := by
  apply scan_congr
  intro e he
  simp only [validityExceptions, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> exact ⟨rfl, rfl⟩

/-- 제144조제1항: a ratification by the person before the cause of rescission ended has no effect on the outcome. -/
theorem ratification_before_capacity_no_effect (p : Params) (f : Facts) (h1 : f.ratifier = .actor)
    (h2 : f.ratifiedAfterCapacity = false) :
    (decideWith p f).outcome =
      (decideWith p { f with ratifier := .no, ratifiedAfterCapacity := false }).outcome := by
  have hs : (scan extinctionExceptions p f).1 =
      (scan extinctionExceptions p { f with ratifier := .no, ratifiedAfterCapacity := false }).1 := by
    have a1 : exRatLegalRep.fires p f = none := by simp [exRatLegalRep, h1]
    have a2 : exRatActor.fires p f = none := by simp [exRatActor, h1, h2]
    have b1 : exRatLegalRep.fires p { f with ratifier := .no, ratifiedAfterCapacity := false } = none := by
      simp [exRatLegalRep]
    have b2 : exRatActor.fires p { f with ratifier := .no, ratifiedAfterCapacity := false } = none := by
      simp [exRatActor]
    have tail : scan [exStatutory, exThreeYears, exTenYears] p f =
        scan [exStatutory, exThreeYears, exTenYears] p { f with ratifier := .no, ratifiedAfterCapacity := false } := by
      apply scan_congr
      intro e he
      simp only [List.mem_cons, List.not_mem_nil, or_false] at he
      rcases he with rfl | rfl | rfl <;> exact ⟨rfl, rfl⟩
    simp only [extinctionExceptions, scan_cons_none _ _ _ _ a1, scan_cons_none _ _ _ _ a2,
      scan_cons_none _ _ _ _ b1, scan_cons_none _ _ _ _ b2, tail]
  have hv := validity_ignores_ratification p f .no false
  have hr : ({ f with ratifier := Ratifier.no, ratifiedAfterCapacity := false } : Facts).rescissionExercised =
      f.rescissionExercised := rfl
  generalize { f with ratifier := Ratifier.no, ratifiedAfterCapacity := false } = g at hs hv hr ⊢
  unfold decideWith
  rw [hv]
  cases h : (scan validityExceptions p f).1 with
  | some r => simp
  | none =>
    rw [← hs]
    cases (scan extinctionExceptions p f).1 <;> simp [hr] <;> split <;> rfl

/-- 제144조제2항: a legal representative's ratification does not need the capacity condition; if nothing at
stage 1 applies, the right is extinguished by it. -/
theorem legal_rep_ratification_extinguishes (p : Params) (f : Facts)
    (hv : (scan validityExceptions p f).1 = none) (h : f.ratifier = .legalRep) :
    (decideWith p f).outcome = .extinguished .ratifiedByLegalRep := by
  simp [decideWith, hv, scan, extinctionExceptions, exRatLegalRep, h]

/-- 제146조: when one of the two periods has passed (default reading: either period ends the right), the right is
extinguished, unless the act stands from the start. -/
theorem period_extinguishes (p : Params) (f : Facts) (hv : (scan validityExceptions p f).1 = none)
    (hp : p.eitherPeriodExtinguishes = true) (h : f.threeYearsPassed = true ∨ f.tenYearsPassed = true) :
    (decideWith p f).outcome.isExtinguished = true := by
  have hs : ((scan extinctionExceptions p f).1).isSome = true := by
    rcases h with h | h
    · exact scan_isSome p f extinctionExceptions ⟨exThreeYears, by simp [extinctionExceptions],
        by simp [exThreeYears, h, hp]⟩
    · exact scan_isSome p f extinctionExceptions ⟨exTenYears, by simp [extinctionExceptions],
        by simp [exTenYears, h, hp]⟩
  unfold decideWith
  rw [hv]
  simp only
  cases h2 : (scan extinctionExceptions p f).1 with
  | none => rw [h2] at hs; simp at hs
  | some c => simp [Outcome.isExtinguished]

/-! ## 7. Contrary readings, named where used

`ContraReading p q` is the hypothesis `¬p → ¬q` (see `Lawlean.ContraReading`). It is never assumed: each theorem
below takes it as an explicit hypothesis with the name used in `Params`. -/

/-- Timing of a revocation relative to the act. -/
inductive Timing | beforeAct | afterAct deriving DecidableEq, Repr

/-- `contra7`: 제7조 says the representative may revoke while the minor has not yet acted. Read contrariwise, a
revocation after the act is not possible. -/
theorem contra7_late_revocation_not_possible (mayRevoke : Timing → Prop)
    (contra7 : ContraReading (fun t => t = Timing.beforeAct) mayRevoke) : ¬ mayRevoke .afterAct :=
  contra7 .afterAct (by intro h; cases h)

/-- Two facts whose exceptions fire alike give the same winner. -/
theorem scan_fst_congr {α : Type} (p : Params) (f g : Facts) :
    ∀ es : List (Exception α), (∀ e ∈ es, e.fires p f = e.fires p g) → (scan es p f).1 = (scan es p g).1
  | [], _ => rfl
  | e :: es, h => by
    have h1 := h e (List.mem_cons_self ..)
    have h2 := scan_fst_congr p f g es (fun x hx => h x (List.mem_cons_of_mem _ hx))
    simp only [scan, h1]
    cases e.fires p g <;> simp [h2]

/-- With the default reading (`lateRevocationEffective := false`, which is `contra7`), a revocation of the
consent after the act gives the same outcome as no revocation. -/
theorem late_revocation_same_outcome (f : Facts) (h : f.consentRevoked = .afterAct) :
    decide f = decide { f with consentRevoked := .notRevoked } := by
  have hv : (scan validityExceptions {} f).1 =
      (scan validityExceptions {} { f with consentRevoked := .notRevoked }).1 := by
    apply scan_fst_congr
    intro e he
    simp only [validityExceptions, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>
      simp [exAdult, exMarriage, exBenefitOnly, exConsent, exDisposal, exBusiness, exDeception, Rev.stands, disposalCovered, businessCovered, h]
  have hr : ({ f with consentRevoked := Rev.notRevoked } : Facts).rescissionExercised = f.rescissionExercised := rfl
  have he : (scan extinctionExceptions {} f).1 =
      (scan extinctionExceptions {} { f with consentRevoked := .notRevoked }).1 := by
    apply scan_fst_congr
    intro e he
    simp only [extinctionExceptions, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl | rfl | rfl <;> rfl
  unfold decide decideWith
  generalize { f with consentRevoked := Rev.notRevoked } = g at hv he hr ⊢
  rw [← hv, ← he, ← hr]
  cases (scan validityExceptions {} f).1 <;> cases (scan extinctionExceptions {} f).1 <;> simp <;> split <;> rfl

/-- `contra6`: 제6조 says property permitted with a defined scope may be disposed of freely. Read contrariwise,
an act outside the scope is not covered. -/
theorem contra6_outside_scope_not_covered (mayDispose : Facts → Prop)
    (contra6 : ContraReading (fun f : Facts => f.disposalPermitted = true ∧ f.disposalWithinScope = true) mayDispose)
    (f : Facts) (h : f.disposalWithinScope = false) : ¬ mayDispose f :=
  contra6 f (by intro hh; rw [h] at hh; exact absurd hh.2 (by simp))

/-- The default parameter follows `contra6`: an act outside the scope is not covered by the permission. -/
theorem outside_scope_default (f : Facts) (h : f.disposalWithinScope = false) : disposalCovered {} f = false := by
  simp [disposalCovered, h]

/-- `contra8`: 제8조제1항 gives capacity "for the specific business". Read contrariwise, an act outside it has
no such capacity. -/
theorem contra8_outside_business_not_covered (hasCapacity : Facts → Prop)
    (contra8 : ContraReading (fun f : Facts => f.businessPermitted = true ∧ f.actInBusiness = true) hasCapacity)
    (f : Facts) (h : f.actInBusiness = false) : ¬ hasCapacity f :=
  contra8 f (by intro hh; rw [h] at hh; exact absurd hh.2 (by simp))

/-- The default parameter follows `contra8`. -/
theorem outside_business_default (f : Facts) (h : f.actInBusiness = false) : businessCovered {} f = false := by
  simp [businessCovered, h]

/-! ## 8. Examples (checked by `decide`) -/

/-- A minor, no consent, nothing else: voidable (제5조제2항) by any of the persons of 제140조. -/
example : decide {} = .voidable whoMayRescind := by decide

/-- Outside the permitted scope (with the default reading): voidable. -/
example : decide { disposalPermitted := true, disposalWithinScope := false } = .voidable whoMayRescind := by decide

/-- Without the contrary reading (`outsideScopeIsNotCovered := false`) the same act stands: the named choice. -/
example : (decideWith { outsideScopeIsNotCovered := false } { disposalPermitted := true, disposalWithinScope := false }).outcome
    = .valid .disposalPermit := by decide

end Lawlean.Civil.Minor
