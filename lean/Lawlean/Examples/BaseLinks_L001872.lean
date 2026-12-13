-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Base

/-! Links of 근로기준법 (L001872) to the base vocabulary. GENERATED scaffold by
    scripts/12_base_vocab.py link --lean — review each mode, then replace `opaque` with the definition.
    Refinement = this law redefines a base word (lex specialis, scoped); isa = new term under a base genus. -/

namespace Lawlean.Law.L001872
open Lawlean Lawlean.Base

/-- L001872.A2.P1.I2: "사용자"란 사업주 또는 사업 경영 담당자, 그 밖에 근로자에 관한 사항에 대하여 사업주를 위하여 행위하는 자를 말한다. -/
opaque «사용자» : Rel
def «사용자».refines : RefinementR :=
  { term := "사용자", src := "L001872.A2.P1.I2", scope := "L001872",
    mode := .replaces, base := uncurryRel Lawlean.Base.«사용자», here := uncurryRel Lawlean.Law.L001872.«사용자» }

/-- L001872.A2.P1.I1: "근로자"란 직업의 종류와 관계없이 임금을 목적으로 사업이나 사업장에 근로를 제공하는 사람을 말한다. -/
opaque «근로자» : Pred
def «근로자».isa : Prop := ∀ w x, Lawlean.Law.L001872.«근로자» w x → Lawlean.Base.«사람» w x

/-- L001872.A2.P1.I4: "근로계약"이란 근로자가 사용자에게 근로를 제공하고 사용자는 이에 대하여 임금을 지급하는 것을 목적으로 체결된 계약을 말한다. -/
opaque «근로계약» : Pred
def «근로계약».isa : Prop := ∀ w x, Lawlean.Law.L001872.«근로계약» w x → Lawlean.Base.«계약» w x

end Lawlean.Law.L001872
