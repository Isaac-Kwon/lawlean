-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Sym

open Lawlean Lawlean.Sym

/-! Translation defect TD3 (unused binder). `∃ y. Ill(x)` was meant to relate `y` to `x`; the binder does nothing.
 False claim: an applying norm gives the addressee a witness related to them. -/

theorem unused_binder_gives_a_witness (Person Ill : World → Entity → Prop) (rel : World → Entity → Entity → Prop)
    (w : World) (a : Entity)
    (h : NormB.applies { src := "", kind := .obligation, subject := Person,
                         cond := fun w x => ∃ _y : Entity, Ill w x, act := fun _ _ => True } w a) :
    ∃ y, rel w a y := by
  -- PROOF
  obtain ⟨y, _⟩ := h.2.1
  exact ⟨y, h.2.1.2⟩
  -- QED
