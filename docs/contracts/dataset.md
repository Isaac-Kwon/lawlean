# Dataset directory contract

Where inputs live and how a data collection describes itself. Schema:
[schemas/collection.v1.json](../../schemas/collection.v1.json) (`lawlean.collection/v1`), example
`schemas/examples/collection.gold-ir.json`.

## 1. Layout

```
<data>/
  corpus/<name>/        pinned git clones: legalize-kr, admrule-kr, ordinance-kr, precedent-kr
  collection/<name>/    one git repository per collection
    manifest.json       lawlean.collection/v1
    answer.jsonl *.tsv *.lean ...
```

`<data>` is `<workspace>/data` unless the config says otherwise.

## 2. Resolving paths

Code never builds corpus paths itself; it asks the config layer for `corpus(<name>)` or `collection(<name>)`.
Lookup order for a corpus:

1. an explicit path in the config (`lawlean.toml` / user config) or on the command line;
2. `<data>/corpus/<name>`;
3. `<data>/<name>` (the flat layout used today; valid until the data directory is physically moved, which
   needs the maintainer's approval).

The first existing directory wins. A missing required input is an error; there is no download fallback.

## 3. Corpora

- Read-only. No stage writes inside a corpus directory, and nothing fetches or checks out another commit
  without the maintainer's instruction.
- Each corpus used by the pipeline is pinned in `corpus.lock.json` (name, url, full commit, local tag,
  shallow). A stage that reads a corpus first checks that its HEAD equals the pin and refuses to run otherwise.
- Clones are shallow. Dates come from document frontmatter, not from git history.
- `precedent-kr` is part of the layout but has no pin yet; a stage that needs it cannot run until one is added.

## 4. Collections

A collection holds predefined material that stages may read: fixed answers, dictionaries, hand-written Lean.
Collections are versioned and cloned independently of the code and of each other.

Manifest fields: `name` (equals the directory name), `version` (semver; bump major when a file's columns or
keys change), `description`, `license`, `visibility`, `source`, `corpus_pins` (the snapshot the content was
made against), `items[]` (`path`, `kind`, `sha256`, `rows`, `key`, `origin`).

| kind | format |
|---|---|
| `answers` | JSONL, one record per line, identified by `key` (normally a unit uid such as `L011357.A15`) |
| `dictionary` | TSV with a header row |
| `table` | TSV or CSV with a header row |
| `lean` | Lean source |
| `docs` | Markdown |

All text is UTF-8 without BOM with LF line endings. TSV fields escape tab, newline and backslash as `\t`,
`\n`, `\\`. Every collection repository commits a `.gitattributes` with `* -text` (or `* text eol=lf`) so that
a Windows checkout with `core.autocrlf` keeps the bytes the `sha256` values were computed from.

Rules:

- Every data file is listed in `items` with the sha256 of its bytes. A file that does not match is an error,
  not a warning.
- A run that reads a collection records it in its manifest `inputs` as
  `{"type": "collection", "name", "manifest_sha256", "commit"}` (see [run.md](run.md)).
- If `corpus_pins` differ from the current pins, the loader warns: unit ids are stable across amendments, but
  the text a label refers to may have changed.
- `origin` says whether rows were made by a person, a model or a rule. Evaluation may only treat `human`
  rows as reference answers.
- `private` collections are never exported or published.
