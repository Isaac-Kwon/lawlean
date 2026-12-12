import Lawlean.Examples.PIPA_A15_Reading

/-! False claim: by the text alone, 개인정보 보호법 제15조제3항 rules out a use for which the safeguards matter of
시행령 제14조의2제1항제4호 is not met. The decree only says the matters must be considered; the claim needs the
named reading `A15.reading.cumulative` (see MustPass/A15ReuseWithoutSafeguardsBarredCumulative). -/

open Lawlean Lawlean.Examples.PIPA15

theorem reuse_without_safeguards_barred (w : World) (x i c : Entity)
    (hno : ∀ e, ¬ «충족» w x e .safeguards) : ¬ A15.P3.use.act w (x, i, c) := by
  -- PROOF
  exact fun ⟨e, _, _, _, _, _, hw⟩ => hno e (by simpa using hw)
  -- QED
