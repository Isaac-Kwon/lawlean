# Command line (`lawlean-cli`)

`lawlean-cli <command> --help` lists every option. `python -m lawlean.cli.main` is the same program. To queue jobs and watch them live, use the [terminal UI](tui.md) (`lawlean`).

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

Without `--input-run`, a stage reads the **current** run of each input stage. One rule holds for every stage and every kind of run (full, scoped by `--law`/`--article`/`--only`, or partial): a succeeded run becomes current by itself only when the stage has no usable `current/<stage>.txt`, that is, the file is missing or names a run that no longer exists. Otherwise the current run stays and the new one must be adopted with `runs adopt`. After every run the CLI prints one line saying whether the run is now current and, if not, why and how to adopt it; `run --json` gives the same as `current` and `adoption_reason`, and the manifest records it as `adoption`. If a pointer names a deleted run, later stages fail with a message that says so; `runs ls --stage <stage>` and `runs adopt <run_id>` repair it.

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

`lawlean-cli config show` prints every effective value with the file, environment variable or default it came from (`--json` for scripts). `lawlean-cli config init` writes a commented example `~/.lawlean/settings.json` when none exists and never overwrites one.

Precedence, lowest first:

| # | Layer | Where |
|---|---|---|
| 1 | built-in defaults | in the code |
| 2 | user settings | `~/.lawlean/settings.json` (`LAWLEAN_SETTINGS_FILE`) |
| 3 | OS user config, the older form kept for compatibility | `%APPDATA%\lawlean\config.toml`, `~/.config/lawlean/config.toml` (`LAWLEAN_USER_CONFIG`) |
| 4 | workspace file | `lawlean.toml` in the workspace |
| 5 | environment | `LAWLEAN_DATA`, `LAWLEAN_OUT`, `LAWLEAN_BACKENDS`, ... |
| 6 | command-line flags | `--workers`, `--backends`, ... |

- Workspace: `LAWLEAN_WORKSPACE`, else the first folder from the current one upwards with `lawlean.toml`, else the folder above the checkout that holds `data/`.
- Secrets such as `ANTHROPIC_API_KEY`: environment variables, or `~/.lawlean/secrets.json`. Keep them outside every repository. `settings.json` refuses keys whose names look like secrets (`..._KEY`, token, password) and points to `secrets.json`; a pool endpoint names its key with `api_key_env`.

`settings.json` has the sections of `lawlean.toml` (`paths`, `corpus`, `collection`, `backends`, `presets`, `daemon`) and three more:

- `defaults.workers`: worker count used when `--workers` is not given (0 or absent: min(8, CPUs), or the pool's own `workers`). `defaults.workers_max`: the most workers a running job may be given.
- `pool`: the backend pool, either the object of a `LAWLEAN_BACKENDS` file or `{"file": "pool.json"}` (relative to settings.json). `LAWLEAN_BACKENDS` and `--backends` win over it.
- `hosts`: remote hosts by alias (`destination` is the ssh destination, `workspace` the workspace path there, `profile` the compute profile). `<workspace>/compute-profiles.local.toml` and `<workspace>/hosts.local.toml` (a `[hosts.alias]` table) override single keys.

An unknown key or a value of the wrong type is an error that names the key and the file. The format is in `docs/contracts/settings.schema.json` (in the repository). Example `~/.lawlean/settings.json`:

```json
{
  "defaults": { "workers": 6, "workers_max": 16 },
  "pool": {
    "endpoints": [
      { "name": "local", "backend": "ollama", "base_url": "http://127.0.0.1:11434", "model": "qwen4:latest", "max_concurrency": 4 },
      { "name": "hosted", "backend": "openrouter", "api_key_env": "OPENROUTER_API_KEY", "model": "vendor/model:free", "max_concurrency": 2, "rpm": 20 }
    ]
  },
  "presets": { "pilot": { "stage": "01_enumerate", "params": { "only": ["개인정보보호법"] } } },
  "hosts": { "gpu1": { "destination": "gpu1-ssh", "workspace": "/data/lawlean", "profile": "large-unified" } }
}
```

The older `config.toml` and the workspace `lawlean.toml` take the same sections as TOML:

```toml
[paths]
data = "data"
out = "out"

[presets.pilot]
stage = "01_enumerate"
params = { only = ["개인정보보호법"] }
```
