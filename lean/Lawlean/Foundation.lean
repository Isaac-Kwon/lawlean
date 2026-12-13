-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Basic
import Lawlean.Foundation.Effect
import Lawlean.Foundation.Period
import Lawlean.Foundation.Scope
import Lawlean.Foundation.Subject

/-!
# Lawlean.Foundation — hand-written cross-cutting core

Written by hand, never generated. Generated statute Lean may use these names; it must not redefine them.
Design notes, the assumption register and what is not covered: `lean/Lawlean/Foundation/README.md`.

* `Basic`   — `Source` (verbatim statute text, checked against the pinned corpus by a test) and
              `Assumption` (a named proposition for contested readings; never an axiom)
* `Effect`  — `EffectKind`: sanction / civil / procedural consequences of a breach
* `Period`  — `PeriodMode`: counting rules of 민법, 형법, 형사소송법, 행정기본법; computable day-period expiry
* `Scope`   — `LawScopeFilter`: exclusion lists and subsidiarity clauses of general laws
* `Subject` — `SubjectClass`: constitutional subject hierarchy, text holder vs. reading
-/
