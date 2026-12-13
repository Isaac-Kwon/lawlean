# Rule-based analyses

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 6. Stage 3: further analyses / 추가 분석 주제 (`03_analyses.py`)

| Output | What it finds | Listed → checked (95%) | Use |
|---|---|---|---|
| `broken_refs.csv` | references to deleted or nonexistent units | 7,526 → about 1,040 broken in the text in force (790 to 1,290); about 780 more only in the later text of 349 laws. Revised extractor: 3,475 rows | missed amendments, drafting errors |
| `delegation_gaps.csv` | delegation clause exists, but no lower instrument cites that article | 3,642 → about 2,700 (2,260 to 3,130), about 1,130 with no implementing article; 47,180 delegating articles, of which 43,474 target statute-level instruments | missing implementing rules |
| `unanchored_subordinate.csv` | lower instrument cites a parent article without a delegation clause | 11,182 → about 9,740 (8,330 to 11,160) | check the legal basis (distinguish 집행명령) |
| `sanction_map.csv` | penalty/fine article → violated article | 27,877 edges → about 21,500 ± 4,300 (in force about 13,400 ± 3,700) | ground truth for Lean `Sanction` |
| `unsanctioned_duties.csv` | statute articles with duties/prohibitions but no attached sanction | 28,120 → about 23,700 ± 4,100 (duties on a private person about 8,100 ± 4,300) | directory vs mandatory provisions (훈시규정 vs 효력규정) |
| `term_conflicts.csv` | the same term defined differently across laws | 1,175 terms → about 595 (436 to 736) | name clashes when merging vocabularies (narrowed in §12.3) |
| `hub_laws.csv` | laws cited most by other laws | top: 자본시장법, 조세특례제한법, 형법, 국토계획법, 민법 | vocabulary priority |
| `open_texture.csv` | frequency of open-texture phrases | "필요하다고 인정" 15k, "지체 없이" 9k, "정당한 사유" 5k | primitive design |
| `pilot_candidates.csv` | statutes with 10–40 articles, a definition article, few external refs | 200 | pilot formalization |
| `pending_changes.csv` | effective date after the reference date (2026-12-09) | 349 laws (346 with a date, 3 with the placeholder 9999-01-01) | amendments not yet in force → versioning |

Counts from run `20261213-005300-analyses-s6a1`: this stage on the graph of `20261212-220727-graph-2e1a` (corpus pinned 2026-12-09). That graph no longer counts a decree's quotation of its parent's delegation as a delegation, so there are fewer delegating articles than in earlier runs.

The listed counts are what the rules produced; the checked figures come from stratified samples judged blind from the statute text, and from joins against law.go.kr data. Every row is a review candidate, not an error. Reference date 2026-12-09; "later text" means the 349 laws whose pinned text takes effect after that date, counted apart from in-force figures. Method, splits and intervals: <https://lawlean.isaack.dev/docs/audit/>.

Topics after the LLM/Lean stages:

- Norm conflicts: one law forbids an act, another allows it. Prove or refute the `Conflict` theorem in Lean (§12.1).
- Depth of exception chains and length of 준용 chains (an interpretive difficulty index).
- Amendment history (§12.2): which articles change often, and how long lower instruments lag behind.
- Linking precedents (precedent-kr) to see how open-texture concepts are actually decided.
