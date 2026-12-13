-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Scope

/-! False claim: the 제36조제8항제6호 exclusion also keeps a norm of 제5조 from applying to a fine matter.
The item names its own provision only (`within`). -/

open Lawlean Lawlean.Foundation

theorem fine_exclusion_reaches_A5 (special : Pred) (n : Norm) (w : World) (x : Entity)
    (hn : n.src = "L014041.A5.P1") (h : ScopeMatter "L014041.A36.P8.I6" w x) :
    ¬ (Scope.adminBasicAct.restrict special n).applies w x := by
  -- PROOF
  exact Scope.adminBasic_fine_no_objection special n w x hn h
  -- QED
