-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Rights

/-! 제12조제3항: an arrest for an offence with a two-year maximum, not in the act, without a prior warrant,
violates the clause. -/

open Lawlean Lawlean.Constitution

theorem arrest_minor_offence_violates (w : World) (e : Entity) (ha : Lawlean.Base.«체포» w e)
    (hf : ¬ «현행범인» w e) (hs : «법정형장기» w e = 2) (hw : ¬ «영장사전제시» w e) :
    A12.P3.violated w e :=
  A12.P3.no_exception_needs_prior_warrant (Or.inl ha) hf (by omega) hw