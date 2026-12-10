# Getting started

## Requirements

- Python 3.10+, `pip install -r requirements.txt` (only PyYAML; the LLM client uses the standard library)
- Source data: the legalize-kr repository
- (Stage 4) An Ollama server. If it is remote, `:11434` must be reachable, for example over Tailscale.
- (Stage 5) Lean 4 and `lake` (install with [elan](https://github.com/leanprover/elan))

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt
git clone --depth 1 https://github.com/legalize-kr/legalize-kr data/legalize-kr
```

## Everything at once (unattended) {#run-all}

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
pip install -r requirements.txt tqdm
export OLLAMA_HOST=http://<tailscale-ip>:11434 LAWLEAN_MODEL=qwen4:latest WORKERS=4
tmux new -s lawlean 'scripts/run_all.sh data out'     # or: nohup scripts/run_all.sh data out >/dev/null 2>&1 &
```

`run_all.sh` clones the four source repositories (plus a bare full-history clone of legalize-kr), then runs 18 stages in order: the rule-based stages 01 → 03f, conflict collection (06), the visualizations, and the LLM batches (including conflict review and the conflict report). If it stops, run the same command again: finished rule stages are marked in `out/.done/`, and LLM results already in the jsonl files are skipped.

| Variable | Meaning |
|---|---|
| `OLLAMA_HOST`, `LAWLEAN_MODEL` | LLM server and model (required for the LLM stages) |
| `WORKERS=4` | concurrent requests (match the server's parallel slots) |
| `SHARD=0/1` | with several servers: `0/2`, `1/2` … |
| `SKIP_LLM=1` | rule-based stages only |
| `REDO=1` | redo rule stages from scratch (ignore `out/.done`) |
| `UPDATE=1` | `git pull` the source repositories |
| `LAWLEAN_VERBOSE=1` | 0 quiet / 1 progress bar / 2 per document / 3 per resolution / 4 everything |

- Logs: `out/logs/run_all_*.log`. LLM progress: `out/llm/<task>/_progress.json`.
- Disk about 30 GB (sources 7 GB + outputs 17 GB+), 16 GB+ RAM recommended. The rule stages take a few hours; the LLM stages days to weeks depending on the server (see [LLM speed & accuracy](pipeline/bench.md)).
- Lean compilation (stage 5) runs separately on a machine with Lean installed.
- `scripts/run_rules.sh DATA OUT` runs only the rule stages; `scripts/run_llm_all.sh OUT [SHARD]` only the LLM batches.

The sections below run single stages by hand.

## Rule-based stages (1–3): about 2 minutes, no LLM

```bash
python scripts/01_enumerate.py   --repo data/legalize-kr --out out   # enumerate laws and provisions (~1 min)
python scripts/02_build_graph.py --out out                           # reference & defined-term graph (~1 min)
python scripts/03_analyses.py    --out out                           # consistency analyses → out/analysis/summary.md
```

To look at a few laws only, pass directory names under `kr/` with `--only` (repeatable).

```bash
python scripts/01_enumerate.py --repo data/legalize-kr --out out_pipa --only 개인정보보호법
```

## LLM stage (4)

```bash
export OLLAMA_HOST=http://<tailscale-host>:11434
export LAWLEAN_MODEL=qwen4:latest

python scripts/04_llm_batch.py --out out --ping                                     # check connection and models
python scripts/04_llm_batch.py --out out --task ir --law 개인정보보호법 --dry-run    # save prompts only
python scripts/04_llm_batch.py --out out --task classify --law 개인정보보호법 --workers 4
python scripts/04_llm_batch.py --out out --task ir   --law L011357 --articles A2,A15
python scripts/04_llm_batch.py --out out --task lean --law L011357
```

`--law` accepts a law uid (`L011357`), a `kr/` directory name, or the law's title. Results are appended to one jsonl per law, and items that already succeeded are skipped on re-runs.

## Lean stage (5)

```bash
cd lean && lake build && cd ..                                   # check Core.lean first
python scripts/05_lean_check.py --out out --lean-root lean --law L011357
```

## Tests

```bash
python tests/test_refs.py
```

## Viewer

```bash
python viewer/indexer/build_index.py --out out
cd viewer/app && npm install && npm start -- --db ../../out/viewer.sqlite
```

See [Viewer & visualization](viewer.md).

## Previewing this site locally

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
