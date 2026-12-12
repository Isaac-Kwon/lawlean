# Repository layout

| Path | Content |
|---|---|
| `lawlean/` | python package: `corpus/` (parser, ID scheme, per-corpus adapters, norm segmentation, version history), `graph/` (references and definitions, ordering, closure, statute-specific structures), `llm/` (backends, LLM input packets, answer formats), `lean/` (symbolic IR parser and Lean emitter, defect checks), `nlp/` (clause split, predicates), `quality/` (metrics, grounding, date table), `platform/` (configuration, runs, stage registry, logging and dashboard), `leangen/`, `llmops/`, `export/`, `cli/` |
| `scripts/` | pipeline stages and tools ([manual](pipeline-manual.md)) |
| `lean/` | Lake project: core types, `Legal.lean` (time, conflicts, 준용, 간주/추정 …), `Sym.lean`, checks, base codes, examples |
| `prompts/` | Korean prompts and JSON schemas (the model reads Korean statute text) |
| `sym/` | symbolic IR specification and worked example |
| `gold/` | human-labelled answers for accuracy evaluation |
| `vocab/` | base vocabulary lists |
| `server/` | LLM server tuning (Ollama, vLLM) |
| `tests/` | reference-extraction and defect-check tests |
| `sample_out/` | stage 1–2 output on six files and a full-corpus summary |
| `viewer/` | legacy Electron viewer and indexer |
| `website/` | mkdocs site with usage and protocol documentation (the landing site is separate: https://lawlean.isaack.dev/), built on GitHub Pages (`.github/workflows/docs.yml`) and Vercel (`vercel.json`; set `SITE_URL` to the production URL, otherwise the Vercel production domain is used) |
