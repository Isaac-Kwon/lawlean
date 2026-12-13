-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation

/-!
# 민법 총칙: validity of a juristic act (법률행위의 효력 상태) — hand-written

Source: legalize-kr `kr/민법/법률.md` (L001706, MST 284415) at the pinned commit; each `src` is checked by
`tests/lean/test_foundation_sources.py`.

Three parts:
1. **Defects** (`Defect`) found from the facts of one act (`ActFacts`): void grounds (제103조, 제104조,
   제107조제1항 단서, 제108조, 제151조제1항) and voidable grounds (제5조, 제10조, 제109조, 제110조), with the
   exceptions the text attaches (제5조제1항 단서, 제10조제4항, 제17조, 제109조제1항 단서, 제110조제2항).
2. **Status** (`Status`: valid, void, voidable, pending ratification) and how it changes (`step`): rescission
   (제141조), confirmation (제143조), deemed confirmation (제145조), lapse of the right (제146조), ratification or
   refusal by the principal (제130조, 제133조).
3. **Third parties**: which nullities or rescissions cannot be asserted against a third party in good faith
   (제107조제2항, 제108조제2항, 제109조제2항, 제110조제3항).

Judgments (선량한 풍속 위반, 현저하게 공정을 잃음, 중요부분, 중대한 과실, 알 수 있었음) are inputs: `ActFacts`
records what a court found. Two modelling choices, both stated where they are made: a void ground wins over a
voidable one (`initial`), and an unauthorised agency contract without a void ground is `pending` even if it
also has a voidable ground.

Not covered: 제13조 (scope set by the family court), 제137조 (partial nullity), 제138조 (conversion), 제139조
단서 (a confirmed void act as a new act: a new act, not a change of status), 제141조 단서 (restitution),
conditions and time limits other than 제151조제1항 (제147조–제154조), apparent agency (제125조, 제126조, 제129조),
and 제105조·제106조 (default rules vs. agreement and custom).
-/

namespace Lawlean.CivilAct

open Lawlean Lawlean.Foundation

/-! ## Sources -/

def A5.P1.src : Source := ⟨"L001706.A5.P1", "미성년자가 법률행위를 함에는 법정대리인의 동의를 얻어야 한다. 그러나 권리만을 얻거나 의무만을 면하는 행위는 그러하지 아니하다."⟩
def A5.P2.src : Source := ⟨"L001706.A5.P2", "전항의 규정에 위반한 행위는 취소할 수 있다."⟩
def A10.P1.src : Source := ⟨"L001706.A10.P1", "피성년후견인의 법률행위는 취소할 수 있다."⟩
def A10.P4.src : Source := ⟨"L001706.A10.P4", "제1항에도 불구하고 일용품의 구입 등 일상생활에 필요하고 그 대가가 과도하지 아니한 법률행위는 성년후견인이 취소할 수 없다."⟩
def A17.P1.src : Source := ⟨"L001706.A17.P1", "제한능력자가 속임수로써 자기를 능력자로 믿게 한 경우에는 그 행위를 취소할 수 없다."⟩
def A17.P2.src : Source := ⟨"L001706.A17.P2", "미성년자나 피한정후견인이 속임수로써 법정대리인의 동의가 있는 것으로 믿게 한 경우에도 제1항과 같다."⟩
def A103.src : Source := ⟨"L001706.A103", "선량한 풍속 기타 사회질서에 위반한 사항을 내용으로 하는 법률행위는 무효로 한다."⟩
def A104.src : Source := ⟨"L001706.A104", "당사자의 궁박, 경솔 또는 무경험으로 인하여 현저하게 공정을 잃은 법률행위는 무효로 한다."⟩
def A107.P1.src : Source := ⟨"L001706.A107.P1", "의사표시는 표의자가 진의아님을 알고 한 것이라도 그 효력이 있다. 그러나 상대방이 표의자의 진의아님을 알았거나 이를 알 수 있었을 경우에는 무효로 한다."⟩
def A107.P2.src : Source := ⟨"L001706.A107.P2", "전항의 의사표시의 무효는 선의의 제삼자에게 대항하지 못한다."⟩
def A108.P1.src : Source := ⟨"L001706.A108.P1", "상대방과 통정한 허위의 의사표시는 무효로 한다."⟩
def A108.P2.src : Source := ⟨"L001706.A108.P2", "전항의 의사표시의 무효는 선의의 제삼자에게 대항하지 못한다."⟩
def A109.P1.src : Source := ⟨"L001706.A109.P1", "의사표시는 법률행위의 내용의 중요부분에 착오가 있는 때에는 취소할 수 있다. 그러나 그 착오가 표의자의 중대한 과실로 인한 때에는 취소하지 못한다."⟩
def A109.P2.src : Source := ⟨"L001706.A109.P2", "전항의 의사표시의 취소는 선의의 제삼자에게 대항하지 못한다."⟩
def A110.P1.src : Source := ⟨"L001706.A110.P1", "사기나 강박에 의한 의사표시는 취소할 수 있다."⟩
def A110.P2.src : Source := ⟨"L001706.A110.P2", "상대방있는 의사표시에 관하여 제삼자가 사기나 강박을 행한 경우에는 상대방이 그 사실을 알았거나 알 수 있었을 경우에 한하여 그 의사표시를 취소할 수 있다."⟩
def A110.P3.src : Source := ⟨"L001706.A110.P3", "전2항의 의사표시의 취소는 선의의 제삼자에게 대항하지 못한다."⟩
def A130.src : Source := ⟨"L001706.A130", "대리권없는 자가 타인의 대리인으로 한 계약은 본인이 이를 추인하지 아니하면 본인에 대하여 효력이 없다."⟩
def A133.src : Source := ⟨"L001706.A133", "추인은 다른 의사표시가 없는 때에는 계약시에 소급하여 그 효력이 생긴다. 그러나 제삼자의 권리를 해하지 못한다."⟩
def A139.src : Source := ⟨"L001706.A139", "무효인 법률행위는 추인하여도 그 효력이 생기지 아니한다. 그러나 당사자가 그 무효임을 알고 추인한 때에는 새로운 법률행위로 본다."⟩
def A140.src : Source := ⟨"L001706.A140", "취소할 수 있는 법률행위는 제한능력자, 착오로 인하거나 사기ㆍ강박에 의하여 의사표시를 한 자, 그의 대리인 또는 승계인만이 취소할 수 있다."⟩
def A141.src : Source := ⟨"L001706.A141", "취소된 법률행위는 처음부터 무효인 것으로 본다. 다만, 제한능력자는 그 행위로 인하여 받은 이익이 현존하는 한도에서 상환(償還)할 책임이 있다."⟩
def A143.P1.src : Source := ⟨"L001706.A143.P1", "취소할 수 있는 법률행위는 제140조에 규정한 자가 추인할 수 있고 추인후에는 취소하지 못한다."⟩
def A144.P1.src : Source := ⟨"L001706.A144.P1", "추인은 취소의 원인이 소멸된 후에 하여야만 효력이 있다."⟩
def A145.src : Source := ⟨"L001706.A145", "취소할 수 있는 법률행위에 관하여 전조의 규정에 의하여 추인할 수 있는 후에 다음 각호의 사유가 있으면 추인한 것으로 본다. 그러나 이의를 보류한 때에는 그러하지 아니하다."⟩
def A146.src : Source := ⟨"L001706.A146", "취소권은 추인할 수 있는 날로부터 3년내에 법률행위를 한 날로부터 10년내에 행사하여야 한다."⟩
def A151.P1.src : Source := ⟨"L001706.A151.P1", "조건이 선량한 풍속 기타 사회질서에 위반한 것인 때에는 그 법률행위는 무효로 한다."⟩

/-! ## 1. Defects -/

/-- What a court found about one act or declaration. All fields default to "no". -/
structure ActFacts where
  /-- 제103조: content against good morals or social order -/
  againstPublicOrder        : Bool := false
  /-- 제104조: grossly unfair through need, rashness or inexperience -/
  grosslyUnfair             : Bool := false
  /-- 제151조제1항: a condition against good morals or social order -/
  illegalCondition          : Bool := false
  /-- 제107조제1항 본문: the declarant knew the declaration was not meant -/
  notGenuine                : Bool := false
  /-- 제107조제1항 단서: the counterpart knew or could have known that -/
  counterpartKnewNotGenuine : Bool := false
  /-- 제108조제1항: sham declaration agreed with the counterpart -/
  sham                      : Bool := false
  /-- 제109조제1항 본문: mistake in an essential part of the content -/
  essentialMistake          : Bool := false
  /-- 제109조제1항 단서: the mistake came from the declarant's gross negligence -/
  grossNegligence           : Bool := false
  /-- 제110조제1항: fraud or duress -/
  fraudOrDuress             : Bool := false
  /-- 제110조제2항: done by a third party, not by the counterpart -/
  byThirdParty              : Bool := false
  /-- the declaration has a counterpart (상대방있는 의사표시) -/
  hasCounterpart            : Bool := true
  /-- 제110조제2항: the counterpart knew or could have known of the third party's fraud or duress -/
  counterpartKnewFraud      : Bool := false
  /-- 제5조: made by a minor -/
  minor                     : Bool := false
  /-- 제5조제1항 본문: with the statutory representative's consent -/
  representativeConsent     : Bool := false
  /-- 제5조제1항 단서: the act only gains a right or only frees from a duty -/
  onlyGainOrRelief          : Bool := false
  /-- 제10조제1항: made by an adult under full guardianship (피성년후견인) -/
  adultWard                 : Bool := false
  /-- 제10조제4항: daily necessity at a price that is not excessive -/
  dailyNecessity            : Bool := false
  /-- 제17조: the person deceived the counterpart about capacity or consent -/
  deceivedAboutCapacity     : Bool := false
  /-- 제130조: a contract made by an agent without authority -/
  unauthorizedAgency        : Bool := false
  deriving Repr, DecidableEq

/-- Defects that make an act void or voidable. -/
inductive Defect where
  | publicOrder
  | grosslyUnfair
  | illegalCondition
  | knownNotGenuine
  | sham
  | minorWithoutConsent
  | adultWard
  | mistake
  | fraudOrDuress
  deriving Repr, DecidableEq

def Defect.src : Defect → Uid
  | .publicOrder         => "L001706.A103"
  | .grosslyUnfair       => "L001706.A104"
  | .illegalCondition    => "L001706.A151.P1"
  | .knownNotGenuine     => "L001706.A107.P1"
  | .sham                => "L001706.A108.P1"
  | .minorWithoutConsent => "L001706.A5.P2"
  | .adultWard           => "L001706.A10.P1"
  | .mistake             => "L001706.A109.P1"
  | .fraudOrDuress       => "L001706.A110.P1"

/-- "무효로 한다" (true) or "취소할 수 있다" (false). -/
def Defect.isVoid : Defect → Bool
  | .publicOrder | .grosslyUnfair | .illegalCondition | .knownNotGenuine | .sham => true
  | .minorWithoutConsent | .adultWard | .mistake | .fraudOrDuress => false

/-- The defect as an `Effect` (Foundation): civil family. -/
def Defect.effect (d : Defect) : Effect := if d.isVoid then .void else .voidable

theorem Defect.effect_civil (d : Defect) : d.effect.kind = .civil := by
  unfold Defect.effect; split <;> rfl

/-- The defects present, with the exceptions of the text applied. -/
def defects (f : ActFacts) : List Defect :=
  (if f.againstPublicOrder then [.publicOrder] else []) ++
  (if f.grosslyUnfair then [.grosslyUnfair] else []) ++
  (if f.illegalCondition then [.illegalCondition] else []) ++
  (if f.notGenuine && f.counterpartKnewNotGenuine then [.knownNotGenuine] else []) ++
  (if f.sham then [.sham] else []) ++
  (if f.minor && !f.representativeConsent && !f.onlyGainOrRelief && !f.deceivedAboutCapacity
    then [.minorWithoutConsent] else []) ++
  (if f.adultWard && !f.dailyNecessity && !f.deceivedAboutCapacity then [.adultWard] else []) ++
  (if f.essentialMistake && !f.grossNegligence then [.mistake] else []) ++
  (if f.fraudOrDuress && (!f.byThirdParty || !f.hasCounterpart || f.counterpartKnewFraud)
    then [.fraudOrDuress] else [])

/-! ## 2. Status and its changes -/

inductive Status where
  /-- 유효 -/
  | valid
  /-- 무효: no effect from the start -/
  | void
  /-- 취소할 수 있음: effective until rescinded -/
  | voidable
  /-- 무권대리 계약: no effect on the principal until ratified (제130조) -/
  | pending
  deriving Repr, DecidableEq

/-- Status right after the act. A void ground wins over everything else (rescinding a void act changes
nothing in this model); an unauthorised agency contract is pending; otherwise any voidable ground makes
it voidable. -/
def initial (f : ActFacts) : Status :=
  if (defects f).any Defect.isVoid then .void
  else if f.unauthorizedAgency then .pending
  else if (defects f).isEmpty then .valid
  else .voidable

inductive Event where
  /-- 취소 by an entitled person (제140조, 제141조) -/
  | rescind
  /-- 추인 of a voidable act after the cause ended (제143조제1항, 제144조) -/
  | confirm
  /-- 법정추인 (제145조) -/
  | deemedConfirm
  /-- the right to rescind lapses (제146조) -/
  | lapse
  /-- the principal ratifies an unauthorised agency contract (제130조, 제133조) -/
  | ratify
  /-- the principal refuses to ratify (제130조) -/
  | refuse
  deriving Repr, DecidableEq

/-- How one event changes the status. Events that do not fit the status change nothing; in particular
confirming a void act gives it no effect (제139조 본문). -/
def step : Status → Event → Status
  | .voidable, .rescind       => .void
  | .voidable, .confirm       => .valid
  | .voidable, .deemedConfirm => .valid
  | .voidable, .lapse         => .valid
  | .pending,  .ratify        => .valid
  | .pending,  .refuse        => .void
  | s,         _              => s

def run (s : Status) (es : List Event) : Status := es.foldl step s

/-- Whether the change reaches back to the time of the act: rescission (제141조 "처음부터") and ratification
(제133조 "계약시에 소급", unless the parties declared otherwise). -/
def retroactive : Status → Event → Bool
  | .voidable, .rescind => true
  | .pending,  .ratify  => true
  | _,         _        => false

theorem step_void (e : Event) : step .void e = .void := by cases e <;> rfl
theorem step_valid (e : Event) : step .valid e = .valid := by cases e <;> rfl

/-- A void act stays void whatever happens (제139조 본문). -/
theorem run_void (es : List Event) : run .void es = .void := by
  induction es with
  | nil => rfl
  | cons e es ih => simp only [run, List.foldl_cons, step_void] at ih ⊢; exact ih

theorem run_valid (es : List Event) : run .valid es = .valid := by
  induction es with
  | nil => rfl
  | cons e es ih => simp only [run, List.foldl_cons, step_valid] at ih ⊢; exact ih

/-- 제143조제1항: after confirmation the act can no longer be rescinded. -/
theorem A143.confirmed_final (es : List Event) : run .voidable (.confirm :: es) = .valid :=
  show run .valid es = .valid from run_valid es

/-- 제141조: once rescinded the act is void for good. -/
theorem A141.rescinded_final (es : List Event) : run .voidable (.rescind :: es) = .void :=
  show run .void es = .void from run_void es

/-- A voidable act never becomes pending. -/
theorem voidable_never_pending : ∀ es : List Event, run .voidable es ≠ .pending
  | [] => by decide
  | .rescind :: es => show run .void es ≠ .pending by rw [run_void]; decide
  | .confirm :: es => show run .valid es ≠ .pending by rw [run_valid]; decide
  | .deemedConfirm :: es => show run .valid es ≠ .pending by rw [run_valid]; decide
  | .lapse :: es => show run .valid es ≠ .pending by rw [run_valid]; decide
  | .ratify :: es => show run .voidable es ≠ .pending from voidable_never_pending es
  | .refuse :: es => show run .voidable es ≠ .pending from voidable_never_pending es

/-- 제146조: the right to rescind lapses after 3 years from when confirmation became possible or 10 years from
the act, whichever comes first. Years are completed calendar years, counted outside Lean. -/
def A146.lapsed (yearsSinceConfirmable yearsSinceAct : Nat) : Bool :=
  3 ≤ yearsSinceConfirmable || 10 ≤ yearsSinceAct

/-- 제140조: who may rescind. -/
inductive Party where
  | declarant
  | agent
  | successor
  | counterpart
  | thirdParty
  deriving Repr, DecidableEq

def A140.mayRescind : Party → Bool
  | .declarant | .agent | .successor => true
  | .counterpart | .thirdParty => false

/-! ## 3. Third parties in good faith -/

/-- Can the defect be asserted against a third party in good faith? The four clauses that say "선의의 제삼자에게
대항하지 못한다" answer no; the others contain no such clause. -/
def Defect.againstGoodFaithThirdParty : Defect → Bool
  | .knownNotGenuine | .sham | .mistake | .fraudOrDuress => false
  | .publicOrder | .grosslyUnfair | .illegalCondition | .minorWithoutConsent | .adultWard => true

/-- Source of the protection, for the defects that have one. -/
def Defect.thirdPartyClause : Defect → Option Uid
  | .knownNotGenuine => some "L001706.A107.P2"
  | .sham            => some "L001706.A108.P2"
  | .mistake         => some "L001706.A109.P2"
  | .fraudOrDuress   => some "L001706.A110.P3"
  | _                => none

theorem Defect.protected_iff_clause (d : Defect) :
    d.againstGoodFaithThirdParty = false ↔ d.thirdPartyClause.isSome := by
  cases d <;> decide

/-! ## Facts about single grounds (each by computation) -/

/-- 제107조제1항 본문: a declaration not meant is still effective. -/
theorem A107.valid_if_counterpart_unaware : initial { notGenuine := true } = .valid := by decide
/-- 제107조제1항 단서: void when the counterpart knew or could have known. -/
theorem A107.void_if_counterpart_knew :
    initial { notGenuine := true, counterpartKnewNotGenuine := true } = .void := by decide
/-- 제109조제1항 단서: no rescission for a mistake caused by gross negligence. -/
theorem A109.gross_negligence_blocks :
    initial { essentialMistake := true, grossNegligence := true } = .valid := by decide
theorem A109.mistake_voidable : initial { essentialMistake := true } = .voidable := by decide
/-- 제110조제2항: third-party fraud on a receptive declaration needs the counterpart's knowledge. -/
theorem A110.third_party_fraud_unknown :
    initial { fraudOrDuress := true, byThirdParty := true } = .valid := by decide
theorem A110.third_party_fraud_known :
    initial { fraudOrDuress := true, byThirdParty := true, counterpartKnewFraud := true } = .voidable := by
  decide
/-- 제5조제1항 단서: a minor may gain a right alone. -/
theorem A5.gain_only_valid : initial { minor := true, onlyGainOrRelief := true } = .valid := by decide
theorem A5.no_consent_voidable : initial { minor := true } = .voidable := by decide
/-- 제17조: deceit about capacity removes the right to rescind. -/
theorem A17.deceit_blocks : initial { minor := true, deceivedAboutCapacity := true } = .valid := by decide
/-- 제10조제4항: daily necessities of an adult ward cannot be rescinded. -/
theorem A10.daily_necessity_valid : initial { adultWard := true, dailyNecessity := true } = .valid := by decide
/-- A void ground wins over a voidable one. -/
theorem void_wins : initial { againstPublicOrder := true, essentialMistake := true } = .void := by decide
/-- 제130조: an unauthorised agency contract waits for the principal; ratified, it is valid from the start. -/
theorem A130.pending_then_ratified :
    initial { unauthorizedAgency := true } = .pending ∧ run .pending [.ratify] = .valid ∧
      retroactive .pending .ratify = true := by decide
/-- 제108조제2항: a sham's nullity cannot be asserted against a third party in good faith. -/
theorem A108.not_against_good_faith : Defect.sham.againstGoodFaithThirdParty = false := rfl

end Lawlean.CivilAct
