-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Terms.Rel
import Lawlean.Terms.Gen.Predicates
import Lawlean.Terms.Gen.Bundles
import Lawlean.Terms.Gen.Derived
import Lawlean.Terms.Gen.Treaty
import Lawlean.Terms.Reading

/-!
# Lawlean.Terms: the term-relations layer

Terms (with scoped senses), the relations between them with source and status, and the alternative readings of disputed
relations. Generated from `vocab/terms` by `lawlean-cli terms lean`; only `Rel.lean` and this file are hand-written.

* `Rel.lean`: the relation vocabulary (`Sub`, `Equal`, `Disjoint`, `Overlap`, ...) and its lemmas.
* `Gen/Predicates.lean`: one predicate per term.
* `Gen/Bundles.lean`: relations as fields of `Statutory`, `Inferred` (and `Doctrinal`, `Rules`); never axioms.
* `Gen/Derived.lean`: derived relations as theorems; the bundles they rest on are in their signatures.
* `Gen/Treaty.lean`: treaty units as units to be interpreted; `Treaty.DomesticEffect_*` (open hypotheses, in no bundle); `TreatyExt` (inferred extensions, each conditional on one).
* `Reading.lean`: each reading of a disputed relation as an alternative `Prop` (`Lawlean.Terms.Reading.*`), in no bundle.

It imports `Lawlean.Core` and `Lawlean.Base`, and no statute formalisation; a formalisation may import it, and bridges
(glue between one formalisation and this layer) add no legal content.

[한국어] 용어 관계 층. 관계는 상태별 가정 묶음의 필드이고 공리가 아니다. 이견이 있는 관계는 해석별 명제로만 둔다.
-/
