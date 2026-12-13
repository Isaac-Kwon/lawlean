-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Constitution.Rights

/-! 제29조제2항 overrides 제29조제1항: a soldier harmed in training has no claim for state damages. -/

open Lawlean Lawlean.Foundation Lawlean.Constitution

theorem soldier_training (w : World) (x : Entity) (hs : «군인» w x) (hd : «직무상불법행위손해» w x)
    (ht : «전투훈련등직무관련» w x) : Defeasible.Outcome A29.rules w x false :=
  A29.soldier_in_training_no_claim hs hd ht