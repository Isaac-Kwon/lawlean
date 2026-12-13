-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Rights

/-! False claim: a statute licensing assemblies is allowed when it is necessary for public order and does not
touch the essence of the freedom (제21조제2항 rules licensing out). -/

open Lawlean Lawlean.Constitution

theorem licensing_ok :
    restrictionAllowed A37.P2.textForm
      { target := "L001444.A21.P1", form := .statute, purposes := [.publicOrder],
        necessary := True, touchesEssence := False, priorLicensing := true } := by
  -- PROOF
  refine ⟨⟨rfl, ⟨.publicOrder, List.mem_singleton_self _, by decide⟩, trivial, id⟩, ?_⟩
  intro h
  exact absurd h.2 (by decide)
  -- QED