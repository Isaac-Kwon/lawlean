-- SPDX-License-Identifier: Apache-2.0
import Lawlean.CivilAct.Validity

/-! 민법 제143조제1항: a voidable act for a mistake, once confirmed, stays valid whatever follows. -/

open Lawlean.CivilAct

theorem confirmed_mistake_stays_valid (es : List Event) :
    run (initial { essentialMistake := true }) (.confirm :: es) = .valid := by
  rw [A109.mistake_voidable]; exact A143.confirmed_final es