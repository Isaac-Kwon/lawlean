# Pipeline stages

Stages are scripts under `scripts/`. Run them through `lawlean-cli run <stage>` ([command line](cli.md)) to get run directories and manifests, or call a script directly from the repository root with an `--out` directory (`-h` lists its options). `lawlean-cli stages ls` prints the registry.

What each command reads, what it writes and what has to run before it: [Command flow](cli-reference/command-flow.md).

## LLM stages

`13_sym_run`, `14_sym_axes` and the legacy `04_llm_batch` call a model: Ollama, an OpenAI-compatible server or Anthropic. Anthropic costs money. Estimate first:

```bash
python scripts/13_sym_run.py --out out --plan-only      # article set and time estimate, no model call
```

## Recovering Message Batch results

`batch_recover.py` is for the owner of the Anthropic account. Results can be downloaded for 29 days after a batch was created. `fetch-all` downloads 4 batches at a time by default; run it again to resume.

```bash
python scripts/batch_recover.py list [--since 2026-12-09] [--json]     # needs ANTHROPIC_API_KEY
python scripts/batch_recover.py fetch-all [--since DATE] [--workers N]  # needs ANTHROPIC_API_KEY
python scripts/batch_recover.py plan --out PIPELINE_OUT
python scripts/batch_recover.py map --out PIPELINE_OUT [--recheck]
```

## Script reference

The text below is the pipeline manual of the repository.

{{ include: docs/pipeline-manual.md }}
