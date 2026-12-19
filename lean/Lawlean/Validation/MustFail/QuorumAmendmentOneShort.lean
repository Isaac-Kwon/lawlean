-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! False claim: 199 votes of 300 members meet 헌법 제130조제1항 "재적의원 3분의 2 이상". -/

open Lawlean.Foundation.Quorum

example : Constitution.A130.P1.vote.Met { enrolled := 300 } 199 := by
  -- PROOF
  decide
  -- QED
