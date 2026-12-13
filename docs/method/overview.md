# Overview, pipeline stages and full runs

Section numbers (§) follow the index in [INSTRUCTIONS.md](../../INSTRUCTIONS.md).

## 0. Summary / 한 줄 요약

> statute text → (rules) enumeration and IDs → (rules) reference and defined-term graph → (rules) consistency analyses
> → (LLM) classification → (LLM) intermediate representation (IR) → (LLM) Lean declarations → (Lean) compile and conflict checks → human review

The LLM only gets **what rules cannot do**. IDs, structure, reference resolution and definition scope are produced first by deterministic (reproducible) scripts, and the LLM receives them as an input **packet**. That way, when a local qwen-family model is wrong, you can trace where it went wrong.
LLM 에는 규칙으로 풀 수 없는 부분만 맡긴다.

---

## 1. Pipeline / 단계별 파이프라인

The table lists the original stages. The current list of scripts, including the symbolic IR path, is in the [pipeline manual](../pipeline-manual.md).

| Stage | Script | LLM | Output | Note |
|---|---|---|---|---|
| 1 enumerate | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | ~1 min for all |
| 2 graph | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json`, `article_order/` | ~1 min |
| 3 analyses | `03_analyses.py` | ✗ | `analysis/*.csv`, `summary.md` | 20 s |
| 4a classify | `04_llm_batch.py --task classify` | ✓ | `llm/classify/` | once per article |
| 4b refcheck | `04_llm_batch.py --task refcheck` | ✓ | `llm/refcheck/` | only articles with ambiguous/broken refs |
| 4c IR | `04_llm_batch.py --task ir` | ✓ | `llm/ir/` | core stage |
| 4d Lean draft | `04_llm_batch.py --task lean` | ✓ | `llm/lean/` | input is the IR only |
| 5 compile | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | errors fed back to 4d |
| 1b extension corpora | `01b_enumerate_ext.py --corpus admrule/ordinance/precedent` | ✗ | `docs_*.jsonl`, `units_*.jsonl` | §10 |
| 1c Constitutional Court | `01c_ccourt.py` | ✗ | `ccourt.jsonl` | §12.3 |
| 2a alias table | `02a_alias_table.py` | ✗ | `aliases_global.json` | short names like "보조금법" |
| 2b extension graph | `02b_ext_graph.py` | ✗ | `edges_admrule/ordinance.jsonl` | jurisdiction-scoped names |
| 2c precedent graph | `02c_precedent_graph.py` | ✗ | `edges_precedent.jsonl`, `versions/` | old versions materialized lazily |
| 3b/3c extension analyses | `03b_ext_analyses.py`, `03c_open_texture.py` | ✗ | `analysis_ext/`, `open_texture/` | §6, §5.6 |
| 3d law-specific structure | `03d_legal_checks.py` | ✗ | `legal/` | §12.3 |
| 3e time | `03e_temporal.py` | ✗ | `temporal/` | §12.2 |
| 3f cycles | `03f_unit_cycles.py` | ✗ | `analysis/unit_cycles.*` | §12.4 |
| 3g implicit terms | `03g_implicit_terms.py` | ✗ | `implicit_terms.jsonl`, `implicit_terms_report.md` | §12.5 |
| 4e precedent holdings | `04_llm_batch.py --task holding --corpus precedent` | ✓ | `llm/holding/` | §5.7 |
| 4f conflict review | `04_llm_batch.py --task conflict` | ✓ | `llm/conflict/` | §12.1 |
| 6 conflicts | `06_conflicts.py collect/report` | ✗ | `conflicts/` | §12.1 |
| 7 visualization | `07_visualize.py` (deprecated: the viewer's law map and network replace `laws` and `ego`) | ✗ | `viz/*.html` | [QUICKSTART](../../QUICKSTART.md#visualization) |
| review | (human) | | primitives, axioms, open-texture list | |

Before running 4a on every law, **run 4a–5 end to end on 3–5 pilot laws** to freeze the IR schema (§8).

---

## 8. Recommended order / 권장 진행 순서

1. Check Core.lean and Legal.lean with `lake build` on a machine with Lean.
2. Pick pilot laws: 개인정보 보호법 (many definitions, important in practice) plus two small laws near the top of `pilot_candidates.csv` (e.g. 경범죄 처벌법, 방조제 관리법).
3. Run `--ping` → `classify` → `refcheck` → `ir` → `lean` → `05_lean_check` on the pilots only, collect error types, and fix prompts and schemas. Use `bench_llm.py --make-gold` to start a gold set.
4. Freeze IR schema v1, then run `classify` on everything (208k articles; about 3 days at 4 workers and 5 s per article **[assumption]**). Use the `skip`/`ready` ratio to narrow the IR targets.
5. Go IR → Lean starting from the vocabulary of hub laws (민법, 형법, …).

---

## 11. Full run / 전체 실행

```bash
scripts/run_all.sh data out        # everything, resumable (QUICKSTART.md)
# or separately:
scripts/run_rules.sh data out
OLLAMA_HOST=http://<tailscale>:11434 WORKERS=4 scripts/run_llm_all.sh out 0/1
```
- `04_llm_batch.py --all --corpus law` follows the dependency order of `law_order.json` (targets first). Order inside an SCC does not matter.
- With several servers, split by document with `--shard i/n` (`SHARD=` in run_all). Results are appended per document; successful keys are skipped on rerun. Progress: `llm/{task}/_progress.json`.
- Scale **[assumption: 5 s per article, 4 workers]**: 208k statute articles × (classify + ir + lean) ≈ 10 days; 125k precedent holdings ≈ 2 days. Decide on ordinance IR (2.29M articles) after narrowing with classify. Measure real throughput with `bench_llm.py`.
