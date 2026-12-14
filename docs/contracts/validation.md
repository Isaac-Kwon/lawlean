# Validation of a remote run (`lawlean.validation/v1`)

`lawlean-cli validate <run_id> --host <alias>` pulls the run (as `runs pull` does), checks it on this computer and
writes a validation run. Without `--host` it checks a run that is already pulled. Code:
`lawlean/platform/validate.py`.

## The validation run

A run of stage `validate` under `out/runs/`, never adopted as current:

- `inputs`: the pulled run's `manifest.json` (artifact `manifest`) and each of its outputs, with their sha256;
  `parent_runs` is the remote run.
- `params`: `run`, `profile` (the compute profile of the host, never the machine), `lean_build`.
- `outputs`: `report.json` and `report.md`. `logs/` holds the output of the scripts run here.
- `counts`: `total`, `ok`, `failed` (= differs), `skipped` (= not run).

`report.json`: `{schema, run, profile, run_status, validation_run, summary{ok, differs, not_run},
checks[{id, title, status, note, details, n_details}]}`. `status` is `ok`, `differs` or `not_run`. Every check is
listed for every run; `not_run` carries the reason and is not a pass. The command exits 1 when any check differs.

## Checks

| id | what | applies to |
|---|---|---|
| `pull` | the copy, checksums of the files | `--host` |
| `manifest` | `schemas/run.v1.json` and the run rules | every run |
| `outputs` | sha256, bytes, rows and files against the manifest | runs with outputs |
| `parse` | every `.json` / `.jsonl` output parses | runs with such outputs |
| `schema` | `view.json` (view.md), `lawmap.json` (`schemas/lawmap.v1.json`) | runs with these files |
| `export` | `schemas/validate.py` on export and analyses trees; file hashes of a dataset release | runs that wrote such a tree |
| `corpus_pins` | the run's pins against `corpus.lock.json` here | runs with pins |
| `code_commit` | the run's commit (and dirty flag) against this checkout | runs with code |
| `verify_refs` | verify_refs run here, rows and counts compared | a verify_refs run; a graph run that has one on the host |
| `recheck` | the stage run again here on the same inputs, result files compared | `17_check`, `q6_coverage`, `q7_rule_checks` |
| `lean_regenerate` | Lean generated here from the sym documents, compared | sym runs with `lean/<group>.json` |
| `lean_build` | Lean files compile | only with `--lean-build` |

Input runs that `recheck` and `verify_refs` need are pulled too. Result files compared: `.jsonl`, `.csv`, `.tsv`
(as multisets of lines), `.json` (without time stamps), `.lean`. Reports in Markdown carry dates and are not compared.
A verify_refs difference can come from a different law.go.kr response cache on the two computers.

## Safety

The pulled directory comes from another computer and is treated as data.

- Only scripts of this checkout run, with the checkout as working directory, on copies of the pulled files.
- Paths, run ids and stage parameters from the pulled manifest are checked before use; a parameter that names a file
  or looks like an option is not passed on (`recheck` is then not run).
- Lean elaboration can run code (`#eval`, macros), and generated files quote text from the data in comments, which
  such text could close. So nothing is compiled by default. With `--lean-build` only files that are identical to what
  this checkout generates from the run's data are compiled (the local copy), and a file with a command a generated
  file never needs (`#eval`, `run_cmd`, `macro`, `elab`, `syntax`, `initialize`, `IO.`, an import outside `Lawlean`)
  is refused. That list is a filter, not a sandbox: pass `--lean-build` only for a host you trust.
