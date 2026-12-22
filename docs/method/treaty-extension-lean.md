# Treaty extension in Lean (`Lawlean.Treaty`)

Reads each constitutional unit against the treaty provisions that look like it and states the result as Lean data, with the
domestic effect of the treaty kept as an open hypothesis. Generated from a treaty_ext run; findings are review candidates.

```
lawlean-cli terms treaty-lean --run <treaty_ext run> [--install] [--build]
```

Inputs (read only): `extension.jsonl`, `treaties.tsv`, `rights.tsv` of the run. Output: `lean/Lawlean/Treaty/Gen/Units.lean` and
`Gen/Records.lean` (committed, like `Lawlean.Terms`), a run with manifest (inputs and outputs with sha256), `lean_result.json`.
The same three files give the same bytes; a test regenerates the committed modules and compares them.

## What the modules say

- **Treaty provision = unit.** `ProvisionUnit` carries an id (`T231.A14.P3.Ig` is ICCPR 14(3)(g)), its Korean text (the fullest
  excerpt quoted anywhere in the run), the in-force date and the reservation record. `Model.covers u p` is the reading of the
  provision itself (whom its holder covers), supplied by a model like the reading of a statute unit.
- **Record = one constitutional unit.** `ExtRecord` has status `Status.inferred` (a reading of the text, not doctrine or case law),
  the verdict (`treatyExtends`, `sameClass`, `narrower`, `noCounterpart`, `unclear`, `notApplicable`), the `isPartial` flag and
  its links to provision units with their role. Verdicts are data, not axioms of truth; there is no `axiom` in the modules.
- **`holdsByTreaty`.** `holdsByTreaty_<unit> M p`: the holder of a linked provision covers `p`. It mentions neither domestic effect
  nor the verdict.
- **Domestic effect is a separate hypothesis.** `DomesticEffect u` (헌법 제6조제1항) is an opaque proposition in no bundle. Every
  theorem that derives a right through a treaty takes it as an argument (`via_<unit>__<provision>`, and `right_held_of_treaty`);
  `domestic_effect_of_holdsExt` shows a held-by-treaty right always has a provision with domestic effect behind it.
- **Eligible links.** A link can carry an extension only if the verdict is `treatyExtends`, the provision is a counterpart (or adds a
  right for foreigners), no reservation stands against it (a reservation record that says "withdrawn" does not count) and the
  review did not tie the right to citizens (e.g. ICCPR 25). `not_eligible_of_*` state these.

## Open points

The reading `covers` of each treaty provision is a model parameter; a unit-by-unit Lean reading of the provisions (own holders and
terms, like a statute unit) is not generated. The roles and verdicts are one reviewer's reading (see REVIEW.md of the run).
Customary international law and treaties outside the cache are not covered.
