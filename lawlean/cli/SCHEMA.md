# The lawlean-cli command schema

One description of every command serves the CLI, the TUI (`lawlean`), the GUI (`lawlean-gui`) and the published
documentation. Source: `lawlean/cli/schema.py` (module docstring has the field list). Print it with

    lawlean-cli schema --json        # the full lawlean.cli-schema/v1 document, deterministic, no live values
    lawlean-cli schema <group>       # commands of a group; with a command: its options
    lawlean-cli choices <group> <command> <option> [--filter text] [--json]   # the valid values right now
    lawlean-cli inventory            # every script and entry point -> command that covers it

## Shape

    {schema, groups[{name, summary, summary_ko}], providers[{name, where}],
     env[{name, summary, summary_ko, type, allowed, default, when_unset, when_unset_ko, secret, scope, commands[]}],
     commands[{id "group.name", group, name, kind stage|tool|native, target, summary, summary_ko, description, description_ko, examples[],
               resource_class, secrets[], env[names],
               options[{name, flags[1], aliases[], type, required, default, multiple, positional, help, help_ko,
                        provider, provider_args, provider_where, free_text, free_text_kind, choices, accepts_file}]}]}

Every option is chosen in exactly one way: a **choice provider** (`provider`, listed under `providers`), the
fixed list `enum` (`choices`), the switch `boolean`, or **free text** (`free_text`, with `free_text_kind` number,
text, date or path). Providers read the real state: run catalog (`runs`, `sym_runs`), corpus lock (`corpora`),
the enumerated laws (`laws`), compute profiles (`profiles`, names only), models (`models`), Anthropic batches
from the local record (`batches`), presets, law.go.kr targets, sibling repositories. They never call the network
or a paid API and are cached by the state of `out/runs`. `provider_args` narrow a provider, e.g. `{"artifact": "laws"}`.

`accepts_file`: a repeatable option also takes `@file` (one value per line). Use it for long lists. Whatever the
size, the executor passes the arguments to the script through `args.json` in the run directory when they exceed
about 12,000 characters (Windows limit 32,767), so a stage over thousands of law names runs.

## Korean

Every group, command and option has Korean text: `summary_ko` (groups, commands), `description_ko` (commands) and
`help_ko` (options). The tables are in `lawlean/cli/helptext.py` (`GROUP_KO`, `SUMMARY_KO`, `DESC_KO`, `KO`, and the
term choices in the comment at its top); `KO` is keyed by the English help text, so a new option needs an English
text there and a Korean one beside it. A script's own Korean help text is kept as `help_ko`. A test fails when a
Korean text is missing.

## Environment variables

`env` lists every environment variable lawlean reads (source: `lawlean/cli/envvars.py`, which also says how to add one).
`scope` is `user` (a person sets it on purpose), `system` (the OS or terminal sets it; lawlean only reads it),
`internal` (lawlean sets it for the processes it starts) or `dev` (only tests and developer tools read it). `commands` holds the ids of the commands that read the variable, and each command carries
the names it reads in `env`. A key (`secret: true`) never has a default and no value is ever shown or written.
`lawlean-cli env [NAME ...] [--scope user|system|internal|dev|all] [--ko] [--json]` prints the table with the current values
(keys only say `set (hidden)` or `unset`). `tests/cli/test_env.py` scans the code and fails for a variable that is
missing from the list.

## Kinds

- `stage`: a stage of the registry (`lawlean/platform/stages.py`); `--job` queues it on the daemon.
- `tool`: a script or module with no stage of its own, wrapped by `lawlean/platform/tools.py` into a tool stage
  (run directory with a manifest, daemon job, TUI form). Options come from `lawlean/cli/tool_specs.json`, a snapshot of
  each script's own argparse definition; regenerate with `py -m lawlean.platform.tools --regen` (a test compares).
- `native`: `pipeline rules|llm`, a sequence of stage runs (the TUI queues the steps one after another).

lawlean-ml commands (`ml ...`) start `python -m lawlean_ml` with `ml/` of this repository on the path (`lawlean/platform/mlpath.py`; a sibling `lawlean-ml` checkout is the fallback); without it
the command fails with a plain message and the providers return empty lists.

## Adding a script

Add a `T(...)` line in `lawlean/platform/tools.py`, run `--regen`, add help for new option names in
`lawlean/cli/helptext.py`, add the script to the inventory if it needs a special row. `tests/cli` fails until
every option has English help and a provider or a free-text declaration.
