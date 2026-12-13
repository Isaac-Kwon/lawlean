-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 준용: the borrowed norm's condition carries the borrowing provision's scope. -/

open Lawlean

theorem scope_kept (m : Mutatis) (w : World) (x : Entity) (h : m.toNorm.cond w x) : m.scope w x :=
  m.toNorm_scope h

theorem cond_inside_scope (m : Mutatis) (w : World) (x : Entity) (hs : m.scope w x)
    (hc : m.mapCond m.base.cond w x) : m.toNorm.cond w x :=
  m.toNorm_cond_of hs hc
