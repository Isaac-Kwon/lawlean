-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Basic
import Lawlean.Foundation.Effect
import Lawlean.Foundation.Period
import Lawlean.Foundation.Scope
import Lawlean.Foundation.Subject
import Lawlean.Foundation.Quorum
import Lawlean.Foundation.Anchor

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
* `Quorum`  — fraction thresholds without division (과반수, 3분의 2 이상, 반수 이상) over an explicit base
              (재적 / 출석 / 투표); requirements of 헌법 and 민법, one declaration each
* `Anchor`  — `AnchoredPeriod`: the event a period is counted from, after it ("경과하면") or before it
              ("N일 전까지"), with the readings of the backward count named
-/
