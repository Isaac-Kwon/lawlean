-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Foundation.Effect — what follows from breaking a norm (`EffectKind`, three families)

A duty or prohibition is not only backed by punishment. Many norms work through the validity of an act or
through a procedure:

| family (`EffectKind`) | typical effects (`Effect`)                                             | source examples |
|---|---|---|
| `sanction`   | criminal penalty, administrative fine (과태료), sanctioning disposition (과징금, 영업정지 …) | 형법 제41조; 질서위반행위규제법 제2조제1호; 행정기본법 제2조제5호, 제28조제1항 |
| `civil`      | void, voidable, not opposable to a third party, no effect against the principal, damages | 민법 제103조, 제5조제2항, 제107조제2항, 제130조, 제750조 |
| `procedural` | dismissal of a suit, evidence excluded, procedure defective, time limit lost             | 민사소송법 제219조; 형사소송법 제308조의2 |

Why it matters: a check such as "a duty without a sanction" (defect N1, `lawlean/lean/defects.py`) is only a
review candidate when the duty has no consequence of *any* family. `Consequence` records which effect a
provision attaches to which norms, and `consequenceKinds` lists the families for one norm.

Classification of an effect into a family is fixed here by definition (`Effect.kind`). Whether a given
statute's consequence *is* one of these effects (for example: does breaking a prohibition void the contract,
or is it a mere regulatory rule?) is a question about that statute and is not decided here: it belongs to the
formalisation of that statute, as a named assumption when contested (see `Lawlean.CivilAct`).
-/

namespace Lawlean.Foundation

/-- The three families of legal consequence. -/
inductive EffectKind where
  /-- punitive: imposed on the actor because of the breach -/
  | sanction
  /-- private-law: the act or the legal relation changes (validity, opposability, liability) -/
  | civil
  /-- inside a judicial or administrative procedure: the step, the evidence or the decision fails -/
  | procedural
  deriving Repr, DecidableEq

/-- Individual legal effects. Each belongs to exactly one family (`Effect.kind`). -/
inductive Effect where
  /-- 형벌: 사형, 징역, 금고, 자격상실, 자격정지, 벌금, 구류, 과료, 몰수 (형법 제41조) -/
  | criminalPenalty
  /-- 과태료 for a 질서위반행위 (질서위반행위규제법 제2조제1호) -/
  | administrativeFine
  /-- 제재처분: a disposition that imposes a duty or limits rights for a breach, e.g. 과징금
  (행정기본법 제2조제5호, 제28조제1항) -/
  | sanctionDisposition
  /-- 무효: no effect from the start (민법 제103조) -/
  | void
  /-- 취소할 수 있음: valid until rescinded, then void from the start (민법 제5조제2항, 제141조) -/
  | voidable
  /-- 대항하지 못함: the effect cannot be asserted against a third party in good faith (민법 제107조제2항) -/
  | notOpposable
  /-- 본인에 대하여 효력이 없음 until ratified (민법 제130조) -/
  | noEffectOnPrincipal
  /-- 손해배상 책임 (민법 제750조) -/
  | damages
  /-- 소 각하 (민사소송법 제219조) -/
  | dismissal
  /-- 증거로 할 수 없음 (형사소송법 제308조의2) -/
  | evidenceExcluded
  /-- 절차상 하자: an administrative decision taken without a required step is defective -/
  | proceduralDefect
  /-- 기간 도과로 인한 실권: a procedural act is no longer possible -/
  | timeBarred
  deriving Repr, DecidableEq

/-- The family of each effect. -/
def Effect.kind : Effect → EffectKind
  | .criminalPenalty | .administrativeFine | .sanctionDisposition => .sanction
  | .void | .voidable | .notOpposable | .noEffectOnPrincipal | .damages => .civil
  | .dismissal | .evidenceExcluded | .proceduralDefect | .timeBarred => .procedural

/-- Every effect value, for exhaustive checks. -/
def Effect.all : List Effect :=
  [.criminalPenalty, .administrativeFine, .sanctionDisposition, .void, .voidable, .notOpposable,
   .noEffectOnPrincipal, .damages, .dismissal, .evidenceExcluded, .proceduralDefect, .timeBarred]

theorem Effect.mem_all (e : Effect) : e ∈ Effect.all := by
  cases e <;> simp [Effect.all]

/-- Every family has at least one effect (the classification is not degenerate). -/
theorem EffectKind.inhabited (k : EffectKind) : ∃ e : Effect, e.kind = k := by
  cases k
  · exact ⟨.criminalPenalty, rfl⟩
  · exact ⟨.void, rfl⟩
  · exact ⟨.dismissal, rfl⟩

/-- A provision that attaches an effect to the breach of some norms
(e.g. 형사소송법 제308조의2 attaches `evidenceExcluded` to collection outside due process). -/
structure Consequence where
  /-- the provision stating the consequence -/
  src         : Uid
  effect      : Effect
  /-- norms whose breach triggers it -/
  forBreachOf : List Uid
  deriving Repr

/-- Families of the consequences attached to norm `n` (with repetitions). -/
def consequenceKinds (cs : List Consequence) (n : Uid) : List EffectKind :=
  (cs.filter (fun c => c.forBreachOf.contains n)).map (·.effect.kind)

/-- `n` is backed by a consequence of family `k`. -/
def BackedBy (cs : List Consequence) (n : Uid) (k : EffectKind) : Prop :=
  ∃ c ∈ cs, n ∈ c.forBreachOf ∧ c.effect.kind = k

/-- `n` has no consequence of any family: the only situation in which "duty without consequence" is a
review candidate. Having no *sanction* alone is not enough. -/
def Unbacked (cs : List Consequence) (n : Uid) : Prop :=
  ∀ k, ¬ BackedBy cs n k

theorem backedBy_iff_mem_kinds (cs : List Consequence) (n : Uid) (k : EffectKind) :
    BackedBy cs n k ↔ k ∈ consequenceKinds cs n := by
  simp only [BackedBy, consequenceKinds, List.mem_map, List.mem_filter, List.contains_iff_mem]
  constructor
  · rintro ⟨c, hc, hn, hk⟩; exact ⟨c, ⟨hc, by simpa using hn⟩, hk⟩
  · rintro ⟨c, ⟨hc, hn⟩, hk⟩; exact ⟨c, hc, by simpa using hn, hk⟩

/-- A norm backed only by a civil or procedural effect is not unbacked, although it has no sanction. -/
theorem not_unbacked_of_backed {cs : List Consequence} {n : Uid} {k : EffectKind}
    (h : BackedBy cs n k) : ¬ Unbacked cs n :=
  fun hu => hu k h

end Lawlean.Foundation
