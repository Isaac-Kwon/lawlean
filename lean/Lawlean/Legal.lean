-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# 법령이라서 생기는 문제들 (Core 위에 얹는 층)

1. 시간: 판본·시행일·실효, 특정 시점에 유효한 법 (`inForceAt`), 부칙 경과규정
2. 충돌 해소: 상위법 우선 / 특별법 우선 / 신법 우선 (`Resolution`), 해소 안 되면 "해석 필요"
3. 준용 (`Mutatis`): 다른 조문을 술어 치환해서 가져옴
4. 간주 vs 추정 (`Deeming` 반증 불가 / `Presumption` 반증 가능)
5. 예외의 우선순위 (`Defeasible`): 본문 < 단서 < 단서의 단서
6. 위임 범위 (`DelegationScope`): 시행령이 위임 범위를 넘으면 `UltraVires`
7. 기간 계산 (`Period`, `Calendar`): 민법 제157조 초일 불산입, 제161조 말일이 공휴일이면 다음 날
8. 위헌·헌법불합치 (`CCDecision`): 결정일부터, 형벌 조항은 소급 (헌법재판소법 제47조제2항)
9. 일반원칙(신의칙 등)이 개별 결론을 뒤집을 수 있다는 단서 (`GeneralPrincipleCaveat`)
10. 반대해석 (`ContraReading`): 명시적 가정으로만, 기본값은 쓰지 않음

Python 쪽 짝: scripts/03d_legal_checks.py, 03e_temporal.py, 06_conflicts.py (INSTRUCTIONS.md §12).
-/

namespace Lawlean

/-! ## 1. 시간 -/

/-- 날짜 = yyyymmdd 자연수 (예: 20240315). 비교만 쓰므로 Nat 로 충분. -/
abbrev Date := Nat

/-- 판본 하나의 유효 기간. `untilDate = none` 이면 현행. -/
structure Validity where
  version   : Uid                 -- "L011357@253527"
  effective : Date                -- 시행일
  untilDate : Option Date := none -- 다음 판본 시행일 또는 폐지일 (그 날부터 무효)
  deriving Repr

def Validity.inForceAt (v : Validity) (d : Date) : Prop :=
  v.effective ≤ d ∧ match v.untilDate with
    | none   => True
    | some u => d < u

/-- 판본이 붙은 규범. 같은 조문이라도 판본마다 다른 `Norm` 이다. -/
structure VNorm where
  norm     : Norm
  validity : Validity
  /-- 공포일 (신법 우선 판단에 씀) -/
  enacted  : Date

/-- 시점 d 에 유효한 규범만 모은 법체계. -/
def inForceAt (ns : List VNorm) (d : Date) : List VNorm :=
  ns.filter (fun n => decide (n.validity.effective ≤ d) && match n.validity.untilDate with
    | none => true | some u => decide (d < u))

/-- 시점 d 의 법체계가 서로 충돌하지 않는다. (`theorem` 으로 증명하거나 반례를 찾는 대상) -/
def ConsistentAt (ns : List VNorm) (d : Date) : Prop :=
  ∀ a ∈ inForceAt ns d, ∀ b ∈ inForceAt ns d, ¬ Conflict a.norm b.norm

/-- 부칙 경과규정 "이 법 시행 전에 … 한 경우에는 종전의 규정에 따른다":
`applyOld` 가 성립하는 사실관계에는 옛 판본 규범을, 아니면 새 판본을 적용. -/
structure Transitional where
  src      : Uid          -- 부칙 단위
  old      : Norm         -- 종전 규정 (옛 판본)
  new      : Norm         -- 개정 규정
  applyOld : Pred         -- 예) "시행일 전에 신청한 자"

def Transitional.effective (t : Transitional) : Norm :=
  { t.new with
    cond := fun w x => (t.applyOld w x ∧ t.old.cond w x) ∨ (¬ t.applyOld w x ∧ t.new.cond w x)
    act  := fun w x => (t.applyOld w x ∧ t.old.act w x) ∨ (¬ t.applyOld w x ∧ t.new.act w x) }

/-- 종전 규정이 적용되는 사실관계에서는 조건과 행위가 옛 판본 그대로이다. -/
theorem Transitional.effective_old (t : Transitional) {w : World} {x : Entity} (h : t.applyOld w x) :
    (t.effective.cond w x ↔ t.old.cond w x) ∧ (t.effective.act w x ↔ t.old.act w x) := by
  simp [Transitional.effective, h]

/-- 종전 규정이 적용되지 않는 사실관계에서는 개정 규정 그대로이다. -/
theorem Transitional.effective_new (t : Transitional) {w : World} {x : Entity} (h : ¬ t.applyOld w x) :
    (t.effective.cond w x ↔ t.new.cond w x) ∧ (t.effective.act w x ↔ t.new.act w x) := by
  simp [Transitional.effective, h]

/-! ## 2. 충돌 해소 -/

/-- 해소 규칙. 위에서부터 차례로 적용 (상위법 > 특별법 > 신법). -/
inductive Resolution where
  | superior  (winner : Uid)  -- 상위법 우선 (lex superior)
  | specialis (winner : Uid)  -- 특별법 우선 (lex specialis): 적용 범위가 더 좁은 쪽
  | posterior (winner : Uid)  -- 신법 우선 (lex posterior): 같은 위계·같은 범위면 나중 것
  | explicit  (winner : Uid)  -- 조문이 직접 정함 ("…에도 불구하고", "다른 법률에 특별한 규정이 있는 경우")
  | needsInterpretation       -- 규칙으로 안 풀림 → 판례·해석 필요 목록으로
  deriving Repr

/-- a 의 적용 범위가 b 보다 좁다 (a 가 특별법). -/
def MoreSpecific (a b : Norm) : Prop :=
  (∀ w x, a.applies w x → b.applies w x) ∧ ∃ w x, b.applies w x ∧ ¬ a.applies w x

/-- 해소 규칙이 옳게 적용되었다는 명제. Python 06_conflicts 가 고른 `Resolution` 을 이걸로 확인. -/
def Resolves (a b : VNorm) : Resolution → Prop
  | .superior w  => (w = a.norm.src ∧ a.norm.tier.rank < b.norm.tier.rank)
                  ∨ (w = b.norm.src ∧ b.norm.tier.rank < a.norm.tier.rank)
  | .specialis w => a.norm.tier = b.norm.tier ∧
                    ((w = a.norm.src ∧ MoreSpecific a.norm b.norm) ∨ (w = b.norm.src ∧ MoreSpecific b.norm a.norm))
  | .posterior w => a.norm.tier = b.norm.tier ∧
                    ((w = a.norm.src ∧ b.enacted < a.enacted) ∨ (w = b.norm.src ∧ a.enacted < b.enacted))
  | .explicit w  => (w = a.norm.src ∧ b.norm.src ∈ a.norm.overrides) ∨ (w = b.norm.src ∧ a.norm.src ∈ b.norm.overrides)
  | .needsInterpretation => True

/-- 위계가 같고 a 의 적용 범위가 b 보다 좁으면 "특별법 우선 (a)" 가 옳게 적용된 것이다. -/
theorem Resolves.specialis_of_moreSpecific {a b : VNorm} (hs : a.norm.tier = b.norm.tier)
    (hm : MoreSpecific a.norm b.norm) : Resolves a b (.specialis a.norm.src) :=
  ⟨hs, Or.inl ⟨rfl, hm⟩⟩

/-- 충돌의 구체적 반례 사실관계 (사람이 읽을 수 있게 이름을 붙여 둔다). -/
structure Counterexample where
  description : String     -- "개인정보처리자가 정보주체 동의 없이 … 한 경우"
  a           : Uid
  b           : Uid
  /-- Lean 에서 실제로 `Conflict` 를 보이는 증인 (있으면) -/
  witness     : Option (World × Entity) := none

/-! ## 3. 준용 -/

/-- "제N조는 X에 관하여 준용한다. 이 경우 'A'는 'B'로 본다" = 원 규범의 술어를 바꿔 끼운 새 규범. -/
structure Mutatis where
  src     : Uid          -- 준용 문구가 있는 단위
  base    : Norm         -- 준용되는 규범
  /-- 원문의 치환 목록 (A → B), 사람이 읽는 용 -/
  substitutions : List (String × String) := []
  /-- 술어 단위 치환 (형식화 결과) -/
  mapSubject : Pred → Pred := id
  mapCond    : Pred → Pred := id
  mapAct     : Pred → Pred := id
  /-- 준용하는 쪽의 적용 범위 (예: "외국인 등록에 관하여") -/
  scope   : Pred := fun _ _ => True

def Mutatis.toNorm (m : Mutatis) : Norm :=
  { m.base with
    src := m.src
    subject := m.mapSubject m.base.subject
    cond := fun w x => m.scope w x ∧ m.mapCond m.base.cond w x
    act := m.mapAct m.base.act }

/-- 준용한 규범의 조건은 준용하는 쪽의 적용 범위를 그대로 지닌다: 범위 밖에서는 조건이 성립하지 않는다. -/
theorem Mutatis.toNorm_scope (m : Mutatis) {w : World} {x : Entity} (h : m.toNorm.cond w x) : m.scope w x :=
  h.1

/-- 범위 안이고 치환된 조건이 성립하면 준용한 규범의 조건이 성립한다. -/
theorem Mutatis.toNorm_cond_of (m : Mutatis) {w : World} {x : Entity} (hs : m.scope w x)
    (hc : m.mapCond m.base.cond w x) : m.toNorm.cond w x :=
  ⟨hs, hc⟩

/-! ## 4. 간주 vs 추정 -/

set_option linter.unusedVariables false in
/-- 간주 ("~로 본다"): 반증을 허용하지 않는 법적 의제. 공리로 쓴다.
`src` 는 읽는 사람을 위한 출처 표시라서 정의 안에서는 쓰이지 않는다. -/
def Deeming (src : Uid) (p q : Pred) : Prop :=
  ∀ w x, p w x → q w x

/-- 추정 ("~로 추정한다"): 반대 사실이 증명되면(`rebut`) 깨진다. -/
structure Presumption where
  src   : Uid
  base  : Pred     -- 전제 사실
  concl : Pred     -- 추정되는 사실
  rebut : Pred     -- 반증 (opaque 로 두는 경우가 많음)

def Presumption.statement (p : Presumption) : Prop :=
  ∀ w x, p.base w x → ¬ p.rebut w x → p.concl w x

/-- 간주는 어떤 반증을 붙여도 추정보다 강하다: 간주가 성립하면 같은 전제·결론의 추정도 성립한다. -/
theorem Deeming.toPresumption {src : Uid} {p q : Pred} (h : Deeming src p q) (rebut : Pred) :
    (Presumption.mk src p q rebut).statement :=
  fun w x hb _ => h w x hb

/-- 간주는 반증을 묻지 않고 결론을 낸다 (반증이 성립해도 결론은 뒤집히지 않는다). -/
theorem Deeming.concludes_despite_rebuttal {src : Uid} {p q : Pred} (h : Deeming src p q) {w : World} {x : Entity}
    (hp : p w x) : q w x := h w x hp

/-- 전제 사실이 모두 반증되면 추정은 아무것도 말하지 않는다 (결론이 거짓이어도 추정 명제는 성립). -/
theorem Presumption.vacuous_when_rebutted (p : Presumption) (h : ∀ w x, p.base w x → p.rebut w x) :
    p.statement :=
  fun w x hb hr => absurd (h w x hb) hr

/-! ## 5. 예외 우선순위 (defeasible) -/

/-- 본문(0) < 단서(1) < 단서의 단서(2) … 숫자가 큰 규칙이 이긴다. -/
structure Defeasible where
  src      : Uid
  priority : Nat
  cond     : Pred
  /-- 결론: true = 해당 양태가 걸림, false = 걸리지 않음 -/
  holds    : Bool

/-- 조건이 성립하는 규칙 중 우선순위가 가장 높은 것의 결론이 b 이다. -/
def Defeasible.Outcome (rs : List Defeasible) (w : World) (x : Entity) (b : Bool) : Prop :=
  ∃ r ∈ rs, r.cond w x ∧ r.holds = b ∧ ∀ r' ∈ rs, r'.cond w x → r'.priority ≤ r.priority

/-- 조건이 성립하는 규칙 가운데 우선순위가 가장 높은 규칙 r 이 하나뿐이면 (나머지는 모두 더 낮으면) 결과는 r 의
결론이다. -/
theorem Defeasible.outcome_of_unique_top {rs : List Defeasible} {w : World} {x : Entity} {r : Defeasible}
    (hr : r ∈ rs) (hc : r.cond w x) (htop : ∀ r' ∈ rs, r'.cond w x → r' ≠ r → r'.priority < r.priority)
    {b : Bool} : Defeasible.Outcome rs w x b ↔ r.holds = b := by
  constructor
  · rintro ⟨r', hr', hc', hb, hmax⟩
    by_cases heq : r' = r
    · subst heq; exact hb
    · have h1 := htop r' hr' hc' heq
      have h2 := hmax r hr hc
      omega
  · intro hb
    refine ⟨r, hr, hc, hb, fun r' hr' hc' => ?_⟩
    by_cases heq : r' = r
    · subst heq; exact Nat.le_refl _
    · exact Nat.le_of_lt (htop r' hr' hc' heq)

/-- 단서가 걸리고 (조건이 성립하는 다른 규칙은 모두 단서보다 낮고) 결론이 본문과 다르면, 본문의 결론은 결과가
되지 못한다. 본문이 규칙 목록에 있다면 그 우선순위는 단서보다 낮다 (`htop`). -/
theorem Defeasible.proviso_overrides {rs : List Defeasible} {w : World} {x : Entity} {main prov : Defeasible}
    (hp : prov ∈ rs) (hc : prov.cond w x)
    (htop : ∀ r' ∈ rs, r'.cond w x → r' ≠ prov → r'.priority < prov.priority)
    (hdiff : main.holds ≠ prov.holds) : ¬ Defeasible.Outcome rs w x main.holds := fun h =>
  hdiff ((Defeasible.outcome_of_unique_top hp hc htop).1 h).symm

/-! ## 6. 위임 범위 -/

/-- 상위법의 위임 문구가 허용하는 범위. -/
structure DelegationScope where
  src        : Uid      -- 위임 문구 ("대통령령으로 정한다")
  instrument : String
  scope      : Pred     -- 위임된 사항의 범위

/-- 하위 규범이 위임 범위를 벗어남 (위임입법의 한계 위반 후보). -/
def UltraVires (d : DelegationScope) (lower : Norm) : Prop :=
  ∃ w x, lower.applies w x ∧ ¬ d.scope w x

/-- 증인: 하위 규범이 적용되는 사실관계 (w, x) 가 위임 범위 밖이면 위임 범위를 벗어난다. -/
theorem UltraVires.of_witness {d : DelegationScope} {lower : Norm} {w : World} {x : Entity}
    (h : lower.applies w x) (hs : ¬ d.scope w x) : UltraVires d lower := ⟨w, x, h, hs⟩

/-- 위임된 범위가 비어 있으면 하위 규범이 한 번이라도 적용되는 순간 위임 범위를 벗어난다. -/
theorem UltraVires.of_empty_scope {src : Uid} {instrument : String} {lower : Norm} {w : World} {x : Entity}
    (h : lower.applies w x) : UltraVires ⟨src, instrument, fun _ _ => False⟩ lower :=
  UltraVires.of_witness h id

/-! ## 7. 기간 계산 (민법 제155조~제161조) -/

inductive PeriodUnit where
  | day | week | month | year
  deriving Repr, DecidableEq

structure Period where
  src      : Uid
  amount   : Nat
  unit     : PeriodUnit
  /-- 초일 산입 여부 (기본 불산입, 민법 제157조. 0시부터 시작하면 산입) -/
  countFirstDay : Bool := false
  /-- "이내"(기간 안) / "까지"(특정 일까지) / "지체 없이"(OT.timely 로) -/
  phrase   : String := "이내"

/-- 달력: 기간의 말일 계산은 공휴일 표가 있어야 하므로 Lean 안에서 계산하지 않고 값으로 받는다
(Python `lawlean/graph/legal.py: deadline()`, 일 단위·주 단위의 계산 규칙은 `Foundation.Period.expiry`).
기간은 시작일보다 앞에서 끝나지 않는다는 조건은 달력이 갖춰야 할 성질로 필드에 둔다 (공리가 아니다). -/
structure Calendar where
  deadline    : Period → Date → Date
  deadline_ge : ∀ p start, start ≤ deadline p start

/-- 기간 안에 했다: 말일을 넘기지 않았다. -/
def WithinPeriod (cal : Calendar) (p : Period) (start done : Date) : Prop :=
  done ≤ cal.deadline p start

/-- 시작일 당일에 한 일은 어떤 기간 안에서도 기간 안이다. -/
theorem WithinPeriod.start_day (cal : Calendar) (p : Period) (start : Date) : WithinPeriod cal p start start :=
  cal.deadline_ge p start

/-! ## 8. 위헌·헌법불합치 -/

inductive CCKind where
  | unconstitutional          -- 단순위헌: 결정일부터 효력 상실 (형벌조항은 소급)
  | nonconforming (limit : Option Date)  -- 헌법불합치: 개선입법 시한까지 잠정 적용 또는 적용중지
  | limitedUnconstitutional   -- 한정위헌: 특정 해석 부분만 무효
  | limitedConstitutional     -- 한정합헌
  deriving Repr

/-- 효력이 언제부터 없어지는가. 날짜는 yyyymmdd 이므로 "다음 날" 은 `d < t` 로 쓴다. -/
inductive VoidFrom where
  | never                -- 이 결정만으로는 효력을 잃지 않는다
  | origin               -- 소급에 한계가 없다: 처음부터 효력이 없었던 것으로 본다
  | onDay (d : Date)     -- d 일부터 (d 일 포함)
  | dayAfter (d : Date)  -- d 일의 다음 날부터 (d 일은 포함하지 않는다)
  deriving Repr

/-- 날짜 t 에 효력이 없는가. -/
def VoidFrom.holdsOn : VoidFrom → Date → Prop
  | .never, _       => False
  | .origin, _      => True
  | .onDay d, t     => d ≤ t
  | .dayAfter d, t  => d < t

structure CCDecision where
  caseNo   : String   -- "2012헌바105"
  decided  : Date
  target   : Uid      -- 대상 조문 (판본 포함 가능)
  kind     : CCKind
  /-- 한정위헌·한정합헌의 해석 부분 (원문) -/
  part     : String := ""
  /-- 형벌에 관한 법률 또는 조항인가 (헌법재판소법 제47조제2항 단서). 사실 판단이라서 기록하는 쪽이 정한다. -/
  penal    : Bool := false
  /-- 같은 조항을 합헌으로 결정한 가장 최근의 종전 결정일 (있으면). -/
  lastUpheld : Option Date := none

/-- 기록이 앞뒤가 맞는다: 종전 합헌 결정은 이번 결정보다 앞선다. -/
def CCDecision.WellFormed (c : CCDecision) : Prop :=
  ∀ d, c.lastUpheld = some d → d < c.decided

/-- 위헌으로 결정된 것 (조항 전체 또는 한정위헌의 해석 부분) 이 효력을 잃는 시점.
* 일반 조항: 결정이 있는 날부터 (헌법재판소법 제47조제2항 본문).
* 형벌 조항: 소급 (같은 항 단서). 종전에 합헌으로 결정한 사건이 있으면 그 결정일의 다음 날부터, 없으면 처음부터.
  주의: 종전 합헌 결정의 다음 날로 소급을 끊는 규칙은 고정된 시점(`430ea6e8`)의 제47조 본문에 쓰여 있지 않다
  (같은 조 제3항은 재심 청구 규정이다). 이 규칙은 헌법재판소의 실무에서 온 것이라서, 여기서는 도출하지 않고
  `lastUpheld` 를 입력으로 받는다.
* 헌법불합치: 개선입법 시한이 있으면 그 날부터 효력을 잃는다. 시한이 없는 경우 (적용 중지·잠정 적용 주문의 내용)
  와 한정합헌은 모형화하지 않는다 (`never`). -/
def CCDecision.dating (c : CCDecision) : VoidFrom :=
  match c.kind with
  | .unconstitutional | .limitedUnconstitutional =>
      if c.penal then
        (match c.lastUpheld with
          | some d => .dayAfter d
          | none   => .origin)
      else .onDay c.decided
  | .nonconforming (some u) => .onDay u
  | .nonconforming none => .never
  | .limitedConstitutional => .never

/-- 조항 전체가 효력을 잃는 시점. 한정위헌·한정합헌은 해석 부분만 효력을 잃으므로 조항 전체는 `never` 이다.
어떤 사실이 그 해석 부분에 드는지는 `part` 의 원문 해석이라서 여기서 판단하지 않는다 (`partVoidFrom` 은 시점만 준다). -/
def CCDecision.voidFrom (c : CCDecision) : VoidFrom :=
  match c.kind with
  | .limitedUnconstitutional | .limitedConstitutional => .never
  | _ => c.dating

/-- 한정위헌에서 `part` 로 적은 해석 부분이 효력을 잃는 시점. -/
def CCDecision.partVoidFrom (c : CCDecision) : VoidFrom :=
  match c.kind with
  | .limitedUnconstitutional => c.dating
  | _ => .never

/-- 일반 조항의 단순위헌: 결정일에 효력을 잃고 그 전날에는 아직 있다. -/
theorem CCDecision.plain_void_from_decision {c : CCDecision} (hk : c.kind = .unconstitutional)
    (hp : c.penal = false) {t : Date} : c.voidFrom.holdsOn t ↔ c.decided ≤ t := by
  simp [CCDecision.voidFrom, CCDecision.dating, hk, hp, VoidFrom.holdsOn]

/-- 형벌 조항의 단순위헌에 종전 합헌 결정이 없으면 어느 날짜에도 효력이 없다 (처음부터). -/
theorem CCDecision.penal_void_always {c : CCDecision} (hk : c.kind = .unconstitutional) (hp : c.penal = true)
    (hl : c.lastUpheld = none) (t : Date) : c.voidFrom.holdsOn t := by
  simp [CCDecision.voidFrom, CCDecision.dating, hk, hp, hl, VoidFrom.holdsOn]

/-- 형벌 조항의 단순위헌에 종전 합헌 결정일 d 가 있으면 d 일까지는 효력이 있고 다음 날부터 없다. -/
theorem CCDecision.penal_void_after_upheld {c : CCDecision} (hk : c.kind = .unconstitutional)
    (hp : c.penal = true) {d : Date} (hl : c.lastUpheld = some d) (t : Date) :
    c.voidFrom.holdsOn t ↔ d < t := by
  simp [CCDecision.voidFrom, CCDecision.dating, hk, hp, hl, VoidFrom.holdsOn]

/-- 형벌 조항은 결정일 전의 날짜에도 효력이 없을 수 있다 (소급): 종전 합헌 결정일 d 와 결정일 사이의 날짜 t 에서
형벌 조항은 효력이 없고, 같은 결정이 일반 조항이었다면 그 날짜에는 아직 효력이 있다. -/
theorem CCDecision.penal_retroactive {c : CCDecision} (hk : c.kind = .unconstitutional)
    (hp : c.penal = true) {d : Date} (hl : c.lastUpheld = some d) {t : Date} (h1 : d < t) (h2 : t < c.decided) :
    c.voidFrom.holdsOn t ∧ ¬ (CCDecision.mk c.caseNo c.decided c.target c.kind c.part false none).voidFrom.holdsOn t := by
  refine ⟨(CCDecision.penal_void_after_upheld hk hp hl t).2 h1, ?_⟩
  simp [CCDecision.voidFrom, CCDecision.dating, hk, VoidFrom.holdsOn]
  omega

/-- 한정위헌은 조항 전체의 효력을 없애지 않는다. -/
theorem CCDecision.limited_keeps_provision {c : CCDecision} (hk : c.kind = .limitedUnconstitutional) (t : Date) :
    ¬ c.voidFrom.holdsOn t := by
  simp [CCDecision.voidFrom, hk, VoidFrom.holdsOn]

/-! ## 9. 일반원칙 단서 -/

/-- 형식화 결론은 신의성실(민법 제2조)·권리남용금지·비례원칙 등 일반원칙에 의해 개별 사건에서
달라질 수 있다. 결론 명제에 이 단서를 붙여 "형식적 결론"임을 표시한다. -/
structure GeneralPrincipleCaveat where
  principles : List String := ["신의성실", "권리남용금지", "비례원칙", "신뢰보호"]

/-! ## 10. 반대해석 (contrary reading) — off by default -/

/-- A statute states `p → q` ("p 인 경우에는 q 할 수 있다"). The contrary reading adds `¬p → ¬q`. It is not a rule
of logic and is often wrong (other provisions may grant `q`), so nothing in this library assumes it: a theorem
that needs it takes a `ContraReading` as an explicit hypothesis. -/
def ContraReading {α : Sort _} (p q : α → Prop) : Prop := ∀ a, ¬ p a → ¬ q a

namespace ContraReading
variable {α : Sort _} {p q : α → Prop}

/-- With the contrary reading, `q` holds only where `p` does (classical logic). -/
theorem only_if (h : ContraReading p q) {a : α} (hq : q a) : p a :=
  Classical.byContradiction fun hp => h a hp hq

/-- The stated rule together with its contrary reading is an equivalence. -/
theorem iff_of (rule : ∀ a, p a → q a) (h : ContraReading p q) (a : α) : p a ↔ q a :=
  ⟨rule a, h.only_if⟩

end ContraReading

/-! ## 11. Conflict candidates: definitions of the same word, and outcome records

`06_conflicts` reports two kinds of candidates that need different checks in Lean.

* Two **norms** that may clash: prove `Resolves a b r` for a resolution, or show `Conflict` on a named fact
  pattern (a `Counterexample` whose `witness` is filled).
* Two **definitions** of the same word in different laws ("이 법에서 사용하는 용어의 뜻은 …"). A definition is
  not a norm, so `Conflict` does not apply. Each definition reaches only the law that states it; two definitions
  of different laws never govern the same provision (`DefinitionsSeparate`). Nothing has to give way, so the
  candidate is closed without a `Resolution`.

`CandidateRecord` keeps the outcome of one candidate next to the names of the theorems that prove it. -/

/-- A defined word with the reach of its definition. `law` is the law the definition speaks for: "이 법에서"
gives the defining law itself. `meaning` is the formalized definition. -/
structure ScopedDefinition where
  src     : Uid
  word    : String
  law     : Uid
  meaning : Pred

/-- The definition gives the meaning of its word in the provisions of law `l`. -/
def ScopedDefinition.governs (d : ScopedDefinition) (l : Uid) : Prop := d.law = l

/-- No provision is governed by both definitions. -/
def DefinitionsSeparate (a b : ScopedDefinition) : Prop :=
  ∀ l : Uid, ¬ (a.governs l ∧ b.governs l)

/-- Definitions of two different laws are separate. -/
theorem DefinitionsSeparate.of_law_ne {a b : ScopedDefinition} (h : a.law ≠ b.law) : DefinitionsSeparate a b :=
  fun _ ⟨ha, hb⟩ => h (ha.trans hb.symm)

/-- How a candidate was closed in Lean. -/
inductive CandidateOutcome where
  /-- `Resolves a b r` is proved for this resolution -/
  | resolved (r : Resolution)
  /-- two definitions that never govern the same provision (`DefinitionsSeparate` is proved) -/
  | separateDefinitions
  /-- not proved; the reason says what is missing -/
  | unproved (reason : String)
  deriving Repr

/-- The outcome of one conflict candidate. `run` is the run directory of the detector output; `counterexample`
is true when `Conflict` is proved on a named fact pattern (for the provisions as written, or as read without
the clause that resolves them, as `note` says). `theorems` are the Lean names of the proofs. -/
structure CandidateRecord where
  id             : String
  run            : String
  a              : Uid
  b              : Uid
  outcome        : CandidateOutcome
  counterexample : Bool := false
  theorems       : List String := []
  note           : String := ""
  deriving Repr

end Lawlean
