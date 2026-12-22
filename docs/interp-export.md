# Interpretation export (per law, four producer tracks)

Prepares the interpretation outputs of every producer for the public data repository. This page is the layout contract. The
current commands only measure and write stage indexes; writing blobs into the data repository is a later step after review.

```
python scripts/interp_export.py measure [RUNS_ROOT]     # sizes, no export        (lawlean-cli export interp-measure)
python scripts/interp_export.py index   [RUNS_ROOT]     # stage indexes, no blobs (lawlean-cli export interp-index)
```

`RUNS_ROOT` is any directory of run directories (default `out/runs` of the workspace), so a larger run store is measured
by passing its path. Without `--out` the report is a run (`data_measure`, `data_index`) with a `manifest.json`
(`lawlean.run/v1`, inputs and outputs with `file` and `sha256`).

## Tracks

Four tracks per law, kept side by side and never merged:

| track | producer |
|---|---|
| `harness` | Fable through the lawlean harness (units, IR chunk runs, judge packets, labels, comparisons) |
| `batch` | daemon batch runs with local models |
| `haiku` | Anthropic haiku runs |
| `free` | the no-harness Fable conversion (Lean files, NOTES, coverage, relations, review records) |

## Placement is data

`lawlean/interp_export/stage_map.json` decides, per run, from `manifest.json` (stage, model fields):

1. stage = `stage.id`, `stage_id`, `stage`, or, when the manifest has none, the stage part of the run directory name;
2. a stage marked `out` is out of scope: it is referenced by run id and sha256 only (corpus copies, graph rebuilds,
   deterministic analyses, API caches, model score dumps);
3. `model_rules` (regex on backend and model name) place a run in `haiku` or `batch`, whatever its stage;
4. otherwise the stage's default producer is used;
5. anything else (unknown stage, no manifest and no stage in the name, a stage without default and no model match) is
   `unplaced`: listed in the report and in `unplaced.json`, never exported.

The file also holds the exclude globs (build products, logs, `.lake`), the Korean code names to law slugs, the path
rules that attribute a file to a law, and the size thresholds (split at 50 MB, GitHub refuses 100 MB).

## Law of a file

Path rules first (`units_<law>.jsonl`, `buchik_<law>.jsonl`, `ir/<law>-NNN.codes`), then `params.code` / `params.codes` of the
manifest when it names one law, otherwise `_run` (files of a multi-law run that name no law). `manifest.json` is listed under
every law of its run.

## Layout of the data repository

```
interp/
  index.json                         tracks, laws, entry counts, stage_map sha256
  blobs/<track>/<aa>/<sha256>        content-addressed; one blob per distinct file content within a track
  laws/<law>/<track>/stages.json     the stage index (below)
  out_of_scope.json                  runs referenced by run id, stage, reason, bytes and manifest sha256 only
  unplaced.json                      runs the map cannot place
```

Identical files are stored once per track (`<aa>` is the first two hex digits of the sha256); the index points at them.
Tracks do not share blobs, so a track can be removed or re-exported without touching the others.

Files over 50 MB are split by law (a `.jsonl` whose rows carry a law key, from `law_json_keys`): the index entry lists the
parts, each with its own blob (`parts: [{law, sha256, size}]`), and the whole file's sha256 so a reader can verify a rejoin.
Files over the threshold that cannot be split (not line-oriented, or no law key) are reported by `measure` and need a
decision before export.

## Stage index (`stages.json`, `lawlean.interp-export-stages/v1`)

One document per law and track, with `entries` in chronological order, one per run and every stage kept (never only the
latest). Entry fields:

| field | meaning |
|---|---|
| `stage`, `run_id`, `producer`, `model`, `date`, `status` | from the run manifest; `placed_by` records the rule that placed it |
| `manifest` | `sha256` and `size` of the run manifest (it is a blob too) |
| `files[]` | `path` (relative to the run), `sha256`, `size`, `lines` (text files) |
| `counts` | files, bytes, lines of the entry |
| `diff` | against the previous entry of the same law and track (null for the first): `prev_run`, `prev_stage`, `added`, `removed`, `changed`, `unchanged` (files by relative path, changed = sha256 differs), the file name lists, `lines_added`, `lines_removed` |

Line counts are the multiset difference of the lines of added, removed and changed files (order-insensitive); `lines_exact`
is false when a non-text or over-50 MB file was left out of them.

## Measure report (`measure.json`, `measure.txt`)

Per track and per stage: files and bytes raw, files and bytes deduplicated by sha256 within the track, and the bytes a stage
adds that no earlier stage had. Also: the largest files, every file over the split threshold, the files that would be split
by law (key, number of parts, largest part), the over-threshold files that cannot be split, the unplaced runs, and the
out-of-scope stages with their sizes.
