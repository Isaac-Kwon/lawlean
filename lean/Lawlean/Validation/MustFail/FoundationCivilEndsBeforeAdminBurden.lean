-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Period

/-! False claim: the civil rule ends a period before the burden rule of 행정기본법 제6조제2항. -/

open Lawlean.Foundation

theorem civil_before_burden (off : Nat → Bool) (s e₁ e₂ : Nat)
    (h₁ : Expires PeriodMode.adminBurden.rule off s (.days 10) e₁)
    (h₂ : Expires (PeriodMode.civil.rule false) off s (.days 10) e₂) : e₂ < e₁ := by
  -- PROOF
  have := adminBurden_ends_before_civil (by decide) h₁ h₂
  omega
  -- QED