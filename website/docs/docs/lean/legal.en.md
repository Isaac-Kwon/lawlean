# Law-specific problems

Statutes are more than a list of rules: they conflict and get resolved by meta-rules, change over time, borrow each other's provisions, deem and presume, delegate within limits, count periods in particular ways, and can be struck down by the Constitutional Court. This page covers how Lawlean handles each of these.

- Lean: `lean/Lawlean/Legal.lean` (drafted, not compiled yet)
- Python: `lawlean/graph/legal.py`, `scripts/03d_legal_checks.py`, `scripts/03e_temporal.py`, `scripts/06_conflicts.py`, `scripts/01c_ccourt.py`

## After a conflict is found {#conflicts}

Detection is not the end. Every candidate goes through three steps:

```bash
python scripts/06_conflicts.py collect --out out        # gather candidates, rule-based resolution, attach decisions
python scripts/04_llm_batch.py --out out --task conflict --all   # LLM review
python scripts/06_conflicts.py report --out out         # reader-friendly list
```

```mermaid
flowchart LR
  D1[03d term-scope conflicts] --> C
  D2[03d ultra vires] --> C
  D3[03e amendment drift] --> C
  D4[LLM ir issues] --> C
  D5[Lean Conflict proofs] --> C
  C[06 collect<br>candidates.jsonl] --> L[04 --task conflict]
  L --> R[06 report<br>report.md · report.csv · conflicts.json]
```

1. **Triage**: extraction error, formalization error (IR or Lean misread the text), no conflict (scopes don't overlap), or real conflict. Errors go back to IR/Lean regeneration.
2. **Resolution rules, in order**: lex superior (`Tier`) → explicit override ("…에도 불구하고" *notwithstanding*, "다른 법률에 특별한 규정이 있는 경우" *where another Act provides otherwise*) → lex specialis (narrower scope, `MoreSpecific`) → lex posterior (later promulgation). `Resolves a b r` states what it means for rule `r` to be applied correctly.
3. **Unresolved → needs interpretation**, bundled with the decisions citing either article.
4. **Counterexample**: the LLM writes the concrete facts under which both cannot hold (`Counterexample`).
5. **Output**: `conflicts/report.md`, `report.csv`, and `conflicts.json` (schema `lawlean.conflicts/v1`, for the viewer).

Amendment drift is a legislative-maintenance issue rather than a norm conflict: the review marks it `no_conflict` with "needs updating" in the reasoning.

## Time: editions and points in time {#time}

- The legalize-kr git history is a version chain for each law. Commit dates are promulgation dates; the effective date is in each version's frontmatter. Before 1970 the git dates collapse, so those results are flagged `ambiguous`.
- In Lean, `Validity` gives a norm its validity interval and `VNorm` pairs a norm with it; `inForceAt ns d` picks the norms in force at date `d`, and `ConsistentAt ns d` states that they do not conflict.

| Command | Does | Output |
|---|---|---|
| `03e_temporal.py drift` | for each reference to a unit that no longer exists, walk the target law's chain back, find the amendment that removed it, and check whether the citing law was amended afterwards | `temporal/drift.csv`, `drift_summary.md` (`drift_src_not_updated` = citing law never updated) |
| `03e_temporal.py snapshot --at DATE` | the editions in force at a date | `temporal/in_force_<date>.jsonl` → input for `ConsistentAt` |
| `03e_temporal.py diff --at A --at2 B [--law X]` | what changed between two dates; with `--law`, unit by unit | `temporal/diff_<A>_<B>.csv` — find the amendment that introduced a conflict |

All three take `--history-git data/legalize-kr.git`. Decisions are tied to the edition in force at the decision date (stage 2c); when no edition is found the result carries a `version_note` and is never silently replaced with the current text. Transitional rules in addenda ("종전의 규정에 따른다", *the former provisions apply*) are extracted to `legal/transitional.jsonl` → `Transitional` (old rule for facts before the cut-over, new rule after).

## Structures specific to statutes {#structures}

`scripts/03d_legal_checks.py --out out --repo data/legalize-kr` → `out/legal/`

| Structure | Korean | Extracted to | Lean |
|---|---|---|---|
| *Mutatis mutandis* | 준용 (+ "이 경우 'A'는 'B'로 본다" substitutions) | `mutatis.jsonl` | `Mutatis.toNorm` |
| Deeming (irrebuttable) | 간주 "…로 본다" | `deeming.jsonl`, kind=deeming | `Deeming` |
| Presumption (rebuttable) | 추정 "…로 추정한다" | `deeming.jsonl`, kind=presumption | `Presumption` (with `rebut`) |
| Nested exceptions | main text < proviso < proviso to the proviso | IR `exceptions` | `Defeasible.Outcome` |
| Limits of delegation | 위임입법의 한계 | `ultra_vires.csv` | `DelegationScope`, `UltraVires` |
| Periods | 기간 (Civil Act Art. 157 first day excluded, Art. 160, Art. 161 holidays roll over) | `periods.jsonl`, `lawlean.graph.legal.deadline()` | `Period`, `WithinPeriod` |
| Definition scope | 정의 범위 ("in this Act / chapter / article") | `term_scope_conflicts.csv` | per-law vocabulary namespace |
| Constitutional decisions | 위헌 · 헌법불합치 · 한정위헌 | `cc_decisions.jsonl` (+ `01c_ccourt.py`) | `CCDecision.voidFrom` |
| General principles | 신의칙 · 권리남용 · 비례원칙 (good faith, abuse of rights, proportionality) | caveat on conclusions | `GeneralPrincipleCaveat` |
| Territorial scope | 조례의 지역 | `Norm.jurisdiction` | `Norm.jurisdiction` |

`term_scope_conflicts.csv` keeps only differing definitions between laws that cite each other (Act and its Decree, etc.) — the real candidates. `ultra_vires.csv` lists decrees and rules that say "as prescribed by Decree under Article N of the Act" where Article N has no delegation clause.

### Constitutional Court decisions {#ccourt}

legalize-kr and precedent-kr do not contain them, and statute text carries only about 13 "struck down" annotations (03d picks those up). For full coverage:

```bash
python scripts/01c_ccourt.py import --file decisions.csv   # case_no, decided, result, law, article, deadline
python scripts/01c_ccourt.py fetch --oc <your OC id>       # open.law.go.kr API (endpoint not yet verified)
```

Results (`unconstitutional`, `nonconforming`, `limited_unconstitutional`, `limited_constitutional`, `constitutional`, `dismissed`, with an optional deadline for nonconformity) are merged by 03d into `legal/cc_decisions.jsonl`; `CCDecision.voidFrom` gives the date from which a provision is void.

!!! warning "Formal conclusions"
    A formal conclusion is only formal: general principles such as good faith can change the outcome of an individual case. Reports say so.

## Full source

??? abstract "lean/Lawlean/Legal.lean"
    ```lean
    --8<-- "lean/Lawlean/Legal.lean"
    ```
