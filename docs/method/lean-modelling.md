# Lean modelling conventions

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 5. Lean modelling conventions (`lean/Lawlean/Core.lean`, `Legal.lean`) / Lean 모델링 규약

### 5.1 Basic types
- **Single sort:** `Entity` covers people, agencies, information and things, and `World` is a situation. Defined terms, conditions and actions are all `Pred := World → Entity → Prop`.
- **`Norm`:** {src, kind, tier, jurisdiction, subject, cond, act, exc, excRefs, overrides}, with `Norm.applies`, `violatedBy`, `licenses` and `Conflict`.
- **`Delegated τ`, `Sanction`:** record delegations and sanctions. Time, conflict resolution, 준용, 간주/추정 and the like live in `Legal.lean` (§12).
- **Example:** `lean/Lawlean/Examples/PIPA_A15.lean` is an early hand-written sketch of 개인정보 보호법 제2조 and 제15조제1항 (it drops the object of the act; tests use it as a negative example). `lean/Lawlean/Examples/PIPA_A15_Reading.lean` is the full hand-written reading of 제15조제1항–제3항 with 시행령 제14조의2: each word is a shared element (nouns, events, roles, relations such as «귀속» and «목적의»), open words are kept per unit, `Sym.NormB` norms reuse the same symbols across paragraphs, verbatim `Source` text checked against the corpus, and contested readings as named `Assumption`s.
- **Build:** `cd lean && lake build` passes on Lean v4.36.0 (18 jobs, checked 2026-12-09 at 1c4085a; toolchain pinned in `lean/lean-toolchain`). There is no CI yet: re-run it after changing Lean files or regenerating examples.

### 5.2 Two layers (for the giant cycle) / 2층 구조
1. **Vocabulary** `Lawlean/Vocab/L{id}.lean`: defined terms (`def`), primitives (`opaque`), delegation placeholders. Terms only refer to terms. §12.4 measured this graph: 61 small cycles (max 8 articles, all within one law) → order per article and put each cycle in one `mutual` block.
2. **Norms** `Lawlean/Norms/L{id}.lean`: `Norm` values. Another provision is referenced either through its condition/action predicates (vocabulary layer) or only as a `Uid` string (`excRefs`, `overrides`, `forViolationOf`). Norm files therefore need not import each other.
3. **Checks** `Lawlean/Checks/`: gathers norms across laws and states or proves properties such as `Conflict` and `ConsistentAt`.

### 5.3 Names
- Norms and units: the part of the ASCII ID after the law (`namespace Lawlean.L011357`, `def A15.P1 : Norm`).
- Defined terms and primitives: Korean as written, `«개인정보처리자»` (Lean 4 does not accept Hangul as identifier characters without «»).
- **[decision needed]** whether to use romanized or English names instead of Korean identifiers. The current choice keeps the source wording.

### 5.4 Mutatis, deeming, delegation / 준용·간주·위임
- **준용:** copy the target norm, with the "reading changes" (substitution of subjects and agency names) recorded in the IR, and build it in Lean as `Mutatis.toNorm` (`{ base with subject := …, src := "the citing provision" }`).
- **간주 (deeming):** when the condition holds, the predicate is *defined* true → in the vocabulary layer, extend the `def` (∨) or state `Deeming` as an axiom. **추정 (presumption)** is a `Presumption` with a `rebut` predicate, so it can be defeated.
- **위임 (delegation):** `opaque` until the lower instrument is formalized. When the lower instrument has a `delegation_fill` definition, replace the opaque with it.

### 5.5 Forbidden
- `sorry`, or an `axiom` without grounds. Every new axiom goes on the primitives list and needs human approval.
- Making open-texture concepts ("정당한 사유", "상당한 기간") concrete with arbitrary numbers or conditions. Leave them `opaque` and list them under `open_texture`.

### 5.6 Open texture / 불확정 개념 (사법적 유동성)
Expressions left to courts or agencies, such as "정당한 사유", "지체 없이", "상당한 기간" and "필요하다고 인정하는", are handled in four layers (`OT`, `InterpSet`, `Verdict`, `ThresholdBound` in `Core.lean`):

1. **An opaque predicate per provision.** The same "정당한 사유" can mean different things in different articles, so it is written `OT.evaluative "정당한 사유" "L…A15.P1"`, taking the unit ID as an argument. Formalization uses it only as a condition and never fills in its content.
2. **Temporal and quantitative concepts become threshold parameters.** `OT.timely "지체 없이" uid "통지"` is defined as `elapsed ≤ OT.threshold …` with an opaque threshold. If a court says "7 days is a delay", only the range is narrowed: `ThresholdBound {hi := 6}`.
3. **Interpretation sets (`InterpSet`).** Precedent interpretations (`Interpretation`) are bundled with their sources. Theorems take the form `I.holds → …`, so it is explicit which interpretations they assume. Swapping the set (Supreme Court only, lower courts included, precedents before a date) shows how conclusions change.
4. **Three-valued verdict (`Verdict`).** `Judged I c w x` looks at every reading of the concept that the set admits (`InterpSet.Admits`): `.yes` if it holds under all of them, `.no` if under none, `.undetermined` if admitted readings disagree: that is the point of discretion or judicial judgment. Counting such points across all statutes is itself a result.

Pipeline: `03c_open_texture.py` registers every occurrence with its `OT.*` expression (`open_texture/registry.jsonl`). It attaches, as candidate interpretations, precedents that cite the same article and use the same phrase in their holdings. When the holding task extracts a `threshold`, it becomes a `ThresholdBound`.

### 5.7 Hierarchy, territory, precedents / 위계·지역·판례
- **Hierarchy and territory:** `Norm.tier` (`Tier`: constitution > statute > presidential decree > ministerial decree > administrative rule > ordinance > local rule) and `Norm.jurisdiction` (the area an ordinance applies to). `HierarchyConflict upper lower` means a lower norm conflicts with an upper one, a candidate for illegality review. Resolution rules are in §12.1.
- **Precedents:** they are interpretations, not norms (`Interpretation`: sufficient / necessary / notSufficient / definition). Only human-approved ones enter a set. A precedent's facts and conclusion serve as `example` regression tests (`Examples/Precedent_Template.lean`).
