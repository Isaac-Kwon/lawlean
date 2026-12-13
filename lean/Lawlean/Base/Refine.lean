-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Base.Refine — law-scoped redefinitions of base terms (lex specialis)

The base layer (`Lawlean.Base.*`, generated from `vocab/base_terms.txt`) declares each core term of the six
foundational codes once. Every other law imports and reuses those symbols.

When a law redefines a word ("이 법에서 X란 …을 말한다", "…는 X로 본다", "X에는 …를 포함한다"), the new
meaning is **not** a fresh unrelated symbol. It is a `Refinement` of the base concept, scoped to that law (or
to one article/paragraph), with a mode that says how the two relate:

| mode       | statute pattern (한국어)                          | relation                           |
|------------|---------------------------------------------------|------------------------------------|
| `narrows`  | "X란 …하는 Y를 말한다" (Y = base genus)            | here ⊆ base                        |
| `widens`   | "X에는 …를 포함한다"                               | base ⊆ here                        |
| `deems`    | "…는 X로 본다" (간주)                              | base ⊆ here, extra cases by fiat   |
| `same`     | restates the general meaning                      | here = base                        |
| `replaces` | same word, different concept (동음이의 / 전면 재정의) | no inclusion assumed               |

`resolve` gives the meaning of a word at a citing unit `ctx`: the in-scope refinement with the longest
(most specific) scope wins, otherwise the base meaning. This is lex specialis made structural: the scope
prefix is the "special" law, the base is the general one. Coherence (`Refinement.coherent`) is a
proposition to assume or prove, never an axiom.

기초 개념의 법령별 재정의. "이 법에서 X란"은 새 기호가 아니라 기초 개념의 세분(narrows)·확장(widens)·간주(deems)·
대체(replaces)로 적고, 적용 범위(법령/조/항 UID 접두어)가 가장 좁은 것이 이긴다 (특별법 우선).
-/

namespace Lawlean.Base

inductive RefineMode where
  | narrows
  | widens
  | deems
  | same
  | replaces
  deriving Repr, DecidableEq

/-- `scope` matches `ctx` when it is the same unit or an ancestor ("L011357" ⊒ "L011357.A15.P1"). -/
def scopeMatch (scope ctx : Uid) : Bool :=
  ctx == scope || (scope ++ ".").isPrefixOf ctx

/-- A law-scoped meaning of a base term. `σ = Entity` for one-place terms, `Entity × Entity` for relations. -/
structure Refinement (σ : Type) where
  /-- the word as written (한국어 용어) -/
  term  : String
  /-- unit holding the definition, e.g. "L001872.A2.P1.I2" -/
  src   : Uid
  /-- where the definition applies: a law uid ("이 법에서") or a unit uid ("이 조에서", "제1항에서") -/
  scope : Uid
  mode  : RefineMode
  base  : World → σ → Prop
  here  : World → σ → Prop

abbrev RefinementP := Refinement Entity
abbrev RefinementR := Refinement (Entity × Entity)

/-- view a base relation as a predicate on pairs, to refine it -/
def uncurryRel (r : Rel) : World → Entity × Entity → Prop := fun w p => r w p.1 p.2

namespace Refinement
variable {σ : Type}

def inScope (r : Refinement σ) (ctx : Uid) : Bool := scopeMatch r.scope ctx

/-- what the mode claims about the two meanings -/
def coherent (r : Refinement σ) : Prop :=
  match r.mode with
  | .narrows  => ∀ w x, r.here w x → r.base w x
  | .widens   => ∀ w x, r.base w x → r.here w x
  | .deems    => ∀ w x, r.base w x → r.here w x
  | .same     => ∀ w x, r.here w x ↔ r.base w x
  | .replaces => True

theorem narrows_sub (r : Refinement σ) (h : r.coherent) (hm : r.mode = .narrows) :
    ∀ w x, r.here w x → r.base w x := by
  intro w x hx
  have h' := h
  simp only [coherent, hm] at h'
  exact h' w x hx

end Refinement

/-- the in-scope refinement with the longest scope (most specific) -/
def mostSpecific {σ : Type} (rs : List (Refinement σ)) (ctx : Uid) : Option (Refinement σ) :=
  rs.foldl (fun acc r =>
    if r.inScope ctx then
      match acc with
      | none   => some r
      | some a => if a.scope.length < r.scope.length then some r else some a
    else acc) none

/-- meaning of a word at unit `ctx`: special (scoped) definition first, else the base concept -/
def resolve {σ : Type} (base : World → σ → Prop) (rs : List (Refinement σ)) (ctx : Uid) : World → σ → Prop :=
  match mostSpecific rs ctx with
  | some r => r.here
  | none   => base

end Lawlean.Base
