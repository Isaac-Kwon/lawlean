-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-! 헌법재판소법 제47조제2항: a penal provision loses effect retroactively; with an earlier upholding decision from the day after it, without one from the start; a plain provision from the decision day. -/

open Lawlean

theorem plain (c : CCDecision) (hk : c.kind = .unconstitutional) (hp : c.penal = false) (t : Date) :
    c.voidFrom.holdsOn t ↔ c.decided ≤ t :=
  CCDecision.plain_void_from_decision hk hp

theorem penal_from_start (c : CCDecision) (hk : c.kind = .unconstitutional) (hp : c.penal = true)
    (hl : c.lastUpheld = none) (t : Date) : c.voidFrom.holdsOn t :=
  CCDecision.penal_void_always hk hp hl t

theorem penal_after_upholding (c : CCDecision) (hk : c.kind = .unconstitutional) (hp : c.penal = true) (d : Date)
    (hl : c.lastUpheld = some d) (t : Date) : c.voidFrom.holdsOn t ↔ d < t :=
  CCDecision.penal_void_after_upheld hk hp hl t

theorem limited_keeps_provision (c : CCDecision) (hk : c.kind = .limitedUnconstitutional) (t : Date) :
    ¬ c.voidFrom.holdsOn t :=
  CCDecision.limited_keeps_provision hk t
