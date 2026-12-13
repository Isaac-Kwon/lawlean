-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal
import Lawlean.Examples.SymPIPA

/-!
# Contrary reading (반대해석): two examples

`ContraReading` (Legal.lean) is an explicit hypothesis. The `allowed` / `fined` predicates are whatever the
legal consequence is; the statute only says when it holds. The same claims without the hypothesis are in
Lawlean/Validation/MustFail.
-/

namespace Lawlean.Examples.ContraReadingPIPA
open Lawlean Lawlean.Sym Lawlean.Sym.L011357

/-- 제15조제1항: the listed grounds allow collection. Read contrariwise, without a ground it is not allowed. -/
theorem not_allowed_without_ground (allowed : World → Entity × Entity → Prop) (w : World) (x i : Entity)
    (contra : ContraReading (A15.P1.N1.cond w) (allowed w))
    (noGround : ¬ A15.P1.N1.cond w (x, i)) : ¬ allowed w (x, i) :=
  contra (x, i) noGround

/-- 제75조제2항제17호: a breach of 제34조제1항 leads to the fine. Read contrariwise, a fine under that item
implies a breach. -/
theorem fined_only_on_breach (fined : World → Entity → Prop) (w : World) (x : Entity)
    (contra : ContraReading (A75.P2.I17.trigger w) (fined w)) (h : fined w x) :
    ∃ i k a : Entity, Sym.NormB.violatedBy A34.P1.I1 w (x, i, k, a)
      ∨ Sym.NormB.violatedBy A34.P1.I2 w (x, i, k, a) ∨ Sym.NormB.violatedBy A34.P1.I7 w (x, i, k, a) :=
  contra.only_if h

end Lawlean.Examples.ContraReadingPIPA
