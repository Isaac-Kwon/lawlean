# lawlean-ml

Dedicated models for lawlean. So far: data triage, a training-set format and an evaluation harness.

**No training yet.** Training waits until the lawlean IR schema is frozen. Datasets built now are marked
`trainable: false` and record the hash of the sym prompt they were made with.

## Use

Python 3.11+ and a `lawlean` checkout (next to this repo, or `LAWLEAN_REPO`). No other runtime packages;
tests need pytest. Nothing here calls a model or downloads one.

```
python -m lawlean_ml triage --run <recovery run dir> --lawlean-out <lawlean out dir> [--files N] [--limit N]
python -m lawlean_ml build  ... --to <dir outside this repo>
python -m lawlean_ml eval   --reference <dev.jsonl | lawlean gold/ir.jsonl> --predictions <file> --lawlean-out <dir>
python -m pytest
```

Only `batches/` of the run directory is read.

## Compute profiles, experiment records, privacy guard

- Hardware is named only by profile (`lawlean_ml/profiles.py`): a memory budget and capability flags. The mapping
  from machines to profiles is a local file outside every repo; `profiles.example.toml` shows its shape.
- Every experiment is one `lawlean-ml.experiment/v1` record (`lawlean_ml/experiment.py`): run ids with manifest
  hashes, sym version, base model, hyperparameters, profile, library versions, scores.
- `python -m lawlean_ml.privacy` (also a test) scans tracked files for user paths, emails, addresses and remote
  URLs, plus a denylist kept outside the repo (`$LAWLEAN_ML_DENYLIST`).

## Coverage gate

`lawlean_ml/triage.py` looks for omissions: norm slots, provisos ("다만"), items (호·목), sanctions, 준용 and
formula syntax. It is rule-based; a failed article is a review candidate, not a proven error. Passing does not
mean the answer is correct. 준용 is always `deferred` at best, because the IR cannot express it yet. Only
articles that pass go into the split files.

## Formats

- Example (`lawlean-ml.example/v1`, one JSON line per article): see `lawlean_ml/dataset.py`. One answer is kept
  per article (the best by the gate). Splits are by law; gold laws are held out.
- Dataset manifest: `dataset.json` with run id, run manifest hash, IR schema, split counts and hashes.
- Prediction (one JSON line): `{"article": "L000001.A1", "answer": {...}}`, `answer` null if there is none.
- Scores: answered, slot alignment, norm kind accuracy, vocabulary overlap, gate rates. Every reference article
  counts; a missing answer counts against the rates.

## Limits

- An answer is paired with an article by the ids it names; answers naming none are dropped.
- The item check compares shared wording, so it can miss omissions and flag paraphrases.
- Formulas are checked for syntax only, not for declared symbols or arity (lawlean's validator does that).
