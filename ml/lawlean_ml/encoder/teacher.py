# SPDX-License-Identifier: Apache-2.0
"""Category labels from a local open-weight teacher model served by llama.cpp (no API).

  python -m lawlean_ml.encoder.teacher --llama <dir> --model <x.gguf> --prompt <lawlean prompts/task_classify.md>
        --data <dataset dir> --split train --n 2500 --out <run dir>

The instruction is lawlean's classify prompt; only the category is asked for (JSON schema enforced). Labelling
resumes: articles already in the output file are skipped. With --split gold the accuracy is printed.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..measure.server import post, server
from . import labels, metrics
from .data import ROOT, jsonl

SCHEMA = {"type": "object", "properties": {"category": {"type": "string", "enum": list(labels.CATEGORIES)}},
          "required": ["category"], "additionalProperties": False}


def instruction(prompt: str) -> str:
    return prompt.split("- `unit_kinds`")[0] + "\n답은 JSON 하나: {\"category\": ...}"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("llama", "model", "prompt", "data", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--split", choices=("train", "gold"), required=True)
    ap.add_argument("--n", type=int, default=0, help="random sample size (0 = all)")
    ap.add_argument("--slots", type=int, default=8)
    ap.add_argument("--max-chars", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args(argv)
    if a.out.resolve().is_relative_to(ROOT):
        sys.exit("run outputs stay out of the repo")

    system = instruction(a.prompt.read_text(encoding="utf-8"))
    rows = list(jsonl(a.data / f"{a.split}.jsonl"))
    if a.n:
        rows = random.Random(a.seed).sample(rows, min(a.n, len(rows)))
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"teacher_{a.split}.jsonl"
    done = {r["article"] for r in jsonl(path)} if path.is_file() else set()
    todo = [r for r in rows if r["article"] not in done]

    def one(url, row):
        reply = post(url + "/v1/chat/completions", {
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": row["text"][:a.max_chars]}],
            "temperature": 0, "max_tokens": 32, "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "c", "schema": SCHEMA}}})
        try:
            category = json.loads(reply["choices"][0]["message"]["content"])["category"]
        except (ValueError, KeyError, TypeError):
            category = None
        return {"article": row["article"], "category": category}

    started = time.time()
    if todo:
        with server(a.llama, a.model, 4096 * a.slots, a.slots, ["-ctk", "q8_0", "-ctv", "q8_0"]) as url, \
                ThreadPoolExecutor(a.slots) as pool, path.open("a", encoding="utf-8") as fh:
            for rec in pool.map(lambda r: one(url, r), todo):
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
    print(json.dumps({"split": a.split, "asked": len(todo), "seconds": round(time.time() - started)}))
    if a.split == "gold":
        by = {r["article"]: r["category"] for r in jsonl(path)}
        scored = metrics.score(rows, [{"category": by.get(r["article"])} for r in rows])
        (a.out / "teacher_gold_scores.json").write_text(json.dumps(scored, indent=1), encoding="utf-8")
        print(json.dumps({k: scored["category"][k] for k in ("accuracy", "accuracy_lenient", "macro_f1")}))


if __name__ == "__main__":
    main()
