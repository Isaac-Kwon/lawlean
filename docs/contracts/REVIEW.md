# Contract review (C1.6)

One review of the contract set (run.md, dataset.md, export.md, daemon-api.md + OpenAPI, datasource.ts, the
schemas and examples) before platform, export, viewer, quality, Lean and website work builds on it. Checked
against the plan's consumer tasks and against real pipeline output (legacy `out/` of 2026-12-09: 5,786 laws,
1.19 M units, 953 k edges, 93 k terms; the `sym/examples` worked example; the first wave-1 run directories).

Verification after the changes: `python schemas/validate.py` (all examples valid; new checks shown below fire
on broken copies), `tsc --noEmit --strict` on `datasource.ts` (exit 0).

## 1. Findings and decisions

| # | Area | Finding | Decision |
|---|---|---|---|
| 1 | export / data | `dst_missing` is a string in real edges (the cited uid that does not exist; `dst` then holds the nearest existing ancestor). Schema and TS said boolean: every broken reference would fail validation. | Fixed: uid string in schema, TS and export.md. |
| 2 | export / data | Real edge records also carry `candidates`, `table`, `form`, `extra`; the TS `Ref` lacked them. | Added to TS; export.md lists all edge fields. |
| 3 | export / data | Ordinances have `status: null`; administrative rules use 발령일자 (`issued`) instead of 공포일자. `meta.status` was a required string and there was no `issued`. | `status` nullable; `issued` added to meta, `laws.tsv`, the `laws` query table and `LawSummary`. Dates get a `YYYY-MM-DD` pattern. |
| 4 | export / data | Units' `path` is `{}` for laws without divisions, and sorted JSON keys put 관 < 장 < 절 < 편, so key order cannot express the hierarchy. | Documented: `{}` allowed; readers order levels 편, 장, 절, 관. |
| 5 | export / Lean | The sym stage shares vocabulary per group (a 시행령 uses its parent's) and writes one Lean file per group; the contract put `lean/*` in every law directory, which cannot build for member laws. | Lean files live in `laws/<sym_group>/lean/`; member laws' `meta.files.lean_*` point there. `sym_group` is now required (null without sym). Lean shards: their concatenation builds (the old "each shard builds on its own imports" was not achievable). Checked by validate.py. |
| 6 | export / sym | Real records keep `tgt`, `tgt_class`, `obj_class` inside `axes`; the export and the `sym_norms` table expect them at the top level. | Documented: the exporter writes them at the top level, as `13_sym_run` already merges them. |
| 7 | determinism | Partial export "regenerates indexes from law directories present", but terms, term uses and edge summaries are not in law directories; `refs_in` of laws not rewritten goes stale if the graph run changed. | Partial export allowed only with the same 01/02 runs; indexes built from source runs plus present sym records. |
| 8 | determinism | Per-law provenance was missing, so a partial export could not say where a law directory came from; order of `source_runs`/`corpus_pins` unspecified; shard cut points unspecified; JSON sharding impossible. | `meta.source_runs` added (subset of `export.json`, checked); both lists sorted; greedy deterministic shards; `.json` never sharded. TSV sort order made precise per column. |
| 9 | determinism / Windows | Python text mode writes CRLF on Windows; collection repos checked out with `core.autocrlf` would no longer match their `sha256`. | run.md and export.md require binary or `newline="\n"` writes; dataset.md requires a `.gitattributes` in each collection repo. |
| 10 | provenance | Commits were allowed as 7-hex short hashes, which become ambiguous. | Full 40-hex for `code.commit`, invocations, collection commits, `exporter.commit`, `meta.source.commit`; examples updated. |
| 11 | runs | Targeted reruns of selected articles (central to the plan's "rerun only what is needed") had no defined way back into a complete adopted result: `current/` holds one run, a scoped run is incomplete. | New `base_run` (run.md §3.4): a scoped rerun of a law/article-keyed stage carries over the base run's records outside its scope, so `current/<stage>.txt` keeps naming one complete run and no consumer changes. Records keep their own `run_id`; export `source_runs` lists them. Added to manifest schema, JobRequest/Job (OpenAPI, TS). validate.py checks `parent_runs` = input runs + base run. |
| 12 | runs | Status table did not allow the transitions the daemon contract requires (restart re-queues interrupted jobs; resume of failed runs; cancelling a waiting batch; start-time pin failure). | Table extended: interrupted/failed → queued, waiting_external → cancelled, queued → failed. |
| 13 | runs / Windows | Liveness by "lock file" or PID is unreliable on Windows (stale files after a crash, fast PID reuse). `os.replace` fails while a reader holds the file. | OS-level lock on `runs/<id>/.lock` defines liveness; writers retry `os.replace`; `current/` pointers use tmp-then-replace. |
| 14 | runs / Windows | Child scripts print Korean; a cp1252/cp949 console encoding crashes them. Hard links fail across volumes. Worktree paths differ between lanes. | Adapters set `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, read output as UTF-8 with replacement; hard link falls back to copy; repo files recorded as `lawlean/<path>` regardless of checkout. |
| 15 | stages | `{param:x}` "drops the argument and its flag" did not say which element is the flag. | Precise rule: the element before it if it starts with `-`. |
| 16 | daemon / Windows | `localhost` may resolve to `::1` first on Windows (Node/Electron clients then fail or stall); the daemon listens on IPv4 only. Port 8765 may be taken. | Clients use `127.0.0.1`; the daemon falls back to a free port recorded in `daemon.json`; stale `daemon.json` ignored. |
| 17 | daemon / Windows | A daemon started as a child of the GUI can die with it or on a broken stdout pipe; cancelling a stage kills only the direct child, leaving worker processes. | Daemon started detached with logs to `out/logs/daemon.log`; cancel terminates the process tree (job object on Windows). |
| 18 | security | Path rules for `/v1/runs/{id}/files/…` and `/v1/dataset/…` were "refuse anything outside"; Windows adds backslashes, drive letters, ADS (`:`), device names, trailing dots. Preset names allowed `..` and mixed case. Path ids had no patterns. | Explicit path rules (reject `\`, `:`, `.`/`..`/empty segments, trailing dot/space, device names; resolve real path; only declared outputs and logs). Patterns for runId, stageId, jobId; preset names lower-case `^[a-z0-9][a-z0-9_-]{0,63}$`. |
| 19 | security | CORS response, request without `Origin`, body size and DuckDB hardening were unstated. | Exact-origin CORS with listed headers; no `Origin` allowed (non-browser clients); 1 MiB body cap; `lock_configuration` plus memory/thread limits for queries. The public web viewer never talks to a local daemon. |
| 20 | viewer | Dataset files change when an adopted run changes, but the TS events had no such signal; `RunEvent` is a mapped type although the header claimed no mapping layer. | `current` event added with the wire → TS mapping documented; `/v1/dataset` honours `If-None-Match`. |
| 21 | viewer | `LeanDecl` line numbers were "inside `code`", which is meaningless for linking; `StageInfo` lacked outputs/resumable; `RunSummary` lacked counts; `SymbolInfo` lacked fields the schema has. | `LeanDecl.file` + line range in that file; fields added. |
| 22 | export | `term_id` naming vs the pipeline's `id`, and where the definition text comes from, were implicit. | Documented (term_id = 02 `id`; definition text = text of `defined_in` unit). |
| 23 | schemas | `$id` used a domain the project does not use. | Changed to the project's site domain (identifiers only; nothing fetches them). |
| 24 | tooling | validate.py did not check TSV headers, run-link rules or the OpenAPI file. | Added: TSV headers vs export.md §6, run_id/stage and parent_runs, OpenAPI parses and its file `$ref`s exist, meta source_runs and Lean location. |

Checked and found consistent: unit uid pattern against all 1.19 M units and 953 k edge endpoints; the four edge
kinds; term `form` values; per-law file sizes (largest `units.jsonl` 3.1 MB pretty-printed, largest `refs_in`
1.7 MB, largest `term_uses` 0.2 MB, all under 5 MB); `terms.tsv` is about 9.5 MB and will be two shards; no
floats in exported records (sanction caps are integer pairs).

## 2. Items beyond the plan

| Item | Keep? | Reason |
|---|---|---|
| `refs_out.jsonl` / `refs_in.jsonl` | keep | The structure view needs "cites" and "cited by"; one file each avoids scanning the whole edge set in the browser. |
| `vocab.jsonl`, `lean/conversion.json`, `lean/index.json` | keep | The norm and Lean views need symbol glosses, the `<<term>>` ↔ identifier table and declaration → article line ranges. |
| `symbols.tsv`, `symbol_uses/<group>.tsv` | keep | The term view (word → Lean options → articles) has no other source on the static site. |
| `/v1/dataset` serving | keep | Lets one viewer code path read local and published data (only the base URL differs); without it the daemon would need a second read API. Now tied to `current.changed` for cache invalidation. |
| Host and Origin checks, `Lawlean-Client` header | keep | "No authentication" is only safe if web pages in the user's browser cannot reach the daemon (DNS rebinding, cross-site requests). The checks cost nothing for local clients. |
| `/v1/resources`, `/v1/shutdown`, Idempotency-Key | keep | The job monitor shows the balancer state; clients need a clean stop; LLM submits cost money and must not double on retry. |
| §7 query tables and Parquet layout | keep | Same SQL on daemon and web is a plan requirement; the table list is the shared surface. |

## 3. Deferred

- Index growth when administrative rules (22,743) and ordinances (165,722) are exported: `laws.tsv` would be
  about 40 MB in shards. Add per-corpus indexes later (additive: new names in `export.indexes`).
- Disjunct-level links (hover one alternative of a condition → its source text) are not in v1; the landing page
  can use its own fixture. A later additive `sym` field could carry spans per formula part.
- Precedent edges (`version_of`, `J…` uids) and check findings have no export rules yet.
- Left to the implementing tasks: preset storage location (P2.2; names are already file-safe), stage registry
  location (P2.4), Idempotency-Key retention and cursor format (P3.1).
- The OpenAPI file is parsed and its file references checked, not linted against the full OpenAPI 3.1 rules.
