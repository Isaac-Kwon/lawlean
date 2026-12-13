-- SPDX-License-Identifier: Apache-2.0
-- law: 개인정보 보호법 (L011357, MST 289415) — corpus: legalize-kr @ 430ea6e8 (pinned 2026-12-09)
import Lawlean.PIPA.Registry
import Lawlean.PIPA.Source

/-!
# Lawlean.PIPA.Checks — hand-written theorems over the generated formalization

Written by hand (not generated). Each theorem checks one structural claim the IR makes about the Act:
that an override ("…에도 불구하고", a proviso) really blocks the overridden norm, that a sanction is
triggered only by a breach of the norm it cites, that a scope exclusion keeps a norm from applying, and
that the statutory ranges are recorded as the text states them. No `sorry`, no `axiom`.
-/

namespace Lawlean.PIPA.Checks
open Lawlean Lawlean.Sym Lawlean.Foundation Lawlean.PIPA

/-! ## 제6조 — subsidiarity (reuses `Foundation.LawScopeFilter`) -/

/-- The Act yields to special provisions of other statutes (제6조제1항). -/
def scopeFilter : LawScopeFilter :=
  { law := lawUid, subsidiary := some Src.A6.P1 }

/-- Where another statute has a special provision on the matter, the Act does not reach it. -/
theorem a6_special_not_reached (n : Norm) (w : World) (m : Entity) (h : A6.P1.special w m) :
    ¬ scopeFilter.Reaches (fun w m => A6.P1.special w m) n w m :=
  fun ⟨_, hs⟩ => hs rfl h

/-- 제6조제1항 as a restriction of a bound norm: 제15조제1항 (collection), limited to matters the Act
reaches, does not apply to a collection governed by a special provision of another statute. -/
def A15.P1.collect.scoped : Sym.NormB (Entity × Entity × Entity) :=
  NormB.restrictTo A15.P1.collect (fun w k => A6.P1.reach w k.2.2)

theorem a6_blocks_a15_collect (w : World) (x i c : Entity) (h : A6.P1.special w c) :
    ¬ A15.P1.collect.scoped.applies w (x, i, c) :=
  NormB.restrictTo_not_applies _ _ (fun hr => hr h)

/-! ## 제58조 — scope exclusion of 제3장–제8장 -/

/-- 제15조제1항 restricted by 제58조제1항: information used for national-security analysis or by the
press, religious bodies and parties for their own purposes is outside 제3장–제8장. -/
def A15.P1.collect.a58 : Sym.NormB (Entity × Entity × Entity) :=
  NormB.restrictTo A15.P1.collect (fun w k => ¬ A58.P1.excluded w k.2.1)

theorem a58_excludes_a15_collect (w : World) (x i c : Entity) (h : A58.P1.excluded w i) :
    ¬ A15.P1.collect.a58.applies w (x, i, c) :=
  NormB.restrictTo_not_applies _ _ (fun hr => hr h)

/-- The duties of 제58조제4항 bind exactly where the exclusion of 제1항 operates. -/
theorem a58_p4_needs_exclusion (w : World) (x i e : Entity) (h : A58.P4.minimal.applies w (x, i, e)) :
    A58.P1.excluded w i :=
  h.2.1.1

/-! ## Overrides inside the Act -/

/-- 제18조제2항 ("제1항에도 불구하고"): where a ground of 제2항 holds, the prohibition of 제1항 on use
beyond the purpose does not apply. -/
theorem a18_p2_blocks_p1_use (w : World) (x i e : Entity) (h : A18.P2.ground w x i e) :
    ¬ A18.P1.use.applies w (x, i, e) :=
  fun ⟨_, _, he⟩ => he (Or.inr h)

/-- The same for provision to third parties. -/
theorem a18_p2_blocks_p1_provide (w : World) (x i z g : Entity) (h : A18.P2.ground w x i g) :
    ¬ A18.P1.provide.applies w (x, i, z, g) := by
  intro ⟨_, _, he⟩
  exact he (by unfold A18.P1.provide; simp only; exact Or.inr h)

/-- 제64조의2제11항 and 제12항: in the case of 제12항 (a fine re-imposed after a court annulment), the
interest rule of 제11항 gives way. -/
theorem a64_2_p12_blocks_p11 (w : World) (b x g : Entity) (h : A64_2.P12.case w b x g) :
    ¬ A64_2.P11.applies w (b, x, g) :=
  fun ⟨_, _, he⟩ => he h

/-- 제60조 proviso: a special provision of another statute lifts the duty of secrecy. -/
theorem a60_proviso (w : World) (x s a : Entity) (h : A60.exempt w (x, s, a)) :
    ¬ A60.applies w (x, s, a) :=
  fun ⟨_, _, he⟩ => he h

/-! ## Sanctions are triggered by the norms they cite -/

/-- 제71조제4호: a 민감정보 offence is a breach of 제23조제1항. -/
theorem a71_i4_breach (w : World) (x : Entity) (h : A71.I4.trigger w x) :
    ∃ i e, A23.P1.violatedBy w (x, i, e) :=
  h

/-- 제64조의2제1항제9호: the leak 과징금 requires a breach of 제29조 (the proviso "조치를 다한 경우"). -/
theorem a64_2_i9_breach (w : World) (x : Entity) (h : A64_2.P1.I9.trigger w x) :
    ∃ i, A29.violatedBy w (x, i) := by
  obtain ⟨i, _, _, _, _, _, _, hv⟩ := h
  exact ⟨i, hv⟩

/-- 제64조의2제2항제3호 aggravates 제1항제9호: its trigger contains the base trigger. -/
theorem a64_2_p2_i3_aggravates (w : World) (x : Entity) (h : A64_2.P2.I3.trigger w x) :
    A64_2.P1.I9.trigger w x :=
  h.1

/-- 제75조제2항제27호: the fine for not following a corrective order is a breach of the implied duty to
obey (제64조제1항); an accepted 시정권고 counts as such an order (deeming `A63_2.P4`). -/
theorem a75_p2_i27_breach (w : World) (x : Entity) (h : A75.P2.I27.trigger w x) :
    ∃ o, A64.P1.obey.violatedBy w (x, o) :=
  h

/-- 제74조제1항 (양벌규정): the entity's fine presupposes an offence of 제70조 by its agent. -/
theorem a74_p1_needs_offence (w : World) (x : Entity) (h : A74.P1.trigger w x) :
    ∃ p, A70.I1.trigger w p ∨ A70.I2.trigger w p := by
  obtain ⟨p, _, _, _, _, ho, _⟩ := h
  exact ⟨p, ho⟩

/-- 제74조 proviso: an entity that took due care and supervision is not fined. -/
theorem a74_p1_due_care (w : World) (x : Entity)
    (hc : ∀ u, A74.care w x u) : ¬ A74.P1.trigger w x := by
  intro ⟨_, u, _, _, _, _, hn⟩
  exact hn (hc u)

/-! ## Statutory ranges (as the text states them) -/

theorem a70_range : A70.I1.penalty.prisonYears = some 10 ∧ A70.I1.penalty.fineWon = some 100000000 :=
  ⟨rfl, rfl⟩
theorem a71_range : A71.I1.penalty.prisonYears = some 5 ∧ A71.I1.penalty.fineWon = some 50000000 :=
  ⟨rfl, rfl⟩
theorem a72_range : A72.I1.penalty.prisonYears = some 3 ∧ A72.I1.penalty.fineWon = some 30000000 :=
  ⟨rfl, rfl⟩
theorem a73_range : A73.P1.I1.penalty.prisonYears = some 2 ∧ A73.P1.I1.penalty.fineWon = some 20000000 :=
  ⟨rfl, rfl⟩
/-- 제74조제2항 "해당 조문의 벌금형": the entity's fine follows the article its agent breached. -/
theorem a74_p2_ranges :
    A74.P2.A71.penalty.fineWon = A71.I1.penalty.fineWon ∧ A74.P2.A72.penalty.fineWon = A72.I1.penalty.fineWon ∧
    A74.P2.A73.penalty.fineWon = A73.P1.I1.penalty.fineWon :=
  ⟨rfl, rfl, rfl⟩

/-- The 과태료 tiers of 제75조: 5천만, 3천만, 2천만, 1천만원. -/
theorem a75_tiers :
    A75.P1.I1.penalty.fineWon = some 50000000 ∧ A75.P2.I1.penalty.fineWon = some 30000000 ∧
    A75.P3.I1.penalty.fineWon = some 20000000 ∧ A75.P4.I1.penalty.fineWon = some 10000000 :=
  ⟨rfl, rfl, rfl, rfl⟩

/-- Every sanction family maps to a sanction-kind effect (`Foundation.Effect`). -/
theorem consequences_are_sanctions :
    (effectOfSort "형벌").kind = .sanction ∧ (effectOfSort "과태료").kind = .sanction ∧
    (effectOfSort "과징금").kind = .sanction :=
  ⟨effectOfSort_sanction _, effectOfSort_sanction _, effectOfSort_sanction _⟩

end Lawlean.PIPA.Checks
