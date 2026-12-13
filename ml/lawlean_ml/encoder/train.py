# SPDX-License-Identifier: Apache-2.0
"""Train and score the multi-head classify encoder (category, norm kinds, needs sym).

  python -m lawlean_ml.encoder.train --data <dataset dir> --model <local model dir> --out <run dir>
        --profile <compute profile> [--teacher <teacher.jsonl>] [--baseline <classify.jsonl> ...]

Writes model.safetensors, predictions, scores.json and an experiment record into --out. Only local model files are
read and no remote model code is run. Needs requirements-train.txt.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

from .. import experiment, profiles
from ..load import sha256
from . import labels, metrics
from .data import ROOT, jsonl, write_jsonl


def load_encoder(path: Path):
    import torch
    from torch import nn
    from transformers import AutoModel, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)

    class Classify(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = AutoModel.from_pretrained(path, local_files_only=True, trust_remote_code=False,
                                                     use_safetensors=True, dtype=torch.float32,
                                                     use_kernels=False)      # Hub kernels are remote code
            size = self.encoder.config.hidden_size
            self.drop = nn.Dropout(0.1)
            self.category = nn.Linear(size, len(labels.CATEGORIES))
            self.kinds = nn.Linear(size, len(labels.KINDS))
            self.sym = nn.Linear(size, 1)

        def forward(self, input_ids, attention_mask):
            hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            h = self.drop(hidden[:, 0])
            return self.category(h), self.kinds(h), self.sym(h).squeeze(-1)

    return tok, Classify()


def encode(tok, rows, max_len):
    return tok([r["text"] for r in rows], truncation=True, max_length=max_len)["input_ids"]


def cut(order, ids, size, budget):
    """Cut an ordered index list into batches of at most `size` rows and `budget` padded tokens."""
    out, cur, width = [], [], 0
    for i in order:
        w = max(width, len(ids[i]))
        if cur and (len(cur) == size or w * (len(cur) + 1) > budget):
            out.append(cur)
            cur, w = [], len(ids[i])
        cur.append(i)
        width = w
    return out + [cur] if cur else out


def batches(ids, size, budget, rng=None):
    """Index batches grouped by length (less padding); shuffled when rng is given."""
    length = lambda i: len(ids[i])
    if rng is None:
        return cut(sorted(range(len(ids)), key=length), ids, size, budget)
    order = list(range(len(ids)))
    rng.shuffle(order)
    out = []
    for i in range(0, len(order), size * 50):
        out += cut(sorted(order[i:i + size * 50], key=length), ids, size, budget)
    rng.shuffle(out)
    return out


def pad(ids, idx, pad_id, device):
    import torch
    width = max(len(ids[i]) for i in idx)
    x = torch.full((len(idx), width), pad_id, dtype=torch.long)
    m = torch.zeros((len(idx), width), dtype=torch.long)
    for row, i in enumerate(idx):
        x[row, :len(ids[i])] = torch.tensor(ids[i])
        m[row, :len(ids[i])] = 1
    return x.to(device), m.to(device)


def autocast(device):
    import torch
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else torch.float16
    return torch.autocast(device_type=device, dtype=dtype, enabled=device == "cuda")


def predict(model, ids, pad_id, device, size=64, budget=16384) -> list[dict]:
    import torch
    model.eval()
    out = [None] * len(ids)
    with torch.inference_mode():
        for idx in batches(ids, size, budget):
            with autocast(device):
                cat, kinds, sym = model(*pad(ids, idx, pad_id, device))
            cat, kinds, sym = cat.argmax(-1).tolist(), kinds.float().sigmoid().tolist(), sym.float().sigmoid().tolist()
            for k, i in enumerate(idx):
                out[i] = {"category": labels.CATEGORIES[cat[k]],
                          "kinds": {n for n, p in zip(labels.KINDS, kinds[k]) if p >= 0.5},
                          "needs_sym": sym[k] >= 0.5, "p_sym": round(sym[k], 5)}
    return out


def targets(rows, idx, device):
    import torch
    cat = torch.tensor([labels.CATEGORIES.index(rows[i]["category"]) if rows[i].get("category") else -100
                        for i in idx], device=device)
    kinds = torch.tensor([[float(k in rows[i]["kinds"]) for k in labels.KINDS] if rows[i].get("kinds") is not None
                          else [0.0] * len(labels.KINDS) for i in idx], device=device)
    sym = torch.tensor([float(bool(rows[i]["needs_sym"])) for i in idx], device=device)
    return cat, kinds, sym


def apply_teacher(train: list[dict], teacher: Path) -> int:
    """Teacher categories replace the weak ones; kinds and needs sym stay from the sym answer."""
    by = {r["article"]: r["category"] for r in jsonl(teacher) if r.get("category") in labels.CATEGORIES}
    n = 0
    for r in train:
        if r["article"] in by:
            r["category"], r["source"] = by[r["article"]], "teacher"
            n += 1
    return n


def experiment_record(a, train_rows, teacher_rows, peak, history, scores) -> dict:
    """lawlean-ml.experiment/v1 record of one training run."""
    info = json.loads((a.data / "dataset.json").read_text(encoding="utf-8"))
    runs = [{"run_id": info["run_id"], "manifest_sha256": info["run_manifest_sha256"]},
            {"run_id": a.data.name, "manifest_sha256": sha256(a.data / "manifest.json")
             if (a.data / "manifest.json").is_file() else sha256(a.data / "dataset.json")}]
    flat = {"peak_reserved_mib": peak}
    for split, v in scores.items():
        if split != "gold_llm_baselines":
            flat.update({f"{split}.category_accuracy": v["category"]["accuracy"],
                         f"{split}.category_macro_f1": v["category"]["macro_f1"],
                         f"{split}.kinds_macro_f1": v["kinds"]["macro_f1"],
                         f"{split}.needs_sym_precision": v["needs_sym"]["needs_sym"]["precision"],
                         f"{split}.needs_sym_recall": v["needs_sym"]["needs_sym"]["recall"],
                         f"{split}.no_sym_precision": v["needs_sym"]["no_sym"]["precision"],
                         f"{split}.no_sym_recall": v["needs_sym"]["no_sym"]["recall"]})
    return experiment.record(
        a.out.name, "train", a.profile, data=runs, base_model=a.model.name,
        hyperparameters={"epochs": a.epochs, "batch": a.batch, "batch_tokens": a.batch_tokens, "lr": a.lr,
                         "max_len": a.max_len, "seed": a.seed, "train_rows": train_rows,
                         "teacher_rows": teacher_rows, "teacher_repeat": a.teacher_repeat if teacher_rows else 0,
                         "label_schema": info["classify_version"], "history": history},
        libraries=("torch", "transformers"), scores=flat)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--profile", choices=list(profiles.PROFILES), required=True)
    ap.add_argument("--teacher", type=Path)
    ap.add_argument("--data-run", type=Path, help="lawlean run the labels come from (recorded by id and hash)")
    ap.add_argument("--teacher-repeat", type=int, default=3, help="copies of each teacher-labelled row per epoch")
    ap.add_argument("--baseline", type=Path, action="append", default=[])
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--batch-tokens", type=int, default=8192, help="padded tokens per training batch at most")
    ap.add_argument("--limit", type=int, default=0, help="first N train rows (smoke test)")
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args(argv)
    if a.out.resolve().is_relative_to(ROOT):
        sys.exit("run outputs stay out of the repo")

    import torch
    import transformers
    from safetensors.torch import load_file, save_file

    torch.manual_seed(a.seed)
    rng = random.Random(a.seed)
    device = "cuda" if torch.cuda.is_available() and a.profile != "cpu" else "cpu"
    data = {s: list(jsonl(a.data / f"{s}.jsonl")) for s in ("train", "dev", "test", "gold")}
    if a.limit:
        data["train"] = rng.sample(data["train"], a.limit)
    n_teacher = apply_teacher(data["train"], a.teacher) if a.teacher else 0
    if n_teacher:
        data["train"] += [r for r in data["train"] if r["source"] == "teacher"] * (a.teacher_repeat - 1)

    tok, model = load_encoder(a.model)
    model.to(device)
    ids = {s: encode(tok, rows, a.max_len) for s, rows in data.items()}
    train = data["train"]
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.9)      # fail instead of spilling into host memory
    plans = [batches(ids["train"], a.batch, a.batch_tokens, rng) for _ in range(a.epochs)]
    steps = sum(len(p) for p in plans)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01, fused=device == "cuda")
    sched = transformers.get_linear_schedule_with_warmup(opt, steps // 20, steps)
    scaler = torch.amp.GradScaler(enabled=device == "cuda" and not torch.cuda.is_bf16_supported())
    ce, bce = torch.nn.CrossEntropyLoss(), torch.nn.BCEWithLogitsLoss()

    a.out.mkdir(parents=True, exist_ok=True)
    history, best, started = [], -1.0, time.time()
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for epoch in range(a.epochs):
        model.train()
        total = 0.0
        for idx in plans[epoch]:
            cat_t, kinds_t, sym_t = targets(train, idx, device)
            with autocast(device):
                cat, kinds, sym = model(*pad(ids["train"], idx, tok.pad_token_id, device))
                loss = bce(kinds, kinds_t) + bce(sym, sym_t)
                if (cat_t != -100).any():
                    loss = loss + ce(cat, cat_t)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            opt.zero_grad(set_to_none=True)
            sched.step()
            total += loss.item() * len(idx)
        dev = metrics.score(data["dev"], predict(model, ids["dev"], tok.pad_token_id, device))
        key = (dev["category"]["macro_f1"] + dev["kinds"]["macro_f1"] + dev["needs_sym"]["no_sym"]["f1"]) / 3
        history.append({"epoch": epoch + 1, "train_loss": round(total / len(train), 4), "dev_key": round(key, 4),
                        "dev_category_accuracy": dev["category"]["accuracy"],
                        "minutes": round((time.time() - started) / 60, 1)})
        print(json.dumps(history[-1]), flush=True)
        if key > best:
            best = key
            save_file({k: v.contiguous().cpu() for k, v in model.state_dict().items()}, a.out / "model.safetensors")
    peak = round(torch.cuda.max_memory_reserved() / 2**20) if device == "cuda" else None

    model.load_state_dict(load_file(a.out / "model.safetensors"))
    scores = {}
    for split in ("dev", "test", "gold"):
        preds = predict(model, ids[split], tok.pad_token_id, device)
        scores[split] = metrics.score(data[split], preds)
        write_jsonl(a.out / f"pred_{split}.jsonl",
                    [{"article": r["article"], **p, "kinds": sorted(p["kinds"])} for r, p in zip(data[split], preds)])
    scores["gold_llm_baselines"] = {f"{p.parent.name}/{p.stem}": metrics.score(data["gold"], metrics.llm_predictions(p, data["gold"]))
                                    for p in a.baseline}
    (a.out / "scores.json").write_text(json.dumps(scores, ensure_ascii=False, indent=1), encoding="utf-8")

    record = experiment_record(a, len(train), n_teacher, peak, history, scores)
    experiment.write(record, a.out)
    print(json.dumps(record["eval"], indent=1))


if __name__ == "__main__":
    main()
