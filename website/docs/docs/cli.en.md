# Command line (`lawlean-cli`)

`lawlean-cli <command> --help` lists every option. `python -m lawlean.cli.main` is the same program.

## Stages and runs

```bash
lawlean-cli stages ls                        # every registered stage
lawlean-cli stages show 13_sym_run           # command, inputs, outputs, parameter schema (JSON)
lawlean-cli run <stage> [--set k=v] [--law L011357] [--preset NAME]
```

| Option of `run` | Meaning |
|---|---|
| `--set k=v` | a stage parameter (repeatable; arrays take commas) |
| `--law` | restrict to a law uid or title (repeatable) |
| `--article` | LLM stages: `L011357.A15`, or `A15` with one `--law` |
| `--input-run` | take inputs from this run instead of the current one |
| `--base-run` | keep this run's records outside the scope ([partial reruns](protocols/run.md)) |
| `--preset` | start from a saved parameter set |
| `--yes` | required for a stage that calls a model |
| `-q` | do not echo the script output |

`run` executes the stage in the foreground; no daemon is needed.

!!! warning "LLM stages"
    Stages of class `llm` can cost money. They refuse to run without `--yes`. Check the backend, model and scope first.

## Managing runs

```bash
lawlean-cli runs ls [--stage 13_sym_run]
lawlean-cli runs show <run_id>               # the manifest
lawlean-cli runs diff <run_id> <run_id>
lawlean-cli runs adopt <run_id>              # make it current for its stage
lawlean-cli runs merge <run_id> <run_id> [--base-run RUN] [--yes]
lawlean-cli presets save NAME --stage <stage> [--set k=v] [--law ID]
lawlean-cli presets ls
lawlean-cli legacy import [--source DIR]     # register output made before the run contract
```

Without `--input-run`, a stage reads the **current** run of each input stage. The first successful run of a stage becomes current; later ones only when adopted.

## Querying results

```bash
lawlean-cli index build [--run RUN] [--no-closure]
lawlean-cli query "SELECT ... WHERE law_uid = ?" --param L011357 [--limit N] [--json]
lawlean-cli search [--include TEXT] [--exclude TEXT] [--law ID] [--norm-kind KIND] [--count]
lawlean-cli closure <term|unit|actor|act> [--depth N] [--rels a,b] [--forward] [--through-laws] [--group G]
```

`query`, `search` and `closure` use the catalog built by `index build` from the current runs. `query` accepts one `SELECT`. Table names are in the [export format](protocols/export.md).

## Publishing data

```bash
lawlean-cli export --run <run_id or output dir> [--run ...] --to <dir> [--law L011357] [--out-root DIR]
```

See [export format](protocols/export.md).

## Daemon and jobs

`lawlean-cli daemon` and `lawlean-cli jobs` are described in [Daemon and jobs](daemon.md).

## Configuration

`lawlean-cli config` prints the directories and files in use. Precedence, lowest first: defaults, user config (`%APPDATA%\lawlean\config.toml`, `~/.config/lawlean/config.toml`), `lawlean.toml` in the workspace, environment.

- Workspace: `LAWLEAN_WORKSPACE`, else the first folder from the current one upwards with `lawlean.toml`, else the folder above the checkout that holds `data/`.
- `LAWLEAN_DATA`, `LAWLEAN_OUT` override the data and output directories.
- Secrets such as `ANTHROPIC_API_KEY`: environment variables, or `~/.lawlean/secrets.json`. Keep them outside every repository.

```toml
[paths]
data = "data"
out = "out"

[presets.pilot]
stage = "01_enumerate"
params = { only = ["개인정보보호법"] }
```
