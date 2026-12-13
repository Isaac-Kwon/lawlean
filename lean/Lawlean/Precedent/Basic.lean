-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal
import Lawlean.Examples.SymPIPA

/-!
# Lawlean.Precedent.Basic — shared vocabulary for hand-converted court decisions

A decision does not create a norm here. It is recorded as an `Interpretation` (Legal.lean) over a concept of
the statute formalisation, and every theorem takes `I.statement` as a hypothesis. Nothing is an `axiom`.
The readings are this project's, not the court's words; the quoted text is in `lawlean/precedent/cases/`.

Statute version: the Lean statute follows the pinned corpus (MST 289415, a later text than the one each
decision applied). The case files record the version each court applied.

Below: 개인정보 보호법 제18조제1항 and 제19조 by hand, only as far as the three decisions need them.
-/

set_option linter.unusedVariables false

namespace Lawlean.Precedent.PIPA
open Lawlean Lawlean.Sym Lawlean.Sym.L011357

/-- 제17조제1항 및 제28조의8제1항에 따른 제3자 제공 범위 (not formalised here) -/
opaque «제공범위» : World → Entity → Entity → Prop
/-- 제공받은 목적 -/
opaque «제공받은목적범위» : World → Entity → Entity → Prop
/-- r received information i from p -/
opaque «제공받음» : World → Entity → Entity → Entity → Prop
/-- 제19조제1호: 정보주체로부터 별도의 동의를 받은 경우 -/
opaque «별도동의» : World → Entity → Entity → Prop
/-- 제19조제2호: 다른 법률에 특별한 규정이 있는 경우 -/
opaque «특별규정» : World → Entity → Entity → Prop

/-- x uses or provides i through the act e, outside the range given by `inRange` -/
def usesOutside (act inRange : World → Entity → Prop) (w : World) (x i e : Entity) : Prop :=
  act w e ∧ Sym.«행위자» w e x ∧ Sym.«대상» w e i ∧ ¬ inRange w e

/-- 제18조제1항: 개인정보처리자는 … 범위를 초과하여 이용하거나 … 제3자에게 제공하여서는 아니 된다. -/
def A18.P1 : NormB (Entity × Entity) :=
  { src := "L011357.A18.P1"
    kind := .prohibition
    subject := fun w (x, _) => «개인정보처리자» w x
    cond := fun w (_, i) => «개인정보» w i
    act := fun w (x, i) =>
      (∃ e, usesOutside «이용» (fun w e => «수집목적범위» w e i) w x i e) ∨
      (∃ e, usesOutside «제공» (fun w e => «제공범위» w e i) w x i e) }

/-- 제19조: 개인정보처리자로부터 개인정보를 제공받은 자 (r, from p, information i) -/
def A19 : NormB (Entity × Entity × Entity) :=
  { src := "L011357.A19"
    kind := .prohibition
    subject := fun w (r, p, i) => «개인정보처리자» w p ∧ «제공받음» w r p i
    cond := fun w (_, _, i) => «개인정보» w i
    exempt := fun w (r, _, i) => «별도동의» w r i ∨ «특별규정» w r i
    act := fun w (r, _, i) => ∃ e, («이용» w e ∨ «제공» w e) ∧ Sym.«행위자» w e r ∧ Sym.«대상» w e i
      ∧ ¬ «제공받은목적범위» w e i }

end Lawlean.Precedent.PIPA
