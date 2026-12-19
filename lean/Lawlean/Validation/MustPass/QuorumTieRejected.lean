-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Quorum

/-! 헌법 제49조 제2문 "가부동수인 때에는 부결된 것으로 본다": 150 for, 150 against, 300 present → rejected. -/

open Lawlean.Foundation.Quorum

example : ¬ Constitution.A49.carries { enrolled := 300, present := 300 } 150 :=
  Constitution.A49.tie_rejected _ 150 rfl
