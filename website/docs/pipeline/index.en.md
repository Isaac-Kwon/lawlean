# Pipeline overview

| Stage | Script | LLM | Outputs | Time (full corpus) |
|---|---|:-:|---|---|
| 1 Enumeration | `01_enumerate.py` | ✗ | `laws.jsonl`, `units.jsonl`, `parsed/` | ~1 min |
| 2 Graph | `02_build_graph.py` | ✗ | `edges.jsonl`, `terms.jsonl`, `term_uses.jsonl`, `law_order.json`, `article_order/` | ~1 min |
| 3 Analyses | `03_analyses.py` | ✗ | `analysis/*.csv`, `summary.md` | ~20 s |
| 4a Classify | `04_llm_batch.py --task classify` | ✓ | `llm/classify/` | once per article |
| 4b Reference check | `04_llm_batch.py --task refcheck` | ✓ | `llm/refcheck/` | only articles with ambiguous or broken references |
| 4c IR | `04_llm_batch.py --task ir` | ✓ | `llm/ir/` | the core step |
| 4d Lean draft | `04_llm_batch.py --task lean` | ✓ | `llm/lean/` | input is the IR only |
| 5 Compile | `05_lean_check.py` | ✗ | `lean/Lawlean/Gen/*.lean`, `llm/lean_errors/` | errors fed back to 4d |
| 6 Review | (human) | | primitive, axiom and open-texture lists | |

```mermaid
flowchart TD
  R[(legalize-kr<br>kr/**/*.md)] --> E1[01_enumerate]
  E1 --> L[laws.jsonl<br>units.jsonl<br>parsed/]
  L --> E2[02_build_graph]
  E2 --> G[edges · terms · term_uses<br>law_order · article_order]
  G --> E3[03_analyses] --> AN[analysis/*.csv<br>summary.md]
  G --> P{{store.article_packet}}
  P --> C[4a classify]
  P --> RC[4b refcheck]
  P --> IR[4c ir]
  IR --> LE[4d lean]
  LE --> E5[05_lean_check]
  E5 -- compile errors --> LE
  E5 --> GEN[lean/Lawlean/Gen/*.lean]
```

## Code layout

```
lawlean/   parse.py   Markdown parser
           ids.py     ID rules
           refs.py    reference & definition extraction
           graph.py   strongly connected components, topological order
           store.py   LLM input packets
           ollama.py  HTTP client (standard library only)
scripts/   stages 01–05
prompts/   system_base.md + task_*.md + schemas/*.json (for Ollama structured output)
lean/      Lawlean/Core.lean (shared types), Examples/PIPA_A15.lean (target output example)
tests/     test_refs.py
```

Before running 4a on every law, we recommend running **4a–5 end to end on 3–5 pilot laws** to freeze the IR schema.
