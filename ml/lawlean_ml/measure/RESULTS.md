# Measured throughput and memory (M5.7)

Run `m57_measure-e002`. llama.cpp build b12977, torch 2.11.0, transformers 5.27.1. One run per cell.

| Profile | State |
|---|---|
| `local-12g` | measured |
| `cpu` | measured (small settings) |
| `infer-10g`, `train-20g`, `large-unified`, `legacy-15g` | **unmeasured** |

A memory figure measured on `local-12g` that is below another profile's budget does not show that it runs there.

## GGUF on `local-12g` (`llama-batched-bench`, 1024 prompt + 256 output tokens per sequence)

Memory is the rise of used device memory over the idle baseline (MiB); headroom is what stayed free of 12227 MiB.
Token rates are totals over the batch.

| Model (Q4_K_M) | KV | Batch | Prompt tok/s | Output tok/s | Memory | Headroom | Prompt time, own / shared prompt (s) |
|---|---|---:|---:|---:|---:|---:|---|
| Qwen3-4B | f16 | 1 | 2686 | 92 | 3041 | 8291 | 0.38 / - |
| Qwen3-4B | f16 | 8 | 4296 | 602 | 4301 | 7031 | 1.9 / 0.35 |
| Qwen3-4B | f16 | 32 | 3947 | 985 | 8623 | 2709 | 8.3 / 0.27 |
| Qwen3-4B | q8_0 | 1 | 1136 | 90 | 2961 | 8371 | 0.90 / - |
| Qwen3-4B | q8_0 | 8 | 1548 | 497 | 3633 | 7699 | 5.3 / 0.82 |
| Qwen3-4B | q8_0 | 32 | 2351 | 807 | 5927 | 5405 | 13.9 / 0.63 |
| Qwen3-8B | f16 | 1 | 1513 | 66 | 5131 | 6201 | 0.68 / - |
| Qwen3-8B | f16 | 8 | 2189 | 413 | 6391 | 4941 | 3.7 / 0.93 |
| Qwen3-8B | f16 | 32 | 2575 | 781 | 10491 | 841 | 12.7 / 1.4 |
| Qwen3-8B | q8_0 | 1 | 845 | 57 | 5052 | 6522 | 1.2 / - |
| Qwen3-8B | q8_0 | 8 | 890 | 361 | 5724 | 5850 | 9.2 / 1.9 |
| Qwen3-8B | q8_0 | 32 | 1356 | 601 | 8018 | 3556 | 24.2 / 1.1 |

The q8_0 KV cache saves 2.5 GB at batch 32 (8B) and costs about half of the prompt rate and a quarter of the
output rate.

## Article order and prompt cache (`llama-server`, `local-12g`)

Qwen3-4B, q8_0 KV, 8 slots of 5120 tokens, 64 articles behind the shared sym instruction, 128 output tokens each.

| Order | Prompt cache | Seconds | Articles/s | Prompt tokens computed |
|---|---|---:|---:|---:|
| random | off | 41.9 | 1.53 | 140622 |
| random | on | 23.1 | 2.77 | 28829 |
| sorted by length | off | 40.7 | 1.57 | 140622 |
| sorted by length | on | 23.8 | 2.69 | 28769 |

Prefix caching gives about 1.8x. Length sorting makes no difference with continuous batching.

## `cpu` (GGUF smoke test)

Qwen3-4B, f16 KV, batch 1, 512 + 64 tokens: 123 prompt tok/s, 13.7 output tok/s.

## Encoders (1024 real articles, mean 185 tokens, truncated at 512)

Articles per second, random / sorted by length. Memory is what torch reserves (MiB).

| Model | Profile | Batch 1 | Batch 8 | Batch 32 | Memory at 32 (sorted) |
|---|---|---|---|---|---:|
| A.X-Encoder-base | `local-12g` | 55 / 51 | 224 / 319 | 145 / 384 | 1656 |
| xlm-roberta-base | `local-12g` | 112 / 108 | 418 / 646 | 354 / 858 | 2066 |
| A.X-Encoder-base | `cpu` (128 articles) | 6.1 / 6.8 | 4.7 / 11.4 | 4.2 / 8.3 | - |
| xlm-roberta-base | `cpu` (128 articles) | 2.6 / 12.4 | 8.0 / 16.5 | 7.0 / 13.6 | - |

`cpu` figures are noisy (short runs). Training A.X-Encoder-base (bf16, batches capped at 32 rows and 8192 padded
tokens) peaked at 8.3 GB reserved and took about 10 minutes per epoch of 66,609 articles. A batch of 32 x 512
tokens needs more than 12 GB and spills into host memory, about 20 times slower.
