-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Meta

/-! Counting three judges by premise and by conclusion gives different answers (the reason `needsInterpretation` exists). -/

open Lawlean.Meta

theorem counts_disagree : byPremise judges = true ∧ byConclusion judges = false := doctrinal_paradox
