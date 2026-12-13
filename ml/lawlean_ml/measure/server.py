# SPDX-License-Identifier: Apache-2.0
"""A local llama-server we start and stop ourselves, and the length-sort / prompt-cache measurement on it.

  python -m lawlean_ml.measure.server --llama <dir> --model <x.gguf> --prefix <prompt file> --texts <dataset.jsonl>
        --profile <name> --out <run dir>

Requests are real article texts after one shared instruction prefix. Four conditions, each on a fresh server:
article order random or sorted by length, prompt cache off or on. Generation length is fixed.
"""
from __future__ import annotations

import argparse
import json
import random
import socket
import subprocess
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from . import gpu
from .bench import exe


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(url: str, payload: dict, timeout: float = 600) -> dict:
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


@contextmanager
def server(llama: Path, model: Path, ctx: int, slots: int, extra=(), log: Path | None = None):
    """→ base URL. Ready when the server says it is listening (its output is read, nothing is polled)."""
    port = free_port()
    cmd = [exe(llama, "llama-server"), "-m", str(model), "-c", str(ctx), "-np", str(slots), "--host", "127.0.0.1",
           "--port", str(port), "-ngl", "99", "-fa", "on", "-fit", "off", "--no-ui", "-cram", "0", *extra]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                         errors="replace")
    ready = threading.Event()
    lines: list[str] = []

    def drain():
        for line in p.stdout:
            lines.append(line)
            if "server is listening" in line or "listening on" in line:
                ready.set()
        ready.set()

    t = threading.Thread(target=drain, daemon=True)
    t.start()
    try:
        ready.wait(600)
        if p.poll() is not None or not ready.is_set():
            raise RuntimeError("llama-server did not start: " + "".join(lines[-15:]))
        yield f"http://127.0.0.1:{port}"
    finally:
        p.terminate()
        p.wait()
        t.join(5)
        if log:
            log.write_text("".join(lines), encoding="utf-8")


def condition(url: str, prompts: list[str], slots: int, cache: bool, n_predict: int) -> dict:
    def one(prompt):
        return post(url + "/completion", {"prompt": prompt, "n_predict": n_predict, "ignore_eos": True,
                                          "cache_prompt": cache, "temperature": 0})

    t0 = time.perf_counter()
    with ThreadPoolExecutor(slots) as pool:
        results = list(pool.map(one, prompts))
    seconds = time.perf_counter() - t0
    prompt_total = sum(r["tokens_evaluated"] for r in results)
    computed = sum(r["timings"]["prompt_n"] for r in results)
    out = sum(r["timings"]["predicted_n"] for r in results)
    return {"requests": len(results), "seconds": round(seconds, 2), "prompt_tokens": prompt_total,
            "prompt_tokens_computed": computed, "output_tokens": out,
            "articles_per_s": round(len(results) / seconds, 3), "output_tokens_per_s": round(out / seconds, 1),
            "truncated": sum(bool(r.get("truncated")) for r in results)}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("llama", "model", "prefix", "texts", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--requests", type=int, default=64)
    ap.add_argument("--slots", type=int, default=8)
    ap.add_argument("--ctx-per-slot", type=int, default=5120)
    ap.add_argument("--n-predict", type=int, default=128)
    ap.add_argument("--kv", default="q8_0")
    ap.add_argument("--max-chars", type=int, default=2000)
    a = ap.parse_args(argv)

    prefix = a.prefix.read_text(encoding="utf-8").replace("{packet}", "").replace("{lexicon}", "")
    with a.texts.open(encoding="utf-8") as fh:
        texts = [t for line in fh if len(t := json.loads(line)["text"]) <= a.max_chars]
    texts = random.Random(13).sample(texts, a.requests)
    a.out.mkdir(parents=True, exist_ok=True)
    for order in ("random", "sorted"):
        chosen = texts if order == "random" else sorted(texts, key=len)
        prompts = [prefix + "\n" + t + "\n" for t in chosen]
        for cache in (False, True):
            extra = ["-ctk", a.kv, "-ctv", a.kv]
            with gpu.sampler() as mem:
                with server(a.llama, a.model, a.ctx_per_slot * a.slots, a.slots, extra) as url:
                    r = condition(url, prompts, a.slots, cache, a.n_predict)
            rec = {"profile": a.profile, "model": a.model.stem, "kv": a.kv, "slots": a.slots,
                   "ctx_per_slot": a.ctx_per_slot, "order": order, "prompt_cache": cache, **r, **mem}
            print(json.dumps(rec), flush=True)
            with (a.out / f"server_{a.profile}_{a.model.stem}.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
