-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Examples.PIPA_A15_Reading

/-! Under the named reading `A15.reading.cumulative`, a use under 개인정보 보호법 제15조제3항 is ruled out when the
safeguards matter (시행령 제14조의2제1항제4호) is not met. -/

open Lawlean Lawlean.Examples.PIPA15

theorem reuse_without_safeguards_barred (hr : A15.reading.cumulative.claim) (w : World) (x i c e : Entity)
    (hno : ¬ A15.P3.favours w x i c e .safeguards) : ¬ A15.P3.use.act w (x, i, c, e) := by
  -- PROOF
  exact A15.P3.needs_safeguards hr w x i c e hno
  -- QED
