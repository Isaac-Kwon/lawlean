-- SPDX-License-Identifier: Apache-2.0
import Lawlean.CivilAct.Validity

/-! False claim: a mistake caused by the declarant's gross negligence still makes the act voidable
(민법 제109조제1항 단서 says it does not). -/

open Lawlean.CivilAct

theorem gross_negligence_voidable :
    initial { essentialMistake := true, grossNegligence := true } = .voidable := by
  -- PROOF
  decide
  -- QED