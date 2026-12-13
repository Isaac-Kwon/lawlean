-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Scope

/-! 행정절차법 제3조제2항제6호: no norm of the Act, once restricted to its scope, applies to a criminal matter. -/

open Lawlean Lawlean.Foundation

theorem criminal_matter_outside (special : Pred) (n : Norm) (w : World) (x : Entity)
    (h : ScopeMatter "L001362.A3.P2.I6" w x) :
    ¬ (Scope.adminProcedureAct.restrict special n).applies w x :=
  Scope.adminProcedure_not_criminal_matters special n w x h