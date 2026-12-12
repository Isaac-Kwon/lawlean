# Using Lawlean

Lawlean runs numbered **stages** over pinned corpora of Korean statutes. Every execution is a **run** with its own directory and manifest. You can drive the stages in four ways; all write the same runs.

| Program | What it is | Needs the daemon | Page |
|---|---|:-:|---|
| `lawlean-cli` | command line: run stages, inspect runs, query results | only for `jobs` | [Command line](cli.md) |
| `lawleand` | local daemon: job queue and HTTP API | | [Daemon and jobs](daemon.md) |
| `lawlean` | terminal client of the daemon | yes | [Terminal UI](tui.md) |
| `gui/` | desktop app (Electron) around the web viewer | yes | [Desktop app](gui.md) |

The scripts under `scripts/` can also be run directly: [Pipeline stages](stages.md).

Findings the tools report are review candidates, not verdicts: legal discretion and interpretation may make them valid. Method and design are described on the [project website](https://lawlean.isaack.dev/docs/).
