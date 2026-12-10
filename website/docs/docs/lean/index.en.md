# Lean design

The shared types live in `lean/Lawlean/Core.lean`.

!!! warning
    `Core.lean` was first drafted without a Lean compiler; check it with `lake build`.

## Basic types

| Name | Definition | Meaning |
|---|---|---|
| `Uid` | `String` | statutory unit ID (`"L011357.A15.P1.I2"`) |
| `World` | `opaque` | situation (facts). If time is needed, it goes inside World |
| `Entity` | `opaque` | every individual: people, bodies, information, things (one-sorted) |
| `Pred` | `World → Entity → Prop` | basic shape of defined terms, conditions and acts |
| `Rel` | `World → Entity → Entity → Prop` | binary relation (e.g. x is the data subject of y) |
| `Modality` | inductive | obligation, prohibition, permission, power, right, deeming, presumption, constitutive, declaration |
| `Tier` | inductive | rank in the legal hierarchy: constitution, statute, presidential, ministerial, administrative, ordinance, localRule |
| `Norm` | structure | one norm |
| `Delegated τ` | structure | placeholder for content delegated to subordinate law |
| `Sanction` | structure | a sanction and the provisions whose violation it punishes |

**Why one-sorted**: each law draws the lines between "person", "body", "information" and "thing" differently, and defined terms cut across them (a "personal information controller" covers public institutions, corporations, organizations and individuals). Separate sorts would make type conversions explode when vocabularies from different laws are merged. Kinds are expressed as predicates (`Pred`) instead.

## Norms (`Norm`)

A norm = **subject · condition · modality · act** + lists of exceptions and overrides. When `cond` holds and `exc` does not, the modality applies to `subject` with respect to `act`.

| Field | Meaning |
|---|---|
| `src` | source unit ID |
| `kind` | `Modality` |
| `tier` | `Tier` (default `.statute`) |
| `jurisdiction` | where it applies (ordinances); national law: everywhere |
| `subject`, `cond`, `act` | subject, condition and act predicates |
| `exc` | proviso in the same article ("provided that …") |
| `excRefs` | IDs of other provisions that create exceptions |
| `overrides` | IDs of provisions set aside by "notwithstanding …" |

Derived notions:

- `Norm.applies n w x`: within the jurisdiction, x is a subject, the condition holds, and no exception applies
- `Norm.violatedBy n w x`: an obligation not performed, or a prohibition breached
- `Norm.licenses n w x`: a permission, power or right norm justifies the act
- `Conflict n m`: in some situation, an act that `n` makes a violation is licensed by `m`
- `HierarchyConflict upper lower`: a lower-tier norm conflicts with a higher-tier one (candidate for illegality review)

Open-textured concepts (`OT`), case-law interpretations (`Interpretation`, `InterpSet`) and three-valued verdicts (`Verdict`) are described in [Open texture & case law](open-texture.md); validity in time, conflict resolution, *mutatis mutandis*, deeming and presumption, delegation limits, periods and Constitutional Court decisions (`Legal.lean`) in [Law-specific problems](legal.md).

## Two-layer design {#two-layer}

The law reference graph has a cycle of 2,290 laws, so we cannot have one Lean file per law importing each other. Instead the layers are split.

```mermaid
flowchart TB
  subgraph V[Vocabulary layer Lawlean/Vocab/L{id}.lean]
    v1[defined terms: def]
    v2[primitives: opaque]
    v3[delegation placeholders]
  end
  subgraph N[Norm layer Lawlean/Norms/L{id}.lean]
    n1[Norm values]
  end
  subgraph C[Analysis layer Lawlean/Checks/]
    c1[state & prove Conflict etc.]
  end
  V --> N --> C
  N -. other norms only by Uid string .-> N
```

1. **Vocabulary layer**: defined terms (`def`), primitives (`opaque`), delegation placeholders. They refer only to each other, and dependencies between defined terms are mostly acyclic *[assumption: circular definitions are checked by refcheck]*.
2. **Norm layer**: `Norm` values. To refer to another provision, a norm either uses that provision's *condition/act predicates* (vocabulary layer) or points at the norm itself by `Uid` string only (`excRefs`, `overrides`, `forViolationOf`). Norm-layer files therefore never need to import each other.
3. **Analysis layer**: gathers norms from several laws to state and prove properties such as `Conflict`.

How strictly the order matters depends on the kind of reference. Norms mention other provisions only by `Uid`, so reference cycles never block compilation. Definitional dependencies do, but [stage 3f](../pipeline/graph.md#cycles) found only **61 small cycles of defined terms (at most 8 articles, always inside one law)**. The vocabulary layer can therefore be ordered per article (topological order of the term graph), with each of the 61 groups in one `mutual` block; the split no longer has to follow the 2,290-law component.

## Naming

- Norms and provision units: the part of the ID after the law. `namespace Lawlean.L011357`, `def A15.P1 : Norm`.
- Defined terms and primitives: the Korean wording, `«개인정보처리자»`.
- The first docstring line of a defined term records its source as `@[law "L011357.A2.I1"]`.
- *[decision needed]* whether to use romanized or English names instead of Hangul. The current choice favors keeping the original wording.

## Mutatis mutandis, deeming, delegation

| Device | Lean form |
|---|---|
| *Mutatis mutandis* (준용) | copy the target norm and apply reading changes (substituting subjects or bodies): `{ base with subject := …, src := "applying provision" }`. The reading changes are spelled out in the IR `issues` |
| Deeming (`deeming`, 간주) | when the condition holds the predicate is *defined* true → extend the vocabulary-layer `def` with ∨ |
| Delegation (위임) | `opaque` until the subordinate law is formalized; replaced by the decree's `delegation_fill` definition when there is one |

## Forbidden

- `sorry`, or an `axiom` without grounds. A new axiom must be listed in primitives and approved by a person.
- Making open-textured concepts ("justifiable grounds", "a reasonable period") concrete with arbitrary numbers or conditions → keep them `opaque` and list them under `open_texture`.

## Full source

??? abstract "lean/Lawlean/Core.lean"
    ```lean
    --8<-- "lean/Lawlean/Core.lean"
    ```
