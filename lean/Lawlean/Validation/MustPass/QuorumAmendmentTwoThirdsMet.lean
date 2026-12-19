-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! 헌법 제130조제1항 "재적의원 3분의 2 이상의 찬성": 200 votes of 300 members are enough. (300 is an
illustrative size; the Constitution fixes only "200인 이상", 제41조제2항.) -/

open Lawlean.Foundation.Quorum

example : Constitution.A130.P1.vote.Met { enrolled := 300 } 200 := by decide
