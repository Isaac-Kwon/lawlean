-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 위임 범위: a lower norm that applies outside the delegated scope exceeds it; an empty scope is exceeded at once. -/

open Lawlean

theorem outside_scope (d : DelegationScope) (lower : Norm) (w : World) (x : Entity)
    (h : lower.applies w x) (hs : ¬ d.scope w x) : UltraVires d lower :=
  UltraVires.of_witness h hs

theorem empty_scope (src : Uid) (instrument : String) (lower : Norm) (w : World) (x : Entity)
    (h : lower.applies w x) : UltraVires ⟨src, instrument, fun _ _ => False⟩ lower :=
  UltraVires.of_empty_scope h
