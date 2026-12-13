-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Subject

/-! False claim: without any reading, a foreigner holds a right whose text holder is "모든 국민". -/

open Lawlean.Foundation

theorem foreigner_holds_by_text : HolderUnder [] "L001444.A14" .national .foreigner := by
  -- PROOF
  decide
  -- QED