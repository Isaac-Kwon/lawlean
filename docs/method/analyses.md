# Rule-based analyses

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 6. Stage 3: further analyses / 추가 분석 주제 (`03_analyses.py`)

| Output | What it finds | Count | Use |
|---|---|---|---|
| `broken_refs.csv` | references to deleted or nonexistent units | 7,526 (1.4k deleted) | missed amendments, drafting errors |
| `delegation_gaps.csv` | delegation clause exists, but no lower instrument cites that article | 3,642 / 47,180 delegating articles | missing implementing rules |
| `unanchored_subordinate.csv` | lower instrument cites a parent article without a delegation clause | 11,182 | check the legal basis (distinguish 집행명령) |
| `sanction_map.csv` | penalty/fine article → violated article | 27,877 edges | ground truth for Lean `Sanction` |
| `unsanctioned_duties.csv` | statute articles with duties/prohibitions but no attached sanction | 28,120 | directory vs mandatory provisions (훈시규정 vs 효력규정) |
| `term_conflicts.csv` | the same term defined differently across laws | 1,175 terms | name clashes when merging vocabularies (narrowed in §12.3) |
| `hub_laws.csv` | laws cited most by other laws | top: 자본시장법, 조세특례제한법, 형법, 국토계획법, 민법 | vocabulary priority |
| `open_texture.csv` | frequency of open-texture phrases | "필요하다고 인정" 15k, "지체 없이" 9k, "정당한 사유" 5k | primitive design |
| `pilot_candidates.csv` | statutes with 10–40 articles, a definition article, few external refs | 200 | pilot formalization |
| `pending_changes.csv` | effective date after the reference date (2026-12-09) | 346 | amendments not yet in force → versioning |

Counts from run `20261213-005300-analyses-s6a1`: this stage on the graph of `20261212-220727-graph-2e1a` (corpus pinned 2026-12-09). That graph no longer counts a decree's quotation of its parent's delegation as a delegation, so there are fewer delegating articles than in earlier runs.

These numbers are **first-pass rule-based estimates**. delegation_gaps and unsanctioned_duties in particular probably have many false positives: the lower instrument may spell out the content instead of citing "법 제N조", or the sanction may sit in another law.

Topics after the LLM/Lean stages:

- Norm conflicts: one law forbids an act, another allows it. Prove or refute the `Conflict` theorem in Lean (§12.1).
- Depth of exception chains and length of 준용 chains (an interpretive difficulty index).
- Amendment history (§12.2): which articles change often, and how long lower instruments lag behind.
- Linking precedents (precedent-kr) to see how open-texture concepts are actually decided.
