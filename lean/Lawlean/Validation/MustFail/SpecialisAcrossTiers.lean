-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: a narrower scope settles the conflict by 특별법 우선 even when the tiers differ. -/

open Lawlean

theorem narrower_wins_any_tier (a b : VNorm) (hm : MoreSpecific a.norm b.norm) :
    Resolves a b (.specialis a.norm.src) := by
  -- PROOF
  exact ⟨rfl, Or.inl ⟨rfl, hm⟩⟩
  -- QED
