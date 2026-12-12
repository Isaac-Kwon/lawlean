# Run manifest and stage registry

Contracts `lawlean.run/v1` ([schemas/run.v1.json](../../schemas/run.v1.json)) and `lawlean.stage/v1`
([schemas/stage.v1.json](../../schemas/stage.v1.json)). Examples: `schemas/examples/run.*.json`,
`schemas/examples/stage.*.json`. Check them with `python schemas/validate.py`.

Related: [dataset.md](dataset.md) (inputs), [export.md](export.md) (published data), [daemon-api.md](daemon-api.md).

## 1. Out directory

```
out/
  runs/<run_id>/manifest.json   one per execution
  runs/<run_id>/<outputs>       only files this run produced
  runs/<run_id>/logs/
  current/<stage_id>.txt        adopted run_id of the stage: one line, UTF-8, LF
  index/lawlean.duckdb          rebuildable catalog
  jobs.sqlite                   daemon job queue
  legacy/                       runs imported from before this contract
```

`out/` here is the workspace directory `<workspace>/out`, not the old in-repo `lawlean/out`.

## 2. run_id

`<YYYYMMDD-HHMMSS>-<stage_id>-<4hex>`, for example `20261212-101500-01_enumerate-3fa9`.

- Time is local time at creation. The manifest timestamps carry the UTC offset.
- `stage_id` matches `^[a-z0-9]+([_-][a-z0-9]+)*$`. For wrapped scripts it is the script name without `.py`
  (`01_enumerate`, `18_batch_stats`, `18_closure`), so the duplicated numbers stay unique.
  Tools outside the numbered stages use their own id (`batch_recover`, `export`, `legacy`).
- The 4 hex digits are random. Create the directory with an exclusive `mkdir`; on collision draw again.
- To split a run_id, take the first 15 characters and the last 4; the rest (between hyphens) is the stage id.
- A run directory is never renamed or reused. Resuming continues the same run and appends to `invocations`.

## 3. Manifest rules

`manifest.json` is written when the run is created and rewritten on every status change. Write to
`manifest.json.tmp`, then replace, so readers never see half a file. UTF-8 without BOM, LF, paths with `/`.

| Field | Meaning |
|---|---|
| `schema`, `run_id`, `stage{id,version}` | identity |
| `origin` | `executed` or `imported` (legacy output registered later; `code` may be null, the lock hash may be null) |
| `status` | see below |
| `created_at`, `started_at`, `ended_at` | RFC 3339 with offset |
| `invocations` | one entry per process start (first run, resumes, rechecks) |
| `command`, `host`, `env` | argv without secrets; only `LAWLEAN_*` variables, never keys or tokens |
| `inputs` | `run` (run_id, file, sha256, artifact), `file` (workspace-relative path, sha256) or `collection` |
| `corpus` | sha256 of `corpus.lock.json` (LF-normalized bytes) and the pins the stage actually read or depends on |
| `scope` | laws or articles when the run was restricted |
| `params` | the effective stage parameters, defaults included; valid against the stage's param schema |
| `code` | repo, commit, dirty flag at the first invocation |
| `model` | null for rule-based stages; else backend, model name, settings, prompt file hashes, usage |
| `outputs` | path (relative to the run dir), artifact type, sha256, bytes, rows/files |
| `parent_runs` | every run_id referenced by `inputs` (and by nothing else) |
| `external` | ids of jobs running elsewhere, for example Anthropic batch ids |
| `counts`, `error`, `note` | progress summary, failure reason, free text |

Never put secrets in `params`, `command` or `env`.

Per-article records (LLM answers) keep `law` MST traceable through the `laws` input; a record itself does not
need to repeat the corpus commit, which the manifest holds.

### 3.1 Status

| status | meaning | next |
|---|---|---|
| `queued` | created, not started | running, cancelled |
| `running` | a process is working | succeeded, failed, cancelled, interrupted, waiting_external |
| `waiting_external` | submitted to an external queue; no local process is needed | running |
| `interrupted` | stopped or process died; resumable | running, cancelled |
| `succeeded` | finished; outputs complete and hashed | — |
| `failed` | finished with an error (`error` set) | running (retry in the same run only if the stage is `resumable`) |
| `cancelled` | stopped on request, not to be resumed | — |

Article-level failures do not fail a run: an LLM run that finished with some rejected articles is `succeeded`
with `counts.failed > 0`. A `running` manifest whose process no longer exists is marked `interrupted` by the
daemon or CLI that finds it.

### 3.2 Hashes

- File: sha256 of the bytes on disk.
- Directory (`path` ends with `/`): sha256 of the UTF-8 text made of one line `<file sha256>  <relative path>\n`
  per file, lines sorted by relative path (code point order).
- `outputs` may be partial or empty until the run reaches `succeeded`.

### 3.3 Inputs and `current`

A stage takes each input artifact from: an explicit run_id (`--input-run`), else `current/<producing stage>.txt`.
Only a `succeeded` run can be adopted into `current/`, and adoption is explicit (CLI/daemon), with one exception:
if no pointer exists, the first successful run of a stage is adopted.

Existing scripts expect one `--out` directory that holds several stages' files. The adapter builds a scratch
`work_dir` under `runs/<run_id>/work/` from the input runs (copies; hard links only for files the stage never
opens for writing; no junctions or symlinks), runs the script there, and moves the declared outputs to the run
directory root. Inputs in other run directories are never modified.

## 4. Stage registry

A stage entry says what a stage needs and produces, so CLI, daemon and GUI can offer it without special code.

| Field | Meaning |
|---|---|
| `id`, `version` | bump `version` when outputs or params change incompatibly |
| `status` | `current` or `legacy` |
| `command` | argv template, executed without a shell. A `{param:…}` that is unset drops the argument and its flag |
| `inputs` | artifact type, required, default producing stage |
| `requires_corpora` | corpus names; pins are checked before start (`scripts/dev/check_pins.py`) |
| `outputs` | artifact type and path inside the run directory |
| `params` | JSON Schema object with `additionalProperties: false` |
| `parallel_unit` | `law`, `article`, or `none` |
| `resource_class` | `cpu`, `io`, `llm`, `lean` (the balancer limits each class separately) |
| `resumable` | a second invocation skips finished work |

How params become argv beyond single values (flags, repeated options) is decided by the adapter code; the
schema is the public surface.

## 5. Artifact types

Artifact ids name a file format, not a path. New ids are added here.

| artifact | produced by | content |
|---|---|---|
| `laws` | 01 | `laws.jsonl`, one law per line |
| `units` | 01 | `units.jsonl`, one unit per line |
| `parsed_docs` | 01 | `parsed/<uid>.json` |
| `enumerate_report` | 01 | report JSON |
| `edges` | 02 | `edges.jsonl` (`ref`, `delegation`, `mutatis`, `attachment`) |
| `terms`, `term_uses` | 02 | defined terms and their uses |
| `law_graph` | 02 | `law_nodes.csv`, `law_edges.csv`, `law_order.json` |
| `law_dates` | Q1.1 | `law_dates.jsonl` |
| `clauses` | Q1.2 | `clauses.jsonl` |
| `analysis` | 03*, 06 | directory of CSV/JSONL result tables |
| `sym_plan`, `sym_answers`, `sym_report` | 13 | plan, every try (`answers.jsonl`), report |
| `sym_axes` | 14 | backfilled axes |
| `sym_lean` | 13, L2.1 | generated Lean and sym documents |
| `batch_results` | batch_recover, 17_batch_fetch | raw batch result files |
| `check_report` | 17_check | defects and verification results |
| `export` | export | tree of [export.md](export.md) (usually written outside `out/`) |
