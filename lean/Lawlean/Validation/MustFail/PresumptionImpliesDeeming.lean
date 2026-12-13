-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: a presumption (추정) is as strong as a deeming (간주). -/

open Lawlean

theorem presumption_is_deeming (p : Presumption) (h : p.statement) : Deeming p.src p.base p.concl := by
  -- PROOF
  exact fun w x hb => h w x hb (by assumption)
  -- QED
