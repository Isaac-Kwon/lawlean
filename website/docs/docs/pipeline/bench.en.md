# LLM speed & accuracy

The full corpus means hundreds of thousands of LLM calls, so the server's **total throughput** decides how long a run takes, and the model's **accuracy** decides whether the run is worth it. `scripts/bench_llm.py` measures both on real prompts from pilot laws.

## Running a benchmark

```bash
# Ollama: start the server with OLLAMA_NUM_PARALLEL=8 first
python scripts/bench_llm.py --out out --law "개인정보 보호법" --task ir --workers 1,2,4,8 --think off,on --n 16

# vLLM / SGLang (OpenAI-compatible)
LAWLEAN_BACKEND=openai OLLAMA_HOST=http://spark:8000 LAWLEAN_MODEL=qwen4 \
  python scripts/bench_llm.py --out out --law "개인정보 보호법" --task classify --workers 1,4,8,16,32
```

Each combination of `--workers` × `--think` is one setting. Results go to `out/bench/bench_<time>.csv` and `.md`, with an estimate of the time for the whole corpus. To compare two servers, run twice with different `--host` and read the reports side by side.

| Option | Meaning |
|---|---|
| `--task` | `classify`, `ir`, `refcheck` or `holding` |
| `--law` | pilot laws (default: Personal Information Protection Act) |
| `--workers` | concurrency levels, comma-separated |
| `--think` | `off`, `on` or both |
| `--n` | requests per setting (at least the largest `--workers`) |
| `--backend`, `--host`, `--model`, `--max-tokens` | as in `04_llm_batch.py` |
| `--gold` | human answers to score against (default `gold/<task>.jsonl`) |
| `--make-gold` | write a draft gold file pre-filled with model output |

## Speed metrics

- total output tok/s across all concurrent requests (this is what decides corpus time)
- latency per request, p50 / p90
- JSON failure rate
- average output tokens, thinking included

## Accuracy metrics (`lawlean/evalmetrics.py`)

Computed per result and averaged per setting. None of them needs a human label:

| Metric | What it catches |
|---|---|
| `schema_err` | JSON Schema violations (required, enum, type) |
| `lang_mix` | characters outside Korean, ASCII and the Hanja present in the source: simplified Chinese, Hanja absent from the source, kana, Cyrillic … — a typical failure of multilingual local models |
| `bad_id` | unit IDs in ir/refcheck output that do not exist (invented IDs) |
| `bad_source` | `norms[].source` outside the article or non-existent |
| `ref_recall` / `ref_precision` | article-level agreement between the IR `refs` and the rule-based graph (stage 2). The rules are not perfect either, so read this as *agreement*: if it is low, one of the two is wrong — open samples |
| `agree` | same answer as the first (reference) setting: category for classify, category + norm kinds for ir, broken verdicts for refcheck |

### Scoring against gold answers

With human-corrected answers in `gold/<task>.jsonl` (only lines with `"labeled": true` are scored):

| Task | Score |
|---|---|
| classify | category accuracy |
| ir | category accuracy, norm-kind (multiset) F1, refs F1 at article level |
| refcheck | accuracy of the broken verdict per surface form |

To build a gold set:

1. `python scripts/bench_llm.py --out out --task ir --law "개인정보 보호법" --workers 1 --think on --n 60 --make-gold` → `gold/ir.draft.jsonl`, one line per article pre-filled with model output.
2. Check each line's `gold` against the source text, fix it, and set `"labeled": true` and `"labeler": "name"`. If unsure, write a `note` and leave `labeled` false.
3. Rename to `gold/ir.jsonl` and commit.

Recommended size: 50–100 articles from 2–3 pilot laws (PIPA and its Enforcement Decree, part of the Criminal Act), mixing definitions, penalties, delegation and *mutatis mutandis* articles.

## Making the server faster

Single-request tok/s is bound by memory bandwidth and barely moves. Corpus time comes down through **more concurrent requests** and **fewer tokens per request** (`server/README.md`, written for an NVIDIA DGX Spark).

1. **Measure first** with `bench_llm.py`.
2. **Tune Ollama**: `sudo server/ollama_tune.sh 8` sets 8 parallel slots, flash attention, q8_0 KV cache and keep-alive → run with `WORKERS=8`.
3. **Switch to vLLM** for bulk batches: `MODEL=<HF checkpoint> server/vllm_spark.sh`, then on the client `LAWLEAN_BACKEND=openai OLLAMA_HOST=http://<spark>:8000 LAWLEAN_MODEL=qwen WORKERS=16`. NVFP4/FP8 checkpoints are fastest on Blackwell, and the shared system prompt is reused through the prefix cache.
4. **Cut tokens**: thinking off for classify (default); `LAWLEAN_MAX_TOKENS=4096` against runaway thinking; a smaller model for easy tasks.
5. **Several servers**: run `run_all.sh` on each with `SHARD=0/2`, `SHARD=1/2`.
