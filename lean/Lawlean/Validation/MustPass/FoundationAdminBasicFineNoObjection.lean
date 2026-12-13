-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Scope

/-! 행정기본법 제36조제8항제6호: a fine matter (과태료 부과 및 징수) is outside the norms of 제36조 (이의신청). -/

open Lawlean Lawlean.Foundation

theorem fine_matter_no_objection (special : Pred) (n : Norm) (w : World) (x : Entity)
    (hn : n.src = "L014041.A36") (h : ScopeMatter "L014041.A36.P8.I6" w x) :
    ¬ (Scope.adminBasicAct.restrict special n).applies w x :=
  Scope.adminBasic_fine_no_objection special n w x hn h
