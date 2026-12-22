# Interpretation IR of the six basic codes (F6)

Fable (a Claude Code subagent) reads the units of one chunk of 헌법, 민법, 상법, 형법, 민사소송법 or 형사소송법 and writes one
IR file. `scripts/codes_build.py` checks it against the unit listing (F6.1) and writes Lean, a review sheet and one record
per article with its lineage. The route is the one of the PIPA formalization (`pipa/README.md`): an IR written by the
interpreter, a generator that checks coverage and emits Lean. Differences: the IR is light (no formula language), the
interpreter never types statute text, and every article record carries lineage. Plan: `lawlean-common/dev/PLAN_F6.md`.

Everything generated is **interpreted, unreviewed**. Nothing is accepted foundation before the owner has read the Lean.

## Files

| Path | What |
|---|---|
| `prompts/f6/system.md`, `prompts/f6/task.md` | the chunk brief (templates; `{{...}}` placeholders) |
| `<run>/ir/<chunk>.codes` | the IR the model writes (`<run>` = `out/runs/<run-id>/` made by `brief`) |
| `lean/Lawlean/Codes/<Code>/ir/<chunk>.codes` | accepted IR (copied by `build --accept`); the source of the generated Lean |
| `lean/Lawlean/Codes/Framework.lean` | hand-written records: `ArticleRecord`, `UnitRecord`, `Form`, `XrefKind`, ... |
| `lean/Lawlean/Codes/<Code>/Part<nnn>.lean` | generated, one per chunk: one `ArticleRecord` per 조, source text beside it |
| `lean/Lawlean/Codes/<Code>/Vocab.lean`, `vocab.json` | words first used in this code (opaque predicates) and the registry |
| `lean/Lawlean/Codes/<Code>.lean`, `Codes.lean` | generated module and list `articles` of the interpreted 조 |
| `lean/Lawlean/Codes/<Code>/REVIEW.md` | generated review sheet: readings, assumptions, questions, candidates, cross-references, hooks |
| `<run>/units.jsonl`, `coverage.json`, `issues.json`, `manifest.json` | one `lawlean.codes-unit/v1` record per article, coverage, every check result, run manifest |

Chunk ids are `<ascii code>-<nnn>` (`constitution-001`); the Lean part is `Part<nnn>`. Codes: constitution, civil, commercial, criminal,
civil_procedure, criminal_procedure (Lean names Constitution, Civil, Commercial, Criminal, CivilProcedure, CriminalProcedure).

## IR syntax

A statement starts at column 0. Attributes are lines indented by exactly two spaces, `  key: value`. A deeper-indented line
continues the previous value (`formal:` keeps its line breaks). `#` starts a comment line. Fields are separated by ` | `.

```
code 헌법
chunk constitution-001
word <ko> <EnglishName> "gloss"           # new vocabulary entry
word <ko> reuse <Lean.Name> "gloss"       # a word that already exists in hand-written Lean (e.g. Lawlean.Base.«국민»)
article <id> <EnglishName>                # one per live 조
  unit: <unit id> | <form> [| holder=<SubjectClass> reservation=<none|asStatuteProvides|byStatute>]
  reading: <part|-> | text
  assumption: <Name> | claim | basis [| alternative]
  question: text
  xref: <준용|예외|특칙|위임|대항> | <target> [| note]
  candidate: <tension|gap|drafting|other> | text [| related ids]
  precedent: term | what a court decision would settle
  formal: raw Lean (optional)
```

`form` is one of `declaration right protection stateDuty endeavour personDuty guarantee prohibition delegation effect limitation
power obligation permission definition deeming presumption procedure sanction constitutive container` (`Form` in the framework;
the first twelve are the `ClauseKind` of the hand-written Constitution, the rest cover private, criminal and procedural codes).
`holder` is a constructor of `Lawlean.Foundation.SubjectClass` (read from `Foundation/Subject.lean`).

## Checks (all in `build`/`check`; names follow the schema's `checks[].name`)

- **coverage**: every unit with text of an interpreted article has one `unit:` line; no unit is outside the article or deleted; no
  article twice; deleted articles are listed, not interpreted; every live article of the code is counted as done or missing, and
  the missing ones are printed as ranges (`A4..A130`). With `--articles` the chunk must be covered exactly.
- **source_literal**: the Lean `Source` text comes from the unit listing, never from the model. The listing text must match its
  hash; the corpus is at the pin; the corpus file hash equals the one the listing records (`counts.json`). Where a hand-written
  `Source` exists (`Lawlean.Constitution.A1.P1.src`) the generated record points at it (import, never redeclare); a literal that
  differs from the corpus text is not reused and the build writes a repair `source-reuse-skipped`.
- **xref**: the target exists in the unit listing of its code; a target in a part not interpreted yet is marked `pending` (repair
  `xref-pending`); a target in a law outside the six codes is a warning (existence not verified here).
- **other**: names are English UpperCamel and unique (articles, assumptions, vocabulary); one English identifier per Korean term
  across the codes (`vocab.json`, earlier codes first); at least one reading per article; `formal:` has no `sorry`, `axiom`,
  `import`, `namespace`, `end`, `set_option` and no Korean identifiers; a candidate worded as an "error" is a warning.
- **lake_build** (`build --lake`): `lake build Lawlean.Codes.<Code>`; otherwise recorded as "not recorded". **judge**: not recorded here.

## Lineage record (`units.jsonl`, schema `lawlean.codes-unit/v1`)

Per article: `unit_id`, `code`, `unit_text_hash` (subtree hash of the listing), `corpus_pin`, `future_tag`, `reading[]`,
`assumptions[]`, `questions[]`, `xrefs[]`, `candidates[]`, `precedent_hooks[]`, `lean_name`, `lean_hash` (sha256 of the generated
article text), and `lineage`: `model{name,version}`, `prompt_hash`, `run_id`, `chunk_id`, `repairs[]`, `checks[]`, `superseded_by`. A step
not recorded shows as "not recorded". `prompt_hash` = sha256 of the rendered system prompt, a newline, the rendered task prompt (the
registry and the units are part of the task prompt). Human review status is not part of the record.

## Commands (per chunk; cwd = the lane worktree, PYTHONUTF8=1)

```
py scripts/codes_build.py brief --code 헌법 --chunk constitution-001 --articles A1..A20   # run dir, brief/, lineage.json, prompt hash
# the model writes <run>/ir/constitution-001.codes (the brief gives it the check command)
py scripts/codes_build.py check --code 헌법 --ir-file <run>/ir/constitution-001.codes --chunk constitution-001 --articles A1..A20 --lineage <run>/lineage.json
py scripts/codes_build.py build --code 헌법 --ir-file <run>/ir/constitution-001.codes --articles A1..A20 --lineage <run>/lineage.json --model-version <version the run reported> --run-dir <run> --accept
cd lean && lake build Lawlean.Codes.Constitution     # in the background
py scripts/codes_build.py coverage --code 헌법        # what is still missing
```
`--units-dir` defaults to the newest `*codes_units*` run under `out/runs`. A check with errors writes nothing; `build` with errors
writes only the run directory (status failed).
