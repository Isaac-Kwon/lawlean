<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://lawlean.isaack.dev/brand/lawlean-logo-horizontal-dark.svg">
    <img src="https://lawlean.isaack.dev/brand/lawlean-logo-horizontal.svg" alt="Lawlean" width="300">
  </picture>
</p>

# lawlean-ml

Dedicated models for lawlean. So far: data triage, a training-set format and an evaluation harness.

**No training yet.** Training waits until the lawlean IR schema is frozen. Datasets built now are marked
`trainable: false` and record the hash of the sym prompt they were made with.

## Use

Python 3.11+. This directory is `ml/` of the lawlean repository and imports the `lawlean` package of that same
repository directly (`lawlean_ml/bridge.py`; `LAWLEAN_REPO` overrides). It has its own package and install step, and the
core `pip install -e .` of lawlean does not install it or its dependencies:

```
pip install -e ml            # the package itself; no runtime dependencies
pip install -r ml/requirements-train.txt   # only for training and the encoder code
```

`lawlean-cli ml ...` finds it here (`LAWLEAN_ML_PATH` overrides; a sibling `lawlean-ml` checkout is a fallback).
No other runtime packages; tests need pytest (`cd ml && python -m pytest`). Nothing here calls a model or downloads one.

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

`lawlean_ml/triage.py` runs lawlean's answer validator and looks for omissions: norm slots, formula syntax,
provisos and exception words, item counts, penalty words, 준용, deeming / presumption and delegation. It is
rule-based; a failed article is a review candidate, not a proven error. Passing does not mean the answer is
correct. 준용 is `deferred` at best, because the IR cannot express it yet. In a hand sample judged by a model
(not a lawyer) the failing flags were right about 0.76 (sanctions) to 0.94 (items) of the time, measured on the
same sample the rules were tuned on, so treat these as optimistic.

## Data and evaluation commands

Every command writes a new run directory with a manifest; `<corpus>` is a lawlean output directory.

    python -m lawlean_ml gate --run <recovery run> --lawlean-out <batch corpus> --pin-laws <pinned laws.jsonl> --to <runs>
    python -m lawlean_ml groups --gate-run <gate run> --to <runs> [--holdout <gold v2 run>/holdout_laws.jsonl]
    python -m lawlean_ml goldv2 --corpus <corpus at the pin> --admrule <admrule-kr> --ordinance <ordinance-kr> --to <runs>
    python -m lawlean_ml score <predictions.jsonl> --name <model> --task sym|ir|classify --lawlean-out <corpus> --to <runs>
    python -m lawlean_ml baselines --lawlean-out <corpus> --to <runs>
    python -m lawlean_ml leaderboard --runs <runs> --to <leaderboard.md>

`groups` splits articles into A (passes and is simple: training candidates), B (fails a check: repair and
rejected samples), C (passes but complex, deferred or with an answer-quality defect: re-check) and X (never
used). `goldv2` selects the evaluation articles and prepares drafting requests; drafts stay silver until a
person reviews them. A predictions file has one row per article: `{"article", "answer", "out_tok"?,
"latency_s"?}`. `goldv2` and the grounding scores need `pyyaml` and `kiwipiepy`.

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
