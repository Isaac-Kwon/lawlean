# view.json: how a run describes itself

Contract `lawlean.view/v1` ([schemas/view.v1.json](../../schemas/view.v1.json), example
[schemas/examples/view.survey-network.json](../../schemas/examples/view.survey-network.json)). Code:
`lawlean/platform/view.py` (writer, reader, validator). Check examples with `python schemas/validate.py`.

A stage may write `view.json` next to its outputs. It says what the stage did in steps, which files it left and how to
look at them. The TUI (step view and result view), the GUI and the web viewer read it, so a new analysis needs no
screen of its own. A run without `view.json` keeps working: clients show the manifest and the file list as before.
Related: [run.md](run.md) (manifest), [daemon-api.md](daemon-api.md), [export.md](export.md).

## 1. Where it is

`view.json` is in the run directory root. A wrapped tool stage keeps its files in `tool/`, so its view is
`tool/view.json`; the law map stage writes `lawmap/view.json`. `view.find(run_dir)` checks those three places in that
order. Every path inside the view is relative to the directory that holds `view.json`, uses `/`, and has no `..`.
The file is a declared output (artifact `view`), so the daemon serves it with the run's other files, and also as
`GET /v1/runs/{id}/view` (daemon-api.md §4). It is UTF-8, LF, written to a temporary file and replaced.

## 2. Shape

```
{schema: "lawlean.view/v1", stage, run_id?, title, title_ko?, summary?,
 labels[{id, kind, text, text_ko?}],
 steps[{id, title, title_ko?, status: done|skipped|failed|pending, counts{name: number}?, note?, outputs[output id]?}],
 outputs[{id, path, kind: table|json|markdown|text|file|directory, title?, rows?, bytes?, step?, intermediate?, held?, held_reason?, held_reason_ko?}],
 views[{id, kind, title, title_ko?, labels[label id]?, held?, held_reason?, held_reason_ko?, ...by kind}]}
```

Ids match `^[a-z][a-z0-9_]*$` and are unique inside their list. `title_ko` and `text_ko` carry Korean text where the
stage has it; clients fall back to English.

**Steps** are the stages of work in the order they ran. `outputs` lists what a step left, so a client can show
intermediate files (`intermediate: true` on the output) next to the final ones. A `skipped` step says why in `note`
(for example missing input data).

**Outputs** describe files. `table` outputs are `.csv`, `.tsv` (header line) or `.jsonl` (one object per line);
`rows` is their row count when known. A client reads rows from the file, so large tables are never copied into the view.

**Labels** mark how far a view can be trusted. Standard ids and kinds: `review_candidates` ("review candidates, not
errors": findings are material for a reviewer, never asserted errors), `practice_unverified` ("practice (unverified)":
a pattern seen in use that nobody has confirmed), `provisional` (a figure that waits for an owner decision),
`rule_based` (no model call). A view lists the label ids that apply to it in `labels`; a client shows them beside the
title and must not hide them.

## 3. View kinds

| kind | fields | meaning |
|---|---|---|
| `table` | `source` (output id), `columns[{key, title, title_ko?, type, align?, width?}]`, `rows` (inline preview, at most 20), `total`, `sort` (a column key, `-` prefix for descending) | rows of a table output |
| `counts` | `items[{key, title?, value, of?, group?, description?}]` | named numbers; `of` is a total the value is a part of; `group` collects related items (for example in force / not yet in force) |
| `chart` | `chart` (bar, hbar, line, histogram, scatter, heatmap, pie, network, treemap), `series[{name, points[[x, y]]}]` inline, or `source` (output id) with `x` and `y` columns | a picture of numbers; the client draws it |
| `precision` | `sample_n`, `correct`, `partly`, `wrong`, `judged_by?`, `date?`, `by_group?` | the hand-judged sample behind a rule's precision (the record of `survey/common.precision`) |
| `text` | `markdown` | method notes and caveats |

Column types: `text`, `int`, `number`, `percent` (a fraction, 0.25 shows 25%), `date` (`YYYY-MM-DD`), `bool`, `run_id`, and the
two that link: `unit_id` (a unit id such as `L000001.A2.P1`, opens that unit in the reader) and `law_id` (a law id such as
`L000001`). Statistics split by in-force status say so in the `counts` group names.

## 3a. Held data

An output or a view may carry `held: true`, with an optional `held_reason` and `held_reason_ko` (they need `held: true`).
It means the data is held back: an exporter must not publish the output (nor the files it names) and a viewer must not
show the view as a result. A client may show that the data exists and why it is held, not its content. This is
a field of its own, not a label, so it can be enforced. A view whose `source` output is held must be held too (the
validator checks it), so a held table cannot leak through an unheld view. Both fields are optional: a document without
them is valid and nothing in it is held. `view.held_ids(doc)` lists the held output and view ids; `View.hold(id, reason,
reason_ko)` or `output(..., held=True)` sets them. Examples: figures that wait for an owner decision
(`provisional` label as well).

Counts items may carry `title_ko`, the Korean name shown beside the English `title`.

## 4. Writing it

```python
from lawlean.platform import view
view.auto(out_dir, "survey_network", "Law network", counts=counts, descriptions=desc,
          precision=prec, labels=["review_candidates", "rule_based"])
```

`auto` writes one step, one output per file in `out_dir`, a counts view, a precision view when a sample was judged, and a
table view per `.csv`/`.tsv`/`.jsonl` file with columns inferred from the first rows (unit and law ids are
recognised). For richer views build one with `view.View` (`step`, `output`, `table`, `counts`, `chart`,
`precision`, `text`, `write`). `write` checks the document and raises when it breaks the contract. Do not write
numbers into a view that the run did not compute.

## 5. Reading it

`view.load(run_dir)` returns the document or None (no file, or not valid). `view.read_rows(dir, output, limit, offset)`
reads rows of a table output. Clients ignore unknown fields and unknown view kinds (they list them as files).
Within v1 changes are additive.

## 6. Who emits it

Stages that emit it: survey (every subcommand; steps from the progress phases, ko/en column labels from `lawlean/survey/viewspec.py`; PA5 marks its provisional tables, counts and text with the label `held`, "held, waits on review", kind `provisional`, and copies no preview rows of them), reader (impact, bundle, obligations) and the law map. Other lanes
adopt it with the call above and add the file to their declared outputs (`Out("view", optional=True)`; tool stages need
nothing, `tool/` is already an output).

## 7. Live parts of a job: the stage panel and the samples

`view.json` describes a finished run. While a job runs, a stage can describe itself through the progress channel
(`lawlean/platform/progress.py`, files in the run's `progress/` directory) in two more ways. Both are the stage's own
declaration: clients draw them generically and carry no code per stage. A stage that sends nothing shows nothing: no
placeholder box.

**Stage panel** (`progress.panel`, file `panel.json`, returned as `progress.panel` in the job): the region of the dashboard
kept for the stage, below the shared panels (header, overall progress, workers and endpoints, throughput, errors, machine).

```
{title, t, counts{name: number}, lines[text], columns[name], rows[[cell]]}
```

At most 16 counts, 4 lines (160 characters), 6 columns and the last 6 rows (cells 80 characters), written at most every 2 s
(`PANEL_EVERY`). Counts name what the stage counts ("accepted: too_long", "lexicon locks", "edges", "pages", "API quota left");
lines say what it is doing now (the law and article); rows are a small table of the latest items. A client shows counts as
`name n` pairs, lines as they are, and the table with the column names it was given. Stages that send it today: sym-run
(`13_sym_run`), law.go.kr collection, graph build and the survey loops. Gaps: see the lane report; the other stages
send nothing yet.

The "progress state view" tab (the `peek`, up to 20 rows, 16 KiB) stays the large version of the current step; the panel is
the permanent small one.

**Samples** (`progress.sample`, files `samples-<pid>.json`, not part of `progress`): a ring buffer of the last items the job
read and wrote, for the Live I/O tab. One entry: `{item, worker, t, input, output, note}`; `input` and `output` are excerpts
(the article text or prompt head; the model answer, the extracted rule or the edge written), each at most 2048 bytes of
UTF-8; one file holds at most 32 KiB and 20 items per process (the oldest go first); the writer flushes at most once a
second. Secrets, API keys and HTTP header values are removed before anything is written (`progress.redact`), and the
entry has no free-form keys. The daemon serves the newest items of all processes as
`GET /v1/jobs/{id}/samples?limit=5` (daemon-api.md, newest first, at most 20), so a client behind a forward reads them the
same way; `lawlean --attach` reads the files of the run directory. The client polls only while the Live I/O tab is
visible (default every 1.5 s, adjustable in the TUI). A new phase clears the samples and the panel.
