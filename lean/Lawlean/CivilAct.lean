-- SPDX-License-Identifier: Apache-2.0
import Lawlean.CivilAct.Period
import Lawlean.CivilAct.Validity
import Lawlean.CivilAct.Vocabulary

/-!
# Lawlean.CivilAct — 민법 (L001706) general part, hand-written core

* `Period`     — 제155조–제161조 tied to `Foundation.PeriodMode.civil`
* `Validity`   — defects, validity status and its changes, third parties in good faith
* `Vocabulary` — 사람, 성년, 주소, 물건, 부동산, 동산, 친족, 기간 and the word → source table `standardTerms`

Design and assumptions: `lean/Lawlean/Foundation/README.md`.
-/