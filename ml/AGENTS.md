# lawlean-ml — agent guide

Dedicated models for lawlean: encoders for classification and span extraction (clause split, role candidates), and a distilled small LM for the symbolic IR, with grammar-constrained decoding. Validators come from the lawlean repo (sym parser/validator, defect checks, Lean build).

## Status
Scaffold in place (`lawlean_ml/`: triage gate, training-set format, eval harness; see README.md). No training: it waits until the lawlean IR schema is frozen (otherwise every schema change forces retraining).

## Rules
- Training data comes from lawlean run outputs referenced by run_id + manifest hash; never copy raw corpus dumps into this repo. Large datasets and checkpoints stay out of git (document where they live).
- Every experiment records: data run_ids, schema version, base model, hyperparameters, eval scores on the gold set.
- Gold labels (lawlean `gold/`) are for evaluation; when used in training, mark it and keep a held-out split.
- No API keys or private notes in the repo. Push only on the maintainer's instruction. Agent docs in English.
