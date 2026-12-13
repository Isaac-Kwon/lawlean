-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 부칙 경과규정: facts that the old rule still governs get the old condition and act. -/

open Lawlean

theorem old_branch (t : Transitional) (w : World) (x : Entity) (h : t.applyOld w x) :
    (t.effective.cond w x ↔ t.old.cond w x) ∧ (t.effective.act w x ↔ t.old.act w x) :=
  Transitional.effective_old t h

theorem new_branch (t : Transitional) (w : World) (x : Entity) (h : ¬ t.applyOld w x) :
    (t.effective.cond w x ↔ t.new.cond w x) ∧ (t.effective.act w x ↔ t.new.act w x) :=
  Transitional.effective_new t h
