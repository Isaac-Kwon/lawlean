-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: every applicable lower norm exceeds the delegated scope. -/

open Lawlean

theorem always_ultra_vires (d : DelegationScope) (lower : Norm) (w : World) (x : Entity)
    (h : lower.applies w x) : UltraVires d lower := by
  -- PROOF
  exact ⟨w, x, h, id⟩
  -- QED
