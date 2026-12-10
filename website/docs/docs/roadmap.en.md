# Roadmap

## Goal: Lean analysis of every law

| Area | Status |
|---|---|
| Enumeration, reference graph, rule-based analyses — statutes | done (5,786 laws) |
| Same for administrative rules, ordinances, decisions, former editions | done (stages 1b–3c) |
| LLM tasks classify / refcheck / ir / lean / holding | prompts, scripts, resumable batch runner ready |
| LLM speed and accuracy benchmark, gold sets | tool ready, gold sets to be labelled |
| Lean core: norms, hierarchy, jurisdiction, open texture, interpretations | drafted, `lake build` pending |
| Conflict triage & resolution, time (drift/snapshot/diff), statute-specific structures, Constitutional Court decisions | rule stages and LLM review ready; `Legal.lean` drafted, not compiled |
| Viewer and visualization | v0 |

Next steps, in order:

1. Confirm `Core.lean` compiles.
2. Label gold sets and pick the model, backend and thinking settings with [bench_llm](pipeline/bench.md).
3. Run stages 4a–5 end to end on 3–5 pilot laws → freeze IR schema v1.
4. `classify` every article → narrow the formalization targets.
5. IR → Lean, starting with the vocabulary layer of the most-cited laws, then the norm layer and the analysis layer (`Conflict`, `HierarchyConflict`, undetermined points).
6. Decision holdings → `Interpretation` / `ThresholdBound`, with regression tests.

Conflict resolution, the temporal model and statute-specific structures are described in [Law-specific problems](lean/legal.md).

## Known limitations

- **Addenda**: transitional rules ("종전의 규정에 따른다") are extracted; other addenda content is not modelled yet.
- **Constitutional Court decisions** need an external list or the open.law.go.kr API (`01c_ccourt.py fetch` is not verified yet).
- **Annexes** (tables, forms) are only links in legalize-kr; their content must be fetched separately from law.go.kr.
- **`term_uses` false matches**: longest string match also hits compounds (the defined term "처리" (processing) inside "처리자" (controller) or "처리방침" (processing policy)). A morphological analyzer (kiwi etc.) is under consideration.
- **Preceding article (前條)** resolution approximates branch articles and marks the result `ambiguous`.
- **Former editions before 1970** cannot be told apart in the git history (all dated 1970-01-01) and are marked `ambiguous`.
- **Viewer** links reference text by string search, so repeated phrases can be misplaced; the relationship map shows one hop only; there is no edition-comparison view.

## Open decisions

- Include lower-court decisions, or the Supreme Court only.
- Local ordinance scope for IR: all 297 bodies, or pilot local governments first (2.29M articles in total).
- Romanized or English Lean identifiers instead of Hangul.
- Whether to cover the full amendment history beyond the editions decisions cite.
