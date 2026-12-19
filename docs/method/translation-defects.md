# Translation defects (XK17) and kernel-checked vacuity (XK10)

A separate layer next to the statute findings of `lawlean/lean/defects.py`. The N-codes say something about the statute as
translated; this layer says where the **translation** is suspect. Its codes (TD*, TV*), output and gate are its own, so
the two kinds of result are never mixed. Everything here is a review candidate. **No precision is claimed**: each class is
judged on a sample of real data on the main host before it may gate.

Code: `lawlean/lean/transdefects.py`; certificates: `lawlean/lean/checklean.py` (`vacuity_certs`); injections for tests:
`lawlean/leangen/mutants.py` (`defect_mutants`); Lean fixtures: `lean/Lawlean/Validation/MustFail/TD*.lean`, `TV*.lean`.

| class | what | repair route (classification only) |
|---|---|---|
| TD1 | the same variable twice in one atom (arity padding or a wrong relation) | rerun |
| TD2 | a quantifier rebinds a variable of the norm | rule (rename) |
| TD3 | a bound variable that its scope never uses | rule (drop the binder) |
| TD4 | `act` is ⊤ or ⊥ | rerun |
| TD5 | `exempt` equals `cond`, or `cond` implies `exempt` (extends N7) | rerun |
| TD6 | negated `act` under an obligation or prohibition. **Report only, never gates** | rerun |
| TV1 | `subject ∧ cond` unsatisfiable: the norm never applies | rerun |
| TV2 | never violable: prohibition `applies ∧ act` unsatisfiable, obligation `applies → act ∨ alt` valid | rerun |
| TV3 | `exempt` refutes `applies`: the exemption covers every case | rerun |

TV verdicts come from the propositional skeleton (`propfm`), which is sound when it says unsatisfiable or valid. Each TV
finding gets a theorem (`checklean.vacuity_certs`) that Lean checks with the lemma method of the N6/N7 certificates. A
theorem that fails means "not certified".

## Open question (owner)
How SPEC reads "할 수 없다": a prohibition, or the statement that a power is absent. Until this is decided, a negated `act`
under a prohibition is ambiguous, so TD6 is counted and listed but `POLARITY_GATES` stays False and `--gate TD6` is
refused. The code contains `TODO(owner)` at this point. Neither the detector nor the prompt decides the reading.

## Output (`out/runs/<time>-transdefects-<id>/`)
`status.jsonl` one row per norm: class counts, vacuity flags, `autofix` (mechanical repairs the emitter made for that
norm, from `lawlean.lean.symir` `fixes`, run on the norm alone), `gate`, per-class `repair` route.
`findings.jsonl` one row per defect. `rerun_lists.json` slots `rule_repairable` / `rerun` (classification only; nothing is
rerun or rewritten). `summary.md`, `manifest.json`.

```
python -m lawlean.lean.transdefects check  --run <sym run | answers.jsonl | doc.sym.json> [--gate TD1,TV2]
python -m lawlean.lean.transdefects sample --dest <check run dir> --n 50 --seed 0
```
`sample` writes `sample/<class>.jsonl` with up to 50 findings per class chosen by a seeded hash (reproducible), each with an
empty `verdict` for the reader. Nothing gates by default (`DEFAULT_GATE` is empty); a class joins the gate with `--gate`
after its sample was read. Plain text output; there is no terminal dashboard yet (backlog).

## Inside the defect check (XW3)

`scripts/17_check.py ... --transdefects` (stage parameter `transdefects`) runs this layer over the same sym docs and writes
`transdefects/` in the check directory (`status.jsonl`, `findings.jsonl`, `rerun_lists.json`, `summary.md`); with `lean` or `all` the
TV certificates go to `lean/Vacuity/` and `verify` reports them in `vacuity_verify.json`, apart from the N-code certificate counts.
Off by default, and every other output of the check stays byte-identical. `--td-gate` (stage parameter `td_gate`) lists classes that
fail the run (none by default; TD6 is report-only and refused).

A defect is fixed in the generator or prompt and the affected norms are rerun; sym files and outputs are never edited by hand.

## Compile status (XK5)
`compile_status.json` beside `export.json`: per sym group `elaborates` (true when the group's Lean compiled, false on
failure, null on timeout or unknown), `status`, `errors` and the compile `run_id`. A regression field only: the compile it
reports is the sym run's Lean of the group, not the exported files.
