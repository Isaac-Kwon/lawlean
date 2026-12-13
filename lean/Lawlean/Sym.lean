-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core
import Lawlean.Quantity

/-!
# Lawlean.Sym — target of the symbolic IR (sym/SPEC.md)

Builds with Lean v4.36.0 (`lake build`, 18 jobs, 1c4085a).

The symbolic IR states each norm as formulas over *declared* symbols, so Lean follows mechanically.
This file adds what Core.lean lacked for that:

* `NormB κ` — a norm whose subject/cond/act share bound variables (`κ` = tuple of the addressee and the
  variables the condition introduces, e.g. `(x, i, k, a)` = 처리자, 개인정보, 유출 사건, 인지 사건).
* three exception kinds: `exempt` (norm-level 면제), `alt` (대체 이행, e.g. 제34조① 단서 "통지를 갈음하는 조치"),
  and condition-level carve-outs, which need no field because they sit inside `cond` as `¬ …`.
* `unlicensed` — doing what a permission norm permits *without* its grounds ("제15조제1항을 위반하여 처리").
* thematic roles shared by every law (행위자·상대방·대상·내용) over event entities (neo-Davidsonian).
* `SanctionB` (trigger formula + cap) and `Deeming` with an explicit scope.
-/

namespace Lawlean
namespace Sym

/-! ## shared thematic roles (all laws). An act is an event entity `e`; `알림 e`, `수집 e` … are Preds. -/
opaque «행위자» : World → Entity → Entity → Prop   -- 행위자 e x : x 가 e 를 한다
opaque «상대방» : World → Entity → Entity → Prop   -- 상대방 e y : e 가 y 에게 향한다 (통지·제공·동의의 상대)
opaque «대상» : World → Entity → Entity → Prop     -- 대상 e o : e 가 o 에 대해 행해진다 (처리·수집되는 정보 등)
opaque «내용» : World → Entity → Entity → Prop     -- 내용 e c : e 가 전하는 내용 (알리는 사항)

/-! ASCII aliases of the roles, used by the `pure` Lean version (lawlean/leangen/emit.py) -/
abbrev Actor := «행위자»
abbrev Recipient := «상대방»
abbrev Object := «대상»
abbrev Content := «내용»

/-! ## open texture with arity (Core.OT only has 1-place) -/
opaque evaluative2 (phrase : String) (at_ : Uid) : World → Entity → Entity → Prop
/-- days between two events (from the facts) -/
opaque gap : World → Entity → Entity → Nat
/-- "지체 없이" 등: 사건 a 에서 사건 e 까지의 간격이 조문별 임계값 이하 -/
def timely (phrase : String) (at_ : Uid) : World → Entity → Entity → Prop :=
  fun w a e => gap w a e ≤ OT.threshold phrase at_

/-! ## norms with bound variables -/
structure NormB (κ : Type) where
  src       : Uid
  kind      : Modality
  subject   : World → κ → Prop
  cond      : World → κ → Prop
  act       : World → κ → Prop
  /-- 면제: 성립하면 규범이 걸리지 않는다 -/
  exempt    : World → κ → Prop := fun _ _ => False
  /-- 대체 이행: act 대신 이것을 해도 의무를 다한 것 -/
  alt       : World → κ → Prop := fun _ _ => False
  overrides : List Uid := []

namespace NormB
variable {κ : Type}

def applies (n : NormB κ) (w : World) (k : κ) : Prop :=
  n.subject w k ∧ n.cond w k ∧ ¬ n.exempt w k

def fulfilled (n : NormB κ) (w : World) (k : κ) : Prop :=
  n.act w k ∨ n.alt w k

def violatedBy (n : NormB κ) (w : World) (k : κ) : Prop :=
  match n.kind with
  | .obligation  => n.applies w k ∧ ¬ n.fulfilled w k
  | .prohibition => n.applies w k ∧ n.act w k
  | _            => False

/-- 허용 규범의 근거 없이 그 행위를 함 (예: 제15조제1항을 위반하여 개인정보를 처리) -/
def unlicensed (n : NormB κ) (w : World) (k : κ) : Prop :=
  n.subject w k ∧ n.act w k ∧ ¬ (n.cond w k ∧ ¬ n.exempt w k)

def licenses (n : NormB κ) (w : World) (k : κ) : Prop :=
  (n.kind = .permission ∨ n.kind = .power ∨ n.kind = .right) ∧ n.applies w k ∧ n.act w k

end NormB

/-! ## sanctions: trigger formula (refers to `violatedBy` / `unlicensed` of the norms it punishes) + cap -/
structure SanctionB where
  src      : Uid
  /-- "과징금" | "과태료" | "형벌" -/
  sort     : String
  /-- 부과 주체 (형벌이면 법원) -/
  imposer  : String
  /-- 반드시 부과(true, "부과한다") / 재량(false, "부과할 수 있다") -/
  mandatory : Bool
  subject  : Pred
  trigger  : Pred
  /-- 상한 (원): capOk w x m ↔ 금액 m 이 상한 안 -/
  capOk    : World → Entity → Nat → Prop
  violates : List Uid := []
  /-- 법정형·상한 as typed values with the sanction word (`("벌금", .bound .le (.money 30000000))`,
  `("징역", .bound .le (.period { years := 3 }))`), read by rule from the statute text (N1.1) -/
  ceilings : List (String × Quantity.Value) := []

/-! ## deeming with scope ("벌칙을 적용할 때에는 공무원으로 본다") -/
structure Deeming where
  src           : Uid
  who           : Pred
  /-- 범위: 이 조문들(접두어 일치)을 적용할 때만 -/
  scopeUids     : List Uid := []
  /-- 범위: 모든 법률의 형벌 조문 (role = sanction_criminal) -/
  scopeAllPenal : Bool := false

def Deeming.inScope (d : Deeming) (ctx : Uid) (ctxPenal : Bool) : Bool :=
  (d.scopeAllPenal && ctxPenal) || d.scopeUids.any (fun s => s == ctx || (s ++ ".").isPrefixOf ctx)

/-- 조문 ctx 를 적용할 때 술어 p (예: 공무원) 를 간주 대상까지 넓힌다 -/
def Deeming.extend (d : Deeming) (ctx : Uid) (ctxPenal : Bool) (p : Pred) : Pred :=
  fun w x => p w x ∨ (d.inScope ctx ctxPenal = true ∧ d.who w x)

end Sym
end Lawlean
