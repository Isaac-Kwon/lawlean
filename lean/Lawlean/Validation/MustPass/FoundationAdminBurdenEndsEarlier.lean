-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Period

/-! 행정기본법 제6조제2항: a 10-day burden period ends before the civil period, whatever the holidays. -/

open Lawlean.Foundation

theorem burden_before_civil (off : Nat → Bool) (s e₁ e₂ : Nat)
    (h₁ : Expires PeriodMode.adminBurden.rule off s (.days 10) e₁)
    (h₂ : Expires (PeriodMode.civil.rule false) off s (.days 10) e₂) : e₁ < e₂ :=
  adminBurden_ends_before_civil (by decide) h₁ h₂