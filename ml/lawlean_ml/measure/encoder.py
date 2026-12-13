# SPDX-License-Identifier: Apache-2.0
"""Encoder inference throughput and memory: batch 1/8/32, random against length-sorted batches.

  python -m lawlean_ml.measure.encoder --model <local model dir> --texts <dataset.jsonl> --profile <name>
        --out <run dir>

Needs requirements-train.txt. GPU runs use bf16 autocast over fp32 weights as in training; cpu runs use fp32.
Memory is what torch reserves (model included), without the CUDA context of the process.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

from ..encoder.train import autocast, encode, load_encoder, pad


def plan_batches(lengths: list[int], size: int, order: str) -> list[list[int]]:
    idx = list(range(len(lengths)))
    if order == "sorted":
        idx.sort(key=lambda i: lengths[i])
    return [idx[i:i + size] for i in range(0, len(idx), size)]


def padding_share(lengths: list[int], batches: list[list[int]]) -> float:
    padded = sum(max(lengths[i] for i in b) * len(b) for b in batches)
    return round(1 - sum(lengths) / padded, 4) if padded else 0.0


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("model", "texts", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--n", type=int, default=1024)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--batches", default="1,8,32")
    a = ap.parse_args(argv)

    import torch

    with a.texts.open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    rows = random.Random(13).sample(rows, min(a.n, len(rows)))
    device = "cpu" if a.profile == "cpu" else "cuda"
    tok, model = load_encoder(a.model)
    model.to(device).eval()
    ids = encode(tok, rows, a.max_len)
    lengths = [len(x) for x in ids]
    a.out.mkdir(parents=True, exist_ok=True)

    for size in (int(x) for x in a.batches.split(",")):
        for order in ("random", "sorted"):
            plan = plan_batches(lengths, size, order)
            if device == "cuda":
                torch.cuda.empty_cache()
                torch.cuda.reset_peak_memory_stats()
            with torch.inference_mode():
                for idx in plan[:4] + plan[-4:]:                      # warm-up
                    with autocast(device):
                        model(*pad(ids, idx, tok.pad_token_id, device))
                t0 = time.perf_counter()
                for idx in plan:
                    with autocast(device):
                        out = model(*pad(ids, idx, tok.pad_token_id, device))
                    out[2].float().cpu()
                seconds = time.perf_counter() - t0
            rec = {"profile": a.profile, "model": a.model.name, "batch": size, "order": order, "articles": len(ids),
                   "mean_tokens": round(sum(lengths) / len(lengths), 1), "padding_share": padding_share(lengths, plan),
                   "articles_per_s": round(len(ids) / seconds, 1), "tokens_per_s": round(sum(lengths) / seconds),
                   "peak_reserved_mib": round(torch.cuda.max_memory_reserved() / 2**20) if device == "cuda" else None}
            print(json.dumps(rec), flush=True)
            with (a.out / f"encoder_{a.profile}.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
