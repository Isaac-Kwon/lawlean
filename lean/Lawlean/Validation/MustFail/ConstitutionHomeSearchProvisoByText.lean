-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Rights

/-! False claim: on the text of 제16조 alone, a home search in the act with a warrant requested afterwards
is fine. (It holds only under the named reading `A16.withProviso`.) -/

open Lawlean Lawlean.Constitution

theorem home_search_flagrant_text (w : World) (e : Entity) (hf : «현행범인» w e)
    (hr : «사후영장청구» w e) : ¬ A16.violated A16.textOnly w e := by
  -- PROOF
  exact A16.withProviso_flagrant_ok hf hr
  -- QED