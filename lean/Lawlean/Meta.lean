-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Legal

/-!
# Lawlean.Meta — why `Resolution.needsInterpretation` exists

`Resolution` (Legal.lean) lets a conflict be closed by rank, specialty, date or an explicit clause, and keeps a
fourth case, `needsInterpretation`, for conflicts that no such rule closes. This module gives one reason, in a
form that `decide` checks: a rule that settles a case by counting readings can give two answers, depending on
what is counted.

**Doctrinal paradox.** Three judges decide whether a claim succeeds. It succeeds when two premises hold: `p`
and `q`. Each judge votes on each premise; the conclusion follows from the premises.

| judge | p | q | p ∧ q |
|---|---|---|---|
| 1 | yes | yes | yes |
| 2 | yes | no  | no  |
| 3 | no  | yes | no  |

A majority accepts `p` (2 of 3) and a majority accepts `q` (2 of 3), so counting by premise accepts the claim.
A majority rejects `p ∧ q` (only judge 1 accepts), so counting by conclusion rejects it. Both counts are
reasonable "rules"; they disagree. No rule inside the library chooses between them, so a case that depends on
such a choice stays on the list of cases that need interpretation.

Scope: this is a witness, not a theory of aggregation. A general continuity or impossibility theorem is not
adopted here.
-/

namespace Lawlean.Meta

/-- The claim carries if strictly more than half of the votes are in favour. -/
def majority (votes : List Bool) : Bool := votes.length < 2 * (votes.filter id).length

/-- One judge's votes on the two premises. -/
structure Ballot where
  p : Bool
  q : Bool
  deriving Repr, DecidableEq

/-- The conclusion of one judge: the claim succeeds when both premises are accepted. -/
def Ballot.concludes (b : Ballot) : Bool := b.p && b.q

def judges : List Ballot := [⟨true, true⟩, ⟨true, false⟩, ⟨false, true⟩]

/-- Counting by premise: both premises carry, so the claim is accepted. -/
def byPremise (bs : List Ballot) : Bool := majority (bs.map (·.p)) && majority (bs.map (·.q))

/-- Counting by conclusion: the claim is accepted if a majority of the judges accept it. -/
def byConclusion (bs : List Ballot) : Bool := majority (bs.map Ballot.concludes)

/-- The witness: the two ways of counting disagree on the same three judges. -/
theorem doctrinal_paradox : byPremise judges = true ∧ byConclusion judges = false := by decide

/-- So neither way of counting can be called the rule: a function that is meant to agree with both is wrong
somewhere. -/
theorem no_common_rule (f : List Ballot → Bool) (h1 : f judges = byPremise judges)
    (h2 : f judges = byConclusion judges) : False := by
  have h := doctrinal_paradox
  rw [h.1] at h1
  rw [h.2] at h2
  rw [h1] at h2
  exact Bool.noConfusion h2

/-- The same disagreement, as the reason for the fourth `Resolution`: a case that depends on which count to
use is `needsInterpretation`, and `Resolves` accepts it without a winner. -/
theorem needsInterpretation_resolves (a b : VNorm) : Resolves a b .needsInterpretation := trivial

end Lawlean.Meta
