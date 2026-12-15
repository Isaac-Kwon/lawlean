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
  runs/<run_id>/work/           scratch directory of wrapped scripts (§3.3)
  runs/<run_id>/.lock           OS lock held by the process working on the run (§3.1)
  current/<stage_id>.txt        adopted run_id of the stage: one line, UTF-8, LF
  current/<stage_id>/<v>.txt    the same per corpus or task (§3.3)
  index/lawlean.duckdb          rebuildable catalog
  jobs.sqlite                   daemon job queue
  daemon.json                   address of the live daemon (daemon-api.md §1)
  logs/daemon.log               daemon output
  legacy/                       runs imported from before this contract
```

`out/` here is the workspace directory `<workspace>/out`, not the old in-repo `lawlean/out`.

## 2. run_id

`<YYYYMMDD-HHMMSS>-<stage_id>-<4hex>`, for example `20261212-101500-01_enumerate-3fa9`.

- Time is local time at creation. The manifest timestamps carry the UTC offset.
- `stage_id` matches `^[a-z0-9]+([_-][a-z0-9]+)*$`. For wrapped scripts it is the script name without `.py`
  (`01_enumerate`, `18_batch_stats`, `18_closure`), so the duplicated numbers stay unique.
  A `validate` run holds the check of a pulled remote run ([validation.md](validation.md)).
  Tools outside the numbered stages use their own id (`batch_recover`, `export`, `legacy`).
- The 4 hex digits are random. Create the directory with an exclusive `mkdir`; on collision draw again.
- To split a run_id, take the first 15 characters and the last 4; the rest (between hyphens) is the stage id.
- A run directory is never renamed or reused. Resuming continues the same run and appends to `invocations`.

## 3. Manifest rules

`manifest.json` is written when the run is created and rewritten on every status change. Write to
`manifest.json.tmp`, then replace, so readers never see half a file. UTF-8 without BOM, LF, paths with `/`.
The same tmp-then-replace rule applies to `current/<stage_id>.txt`.

Windows notes (the main development machine runs Windows):

- Write text files in binary mode or with `newline="\n"`; Python's text mode would write CRLF.
- `os.replace` fails with `PermissionError` while another process has the target open. Writers retry for a
  short while (for example 10 tries over 1 s) before failing; readers keep files open only briefly.
- Paths inside the code repository are recorded as `lawlean/<repo-relative path>` whatever the checkout location
  (main checkout or a `.wt/` worktree), so manifests from different worktrees compare equal.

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
| `code` | repo, full 40-hex commit, dirty flag at the first invocation |
| `model` | null for rule-based stages; else backend, model name, settings, prompt file hashes, usage |
| `outputs` | path (relative to the run dir), artifact type, sha256, bytes, rows/files |
| `base_run` | optional: the earlier run of the same stage that a partial rerun completes (§3.4) |
| `parent_runs` | every run_id referenced by `inputs` or `base_run` (and by nothing else) |
| `external` | ids of jobs running elsewhere, for example Anthropic batch ids |
| `counts`, `error`, `note` | progress summary, failure reason, free text |
| `pulled` | only on a run copied from a remote host (`lawlean-cli runs pull`): `profile` (the compute profile it came from, never the machine), `at`, `complete`, `files`, `bytes`; `host` of such a manifest is that profile name |
| `adoption` | `{current, reason?}`: whether the run became current when it finished, and why not |

Never put secrets in `params`, `command`, `env` or logs (the daemon serves logs to clients).

Per-article records (LLM answers) keep `law` MST traceable through the `laws` input; a record itself does not
need to repeat the corpus commit, which the manifest holds.

### 3.1 Status

| status | meaning | next |
|---|---|---|
| `queued` | created, not started | running, cancelled, failed (a start-time check such as the pin check failed) |
| `running` | a process is working | succeeded, failed, cancelled, interrupted, waiting_external |
| `waiting_external` | submitted to an external queue; no local process is needed | running, cancelled |
| `interrupted` | stopped or process died; resumable | queued, running, cancelled |
| `succeeded` | finished; outputs complete and hashed | — |
| `failed` | finished with an error (`error` set) | queued, running (retry in the same run only if the stage is `resumable`) |
| `cancelled` | stopped on request, not to be resumed | — |

`queued` again after `interrupted` or `failed` means the daemon re-queued the run (restart recovery or a
resume request); the CLI goes straight to `running`.

Article-level failures do not fail a run: an LLM run that finished with some rejected articles is `succeeded`
with `counts.failed > 0`.

A process working on a run holds an OS-level exclusive lock on `runs/<run_id>/.lock` (`msvcrt.locking` on
Windows, `fcntl.flock` elsewhere) for its whole lifetime. The file's existence means nothing; only the lock
does. A `running` manifest whose lock can be taken has no live process and is marked `interrupted` by the
daemon or CLI that finds it. (PIDs are not used for this: Windows reuses them quickly.)

### 3.2 Hashes

- File: sha256 of the bytes on disk.
- Directory (`path` ends with `/`): sha256 of the UTF-8 text made of one line `<file sha256>  <relative path>\n`
  per file, lines sorted by relative path (code point order).
- `outputs` may be partial or empty until the run reaches `succeeded`.

### 3.3 Inputs and `current`

A stage takes each input artifact from: an explicit run_id (`--input-run`), else `current/<producing stage>.txt`
(one run_id, one line).
Only a `succeeded` run can be adopted into `current/`, and adoption is explicit (CLI/daemon), with one exception:
if the stage has no usable pointer (no file, or a file naming a run that no longer exists), a succeeded run is adopted by
itself. The rule is the same for every stage and for scoped runs. The outcome is recorded in the manifest as
`adoption` (`current`, and `reason` when false), and the CLI prints it after the run.

`01b_enumerate_ext` and `02b_ext_graph` run once per corpus and `04_llm_batch` once per task, so these stages also
have one pointer per value, `current/<stage_id>/<corpus or task>.txt`, written whenever such a run is adopted (and,
by the rule above applied per value, for the first run of a value the stage's current run does not hold). An input
of one corpus or task is read from that pointer, else from `current/<stage_id>.txt` when that run holds the value,
else from the newest unscoped succeeded run of it that can be adopted.

`pipeline rules|llm|official` differs in two ways: a step reads the runs made earlier in the same invocation before
any current run, and each step that succeeds is adopted at once, replacing the current run. A failed run is not
adopted; the steps before it stay current, and `--from-stage` reads them.

A graph built on an overlay (`02_build_graph` with `overlay`: an `inforce_convert` run or a directory) is a variant.
It records every overlay file and its hash as inputs, keeps the overlaid `laws.jsonl`, `units.jsonl` and `parsed/` as its
own outputs (stages that read this graph take them from it, not from `01_enumerate`), and works on copies of its inputs.
Neither it nor any run made from it becomes current by itself, also when the stage has no usable pointer; explicit
adoption still works.

Existing scripts expect one `--out` directory that holds several stages' files. The adapter builds a scratch
`work_dir` under `runs/<run_id>/work/` from the input runs (copies; hard links only for files the stage never
opens for writing, falling back to a copy when linking fails; no junctions or symlinks), runs the script there,
and moves the declared outputs to the run directory root. Inputs in other run directories are never modified.
Child processes get `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8`; their output is read as UTF-8 with
replacement of invalid bytes (a cp1252/cp949 console encoding would otherwise crash on statute text).

### 3.4 Partial reruns

Reruns of selected laws or articles (with new settings or a new prompt) are ordinary runs with `scope`. To make
the result usable as a whole, a run may name a `base_run`: a `succeeded` run of the same stage. The stage then
writes complete outputs: records outside `scope` are carried over from the base run unchanged (they keep their
own `run_id` field where the record has one), records inside `scope` come from this run. `base_run` is also
listed in `parent_runs`. Only stages whose outputs are keyed by law or article (`parallel_unit` `law` or
`article`) accept `base_run`.

So `current/<stage>.txt` always names exactly one run, and every consumer reads one run per stage. A scoped run
without `base_run` covers only its scope; adopting it narrows what downstream stages and the export see.

## 4. Stage registry

A stage entry says what a stage needs and produces, so CLI, daemon and GUI can offer it without special code.

| Field | Meaning |
|---|---|
| `id`, `version` | bump `version` when outputs or params change incompatibly |
| `status` | `current` or `legacy` |
| `command` | argv template, executed without a shell. An element that is exactly `{param:x}` with `x` unset is dropped, together with the element just before it if that one starts with `-` |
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
