-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Meta

/-! False claim: counting the three judges by premise and by conclusion gives the same answer. -/

open Lawlean.Meta

theorem counts_agree : byPremise judges = byConclusion judges := by
  -- PROOF
  decide
  -- QED
