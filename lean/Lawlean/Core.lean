-- SPDX-License-Identifier: Apache-2.0
/-!
# Lawlean.Core — 한국 법령 형식화 공통 어휘 (v0)

Lean v4.36.0 에서 빌드됨 (`lake build`, 1c4085a). 고친 뒤에는 다시 lake build 로 확인할 것.

설계 원칙
* 단일 정렬(one-sorted): 사람·기관·정보·물건·행위 대상 모두 `Entity`. 정의어는 술어(`Pred`).
* 사실관계는 `World` (가능세계/상황). 시간이 필요하면 World 안에 넣는다 (v0 에서는 추상).
* 규범(Norm)은 "주체 · 조건 · 양태 · 행위" 4요소 + 예외/배제 목록.
* 법령에 정의되지 않은 개념은 각 법령 파일에서 `opaque` 로 선언하고, 반드시 `@[primitive]`
  주석 블록에 모은다 (사람 검토 대상).
* 하위법령에 위임된 내용은 `Delegated` 로 표시해 두고, 하위법령을 형식화할 때 구체화한다.
-/

namespace Lawlean

/-- 법령 단위 ID. 예) "L011357.A15.P1.I2" = 개인정보 보호법 제15조제1항제2호 -/
abbrev Uid := String

/-- 상황(사실관계). -/
opaque World : Type
/-- 법적 주체·객체를 포함한 모든 개체. -/
opaque Entity : Type

/-- 상황에 따라 참/거짓이 바뀌는 1항 술어 (정의어·행위·조건의 기본형). -/
abbrev Pred := World → Entity → Prop
/-- 상황 의존 2항 관계 (예: x 가 y 의 정보주체이다). -/
abbrev Rel := World → Entity → Entity → Prop

/-- 규범의 종류. 한국 법령 문체 → 양태 대응은 INSTRUCTIONS.md §4 참조. -/
inductive Modality where
  | obligation    -- ~하여야 한다
  | prohibition   -- ~하여서는 아니 된다
  | permission    -- ~할 수 있다 (사인)
  | power         -- ~할 수 있다 (행정청·기관의 권한)
  | right         -- ~할 권리를 가진다
  | deeming       -- ~로 본다 (간주)
  | presumption   -- ~로 추정한다
  | constitutive  -- ~를 둔다 (기관 설치 등)
  | declaration   -- 목적·이념·책무 선언 (직접 효과 없음)
  deriving Repr, DecidableEq

/-- 규범의 위계. 작을수록 상위 (lawlean/corpus/corpora.py 의 TIER 와 같은 순서). -/
inductive Tier where
  | constitution   -- 헌법
  | statute        -- 법률
  | presidential   -- 대통령령 (시행령)
  | ministerial    -- 총리령·부령 (시행규칙), 대법원규칙 등
  | administrative -- 행정규칙 (고시·훈령·예규)
  | ordinance      -- 조례
  | localRule      -- 자치규칙 (지자체장 규칙·교육규칙)
  deriving Repr, DecidableEq

def Tier.rank : Tier → Nat
  | .constitution => 0 | .statute => 1 | .presidential => 2 | .ministerial => 3
  | .administrative => 4 | .ordinance => 5 | .localRule => 6

/-- 규범 하나. `cond` 가 성립하고 `exc` 가 성립하지 않을 때 `subject` 에게 `act` 에 관한 양태가 걸린다. -/
structure Norm where
  src        : Uid
  kind       : Modality
  /-- 위계 (기본: 법률) -/
  tier       : Tier := .statute
  /-- 적용 지역 (조례·자치규칙). 국가 법령은 모든 상황에 적용. -/
  jurisdiction : Pred := fun _ _ => True
  subject    : Pred
  cond       : Pred
  act        : Pred
  /-- 같은 조문 안의 단서("다만 …") 를 술어로 -/
  exc        : Pred := fun _ _ => False
  /-- 예외를 주는 다른 조문 -/
  excRefs    : List Uid := []
  /-- "…에도 불구하고" 로 배제하는 조문 -/
  overrides  : List Uid := []

namespace Norm

/-- 규범이 적용되는가 -/
def applies (n : Norm) (w : World) (x : Entity) : Prop :=
  n.jurisdiction w x ∧ n.subject w x ∧ n.cond w x ∧ ¬ n.exc w x

/-- 위반 (의무·금지에만 의미 있음) -/
def violatedBy (n : Norm) (w : World) (x : Entity) : Prop :=
  match n.kind with
  | .obligation  => n.applies w x ∧ ¬ n.act w x
  | .prohibition => n.applies w x ∧ n.act w x
  | _            => False

/-- 허용·권한 규범이 그 행위를 정당화하는가 -/
def licenses (n : Norm) (w : World) (x : Entity) : Prop :=
  (n.kind = .permission ∨ n.kind = .power ∨ n.kind = .right) ∧ n.applies w x ∧ n.act w x

end Norm

/-- 하위법령에 위임된 내용의 자리표시자. 값은 하위법령 형식화 때 정의로 대체한다. -/
structure Delegated (τ : Type) where
  src        : Uid      -- 위임 문구가 있는 단위
  instrument : String   -- "대통령령", "총리령", "○○부령", "조례" …
  what       : String   -- 위임 사항 원문 (예: "대통령령으로 정하는 기관")

/-- 제재 규정: 어떤 규범 위반에 어떤 제재가 붙는가 (형량 자체는 문자열로 보존). -/
structure Sanction where
  src            : Uid
  penalty        : String
  forViolationOf : List Uid

/-- 두 규범의 충돌: 한쪽이 금지/의무 위반으로 만드는 행위를 다른 쪽이 허용. -/
def Conflict (n m : Norm) : Prop :=
  ∃ w x, n.violatedBy w x ∧ m.licenses w x

/-- 위계 충돌: 하위 규범이 상위 규범과 충돌 (위법성 검토 후보). -/
def HierarchyConflict (upper lower : Norm) : Prop :=
  upper.tier.rank < lower.tier.rank ∧ (Conflict upper lower ∨ Conflict lower upper)

/-! ## 판례 = 해석

판례는 규범을 새로 만들지 않고, 조문에 쓰인 개념(특히 `opaque` 로 남긴 불확정 개념)의 의미를 좁힌다.
`Interpretation` 은 출처가 붙은 해석 명제이고, 사람이 승인한 것만 `axiom` 으로 올린다.
판례의 사실관계·결론은 `example` 로 적어 형식화의 회귀 테스트로 쓴다 (Examples/Precedent_*.lean). -/

inductive RuleType where
  | sufficient      -- facts → concept
  | necessary       -- concept → facts
  | notSufficient   -- facts 만으로는 concept 아님 (반례 기록용)
  | definition      -- concept ↔ facts
  deriving Repr, DecidableEq

structure Interpretation where
  src      : Uid          -- "J219891.H1"
  articles : List Uid     -- 해석 대상 조문 (옛 판본이면 "L001706@58435.A568")
  ruleType : RuleType
  concept  : Pred
  facts    : Pred

/-- 해석이 말하는 명제. 승인 전에는 가정(hypothesis)으로만 쓴다. -/
def Interpretation.statement (i : Interpretation) : Prop :=
  match i.ruleType with
  | .sufficient    => ∀ w x, i.facts w x → i.concept w x
  | .necessary     => ∀ w x, i.concept w x → i.facts w x
  | .notSufficient => ∃ w x, i.facts w x ∧ ¬ i.concept w x
  | .definition    => ∀ w x, i.concept w x ↔ i.facts w x

/-! ## 불확정 개념 (open texture: "정당한 사유", "지체 없이", "상당한 기간", "현저히" …)

방침 (INSTRUCTIONS.md §5.6):
1. 개념은 **조문별로** 다를 수 있으므로 `Uid` 를 받는 opaque 술어로 둔다: `OT.evaluative "정당한 사유" "L…A15.P1"`.
   법령 형식화는 이 술어를 조건으로만 쓰고, 내용을 지어내지 않는다.
2. 시간·양 개념("지체 없이", "상당한 기간")은 **임계값 매개변수**로: 경과량 d 가 δ 이하이면 충족.
   δ 는 opaque, 판례가 범위를 좁힌다 (예: "7일 경과는 지체" → δ < 7).
3. 판례 해석은 공리가 아니라 **해석 묶음 `InterpSet`** 으로 모은다. 정리는 `(I : InterpSet) → I.holds → …` 꼴로
   어떤 해석을 가정했는지 드러내고, 묶음을 바꿔 끼워 결과를 비교한다.
4. 판단은 3값 `Verdict` 로: 해석 묶음이 결론을 내지 못하면 `.undetermined` = 재량·사법 판단 지점.
-/

namespace OT

/-- 평가 개념 (정당한 사유, 현저히, 중대한, 부득이한 …). 이름·조문별로 따로. -/
opaque evaluative (phrase : String) (at_ : Uid) : Pred

/-- 시간 개념의 임계값 (단위: 일). 조문별로 따로. -/
opaque threshold (phrase : String) (at_ : Uid) : Nat

/-- 경과 일수 (사실관계에서 주어짐). -/
opaque elapsed (event : String) : World → Entity → Nat

/-- "지체 없이" 등: 경과량이 임계값 이하. -/
def timely (phrase : String) (at_ : Uid) (event : String) : Pred :=
  fun w x => elapsed event w x ≤ threshold phrase at_

/-- 재량 개념 ("필요하다고 인정하는", "할 수 있다"의 판단 여지): 행정청의 판단을 술어로. -/
opaque discretion (phrase : String) (at_ : Uid) : Pred

end OT

/-- 3값 판단 -/
inductive Verdict where
  | yes | no | undetermined
  deriving Repr, DecidableEq

/-- 출처가 붙은 해석 묶음. -/
structure InterpSet where
  name  : String
  items : List Interpretation

namespace InterpSet

/-- 묶음에 든 판례 판시사항 ID 들 ("J219891.H1" …) -/
def sources (I : InterpSet) : List Uid := I.items.map (·.src)

/-- 묶음에 든 해석 명제들의 연언. 정리는 이것을 가정으로 받는다. -/
def holds (I : InterpSet) : Prop := ∀ i ∈ I.items, i.statement

/-- 해석 묶음 합치기 -/
def and (a b : InterpSet) : InterpSet :=
  { name := a.name ++ "+" ++ b.name, items := a.items ++ b.items }

/-- 해석 목록을 묶음으로 -/
def ofList (name : String) (is : List Interpretation) : InterpSet := { name := name, items := is }

/-- 개념 c 를 `r` 로 읽어도 묶음의 해석에 어긋나지 않는다. c 에 관한 해석만 `r` 을 제약한다. -/
def Admits (I : InterpSet) (c r : Pred) : Prop :=
  ∀ i ∈ I.items, i.concept = c → ({ i with concept := r } : Interpretation).statement

/-- 해석 명제가 모두 성립하면 개념 자신도 허용되는 읽기이다. -/
theorem admits_self {I : InterpSet} (h : I.holds) (c : Pred) : I.Admits c c := by
  intro i hi hc
  subst hc
  exact h i hi

end InterpSet

/-- 해석 묶음 I 아래에서 개념 c 가 상황 (w, x) 에서 성립/불성립/미정인지의 판정 명세.

개념의 뜻은 열려 있으므로 I 가 허용하는 모든 읽기 `r` 을 본다. 모든 읽기에서 성립하면 `.yes`, 모든 읽기에서
성립하지 않으면 `.no`, 성립하는 읽기와 성립하지 않는 읽기가 모두 있으면 `.undetermined` (재량·사법 판단 지점).

`c w x` 하나만으로는 "미정" 을 쓸 수 없다: `¬ (I.holds → c w x) ∧ ¬ (I.holds → ¬ c w x)` 는 모순이다.
한계: 읽기를 바꾸는 것은 해석의 `concept` 자리뿐이다. `facts` 안에 같은 개념이 들어 있으면 그대로 둔다. -/
def Judged (I : InterpSet) (c : Pred) (w : World) (x : Entity) : Verdict → Prop
  | .yes          => ∀ r, I.Admits c r → r w x
  | .no           => ∀ r, I.Admits c r → ¬ r w x
  | .undetermined => (∃ r, I.Admits c r ∧ r w x) ∧ (∃ r, I.Admits c r ∧ ¬ r w x)

namespace Judged
variable {I : InterpSet} {c : Pred} {w : World} {x : Entity}

/-- `.yes` 판정은 해석을 가정하면 개념이 성립함을 뜻한다. -/
theorem yes_sound (h : Judged I c w x .yes) (hI : I.holds) : c w x := h c (InterpSet.admits_self hI c)

/-- `.no` 판정은 해석을 가정하면 개념이 성립하지 않음을 뜻한다. -/
theorem no_sound (h : Judged I c w x .no) (hI : I.holds) : ¬ c w x := h c (InterpSet.admits_self hI c)

/-- 미정은 `.yes` 도 `.no` 도 아닌 경우와 같다. -/
theorem undetermined_iff : Judged I c w x .undetermined ↔ ¬ Judged I c w x .yes ∧ ¬ Judged I c w x .no := by
  constructor
  · rintro ⟨⟨r, hr, hy⟩, ⟨s, hs, hn⟩⟩
    exact ⟨fun h => hn (h s hs), fun h => h r hr hy⟩
  · rintro ⟨hy, hn⟩
    refine ⟨Classical.byContradiction fun h => hn fun r hr hrw => h ⟨r, hr, hrw⟩,
      Classical.byContradiction fun h => hy fun r hr => Classical.byContradiction fun hrw => h ⟨r, hr, hrw⟩⟩

/-- 해석 명제가 성립하면 `.yes` 와 `.no` 가 함께 나올 수 없다. -/
theorem not_yes_and_no (hI : I.holds) : ¬ (Judged I c w x .yes ∧ Judged I c w x .no) :=
  fun ⟨hy, hn⟩ => no_sound hn hI (yes_sound hy hI)

/-- 해석이 하나도 없으면 모든 상황이 미정이다. -/
theorem undetermined_of_empty (name : String) : Judged (.ofList name []) c w x .undetermined :=
  ⟨⟨fun _ _ => True, nofun, trivial⟩, ⟨fun _ _ => False, nofun, id⟩⟩

/-- "사실이면 개념이 성립한다" 는 해석 하나: 그 사실이 있으면 `.yes`. -/
theorem yes_of_sufficient {i : Interpretation} (hi : i ∈ I.items) (hk : i.ruleType = .sufficient)
    (hf : i.facts w x) : Judged I i.concept w x .yes := by
  intro r hr
  have h := hr i hi rfl
  simp only [Interpretation.statement, hk] at h
  exact h w x hf

/-- 그 해석만 있고 그 사실이 없으면 미정이다: 충분조건은 사실이 없는 경우를 정하지 않는다. -/
theorem undetermined_of_sufficient {i : Interpretation} (name : String) (hk : i.ruleType = .sufficient)
    (hf : ¬ i.facts w x) : Judged (.ofList name [i]) i.concept w x .undetermined := by
  refine ⟨⟨fun _ _ => True, ?_, trivial⟩, ⟨i.facts, ?_, hf⟩⟩ <;>
  · intro j hj _
    obtain rfl : j = i := by simpa [InterpSet.ofList] using hj
    simp only [Interpretation.statement, hk]
    first | exact fun _ _ _ => trivial | exact fun _ _ h => h

end Judged

/-- 임계값에 대한 판례의 제약 (예: "7일 경과는 지체" → threshold < 7). -/
structure ThresholdBound where
  src    : Uid
  phrase : String
  at_    : Uid
  lo     : Option Nat := none   -- threshold ≥ lo
  hi     : Option Nat := none   -- threshold ≤ hi

def ThresholdBound.statement (b : ThresholdBound) : Prop :=
  (match b.lo with | some l => l ≤ OT.threshold b.phrase b.at_ | none => True) ∧
  (match b.hi with | some h => OT.threshold b.phrase b.at_ ≤ h | none => True)

end Lawlean
