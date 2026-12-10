# Open texture & case law

Expressions such as "justifiable grounds" (정당한 사유), "without delay" (지체 없이), "a reasonable period" (상당한 기간) or "where deemed necessary" (필요하다고 인정하는) leave the decision to courts and agencies. Lawlean neither fills them in nor ignores them; it handles them in four layers, all defined in `Core.lean`.

## 1. One opaque predicate per article (`OT`)

The same phrase can mean different things in different articles, so each predicate takes the phrase **and** the unit ID:

```lean
OT.evaluative "정당한 사유" "L011357.A15.P1"   -- evaluative concepts: justifiable grounds, significantly, serious, unavoidable …
OT.discretion "필요하다고 인정" "L…"          -- discretionary judgment of an agency
```

The formalization only uses these predicates as conditions; it never defines them.

## 2. Time and quantity concepts as thresholds

```lean
OT.timely "지체 없이" uid "통지"   -- := elapsed "통지" w x ≤ OT.threshold "지체 없이" uid
```

The threshold (in days) is `opaque`. When a court says "notifying after 7 days is not without delay", a `ThresholdBound` narrows the range (`hi := 6`) without fixing a value.

## 3. Interpretation sets (`InterpSet`)

Decisions are **interpretation, not norms**. An `Interpretation` records a holding with its source:

| Field | Meaning |
|---|---|
| `src` | holding ID, e.g. `"J219891.H1"` |
| `articles` | provisions interpreted (a former edition looks like `"L001706@58435.A568"`) |
| `ruleType` | `sufficient` (facts → concept), `necessary` (concept → facts), `notSufficient` (counter-example), `definition` (↔) |
| `concept`, `facts` | predicates |

`Interpretation.statement` turns it into a proposition. Interpretations are grouped into an `InterpSet` (`InterpSet.ofList`, `InterpSet.and`), and theorems take the form `I.holds → …`, so every result shows which interpretations it assumed. Swapping the set — Supreme Court only, lower courts included, decisions before a given date — shows how the conclusion changes.

## 4. Three-valued verdicts (`Verdict`)

`Judged I c w x v` specifies whether concept `c` holds in situation `(w, x)` under interpretation set `I`: `.yes`, `.no`, or `.undetermined` when `I` implies neither. **Undetermined points are exactly where discretion and judicial judgment live**, and counting them across all statutes is itself a result.

## Hierarchy and jurisdiction

`Norm` carries a `tier` (`Tier`: constitution > statute > presidential decree > ministerial ordinance > administrative rule > ordinance > local rule) and a `jurisdiction` predicate (where an ordinance applies; national law applies everywhere). `Norm.applies` includes the jurisdiction. `HierarchyConflict upper lower` holds when a lower-tier norm conflicts with a higher-tier one — a candidate for illegality review.

## 3c. Open-texture registry {#3c}

`scripts/03c_open_texture.py --out out [--corpus law --corpus admrule --corpus ordinance]` → `out/open_texture/`

Finds every occurrence in statutes, administrative rules and ordinances and maps it one-to-one to an `OT.*` term:

| Category | Examples | Lean |
|---|---|---|
| evaluative | 정당한 사유, 현저히, 중대한, 부득이한 | `OT.evaluative "phrase" "unit ID"` |
| temporal | 지체 없이, 즉시, 상당한 기간 | `OT.timely "phrase" "unit ID" "event"` |
| discretion | 필요하다고 인정하는, 적절한 조치 | `OT.discretion "phrase" "unit ID"` |

Each registry entry (`registry.jsonl`: `id, phrase, category, unit, doc, lean, precedents`) lists as interpretation candidates the decisions that cite the same article and use the same phrase in their holdings. `by_phrase.csv` gives counts per phrase and the share with a decision attached. When the `holding` task extracts a `threshold`, it becomes a `ThresholdBound`.

## Regression tests from decisions

`lean/Lawlean/Examples/Precedent_Template.lean` shows the intended workflow: record the holding as an `Interpretation`, promote it to an `axiom` only after human approval, and write the decision's facts and outcome as an `example` that the formalized law must reproduce.

```lean
--8<-- "lean/Lawlean/Examples/Precedent_Template.lean"
```
