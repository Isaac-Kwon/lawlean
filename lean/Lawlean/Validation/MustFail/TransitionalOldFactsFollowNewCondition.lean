-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: facts that the old rule still governs get the new condition. -/

open Lawlean

theorem old_facts_new_cond (t : Transitional) (w : World) (x : Entity) (h : t.applyOld w x) :
    t.effective.cond w x ↔ t.new.cond w x := by
  -- PROOF
  simp [Transitional.effective, h]
  -- QED
