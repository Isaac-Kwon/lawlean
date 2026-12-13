# Quickstart

Commands are run from the repository root. They use `python`; on Linux it may be `python3`.

## Install

```bash
git clone https://github.com/Isaac-Kwon/lawlean && cd lawlean
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt    # optional: tqdm (progress bars), pytest (tests), anthropic (Claude backend)
```

- On Windows set `PYTHONUTF8=1` (`$env:PYTHONUTF8 = "1"`), otherwise Korean text and logic symbols can crash the console.
- Lean steps need [elan](https://github.com/leanprover/elan); the version is pinned in `lean/lean-toolchain`. Build with `cd lean && lake build`.

## Get the data

Results are tied to fixed corpus commits, listed in [`corpus.lock.json`](corpus.lock.json). Fetch exactly those commits (shallow):

```bash
git init data/legalize-kr
git -C data/legalize-kr config core.longpaths true      # needed on Windows
git -C data/legalize-kr fetch --depth 1 https://github.com/legalize-kr/legalize-kr 430ea6e88c58155121b8e0ea48b900a0a425aac3
git -C data/legalize-kr checkout --detach FETCH_HEAD
```

Repeat for `admrule-kr` and `ordinance-kr` if you need administrative rules and ordinances (URLs and commits are in the lock file). Then check:

```bash
python scripts/dev/check_pins.py --data data     # reports every corpus in the lock file
```

## Rule-based stages (no LLM)

```bash
python scripts/01_enumerate.py   --repo data/legalize-kr --out out    # laws and units
python scripts/02a_alias_table.py --out out                           # short law names
python scripts/02_build_graph.py --out out                            # reference / defined-term graph
python scripts/03_analyses.py    --out out                            # → out/analysis/summary.md
```

Add `--only 개인정보보호법` (a directory name under `kr/`, repeatable) to `01_enumerate.py` for a small trial run.

Further analyses:

```bash
python scripts/03d_legal_checks.py --out out --repo data/legalize-kr  # 준용, 간주/추정, transitional rules, periods, delegation basis
python scripts/03f_unit_cycles.py  --out out                          # cycles at article / unit / definition level
python scripts/03g_implicit_terms.py --out out                        # candidate definitions in other laws
python scripts/06_conflicts.py collect --out out                      # conflict candidates with rule-based resolution
```

Every script, with inputs and outputs, is listed in [docs/pipeline-manual.md](docs/pipeline-manual.md). Stages that need git history (`02c`, `03e`) do not work on the pinned shallow clones.

## Symbolic IR and Lean (LLM)

This is the current LLM path. It needs the output of `01`, `02a` and `02`.

```bash
python scripts/13_sym_run.py --out out --plan-only                    # article set and time estimate
```

Run it with one backend:

```bash
# Ollama or an OpenAI-compatible server (LAWLEAN_BACKEND=openai for vLLM)
OLLAMA_HOST=http://<host>:11434 LAWLEAN_MODEL=qwen4:35b-a3b python scripts/13_sym_run.py --out out --name pilot --workers 8
# Claude (needs ANTHROPIC_API_KEY; costs money). --sync sends direct requests; without it, Message Batches are used.
LAWLEAN_BACKEND=anthropic python scripts/13_sym_run.py --out out --name pilot --max-articles 20 --sync
```

The same command resumes a stopped run. Then:

```bash
python scripts/17_check.py all --run out/sym_run/pilot --out out -j 8     # defect classes, Python and Lean → pilot/check/summary.md
python scripts/18_closure.py 개인정보처리자 --run out/sym_run/pilot --out out --depth 2   # everything linked to one item
```

`17_check.py` needs `lake` on `PATH` for the Lean part. The catalogue of checks is described in [the checks page](website/docs/docs/lean/checks.en.md) ([한국어](website/docs/docs/lean/checks.ko.md)).

## Legacy LLM path

The per-article classify / IR / Lean-draft path is kept but no longer developed.

```bash
python scripts/04_llm_batch.py --out out --ping
python scripts/04_llm_batch.py --out out --task ir --law 개인정보보호법 --dry-run    # inspect prompts
python scripts/04_llm_batch.py --out out --task ir --law L011357 --articles A2,A15
python scripts/04_llm_batch.py --out out --task lean --law L011357
python scripts/05_lean_check.py --out out --lean-root lean --law L011357
```

## Unattended run

```bash
tmux new -s lawlean 'scripts/run_all.sh data out'     # bash; options are in the script header
```

`run_all.sh` runs the rule stages and then the legacy LLM path. It resumes when run again (finished stages are stamped in `out/.done/`, logs go to `out/logs/`). It keeps corpora that are already in `data/`, but it also clones `precedent-kr` and the full `legalize-kr` history at their latest commits, which are not pinned. A full run needs about 30 GB of disk and 16 GB of RAM or more; the LLM stages take days to weeks depending on the server.

## LLM servers, speed and accuracy

- `python scripts/bench_llm.py --out out` measures throughput and accuracy for each concurrency and thinking setting, using the gold labels ([gold/README.md](gold/README.md)).
- [server/README.md](server/README.md) covers tuning Ollama or switching to vLLM. Several endpoints can be balanced with `--backends` (`server/backends.example.json`).
- Backend details are in [docs/method/llm.md](docs/method/llm.md).

## Output level

Most scripts accept `-q` (quiet), default (progress bars), `-v` (per document), `-vv` (per interpretation) and `-vvv` (full prompts and JSON). `LAWLEAN_VERBOSE=0..4` does the same.

## Visualization

`07_visualize.py` is deprecated. The web viewer replaces `ego` and `laws`: the network around a law or article is `#/ego/<uid>` (linked from every law and article page) and the law map is `#/map`. `dashboard` stays until its charts are in the viewer. The commands below still work.

```bash
python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1 --html out/viz/pipa15.html   # network around one article
python scripts/07_visualize.py laws --out out --top 150 --html out/viz/laws.html                       # law citation network
python scripts/07_visualize.py dashboard --out out --html out/viz/dashboard.html                       # analysis summary charts
```

Network pages load vis-network from a CDN; pass `--vis-js <path to vis-network.min.js>` to inline it for offline use.

## Tests

```bash
python -m pytest tests -q
python scripts/dev/linkcheck.py      # relative links in Markdown files
```
