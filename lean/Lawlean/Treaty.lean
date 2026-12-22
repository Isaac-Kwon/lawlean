-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Treaty.Basic
import Lawlean.Treaty.Gen.Units
import Lawlean.Treaty.Gen.Records

/-!
# Lawlean.Treaty: treaty extension of the constitutional rights ("holdsByTreaty")

The reading of each constitutional unit against the treaty provisions that look like it, from a treaty_ext run. Generated from the
run by `lawlean-cli terms treaty-lean`; only `Basic.lean` and this file are hand-written.

* `Basic.lean`: the vocabulary (`ProvisionUnit`, `ExtRecord`, `Verdict`, `Status`), the relation `holdsByTreaty`, the open
  hypothesis `DomesticEffect`, and the theorems that derive a right through a treaty from it.
* `Gen/Units.lean`: the treaty instruments and the treaty provisions as units to be interpreted.
* `Gen/Records.lean`: one record per constitutional unit (status `inferred`, verdict and partial flag as data), `holdsByTreaty_*`
  per record, and per eligible link one theorem that takes `DomesticEffect` of the provision as an argument.

The relation has status `inferred`. A treaty's domestic legal effect (헌법 제6조제1항) is never assumed by a relation; it is an
argument of every theorem that needs it. The module imports nothing else of the library and no statute formalisation.

[한국어] 헌법 기본권의 조약 확장. 관계의 상태는 추론(inferred)이고, 국내법적 효력은 정리의 인자로만 들어간다.
-/
