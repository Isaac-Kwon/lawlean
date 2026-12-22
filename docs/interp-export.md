# Interpretation export (per law, four producer tracks)

Prepares the interpretation outputs of every producer for the public data repository. This page is the layout contract.
`write` produces the export into a target directory given by the caller (or into a new run); it never defaults to the data
repository, and a path naming `lawlean-data` needs `--allow-data-repo`.

```
python scripts/interp_export.py measure [RUNS_ROOT]     # sizes, no export        (lawlean-cli export interp-measure)
python scripts/interp_export.py index   [RUNS_ROOT]     # stage indexes, no blobs (lawlean-cli export interp-index)
python scripts/interp_export.py write   [RUNS_ROOT] [--dest DIR] [--dry-run] [--split-bytes N]   # (export interp-write)
```

All three take `--producer-override FILE` and `--complete-only`.

`RUNS_ROOT` is any directory of run directories (default `out/runs` of the workspace), so a larger run store is measured
by passing its path. Without `--out` the report is a run (`data_measure`, `data_index`) with a `manifest.json`
(`lawlean.run/v1`, inputs and outputs with `file` and `sha256`).

## Redaction and post-scan

Every in-scope file is redacted before it is hashed (`lawlean/interp_export/redact.py`); the commands take no switch to turn
this off.

- Manifests (`manifest.json`): the fields `host`, `hostname`, `machine`, `node`, `user`, `username`, `login`, `home` and similar
  are dropped at any depth. In other JSON and in JSONL a string `host`, `hostname` or `machine` value becomes `<host>`.
- Paths: under the workspace root (and any `--redact-root`) to `<workspace>/...`, under the home directory to `<home>/...`,
  a user path of another account that ends in `Documents/lawlean/...` to `<workspace>/...`, any other absolute user path
  (Windows user folders, Linux and macOS home trees) and mount paths (`/mnt`, `/scratch`) to `<path>`. Separators are normalised to `/`; JSON-escaped
  backslashes are handled. JSON is parsed and only strings are rewritten; a JSONL row or a JSON file with no hit is kept byte for
  byte, a changed row is re-serialised.
- Host names: replaced by `<host>` (word boundaries, case-insensitive; "Apache Spark" style technology names stay). The names are
  never in the code: `--redact-hosts a,b`, `--redact-hosts-file FILE`, `LAWLEAN_PRIVACY_DENYLIST` /
  `LAWLEAN_PRIVACY_DENYLIST_FILE`, or a `privacy-denylist.local.txt` in a directory above the workspace (the sources of
  `tests/test_privacy_guard.py`); this machine's own host and user name are added.
- E-mail addresses become `<email>` (authorship addresses of the privacy guard stay), IP addresses `<ip>` (loopback and
  documentation ranges stay).
- Unknown binary files (not text, not an image) are not redacted and not exported; they are listed per run in
  `binary_excluded` of `measure.json` and in the command output. Images are copied as they are.
- Index: sha256 and size are those of the redacted content. A changed file's entry (and the `manifest` field) carries
  `redacted: true` and `orig_sha256`, the sha256 of the run file, so the lineage to the run directory survives. Hashes
  quoted inside a redacted manifest are the original ones.
- Post-scan: after `write`, the output tree is scanned for absolute user and mount paths, host tokens, e-mail and IP
  addresses, private host names and `host` fields. Any hit fails the write (exit code 3; findings give file, line and kind, never
  the text). In a run the result is `postscan.json`.

## Parallel run (`--workers`)

`measure`, `index`, `write` and `scan` take `--workers N` (0 = the smaller of 8 and the CPU count, or `defaults.workers` of the
settings file; 1 = everything in the calling process, the reference path). The files written do not depend on N: the same
bytes for every worker count, in particular `stages.json`, `index.json`, `measure.json`, the blobs and the split parts.

What runs in a process pool (`lawlean.platform.parallel.pmap` through `lawlean/interp_export/par.py`):

| Phase | Unit of work |
|---|---|
| directory listing | one run directory (file names and sizes) |
| redact, hash, sniff of the files | a batch of small files (about 4 MB), or one line range (2 MB) of a text file of 4 MB or more; the ranges are joined, hashed and counted afterwards, one task per file |
| split planning (`measure`) and splitting (`write`) of files over the threshold | a line range (`measure` 2 MB, `write` 16 MB); per law value the range parts are joined, hashed and moved onto the blob |
| blob copies | a batch of files (up to 64 files or 64 MB) |
| rejoin check of each split file | one split file |
| stage indexes | one (law, track) group, or one study stage |
| post-scan of the written tree | a batch of small files, or one line range (4 MB) of a big text file |

Why the bytes are the same: tasks are cut in a fixed order and their results are merged in that order. Line ranges begin at
the first line start at or after the cut, so every row belongs to exactly one range; per-law parts, the `order` list, byte and
line counts and post-scan line numbers are merged in range order. Counters (redaction stats, blob counts, warnings) are
replayed in the sorted order of the serial loop. Blobs are content-addressed: each is written to a temp file in its directory
and renamed onto its name, and a blob that already exists is left alone, so two tasks that write the same sha never expose a
partial file.

Memory is bounded: files are streamed in 1 MB blocks, a task holds one batch (a few MB) or one range, and the pool keeps at
most 3 chunks per worker in flight. Temporary range parts live under the stage directory (redaction) or `blobs/.tmp` (split;
a dry run uses a system temp directory) and are removed at the end. Progress lines come from the parent only (a run is
reported when all of its files are done), so output lines never interleave.

A failing task stops the command: the pool is terminated and the message names the run and file
(`FAILED: run <run id>, file <path>: <error>`, exit 1). Ctrl-C terminates the workers, removes the temporary export
directory of `write --dest` and exits 130.

## Second source: older `sym_run/<tag>` trees

`--sym-run-root DIR` (repeatable) adds a directory of tag trees (`answers.jsonl`, `lean/`, `plan.tsv`, `report.json` or
`report.md`, no manifest) to the scan. `lawlean/interp_export/symrun.py` synthesises a record per tag (`synthesised: true`,
stage `sym_run`, run id `sym_run-<tag>`, model from `report.json` or `report.md`, date from a `YYYYMMDD_HHMMSS` tag or the
report's modification time, status `synthesised`) and writes it as the tag's `manifest.json`. The map places stage `sym_run`
in `batch` (local models) and the model rule moves haiku tags to `haiku`. `lean/L<id>.lean|json` attribute to law `L<id>`;
`answers.jsonl` splits by its `law` key when over the threshold. Tags that hold the same bytes as a run of the main
source share blobs (sha256); tags that differ stay separate stages.

## Tracks

Four tracks per law, kept side by side and never merged:

| track | producer |
|---|---|
| `harness` | Fable through the lawlean harness (units, IR chunk runs, judge packets, labels, comparisons) |
| `batch` | daemon batch runs with local models |
| `haiku` | Anthropic haiku runs |
| `free` | the no-harness Fable conversion (Lean files, NOTES, coverage, relations, review records) |

Producers are a per-law axis only. `harness` means lawlean's own pipeline code produced or judged the units. Label and design
studies run by agent prompts (Fable labelling, gold sets) are not interpretation tracks: they go to the separate `studies/`
section (below), with `producer` `fable-agent` when the model is Fable.

## Placement is data

`lawlean/interp_export/stage_map.json` decides, per run, from `manifest.json` (stage, model fields):

1. stage = `stage.id`, `stage_id`, `stage`, or, when the manifest has none, the stage part of the run directory name;
2. a stage marked `out` is out of scope: it is referenced by run id and sha256 only (corpus copies, graph rebuilds,
   deterministic analyses, API caches, model score dumps);
3. `model_rules` (regex on backend and model name) place a run in `haiku` or `batch`, whatever its stage;
4. otherwise the stage's default producer is used;
5. a stage marked `study` is filed under `studies/<stage>/` (its own blob domain `blobs/studies/`); the producer is
   `fable-agent` when the model text matches `study_model_rules`, else the other model rules, else the stage default;
6. a run directory with no manifest, no stage in its name and only images is out of scope with category `assets`;
7. anything else (unknown stage, no manifest and no stage in the name, a stage without default and no model match) is
   `unplaced`: listed in the report and in `unplaced.json`, never exported.

`--producer-override FILE` (JSON) is merged over the map without code changes:
`{"stages": {stage: {"scope": "in|study|out", "producer": ...}}, "runs": {run_id: {...}}, "model_rules": [...],
"study_model_rules": [...]}`; its sha256 is recorded in `index.json` and the run params. The rules read only these
manifest fields (also listed in `manifest_fields_read` of the map), so they can be checked on another host:
`stage.id` | `stage_id` | `stage`, `model` (string, or `backend`, `name`, `id`, `provider`), `status`, `created_at` | `started`,
`params.code` | `params.codes`.

`--complete-only` skips runs whose manifest status is in `noncomplete_status` (running, failed, interrupted, ...); they are
listed in `skipped.json`. Without it such runs are exported and the status is recorded in each stage entry.

The file also holds the exclude globs (build products, logs, `.lake`), the Korean code names to law slugs, the path
rules that attribute a file to a law, and the size thresholds (split at 50 MB, GitHub refuses 100 MB).

## Law of a file

The law key is the ASCII slug of the six basic codes (`constitution`, `civil`, ...; see Aliases) and, where no slug exists, the
law uid (`L000000`). Every uid found in a run (path rule, manifest, params, unit ids alike) is turned into the slug when the
corpus checkout (`--corpus-repo`) knows it, so one law has one key everywhere. Evidence, in this order (`lawlean/interp_export/scan.py`, data in `stage_map.json`):

1. Path rules on the file (`units_<law>.jsonl`, `buchik_<law>.jsonl`, `ir/<law>-NNN.codes`, `lean/L<id>.lean|json`).
2. The laws the run manifest names (`StageMap.laws_of_params`): `params.code` / `params.codes` (Korean name or slug),
   `params.law_uid(s)` / `law_id(s)` and any manifest string that is a law uid (`unit_id_sniff.uid_regex`), and any string of
   the manifest outside `outputs` that is a pinned corpus file of a code (`code_files`, e.g. `.../대한민국헌법/헌법.md`) or that
   a path rule attributes to a law (an input `.../units_constitution.jsonl`, `params.units`). Exactly one law: every file
   without a path law belongs to it.
3. Unit ids in the file text (`L001444.A12.P4`, `unit_id_sniff`): the law with more than half of the ids, else the laws with
   at least a quarter of them, else the commonest. Ids of other laws in cross references stay below that limit. Only for
   runs without a path rule and without exactly one manifest law (a run that names 2 to `shared_max_laws` laws still sniffs, and the
   sniffed laws join its laws; a many-law run never sniffs), and only for files up to `max_bytes`.
4. A run that names several laws (steps 1 to 3 together): a file that names no single law is listed under each law of the run
   (`SHARED`; its `law` is null in a study index). An entry of a multi-law run has `laws`, the list of all of them.
5. A run over **many laws** (more than `shared_max_laws` in `stage_map.json`, default 8, counted over path laws, manifest laws
   and sniffed laws), such as the haiku `sym_run` or `batch-recover` runs over ~1,700 laws: only the files a path rule gives to
   a law (`lean/L<id>.lean|json`) are filed under that law. Every other file (`answers.jsonl`, `batches/*`, `batch_state.json`,
   `plan.tsv`, `report.json`, counts, files too large to sniff) is run-level: it is listed once, in the entry of the pseudo-law
   `_run`, as in the first publication (`laws/_run/<track>`), never copied under each law and never sniffed to one law. The entry of
   each law carries `run_files: "_run"` (where the run-level files are), the `_run` entry `run_level: true`, both
   `law_count`; `laws` is not written for a many-law run. `manifest.json` is listed in each.
   A run over at most `shared_max_laws` laws (the six codes of `codes_units`, a two-law judge run) keeps step 4.
6. No evidence at all: `_run`. `manifest.json` follows the run's laws (a run with one law lists it there, with several it is
   listed under each; with none it is under `_run`).

`measure` reports `law_of_runs` (laws and evidence per run; a many-law run gives `many_law`, `law_count`, the first ten laws,
`run_level_files` and `per_law_files`) and `runs_in_pseudo_law`, the runs that stayed in `_run` because no evidence was found
(a many-law run is not one of them). A study stage's `laws` never holds an empty key. A stage whose law is fixed by definition can still be handled by `--producer-override`.

## Layout of the data repository

```
interp/
  index.json                         tracks, laws, entry counts, aliases (code slug -> law uid), stage_map sha256
  blobs/<track>/<aa>/<sha256>        content-addressed; one blob per distinct file content within a track
  laws/<law>/<track>/stages.json     the stage index (below)
  studies/<stage>/stages.json        same index for the study section (files carry `law` only when the path names one)
  out_of_scope.json                  runs referenced by run id, stage, reason, bytes and manifest sha256 only; image folders
                                     have category `assets`
  unplaced.json, skipped.json        runs the map cannot place; runs skipped by --complete-only
  not_written.json                   over-limit files that could not be split (none is silently dropped)
```
Blob domains are the four tracks and `studies`.

Identical files are stored once per track (`<aa>` is the first two hex digits of the sha256); the index points at them.
Tracks do not share blobs, so a track can be removed or re-exported without touching the others.

Files over 50 MB are split by law (a `.jsonl` whose rows carry a law key, from `law_json_keys`): the file entry in the index
gets `split: {by, parts: [{law, sha256, size, lines, blob}], order, whole_sha256, whole_size}`. Rows of one law keep their
file order inside a part; `order` is a run-length list `[[part index, row count], ...]` that restores the original row
order. `write` rejoins every split file from its blobs and fails if the sha256 differs from `whole_sha256`.
Files over the threshold that cannot be split (not line-oriented, or no law key) are reported by `measure` and are stored whole with a warning when under 100 MB and listed in `not_written.json` (not written) above it.

## Stage index (`stages.json`, `lawlean.interp-export-stages/v1`)

One document per law and track, with `entries` in chronological order, one per run and every stage kept (never only the
latest). Entry fields:

| field | meaning |
|---|---|
| `stage`, `run_id`, `producer`, `model`, `date`, `status` | from the run manifest; `placed_by` records the rule that placed it |
| `manifest` | `sha256` and `size` of the run manifest (it is a blob too) |
| `files[]` | `path` (relative to the run), `sha256`, `size`, `lines` (text files) |
| `laws` | only for a run of several laws (at most `shared_max_laws`): all of them (the entry is repeated under each) |
| `law_count`, `run_files`, `run_level` | only for a run over many laws: its number of laws; `run_files: "_run"` in the entry of a law (the run-level files are in the `_run` entry of the track); `run_level: true` in that `_run` entry |
| `counts` | files, bytes, lines of the entry |
| `diff` | against the previous entry of the same law and track (null for the first): `prev_run`, `prev_stage`, `added`, `removed`, `changed`, `unchanged` (files by relative path, changed = sha256 differs), the file name lists, `lines_added`, `lines_removed` |

Line counts are the multiset difference of the lines of added, removed and changed files (order-insensitive); `lines_exact`
is false when a non-text or over-50 MB file was left out of them.

## Measure report (`measure.json`, `measure.txt`)

Per track and per stage: files and bytes raw, files and bytes deduplicated by sha256 within the track, and the bytes a stage
adds that no earlier stage had. Also: the largest files, every file over the split threshold, the files that would be split
by law (key, number of parts, largest part), the over-threshold files that cannot be split, the unplaced runs, and the
out-of-scope stages with their sizes.

## Aliases

The runs of the six basic codes and the constitution are filed under ASCII slugs (`lawlean/codes/units.py` `ASCII`: constitution,
civil, civil_procedure, commercial, criminal, criminal_procedure; `_run` holds only runs with no law evidence and has no alias). `index.json` carries
`aliases`, `{slug: law uid}`, so a viewer can show them on the law page. The uid is read from the front matter of the code's corpus
file (`units.CODES`, `corpus.ids.law_uid`), never hard-coded: `--corpus-repo DIR` (default `data/legalize-kr` of the workspace),
code in `lawlean/interp_export/aliases.py`. The same map gives the one key of each law while scanning. A missing or incomplete
checkout makes the keys mixed (a law under its uid in one run and its slug in another): `measure`, `index` and `write` warn on
stderr, the report says `aliases_source: missing` (with `aliases_missing`), and `write` refuses (exit 2) unless `--no-aliases`
accepts it (`aliases_source: disabled`). `index.json` carries `aliases_source` (`corpus` | `disabled`). Exports from before `aliases` have none; the viewer then
finds the six laws by title in its law index. Data exported before one key per law has the codes' haiku and batch outputs under
their uids as well: the law page merges the uid key and the slug keys of a law, so both are shown.

## Viewer

The web viewer reads this layout (`app/data/src/interp.ts`, `InterpReader` in `docs/contracts/datasource.ts`): `#/interp` lists the
study stages and the laws with outputs, a law page has an "Interpretation outputs" panel with the tracks present (including those filed under an alias slug of the law, labelled by their key). `.lean` blobs are read
from the Lean tree, all others from the data site; files whose path has a `batches` component are not on Pages and are shown as
repository-only with a link. See `app/AGENTS.md`.
