-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: the substituted condition alone gives the borrowed norm's condition, whatever the scope. -/

open Lawlean

theorem scope_dropped (m : Mutatis) (w : World) (x : Entity) (h : m.mapCond m.base.cond w x) :
    m.toNorm.cond w x := by
  -- PROOF
  exact h
  -- QED
