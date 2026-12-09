/-!
# Lawlean.Core — 한국 법령 형식화 공통 어휘 (v0)

⚠ 이 파일은 아직 Lean 컴파일러로 검증하지 않은 초안이다 (작성 환경에 Lean 미설치).
   `lake build` 로 먼저 확인할 것.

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

/-- 규범 하나. `cond` 가 성립하고 `exc` 가 성립하지 않을 때 `subject` 에게 `act` 에 관한 양태가 걸린다. -/
structure Norm where
  src        : Uid
  kind       : Modality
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
  n.subject w x ∧ n.cond w x ∧ ¬ n.exc w x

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

end Lawlean
