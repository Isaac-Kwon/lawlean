# Evaluation

How we judge whether the formalization matches the statutes.

## Premise

Full correctness can never be confirmed. The source is natural language, parts of it are deliberately open to interpretation, and there is no authoritative formal version to compare against. A Lean file that builds is only well-typed; it may still say something the statute does not. So every method below can raise or lower our confidence and point to places worth reading, but none of them certifies a result. Their output is a list of **review candidates**, not errors.

The methods are meant to be independent of each other, so that a mistake that slips past one has a chance of being caught by another.

## Order of work

Numbers first, model reruns last:

1. Count and measure over the whole result set, with rules.
2. Look for outliers and group them by likely cause.
3. Fix selectively: the parser, the rules, the prompt, or only the affected articles.
4. Rerun everything only when nothing narrower works.

## Methods

Status: **available** means the code is in this repository; **planned** means it is not built yet.

| Method | Question it asks | Status |
|---|---|---|
| Numeric anomaly detection | Which laws or articles look unlike the rest (acceptance rate, retries, norm counts, symbol counts, defect counts)? | partly available |
| Parser validation and Lean build | Is the formula well-formed and well-typed? | available |
| Defect checks | Do the graph and the norms contain patterns that deserve a look? | available |
| Citation network vs Lean | Does Lean link the provisions that the text links? | planned |
| Grounding | Does every predicate and term come from the text or a known definition? | planned |
| Must-pass / must-fail | Can we prove what clearly follows, and fail to prove what clearly does not? | planned |
| Back-translation | Does a plain-text rendering of the Lean still say what the article says? | planned |
| Gold set | How close is the model to labelled answers? | available |
| Human sampling | What does a reader find that no rule finds? | manual |

### Numeric anomaly detection and targeted fixes

Run reports (`scripts/13_sym_run.py` writes `report.md`; `scripts/16_sym_compare.py` compares runs; `scripts/18_batch_stats.py` breaks down batch usage) give rates per law and kind. An unusual value is a reason to open a few articles, find the cause, and rerun only what that cause affects. The finer anomaly measures, such as words that disappear between source and Lean, are planned.

### Parser validation and Lean build

`lawlean/lean/symir.py` rejects malformed formulas, and the model is asked again with the error. Lean then type-checks the generated files (`lake build`). This catches broken output, not wrong meaning.

### Defect checks

`scripts/17_check.py` applies a catalogue of defect classes (`lawlean/lean/defects.py`) to the reference graph and the symbolic IR: dangling references, sanctions with no identifiable duty, obligation and prohibition of the same act, conditions that can never hold, and so on. Many classes are written twice, in Python and in Lean, and the two counts must agree. Agreement shows that the check is implemented consistently, not that a finding matters legally.

### Network vs Lean cross-check

The rule-based citation and term graph is built without any model. If article A cites article B, or uses a term that B defines, one expects some trace of that link in A's norms. A link present on one side and missing on the other is a candidate: the model dropped a condition, the rules missed a reference, or the citation has no logical role.

### Grounding

Every predicate and term in a norm should be traceable to the article text, to a defined term supplied with it, to a definition in a cited law, or to the base vocabulary. A word with no such source may have leaked from a prompt example or from another law. Ungrounded terms are ranked and reviewed.

### Must-pass and must-fail proofs

A small suite of statements with known answers. Must-pass statements have to be provable (for example, a clear case of a stated duty). Must-fail statements have to be **rejected** (for example, the conclusion still following after a proviso has been removed, or with obligation and prohibition swapped). The second kind matters because an over-strong or contradictory formalization proves too much. Generated mutants of real norms can extend the suite. A passing suite says nothing about statements it does not contain.

### Back-translation comparison

Lean is rendered back into plain Korean by fixed templates, without a model, and compared with the source: which content words are missing, which objects of a verb were dropped. A difference in wording is expected; a missing object or condition is a candidate.

### Gold set

[`gold/`](../gold/README.md) holds labelled norms for a few laws, scored by `scripts/bench_llm.py` and compared across runs by `scripts/16_sym_compare.py`. Two limits apply: the labels were drafted by a model and are not yet reviewed by a person, and a few laws do not represent the whole corpus. Treat the scores as a measure of agreement with a strong draft.

### Human sampling

A person reads a random sample of articles per law next to their norms and Lean. This is the only method that can notice a kind of mistake nobody has thought of. Record what was sampled and what was found, and turn a repeated finding into a rule or a test.

## Recording results

With every result keep the corpus commit, 법령MST, model name and prompt file hash, so that a change in the numbers can be traced to its cause.
