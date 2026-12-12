# Terminal UI (`lawlean`)

```bash
lawlean
```

`lawlean` takes no options besides `--help`. It needs a terminal, starts the [daemon](daemon.md) if none is running, and uses the same workspace rules as the [command line](cli.md). Quitting only detaches: jobs keep running.

| Tab | Content | Actions |
|---|---|---|
| Jobs | queue, progress, rate, remaining time, log tail | `c` cancel, `r` resume |
| Runs | runs, with a mark on the current one | `a` adopt |
| Stages | stage registry | Enter: launch |
| Presets | saved parameter sets | Enter: launch, `d` delete |

Everywhere: `q` detach, `F5` refresh, `Ctrl+K` stop the daemon (asks first).

The launch dialog takes law ids, `k=v` parameters and an optional preset name. A stage that calls a model asks for confirmation and queues one job per law.
