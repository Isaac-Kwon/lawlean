-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Rights

/-! False claim: an arrest in the act needs no warrant at all (neither before nor requested afterwards). -/

open Lawlean Lawlean.Constitution

theorem flagrant_arrest_without_any_warrant (w : World) (e : Entity) (ha : Lawlean.Base.«체포» w e)
    (hd : «적법절차에따름» w e) (hf : «현행범인» w e) (hw : ¬ «영장사전제시» w e)
    (hr : ¬ «사후영장청구» w e) : ¬ A12.P3.violated w e := by
  -- PROOF
  rintro ⟨_, hn⟩
  exact hn ⟨hd, Or.inr ⟨Or.inl hf, hr⟩⟩
  -- QED