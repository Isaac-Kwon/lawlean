# Methodology

## In one line

> Statute text → (rules) enumeration & IDs → (rules) reference & defined-term graph → (rules) consistency analyses
> → (LLM) classification → (LLM) intermediate representation (IR) → (LLM) Lean declarations → (Lean) compile & conflict checks → human review

## Design principles

### 1. Rules for what is deterministic, the LLM only for interpretation

Article numbering, reference targets and the scope of defined terms can be captured almost exactly with text patterns. Handing these to an LLM gives different results on the same input and makes errors hard to trace. Stages 1–3 are therefore plain Python scripts, and the LLM only receives already-resolved references and definitions and extracts the **logical structure of norms**.

### 2. Input packets

What the LLM sees is one article plus all the context needed to understand it:

- the law, the location and the full article text (with unit IDs)
- the defined terms used in the article and their definitions
- the extracted references and the opening text of each target
- delegation targets (subordinate decrees) and back-references from them

The LLM is told not to fill gaps with knowledge outside the packet (case law, doctrine, common sense).

### 3. Go through an intermediate representation

We do not generate Lean straight from the text. Norms are first decomposed into a JSON intermediate representation (IR). The IR can be read and fixed by people, validated against a schema, and reused for outputs other than Lean (a graph DB, a rule engine).

### 4. Keep open texture open

Concepts like "justifiable grounds" (정당한 사유), "a reasonable period" (상당한 기간) or "deems it necessary" (필요하다고 인정) are left to the judgment of courts and agencies. Turning them into numbers or conditions would make the formalization claim more than the law does. Such concepts are declared as `opaque` predicates and recorded in an `open_texture` list for human review. Any new `axiom` also needs human approval.

### 5. Pin versions

Every result records the legalize-kr commit hash, the 법령MST (edition), the model name and tag, and a hash of the prompt files. Statutes keep changing; without "which edition, translated by which model", results cannot be reproduced.

## Quality control

| Means | What | Status |
|---|---|---|
| Regression tests | `tests/test_refs.py`: reference extraction cases. Add a line for every error found | in place |
| Automatic IR checks | every ID in the IR exists in `units.jsonl`; every atom in `condition_logic` is defined; refs agree with the packet | planned |
| Sample audit | a person compares a random 5% of articles per law with their IR | in operation |
| Compile feedback | Lean errors are fed back into stage 4d (repair loop) | in place |

## Recommended order

1. Check `Core.lean` with `lake build` on a machine with Lean.
2. Pick pilot laws: the Personal Information Protection Act (many definitions, practically important) plus two small laws from the top of `pilot_candidates.csv` (e.g. the Punishment of Minor Offenses Act, the Seawall Management Act).
3. Run `--ping` → `classify` → `refcheck` → `ir` → `lean` → `05_lean_check` on the pilot laws only, collect the error types, and fix prompts and schemas.
4. Freeze IR schema v1, then run `classify` on everything (200k articles; about 3 days at 4 workers and 5 s per article *[assumption]*). Use the `skip`/`ready` ratio to narrow the IR targets.
5. IR → Lean starting with the vocabulary layer of the most-cited laws (Civil Act, Criminal Act, …).

!!! note "Notation"
    On this site, *[assumption]* marks something not confirmed against the data, and *[decision needed]* marks something a person has to decide.
