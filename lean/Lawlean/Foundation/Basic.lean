-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Core

/-!
# Lawlean.Foundation.Basic — source text and named assumptions

Two small structures that every hand-written foundation module uses.

* `Source` keeps the verbatim text of one statute unit (article, paragraph, item) from the pinned corpus,
  next to its UID. `tests/lean/test_foundation_sources.py` compares every `Source` literal in
  `lean/Lawlean/Foundation`, `lean/Lawlean/Constitution` and `lean/Lawlean/CivilAct` with the corpus file,
  so a typo or an amendment shows up as a test failure.
* `Assumption` names a proposition that the statute text does not settle: a contested reading, a doctrine,
  a definition borrowed from another law. A theorem that relies on it takes `(h : a.claim)` as a hypothesis,
  so the name shows in its signature. Nothing here is an `axiom`.

Rule of the foundation layer: the text decides the definitions; interpretation enters only as a named
`Assumption`. When two readings exist, both may be stated; theorems say which one they use.
-/

namespace Lawlean.Foundation

/-- Verbatim text of one statute unit, as it stands in the pinned corpus (see `corpus.lock.json`).
`uid` follows the ID scheme (`L{법령ID}.A{조}[_{가지}].P{항}.I{호}.S{목}`). Paragraph markers (①) and the
amendment notes (`<개정 …>`) are left out; everything else is copied character for character. -/
structure Source where
  uid  : Uid
  text : String
  deriving Repr

/-- A named proposition that a theorem may assume. `claim` is the content; `basis` says where it comes from
(another statute, a reading, case law), in plain words; `contested` marks readings on which lawyers disagree. -/
structure Assumption where
  /-- stable id, e.g. "C.foreigner-human-rights"; referenced from docs and reports -/
  name      : String
  claim     : Prop
  basis     : String
  contested : Bool := true

/-- A list of assumptions holds when each of them does. -/
def Assumption.all : List Assumption → Prop
  | []      => True
  | a :: as => a.claim ∧ Assumption.all as

end Lawlean.Foundation
