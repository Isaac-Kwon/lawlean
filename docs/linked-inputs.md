# Inputs of a stage run are shared, never written

A stage run sees the files of the runs it reads as hard links in its `work/` directory (`lawlean/platform/executor.py`,
`place`). A link is not a copy: `work/laws.jsonl` and the adopted run's `laws.jsonl` are one inode, and so are the
`work/` views of every other run that reads it.

## What went wrong

`official_amendment_content` is given its input directory (`--units`) and its destination (`--dest`) as the same
`work/` directory. Its result table `laws` is written to `<dest>/laws.jsonl`, the name of the input. The writer
opened that name with mode `"w"`, which truncates the shared inode, so the enumeration's `laws.jsonl` of the run that
all other views point to was replaced by the stage's own table. Stages that read it afterwards (and stages that
started later) saw records without the enumeration fields, for example without `title_norm`. The run itself is
reproducible; the damage was the shared input.

## Root fix

Writers do not open an existing name for writing. `lawlean/platform/atomicio.py` writes a temporary file in the
same directory and moves it over the name (`os.replace`). The directory entry changes, the old inode and all its other
links stay as they were, and the bytes written are the same as before. Used by the shared writer helpers that can be
handed an input name: `official_net` (`jsonl_write`, the result files, the snapshot), `extract`, `llmops.lawgo_net`,
`quality.stagerun`, `reader.common`, `survey.common` and the overlay step of the enumeration. The helper of
`officialcheck` already writes this way.

Why this and not read-only inputs: a read-only mode on the shared file would make the stage above fail instead of
writing its own table, and on Windows it also blocks `os.replace`; copy-on-write needs a file system that the daemon
cannot assume. The write-by-replace rule keeps every stage working and keeps the shared file intact.

## Guard

The executor records size and mtime of every input file before a stage runs and compares them afterwards
(`input_state`, `changed_inputs`). A stage that changed an input through its link fails with
`stage changed its input in place` and is not adopted. A new writer that opens an input name directly is caught by
this check on the first run, and `tests/platform/test_linked_inputs.py` covers each writer helper and the guard.

Rule for new code: write results with `atomicio` (or a temporary file and `os.replace`), never `open(path, "w")` or
`Path.write_text` on a path that may be a stage input.
