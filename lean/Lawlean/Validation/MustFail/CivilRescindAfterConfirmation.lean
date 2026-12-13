-- SPDX-License-Identifier: Apache-2.0
import Lawlean.CivilAct.Validity

/-! False claim: a voidable act can still be rescinded after it was confirmed (민법 제143조제1항). -/

open Lawlean.CivilAct

theorem rescind_after_confirm : run .voidable [.confirm, .rescind] = .void := by
  -- PROOF
  decide
  -- QED