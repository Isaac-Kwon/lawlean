# Defect checks and concept closure

This page describes the verification step that runs after the symbolic IR run (`scripts/13_sym_run.py`). It has two parts:

1. **Defect checks** (`scripts/17_check.py`). A catalogue of 33 defect classes a statute corpus can have, from broken references to norms that can never apply. Each class has one definition. Classes that need only one law group are implemented in both Python and Lean, and the two results are compared.
2. **Concept closure** (`scripts/18_closure.py`). Given one item (a term, an article, an actor or an act), the closure collects every item linked to it through definitions, references, delegations, genus relations and norms.

- Lean: `lean/Lawlean/Check.lean`
- Python: `lawlean/lean/defects.py`, `lawlean/lean/propfm.py`, `lawlean/lean/checklean.py`, `lawlean/graph/closure.py`
- Tests: `tests/test_checks.py`, with one synthetic law that contains one example of each sym defect (`tests/check_doc.json`)

## Running it after a sym run {#run}

The commands below assume the pipeline output is in `out/` (stages 01 and 02) and the sym run is in `out/sym_run/haiku_laws/`.

```bash
cd lean && lake build && cd ..        # builds Lawlean.Check with the rest of the library (Lean v4.36.0)

python3 scripts/17_check.py all --run out/sym_run/haiku_laws --out out -j 8
#   check  → out/sym_run/haiku_laws/check/summary.md, defects.jsonl, by_code/<code>.csv
#   lean   → check/lean/Facts/<group>.lean, check/lean/Certs/<group>.lean, manifest.json
#   verify → check/lean_verify.json (and one line in summary.md)

python3 scripts/18_closure.py 개인정보처리자 --run out/sym_run/haiku_laws --out out --depth 2
```

- `--run` accepts a run directory (it reads `lean/*.json` when 13 has written them, and otherwise merges the accepted answers in `answers.jsonl`), a single `answers.jsonl`, or a single sym document.
- `--out` is optional. Without it only the sym checks run. Without `--run` only the graph checks run, over the whole corpus.
- `--laws L011357,L001242` limits the run to some law groups. A law group is a statute together with its enforcement decree and rules, which is how 13 groups the lexicon.
- `verify` needs `lake` on `PATH`. If it is missing, `all` stops after the export and prints the command to run later.
- The subcommands can be run separately: `check`, `lean` (check and export) and `verify --dest <dir>`.

## Catalogue {#catalogue}

Severity 3 means the legal effect breaks, 2 means the item needs review, and 1 is informational. "Lean" marks the classes whose definition is also in `Check.lean` and whose counts are compared per law group.

| code | defect | how it is detected | sev | Lean |
|---|---|---|---|---|
| R1 | reference to a unit that does not exist | the target uid is not among the units | 3 | ✓ |
| R2 | reference to a deleted unit | the target or its article is marked deleted | 3 | ✓ |
| R3 | law name that resolves to no current law | 「name」 did not resolve (renamed or repealed law) | 2 | ✓ |
| R4 | reference to a law that is not in force | the target law's status is not 시행 | 2 | ✓ |
| R5 | ambiguous reference | the extractor found more than one reading | 1 | ✓ |
| R6 | circular reference between articles | strongly connected components of the article graph | 1 | – |
| R7 | gap in item numbering | a sibling number is missing (제1항, 제2항, 제4항) | 1 | – |
| D1 | delegation no subordinate rule takes up | a delegation clause whose article no subordinate rule cites | 2 | ✓ |
| D2 | subordinate rule citing an article without a delegation clause | the cited article has no delegation clause | 2 | ✓ |
| D3 | delegation to a subordinate rule not in the corpus | no subordinate rule exists for the instrument | 2 | ✓ |
| T1 | same term defined twice in one law | same term and scope, different definition text | 2 | ✓ |
| T2 | same term defined differently in laws that cite each other | definitions differ between citing laws | 2 | – |
| T3 | circular definition | a `def` symbol reaches itself through the bodies | 3 | ✓ |
| T4 | defined term never used | no unit uses the term | 1 | ✓ |
| T5 | symbol used but never declared | a formula uses a name that is not in the vocabulary | 1 | ✓ |
| T6 | same symbol with different arities | uses disagree with the declaration | 1 | ✓ |
| N1 | duty without sanction | an obligation or prohibition that no sanction's trigger refers to | 1 | ✓ |
| N2 | sanction without an identifiable duty | the trigger names no norm, unit or other sanction, and does not describe the offence itself | 2 | ✓ |
| N3 | sanction keyed to the breach of a norm that cannot be breached | `@breach` of a permission, power or right | 3 | ✓ |
| N4 | obligation and prohibition of the same act | same addressee and act heads, both can apply together | 3 | ✓ |
| N5 | permission and prohibition of the same act | as N4 with a permission, power or right | 2 | ✓ |
| N6 | condition that can never hold | `subject ∧ cond` is unsatisfiable | 3 | ✓ |
| N7 | exemption that always holds | `subject ∧ cond → exempt` is valid | 3 | ✓ |
| N8 | impossible or vacuous duty | the act (or its alternative) is unsatisfiable or valid | 2 | ✓ |
| N9 | norm without an addressee | a duty or licence whose subject names no one | 2 | ✓ |
| N10 | duplicate norm | identical formulas after renaming variables | 1 | ✓ |
| N11 | penalty without a statutory cap | the sanction states no upper limit | 2 | ✓ |
| N12 | sanction or override pointing at something missing | `@breach` of a norm that is not in the group, or `overrides` of a missing unit | 3 | ✓ |
| N13 | deeming whose scope names missing units | `scope.uids` not among the units | 2 | – |
| N14 | delegated symbol never filled | a `delegated` symbol whose delegation is a D1 gap | 1 | ✓ |
| X1 | law or amendment not yet in force | effective date after `--today` | 1 | – |
| X2 | reference broken by a later amendment the citing law never followed | `temporal/drift.csv` from 03e, when present | 2 | – |
| X3 | reference to a provision held unconstitutional | a reference to a target in `legal/cc_decisions.jsonl` (03d) | 3 | – |

The classes marked "–" need the whole corpus at once (cycles across laws, terms across laws, the dates and decisions of 03d and 03e), so they run only in Python.

### Reading a finding {#reading}

A finding marks a place to look; it does not establish a defect in the statute. The same pattern can come from three sources:

1. **The statute.** For example, a penal clause still cites an article that a later amendment deleted (R2), or a delegation was never taken up (D1).
2. **The formalization.** The sym IR may have dropped a negation, merged two items into one formula, or used a predicate with the wrong arity. In the trial runs, most N6, N8 and N10 findings appear to be of this kind. For example, a model wrote the subject as `국내에주소또는영업소(x)` and the condition as `¬국내에주소또는영업소(x)`, and two items of a list received the same formula.
3. **The extraction.** The reference graph is rule-based. Some R1 and R3 findings come from references that the extractor resolved wrongly, or from laws that are absent from the corpus.

Some classes are expected in certain kinds of law. Civil-law duties are usually enforced through liability rather than sanctions, so N1 is informational. Criminal provisions define the offence inside the sanction, so N2 excludes a trigger that describes its own act. The report lists all findings so that they can be sorted by law and by class. Review goes through the conflict workflow of [law-specific problems](legal.md#conflicts) where it applies (N4, N5, T1, T2).

## What Lean adds {#lean}

### Semantic lemmas {#sem}

`Lawlean.Check.Sem` states, for every norm, why each sym pattern counts as a defect. The lemmas are proved once and do not depend on the data.

| lemma | statement |
|---|---|
| `breach_of_nonduty_never` | a norm that is neither an obligation nor a prohibition is never violated (N3) |
| `dead_cond_never_applies`, `dead_cond_never_violated` | if the condition can never hold, the norm never applies (N6) |
| `total_exempt_never_applies` | an exemption that holds whenever the condition holds switches the norm off (N7) |
| `dilemma` | an obligation and a prohibition with the same act leave no lawful choice where both apply (N4) |
| `permission_vs_prohibition` | a permission that licenses what a prohibition forbids gives a `Conflict` (N5) |
| `impossible_duty`, `vacuous_duty` | an obligation whose act cannot be done is violated whenever it applies; one whose act always holds is never violated (N8) |
| `duplicate_same_violations` | two norms with the same fields are violated in exactly the same cases (N10) |

### Fact modules {#facts}

`17_check.py lean` writes one module per law group. Each module contains the units, references, delegations, terms, and the sym norms reduced to heads and propositional skeletons. It ends with

```lean
#eval expect facts [("R1", 3), ("N1", 12), …]
```

`expect` runs `Check.run` on the facts and compares its counts with the Python counts. If they differ, `#eval` throws and the module fails to build, so a disagreement between the two implementations cannot pass unnoticed. In the trial on six laws and 32 sym groups, all 33 modules agreed.

### Propositional skeletons {#skeletons}

N4 to N8 need to decide whether a formula can be true. `Fm` is the propositional skeleton of a sym formula: every atom, every `@breach[…]` reference and every quantified subformula becomes a variable, and identical text gives the same variable. Any model of the real formula assigns a truth value to each of these, so **an unsatisfiable skeleton implies an unsatisfiable formula**. The converse does not hold, and a satisfiable skeleton proves nothing. `Fm.sat` decides by truth table, up to 16 variables. Wider skeletons count as satisfiable, which means they are never reported as dead. N4 and N5 compare two norms whose variables differ, so their skeletons keep only predicate names. They remain candidates for review.

### Certificates {#certs}

For each N3, N6 and N7 finding, `Certs/<group>.lean` repeats the group's sym Lean (the same output as `lawlean/lean/symir.py`) and adds a theorem about the actual norm. For example:

```lean
theorem cert0_N6 : ∀ w k, ¬ Sym.NormB.applies A32_5.N1 w k := by
  intro w k h
  simp only [Sym.NormB.applies, A32_5.N1] at h
  grind
```

The N3 theorem uses `breach_of_nonduty_never`. `verify` counts the proved theorems; one that fails is listed in `lean_verify.json` as not certified. A group whose sym Lean does not compile (for example, repeated norm ids across the statute and its decree) gets no certificate file, and the reason is recorded in `manifest.json`.

## Concept closure {#closure}

`scripts/18_closure.py` builds a typed graph and walks it breadth-first from the start item.

| node | example | source |
|---|---|---|
| law, unit | `L011357`, `L011357.A15.P1` | 02 |
| term | `term:L011357#개인정보` | 02 `terms.jsonl` |
| sym symbol | `sym:L011357:개인정보처리자` | 13 (vocabulary per law group) |
| base concept | `base:사람` | `vocab/base_terms.resolved.jsonl` |
| norm, sanction, deeming | `norm:L011357.A15.N1`, `sanction:…`, `deem:…` | 13 |

Relations: `refs`, `delegates`, `defines`, `uses_term`, `in` (unit to enclosing unit, forward only), `declared_at`, `def_uses`, `isa`, `same_as` (a sym symbol and a base concept or term with the same name), `at`, `subject`, `cond`, `act`, `exempt`, `alt`, `punishes`, `trigger`, `deems`, `who`. Every relation except `in` is followed in both directions by default. As a result, the closure of a defined term reaches the units that use it, the norms whose condition mentions it, and the sanctions attached to those norms. A whole law is a hub, so it is shown but not expanded unless `--through-laws` is given.

```bash
python3 scripts/18_closure.py 개인정보처리자 --run RUN --out out --depth 2           # Markdown tree
python3 scripts/18_closure.py L011357.A15 --out out --rels refs,delegates,in        # references only
python3 scripts/18_closure.py 공무원 --run RUN --format dot > closure.dot             # Graphviz
python3 scripts/18_closure.py 공무원 --run RUN --format lean > Closure.lean           # recomputed by Lawlean.Check.closure
python3 scripts/18_closure.py --interactive --run RUN --out out                      # build once, query many times
```

A bare name matches every term, sym symbol and base concept with that name. `--group L011357` restricts the match to one law group.

## Limits {#limits}

- The checks see only what the sym IR states. A norm that the model skipped, for example a delegation slot, cannot be checked. A sanction whose trigger is written in words rather than as `@breach` counts toward N2.
- N4 and N5 compare predicate names, so two norms about 제공 to different recipients can still pair up. They are candidates for review, not proofs of conflict.
- R4 and X1 use the snapshot dates in `laws.jsonl`. Questions about which version was in force on a given date belong to `03e_temporal.py snapshot`.
