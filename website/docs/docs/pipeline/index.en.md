# Pipeline overview

Lawlean covers four corpora from the legalize-kr family: **statutes** (legalize-kr), **administrative rules** (admrule-kr), **local ordinances and rules** (ordinance-kr) and **court decisions** (precedent-kr), plus **former editions** of statutes taken from legalize-kr's git history.

## Stages

| Stage | Script | LLM | Main outputs | Page |
|---|---|:-:|---|---|
| 1 Enumerate statutes | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | [1. Enumeration](enumerate.md) |
| 1b Enumerate other corpora | `01b_enumerate_ext.py --corpus admrule\|ordinance\|precedent` | ✗ | `docs_*.jsonl`, `units_*.jsonl` | [Other corpora](corpora.md) |
| 1c Constitutional Court decisions | `01c_ccourt.py import\|fetch` | ✗ | `ccourt.jsonl` | [Law-specific problems](../lean/legal.md#ccourt) |
| 2a Abbreviation table | `02a_alias_table.py` | ✗ | `aliases_global.json` | [Other corpora](corpora.md#2a) |
| 2 Statute graph | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json` | [2. Reference graph](graph.md) |
| 2b Admin rule / ordinance graph | `02b_ext_graph.py --corpus …` | ✗ | `edges_admrule.jsonl`, `edges_ordinance.jsonl` | [Other corpora](corpora.md#2b) |
| 2c Case-law graph | `02c_precedent_graph.py` | ✗ | `edges_precedent.jsonl`, `versions/` | [Other corpora](corpora.md#2c) |
| 3 Statute analyses | `03_analyses.py` | ✗ | `analysis/*.csv` | [3. Analyses](analyses.md) |
| 3b Cross-corpus analyses | `03b_ext_analyses.py` | ✗ | `analysis_ext/*.csv` | [3. Analyses](analyses.md#3b) |
| 3c Open-texture registry | `03c_open_texture.py` | ✗ | `open_texture/registry.jsonl` | [Open texture & case law](../lean/open-texture.md) |
| 3d Statute-specific checks | `03d_legal_checks.py` | ✗ | `legal/*.jsonl`, `legal/*.csv` | [Law-specific problems](../lean/legal.md#structures) |
| 3e Time | `03e_temporal.py drift\|snapshot\|diff` | ✗ | `temporal/` | [Law-specific problems](../lean/legal.md#time) |
| 3f Cycles by granularity | `03f_unit_cycles.py` | ✗ | `analysis/unit_cycles.*` | [2. Reference graph](graph.md#cycles) |
| 4a–d Classify, refcheck, IR, Lean | `04_llm_batch.py --task …` | ✓ | `llm/{task}/` | [4. LLM tasks](llm.md) |
| 4e Case-law holdings | `04_llm_batch.py --task holding --corpus precedent` | ✓ | `llm/holding/` | [4. LLM tasks](llm.md#holding) |
| 4f Conflict review | `04_llm_batch.py --task conflict` | ✓ | `llm/conflict/` | [Law-specific problems](../lean/legal.md#conflicts) |
| 5 Compile | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | [5. Lean compilation](lean-check.md) |
| 6 Conflicts | `06_conflicts.py collect\|report` | ✗ | `conflicts/report.md`, `conflicts.json` | [Law-specific problems](../lean/legal.md#conflicts) |
| 7 Visualize | `07_visualize.py ego\|laws\|dashboard` | ✗ | `viz/*.html` | [Viewer & visualization](../viewer.md#visualize) |
| — Viewer | `viewer/indexer/build_index.py` + app | ✗ | `viewer.sqlite` | [Viewer & visualization](../viewer.md) |
| — LLM benchmark | `bench_llm.py` | ✓ | `bench/*.csv`, `bench/*.md` | [LLM speed & accuracy](bench.md) |

```mermaid
flowchart TD
  subgraph SRC[Sources]
    S1[(legalize-kr)]
    S2[(admrule-kr<br>ordinance-kr)]
    S3[(precedent-kr)]
    S4[(legalize-kr.git<br>history)]
  end
  S1 --> E1[01 enumerate]
  S2 --> E1b[01b enumerate_ext]
  S3 --> E1b
  E1 & E1b --> A2a[02a alias table]
  A2a --> G2[02 statute graph]
  A2a --> G2b[02b admrule/ordinance graph]
  E1b --> G2c[02c precedent graph]
  S4 --> G2c
  G2 & G2b & G2c --> AN[03 / 03b–03f analyses]
  G2 & G2c --> P{{article packet}}
  P --> L4[04 classify · refcheck · ir · lean · holding]
  L4 --> E5[05 lean_check]
  E5 -- errors --> L4
  AN & L4 & E5 --> CF[06 conflicts<br>+ 04 conflict review]
  AN & L4 & E5 & CF --> V[07 visualize · viewer]
```

## Running everything

`scripts/run_all.sh` runs the whole thing unattended and can be resumed: see [Getting started](../getting-started.md#run-all). `scripts/run_rules.sh` runs only the rule-based stages, and `scripts/run_llm_all.sh` only the LLM batches.

## Code layout

```
lawlean/    corpus/parse.py           Markdown parser
            corpus/ids.py             ID rules
            corpus/corpora.py         per-corpus adapters, tiers
            corpus/history.py         former editions from git history
            corpus/precedent_refs.py  parser for case-law citations (참조조문, 참조판례)
            graph/refs.py             reference & definition extraction
            graph/order.py            strongly connected components, topological order
            graph/legal.py            mutatis, deeming, transitional rules, periods (deadline())
            llm/store.py              LLM input packets
            llm/ollama.py             LLM client: Ollama or OpenAI-compatible (vLLM/SGLang), standard library only
            quality/evalmetrics.py    accuracy metrics for bench_llm
            platform/log.py           verbosity levels and progress bars
scripts/    01 … 07, bench_llm.py, run_all.sh, run_rules.sh, run_llm_all.sh
prompts/    system_base.md + task_*.md + schemas/*.json
lean/       Lawlean/Core.lean, Lawlean/Legal.lean, Examples/PIPA_A15.lean, Examples/Precedent_Template.lean
viewer/     indexer/build_index.py, app/ (Electron + web server)
server/     Ollama tuning and vLLM launch scripts
gold/       human-labelled answers for bench_llm
tests/      test_refs.py
```

## Output levels

Every script takes `-q` (quiet), the default progress bar (elapsed < remaining, rate), `-v` (one line per document), `-vv` (one line per resolution / LLM result) and `-vvv` (prompts and raw JSON too). The environment variable `LAWLEAN_VERBOSE=0..4` does the same.
