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

## Previewing this site locally

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
