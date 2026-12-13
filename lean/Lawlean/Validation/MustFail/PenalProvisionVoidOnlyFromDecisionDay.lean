-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! False claim: a penal provision with no earlier upholding decision is valid before the decision day. -/

open Lawlean

theorem penal_not_retroactive (c : CCDecision) (hk : c.kind = .unconstitutional) (hp : c.penal = true)
    (hl : c.lastUpheld = none) (t : Date) : ¬ c.voidFrom.holdsOn t := by
  -- PROOF
  simp [CCDecision.voidFrom, CCDecision.dating, hk, hp, hl, VoidFrom.holdsOn]
  -- QED
