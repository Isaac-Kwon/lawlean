-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 특별법 우선: same tier and a narrower scope make `.specialis` the right resolution. -/

open Lawlean

theorem narrower_wins (a b : VNorm) (hs : a.norm.tier = b.norm.tier) (hm : MoreSpecific a.norm b.norm) :
    Resolves a b (.specialis a.norm.src) :=
  Resolves.specialis_of_moreSpecific hs hm
