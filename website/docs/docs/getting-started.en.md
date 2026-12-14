# Install and quickstart

## Requirements

- Python 3.11 or newer and git.
- Optional: Lean 4 through [elan](https://github.com/leanprover/elan) for the Lean steps (version pinned in `lean/lean-toolchain`; build with `cd lean && lake build`).
- Optional: an LLM backend for the LLM stages, and Node.js for the [desktop app](gui.md).

## Install

A **workspace** is the folder that holds the checkout, the corpora (`data/`) and the outputs (`out/`).

```bash
mkdir workspace && cd workspace
git clone https://github.com/Isaac-Kwon/lawlean
cd lawlean
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
cd ..
```

Install in editable mode (`-e`): scripts, prompts, schemas and `corpus.lock.json` are read from the checkout. Extras: `pip install -e ".[llm]"` (Anthropic client), `".[progress]"` (progress bars), `".[dev]"` (tests). On Windows set `$env:PYTHONUTF8 = "1"`, otherwise Korean text can crash the console.

## Get the data

Results are tied to fixed corpus commits, listed in `lawlean/corpus.lock.json`. A stage refuses to run on another commit.

```bash
git init data/legalize-kr
git -C data/legalize-kr config core.longpaths true      # needed on Windows
git -C data/legalize-kr fetch --depth 1 https://github.com/legalize-kr/legalize-kr 430ea6e88c58155121b8e0ea48b900a0a425aac3
git -C data/legalize-kr checkout --detach FETCH_HEAD
python lawlean/scripts/dev/check_pins.py --data data
```

For administrative rules and ordinances, fetch `admrule-kr` and `ordinance-kr` the same way (URLs and commits are in the lock file). The check reports every corpus in the lock file, including those you did not fetch.

## First runs (no LLM)

From the workspace folder, with the virtual environment active:

```bash
lawlean-cli config                                    # workspace, data and out directories in use
lawlean-cli run 01_enumerate --set only=개인정보보호법      # one law; drop --set for every statute
lawlean-cli run 02a_alias_table
lawlean-cli run 02_build_graph
lawlean-cli run 03_analyses
lawlean-cli runs ls
```

Each command prints its run id. Outputs are in `out/runs/<run_id>/`; see [run manifest](protocols/run.md).

## Look at the results

```bash
lawlean-cli index build                               # out/index/lawlean.duckdb
lawlean-cli search --include 동의 --limit 3
lawlean-cli query "select count(*) from laws"
lawlean-cli closure 개인정보처리자 --depth 1
```

## Next

- [Command line](cli.md): every command
- [Daemon and jobs](daemon.md), [Terminal UI](tui.md): queue many jobs and watch them. The terminal UI is optional: run `lawlean` for a live dashboard of jobs, or `lawlean --attach <run_id>` to look at any run read-only
- [Pipeline stages](stages.md): all scripts, including the LLM stages

## Preview this site

```bash
pip install -r website/requirements.txt
cd website && mkdocs serve     # http://127.0.0.1:8000
```
