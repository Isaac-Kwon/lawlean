# lawlean — agent guide

Formalizing Korean statutes in Lean 4: corpus → enumeration/IDs → reference & defined-term graph → rule-based analyses → LLM symbolic IR ("sym") → deterministic Lean → checks.
Method reference: `INSTRUCTIONS.md` (being split into `docs/`). Sym IR spec: `sym/SPEC.md`.

## Where things are
| Path | Content |
|---|---|
| `lawlean/` | python package, by subpackage: `corpus/` (`parse.py` markdown parser, `ids.py`, `corpora.py`, `slots.py` deterministic norm segmentation, `history.py` git version chain, `precedent_refs.py`), `graph/` (`refs.py` references/definitions, `order.py`, `closure.py`, `citations.py`, `legal.py`), `llm/` (`claude.py` / `ollama.py` / `pool.py` backends, `store.py` LLM packets, `irfmt.py`, `categories.py`, `runlog.py`), `lean/` (`symir.py` sym formula parser/validator → Lean, `defects.py` + `checklean.py` defect catalogue and Python↔Lean cross-check, `propfm.py`), `nlp/` (`actions.py`, `decompose.py`, clause split), `quality/`, `platform/` (config, runs, stages, catalog; `log.py`, `tui.py`, `interrupt.py`, `watchdog.py`), `leangen/`, `llmops/`, `export/`, `cli/`, `daemon/` |
| `scripts/` | numbered stages. Rule-based: 01–03g, 06, 07, 09–12. Current LLM path: `13_sym_run.py` → 14 → 15 → 16, checks `17_check.py`, closure `18_closure.py`, batch tools `17_batch_fetch.py`, `18_batch_stats.py`. Legacy LLM path: `04_llm_batch.py`, `05_lean_check.py`. Numbers 17/18 are duplicated (known; a stage registry will replace numbering). |
| `lean/` | Lake project, Lean **v4.36.0**. `Lawlean/{Core,Legal,Sym,Effect,Check,Base}.lean` (`Effect/`: effect slot proofs and agreement with Sym), `Base/` (six base codes), `Examples/` |
| `prompts/` | Korean prompts (the model reads Korean statutes) + JSON schemas |
| `gold/` | human-labelled answers for evaluation |
| `vocab/` | base vocabulary lists |
| `app/` | npm workspace: `data/` (`@lawlean/data`, the data layer shared with the desktop app: DataSource contract, StaticSource, DaemonSource, query logic, mock daemon, export fixtures) and `web/` (`@lawlean/web`, the web viewer; the public site is built from a pinned commit of this repository by the lawlean-viewer repository, which holds `.github/lawlean.ref` and its own Pages workflow). History of the former lawlean-viewer repository. Read `app/AGENTS.md` |
| `ml/` | lawlean-ml (dedicated models, triage gate, evaluation): own package and install step (`pip install -e ml`), imports `lawlean` directly; found by `lawlean-cli ml` through `lawlean/platform/mlpath.py`. History of the former lawlean-ml repository. Read `ml/AGENTS.md` |
| `viewer/review/` | standalone page for human review of the gold labels (the rest of the old viewer is replaced by `app/` and the sibling repo `lawlean-desktop`, the desktop app) |
| `website/` | mkdocs site (to be reduced to framework docs; landing moves to lawlean-website) |
| `tests/` | per area (`cli/`, `platform/`, `gui/`, ...), plus `test_refs.py`, `test_checks.py`, `test_privacy_guard.py` (no machine names or personal data in any tracked file, also in the sibling lawlean-desktop) and `test_spdx.py` |
| `.github/` | `workflows/build.yml` (one build: Python package and tests, CLI schema JSON, web viewer, desktop installers, docs), `workflows/release.yml` (tag to one GitHub Release), `lawlean-desktop.ref` (pinned lawlean-desktop commit the build checks out) |
| `docs/contracts/` | (new) shared contracts: run manifest, dataset layout, export format, daemon API, viewer DataSource |

## Sibling repositories of the code
`lawlean-desktop` (Electron app) is checked out beside this repository (`../lawlean-desktop` in the workspace; beside `lawlean/` in Actions). It takes `app/data` and `app/web/src` by relative path, so changes there must keep it building: after one, rebuild it (`cd ../lawlean-desktop && npm run build:ui`) and update `.github/lawlean-desktop.ref` once its new commit exists. No package is published.

## Commands (Windows dev PC)
```powershell
$env:PYTHONUTF8 = "1"                       # required: Korean/logic symbols crash the cp1252 console
.venv\Scripts\python -m pytest tests -q     # tests (create .venv first; ignore the Linux venv/)
cd lean; lake build                          # Lean build (~18 jobs)
.venv\Scripts\python scripts\01_enumerate.py --repo ..\data\legalize-kr --out ..\out\runs\<run_id>
cd app; npm ci; npm test; npm run build      # web viewer and data layer (npm workspaces; npm run e2e for Playwright)
cd ml; ..\.venv\Scripts\python -m pytest       # lawlean-ml tests
```
Long commands (full-corpus stages, `lake build`, index builds) run in the background; wait for the exit notification, never poll.

## Data and outputs
- Inputs live outside the repo in `../data/` (pinned corpora; read-only). Never commit corpus files.
- Outputs go to `../out/runs/<run_id>/` with `manifest.json` (contract in `docs/contracts/run.md` once written). The in-repo `out/` is legacy and git-ignored.
- Record with every result: corpus commit, 법령MST, model name, prompt file hash.

## Conventions
- IDs: `L{법령ID}.A{조}[_{가지}].P{항}.I{호}.S{목}`; ASCII, stable across amendments; versions as `L{id}@{MST}`.
- Lean: no `sorry`; no `axiom` without grounds (new axioms need human approval); open-texture concepts stay `opaque`. Generated Lean starts with a header naming the statute.
- Segmentation into norms is decided by code (`lawlean/corpus/slots.py`), not by the model.
- Prompts stay Korean; code, comments, commit messages and agent docs are English.
- Findings are "review candidates", never asserted as errors.
- Dates: frontmatter 공포일자/시행일자 take precedence over git commit dates (git dates collapse to 1970-01-01 for old laws).

## Git
- Stage explicit paths; never `git add -A` / `git add .`.
- Commit messages: `[<TASK-ID>] <summary>` when working from the plan.
- Do not push to `origin` (GitHub) unless the maintainer explicitly says so.
- Several agents may work in parallel through worktrees on `lane/<X>` branches; edit only the paths your lane owns.
- Never run `git worktree remove --force` or recursive deletes on a worktree.

## Dependencies
- Python deps must be added to `requirements.txt` (later `pyproject.toml`) in the same commit; report every added/changed package.
- Prefer the standard library or a small in-repo implementation over a new dependency.
